"""Read-only public exchange collectors for the Five-Dial Fake Out Filter.

Sources (zero API keys required):
- Dial 1: Binance Vision Spot klines (`data-api.binance.vision`) + Coinbase BTC-USD & USDT-USD
- Dial 2: OKX BTC-USDT-SWAP OI history (BTC-denominated, `4H` & `1Dutc`) -> Binance fapi fallback
- Dial 3: OKX BTC-USDT-SWAP funding history + current rate -> Binance fapi fallback
- Dial 4: Deribit public v2 BTC options book summaries + instruments + index price
- Dial 5: Manual inputs only (never fabricated)
"""

from __future__ import annotations

from typing import Any

from .http_client import FetchError, fetch_json
from .math_gex import compute_deribit_gex
from .timeutils import fmt_dual, now_utc_ms

INTERVAL_MS = {
    "4h": 4 * 3600 * 1000,
    "1d": 24 * 3600 * 1000,
}

OKX_PERIOD = {
    "4h": "4H",
    "1d": "1Dutc",
}

CLOSED_BAR_BUFFER_MS = 2_000


def parse_binance_klines(
    raw_rows: list[list[Any]],
    interval: str,
    now_ms: int,
) -> list[dict[str, Any]]:
    """Parse Binance 11-field klines, keeping strictly completed bars."""
    step_ms = INTERVAL_MS[interval]
    parsed: list[dict[str, Any]] = []
    seen: set[int] = set()
    for row in raw_rows:
        if not isinstance(row, list) or len(row) < 11:
            continue
        open_ms = int(row[0])
        close_ms = int(row[6])
        end_excl_ms = open_ms + step_ms
        # Strictly reject forming bars
        if close_ms >= now_ms or end_excl_ms > now_ms - CLOSED_BAR_BUFFER_MS:
            continue
        if open_ms in seen:
            continue
        seen.add(open_ms)

        o = float(row[1])
        h = float(row[2])
        l = float(row[3])
        c = float(row[4])
        vol_btc = float(row[5])
        vol_usdt = float(row[7])
        num_trades = int(row[8])
        taker_buy_btc = float(row[9])
        taker_buy_usdt = float(row[10])

        # Sanity validation (preserve verified zeros!)
        if min(o, h, l, c) <= 0 or h < l or vol_btc < 0 or taker_buy_btc < 0:
            continue
        if taker_buy_btc > vol_btc * 1.0001:
            continue

        taker_sell_btc = max(0.0, vol_btc - taker_buy_btc)
        taker_sell_usdt = max(0.0, vol_usdt - taker_buy_usdt)
        delta_btc = taker_buy_btc - taker_sell_btc
        delta_usdt = taker_buy_usdt - taker_sell_usdt

        parsed.append(
            {
                "open_time_utc_ms": open_ms,
                "close_time_utc_ms": close_ms,
                "end_exclusive_utc_ms": end_excl_ms,
                "open": o,
                "high": h,
                "low": l,
                "close": c,
                "vol_btc": vol_btc,
                "vol_usdt": vol_usdt,
                "num_trades": num_trades,
                "taker_buy_btc": taker_buy_btc,
                "taker_sell_btc": taker_sell_btc,
                "taker_buy_usdt": taker_buy_usdt,
                "taker_sell_usdt": taker_sell_usdt,
                "delta_btc": delta_btc,
                "delta_usdt": delta_usdt,
            }
        )
    parsed.sort(key=lambda r: r["open_time_utc_ms"])
    return parsed


def compute_spot_dial(
    candles: list[dict[str, Any]],
    cb_btc_usd: float | None,
    cb_usdt_usd: float | None,
    interval: str,
    *,
    binance_live_price: float | None = None,
) -> dict[str, Any]:
    """Summarize Dial 1 (Spot CVD, price return, Coinbase Premium raw & FX-adjusted)."""
    if len(candles) < 7:
        return {
            "status": "MISSING",
            "reason": f"Insufficient closed candles ({len(candles)} < 7)",
            "source": "data-api.binance.vision",
        }

    last = candles[-1]
    prev = candles[-2]
    win6 = candles[-6:]
    win12 = candles[-12:] if len(candles) >= 12 else candles

    price_1bar_pct = (last["close"] / prev["close"] - 1.0) * 100.0 if prev["close"] > 0 else None
    price_6bar_pct = (
        (win6[-1]["close"] / win6[0]["open"] - 1.0) * 100.0 if win6[0]["open"] > 0 else None
    )

    cvd_6_btc = sum(b["delta_btc"] for b in win6)
    cvd_6_usdt = sum(b["delta_usdt"] for b in win6)
    vol_6_btc = sum(b["vol_btc"] for b in win6)
    prev6 = candles[-12:-6] if len(candles) >= 12 else []
    vol_prev6_btc = sum(b["vol_btc"] for b in prev6) if prev6 else None
    vol_6bar_chg_pct = (
        (vol_6_btc / vol_prev6_btc - 1.0) * 100.0
        if (vol_prev6_btc is not None and vol_prev6_btc > 0)
        else None
    )
    buy_6_btc = sum(b["taker_buy_btc"] for b in win6)
    buy_share_6_pct = (buy_6_btc / vol_6_btc * 100.0) if vol_6_btc > 0 else None
    delta_share_6_pct = (cvd_6_btc / vol_6_btc * 100.0) if vol_6_btc > 0 else None
    delta_share_1_pct = (last["delta_btc"] / last["vol_btc"] * 100.0) if last["vol_btc"] > 0 else None

    # Cumulative delta sparkline anchored at 0 at start of win12
    cum = 0.0
    spark_cvd: list[dict[str, Any]] = []
    for b in win12:
        cum += b["delta_btc"]
        spark_cvd.append(
            {
                "end_ms": b["end_exclusive_utc_ms"],
                "delta_btc": round(b["delta_btc"], 2),
                "cum_delta_btc": round(cum, 2),
                "close": round(b["close"], 2),
            }
        )

    # Price vs CVD divergence over 6-bar window
    if price_6bar_pct is None:
        divergence = "UNKNOWN"
    elif price_6bar_pct > 0.3 and cvd_6_btc < 0:
        divergence = "BEARISH_DIVERGENCE"  # Price up, spot net selling
    elif price_6bar_pct < -0.3 and cvd_6_btc > 0:
        divergence = "BULLISH_DIVERGENCE"  # Price down, spot net buying
    elif abs(price_6bar_pct) <= 0.8 and cvd_6_btc < -vol_6_btc * 0.02:
        divergence = "SELLING_WITHOUT_DROP"  # Potential passive absorption / watch
    elif abs(price_6bar_pct) <= 0.8 and cvd_6_btc > vol_6_btc * 0.02:
        divergence = "BUYING_WITHOUT_LIFT"  # Potential quiet selling wall
    else:
        divergence = "ALIGNED"

    # Coinbase Premium: compare live Coinbase quote vs live Binance BTCUSDT spot
    # (never compare a live quote to a stale 4H/1D closed bar!).
    cb_ref_binance = binance_live_price if (binance_live_price and binance_live_price > 0) else last["close"]
    cb_ref_basis = "live_ticker" if (binance_live_price and binance_live_price > 0) else "last_closed_bar"
    cb_raw_pct = None
    cb_raw_usd = None
    cb_fx_adj_pct = None
    cb_fx_adj_usd = None
    cb_btc_usdt_equiv = None
    if cb_btc_usd is not None and cb_btc_usd > 0 and cb_ref_binance > 0:
        cb_raw_usd = cb_btc_usd - cb_ref_binance
        cb_raw_pct = (cb_btc_usd / cb_ref_binance - 1.0) * 100.0
        if cb_usdt_usd is not None and cb_usdt_usd > 0:
            cb_btc_usdt_equiv = cb_btc_usd / cb_usdt_usd
            cb_fx_adj_usd = cb_btc_usdt_equiv - cb_ref_binance
            cb_fx_adj_pct = (cb_btc_usdt_equiv / cb_ref_binance - 1.0) * 100.0

    # Simple range position for context (last 12 closed bars)
    hi_12 = max(b["high"] for b in win12)
    lo_12 = min(b["low"] for b in win12)

    return {
        "status": "OK",
        "source": "data-api.binance.vision",
        "interval": interval,
        "closed_bars_used": len(candles),
        "last_bar_open": fmt_dual(last["open_time_utc_ms"]),
        "last_bar_close": fmt_dual(last["end_exclusive_utc_ms"]),
        "price_open": round(last["open"], 2),
        "price_high": round(last["high"], 2),
        "price_low": round(last["low"], 2),
        "price_close": round(last["close"], 2),
        "price_1bar_pct": round(price_1bar_pct, 3) if price_1bar_pct is not None else None,
        "price_6bar_pct": round(price_6bar_pct, 3) if price_6bar_pct is not None else None,
        "range_12_high": round(hi_12, 2),
        "range_12_low": round(lo_12, 2),
        "last_bar_vol_btc": round(last["vol_btc"], 2),
        "last_bar_delta_btc": round(last["delta_btc"], 2),
        "last_bar_delta_usdt": round(last["delta_usdt"], 2),
        "last_bar_delta_share_pct": round(delta_share_1_pct, 2) if delta_share_1_pct is not None else None,
        "vol_6bar_btc": round(vol_6_btc, 2),
        "vol_prev6_btc": round(vol_prev6_btc, 2) if vol_prev6_btc is not None else None,
        "vol_6bar_chg_pct": round(vol_6bar_chg_pct, 2) if vol_6bar_chg_pct is not None else None,
        "cvd_6bar_btc": round(cvd_6_btc, 2),
        "cvd_6bar_usdt": round(cvd_6_usdt, 2),
        "buy_share_6bar_pct": round(buy_share_6_pct, 2) if buy_share_6_pct is not None else None,
        "delta_share_6bar_pct": round(delta_share_6_pct, 2) if delta_share_6_pct is not None else None,
        "divergence_6bar": divergence,
        "coinbase_btc_usd": round(cb_btc_usd, 2) if cb_btc_usd is not None else None,
        "usdt_usd_fx": round(cb_usdt_usd, 6) if cb_usdt_usd is not None else None,
        "coinbase_premium_raw_pct": round(cb_raw_pct, 4) if cb_raw_pct is not None else None,
        "coinbase_premium_raw_usd": round(cb_raw_usd, 2) if cb_raw_usd is not None else None,
        "coinbase_premium_fx_adj_pct": round(cb_fx_adj_pct, 4) if cb_fx_adj_pct is not None else None,
        "coinbase_premium_fx_adj_usd": round(cb_fx_adj_usd, 2) if cb_fx_adj_usd is not None else None,
        "coinbase_btc_usdt_equiv": round(cb_btc_usdt_equiv, 2) if cb_btc_usdt_equiv is not None else None,
        "coinbase_ref_binance_usd": round(cb_ref_binance, 2),
        "coinbase_ref_basis": cb_ref_basis,
        "coinbase_note": (
            "Live Coinbase quote vs live Binance BTCUSDT spot ticker."
            if (cb_btc_usd is not None and cb_ref_basis == "live_ticker")
            else (
                "Live Coinbase quote vs last closed Binance bar (live ticker unavailable)."
                if cb_btc_usd is not None
                else "Coinbase quote unavailable."
            )
        ),
        "sparkline": spark_cvd,
    }


def fetch_spot_dial(interval: str, now_ms: int) -> dict[str, Any]:
    url = (
        "https://data-api.binance.vision/api/v3/klines"
        f"?symbol=BTCUSDT&interval={interval}&limit=30"
    )
    try:
        raw = fetch_json(url)
        candles = parse_binance_klines(raw, interval, now_ms)
    except Exception as exc:
        return {"status": "MISSING", "reason": str(exc), "source": "data-api.binance.vision"}

    cb_btc_usd = None
    cb_usdt_usd = None
    binance_live_price = None
    try:
        r_bn = fetch_json("https://data-api.binance.vision/api/v3/ticker/price?symbol=BTCUSDT", timeout=10, retries=1)
        binance_live_price = float(r_bn["price"])
    except Exception:
        binance_live_price = None
    try:
        r_cb = fetch_json("https://api.coinbase.com/v2/prices/BTC-USD/spot", timeout=10, retries=1)
        cb_btc_usd = float(r_cb["data"]["amount"])
    except Exception:
        cb_btc_usd = None
    try:
        r_fx = fetch_json("https://api.coinbase.com/v2/prices/USDT-USD/spot", timeout=10, retries=1)
        cb_usdt_usd = float(r_fx["data"]["amount"])
    except Exception:
        cb_usdt_usd = None

    return compute_spot_dial(
        candles,
        cb_btc_usd,
        cb_usdt_usd,
        interval,
        binance_live_price=binance_live_price,
    )


def fetch_coin_oi_dial(
    interval: str,
    now_ms: int,
    max_ts_ms: int | None = None,
) -> dict[str, Any]:
    """Dial 2: BTC-denominated Open Interest % change (OKX primary, Binance fapi fallback)."""
    cutoff_ms = max_ts_ms if max_ts_ms is not None else now_ms
    period_okx = OKX_PERIOD[interval]
    errors: list[str] = []

    # Primary: OKX (strictly BTC column index 2)
    try:
        url = (
            "https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history"
            f"?instId=BTC-USDT-SWAP&period={period_okx}&limit=24"
        )
        payload = fetch_json(url)
        if str(payload.get("code")) != "0":
            raise FetchError(f"OKX code={payload.get('code')} msg={payload.get('msg')}")
        rows: list[tuple[int, float]] = []
        for item in payload.get("data", []):
            ts = int(item[0])
            oi_btc = float(item[2])
            if oi_btc > 0 and ts <= cutoff_ms:
                rows.append((ts, oi_btc))
        rows.sort(key=lambda x: x[0])
        if len(rows) >= 7:
            return _summarize_oi_series(rows, f"okx (BTC-USDT-SWAP, {period_okx})", interval)
        errors.append(f"OKX returned only {len(rows)} usable rows")
    except Exception as exc:
        errors.append(f"OKX failed: {exc}")

    # Fallback: Binance USD-M Futures (may geo-block/timeout in some regions)
    try:
        url = (
            "https://fapi.binance.com/futures/data/openInterestHist"
            f"?symbol=BTCUSDT&period={interval}&limit=24"
        )
        payload = fetch_json(url, timeout=8, retries=1)
        rows = []
        for item in payload:
            ts = int(item["timestamp"])
            oi_btc = float(item["sumOpenInterest"])
            if oi_btc > 0 and ts <= cutoff_ms:
                rows.append((ts, oi_btc))
        rows.sort(key=lambda x: x[0])
        if len(rows) >= 7:
            return _summarize_oi_series(rows, f"binance-fapi (BTCUSDT, {interval})", interval)
        errors.append(f"Binance fapi returned only {len(rows)} usable rows")
    except Exception as exc:
        errors.append(f"Binance fapi failed: {exc}")

    return {
        "status": "MISSING",
        "reason": " | ".join(errors) or "No Coin-OI source available",
        "source": "okx / binance-fapi",
    }


def _summarize_oi_series(
    rows: list[tuple[int, float]],
    source: str,
    interval: str,
) -> dict[str, Any]:
    last_ts, last_oi = rows[-1]
    prev_ts, prev_oi = rows[-2]
    b6_ts, b6_oi = rows[-7]
    win12 = rows[-12:] if len(rows) >= 12 else rows

    chg_1_pct = (last_oi / prev_oi - 1.0) * 100.0 if prev_oi > 0 else None
    chg_6_pct = (last_oi / b6_oi - 1.0) * 100.0 if b6_oi > 0 else None

    return {
        "status": "OK",
        "source": source,
        "interval": interval,
        "unit": "BTC",
        "samples_used": len(rows),
        "last_timestamp": fmt_dual(last_ts),
        "prev_timestamp": fmt_dual(prev_ts),
        "base6_timestamp": fmt_dual(b6_ts),
        "oi_btc": round(last_oi, 2),
        "oi_1bar_chg_pct": round(chg_1_pct, 3) if chg_1_pct is not None else None,
        "oi_6bar_chg_pct": round(chg_6_pct, 3) if chg_6_pct is not None else None,
        "oi_1bar_chg_btc": round(last_oi - prev_oi, 2),
        "oi_6bar_chg_btc": round(last_oi - b6_oi, 2),
        "sparkline": [{"ts_ms": ts, "oi_btc": round(val, 2)} for ts, val in win12],
    }


def fetch_funding_dial(now_ms: int) -> dict[str, Any]:
    """Dial 3: Settled perpetual funding rate (OKX primary, Binance fallback)."""
    errors: list[str] = []

    try:
        hist_url = "https://www.okx.com/api/v5/public/funding-rate-history?instId=BTC-USDT-SWAP&limit=9"
        payload = fetch_json(hist_url)
        if str(payload.get("code")) != "0":
            raise FetchError(f"OKX code={payload.get('code')} msg={payload.get('msg')}")
        settled = []
        for item in payload.get("data", []):
            ts = int(item["fundingTime"])
            rate_str = item.get("realizedRate") or item.get("fundingRate")
            if rate_str is None:
                continue
            settled.append((ts, float(rate_str)))
        settled.sort(key=lambda x: x[0])

        current_rate = None
        next_funding_ms = None
        try:
            cur = fetch_json("https://www.okx.com/api/v5/public/funding-rate?instId=BTC-USDT-SWAP", timeout=10, retries=1)
            if str(cur.get("code")) == "0" and cur.get("data"):
                current_rate = float(cur["data"][0]["fundingRate"])
                next_funding_ms = int(cur["data"][0]["fundingTime"])
        except Exception:
            pass

        if settled:
            return _summarize_funding(settled, current_rate, next_funding_ms, "okx (BTC-USDT-SWAP)")
        errors.append("OKX funding history empty")
    except Exception as exc:
        errors.append(f"OKX failed: {exc}")

    try:
        payload = fetch_json("https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT&limit=9", timeout=8, retries=1)
        settled = [(int(item["fundingTime"]), float(item["fundingRate"])) for item in payload]
        settled.sort(key=lambda x: x[0])
        if settled:
            return _summarize_funding(settled, None, None, "binance-fapi (BTCUSDT)")
        errors.append("Binance funding history empty")
    except Exception as exc:
        errors.append(f"Binance fapi failed: {exc}")

    return {
        "status": "MISSING",
        "reason": " | ".join(errors) or "No funding source available",
        "source": "okx / binance-fapi",
    }


def _summarize_funding(
    settled: list[tuple[int, float]],
    current_rate: float | None,
    next_funding_ms: int | None,
    source: str,
) -> dict[str, Any]:
    last_ts, last_rate = settled[-1]
    last3 = [r for _, r in settled[-3:]]
    avg3 = sum(last3) / len(last3)

    # Funding rate thresholds (% per 8h):
    # >= +0.025% = high positive crowding; <= -0.005% = negative / short crowding; between = neutral
    avg3_pct = avg3 * 100.0
    if avg3_pct >= 0.025:
        crowding = "HIGH_POSITIVE"
    elif avg3_pct <= -0.005:
        crowding = "NEGATIVE"
    else:
        crowding = "NEUTRAL"

    return {
        "status": "OK",
        "source": source,
        "last_settled_time": fmt_dual(last_ts),
        "latest_rate_pct_8h": round(last_rate * 100.0, 5),
        "avg3_rate_pct_8h": round(avg3_pct, 5),
        "annualized_avg3_pct": round(avg3_pct * 3.0 * 365.0, 2),
        "predicted_next_pct_8h": round(current_rate * 100.0, 5) if current_rate is not None else None,
        "next_funding_time": fmt_dual(next_funding_ms) if next_funding_ms else None,
        "crowding_state": crowding,
        "history": [
            {"ts_ms": ts, "rate_pct_8h": round(r * 100.0, 5)} for ts, r in settled[-9:]
        ],
    }


def fetch_gex_dial(now_ms: int | None = None) -> dict[str, Any]:
    """Dial 4: Deribit public BTC options Net GEX & Gamma Flip (estimated model)."""
    ts_ms = now_ms if now_ms is not None else now_utc_ms()
    try:
        idx = fetch_json("https://www.deribit.com/api/v2/public/get_index_price?index_name=btc_usd")
        index_price = float(idx["result"]["index_price"])
        books = fetch_json(
            "https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=BTC&kind=option",
            timeout=20,
        )["result"]
        insts = fetch_json(
            "https://www.deribit.com/api/v2/public/get_instruments?currency=BTC&kind=option&expired=false",
            timeout=20,
        )["result"]
        res = compute_deribit_gex(books, insts, index_price, ts_ms)
        res["status"] = "OK"
        res["source"] = "deribit.com/api/v2 (BTC options)"
        res["observed_at"] = fmt_dual(ts_ms)
        return res
    except Exception as exc:
        return {
            "status": "MISSING",
            "reason": str(exc),
            "source": "deribit.com/api/v2",
        }


def build_liq_dial(liq_above: float | None, liq_below: float | None, spot_price: float | None) -> dict[str, Any]:
    """Dial 5: Manual liquidation cluster inputs only (zero fabrication)."""
    if liq_above is None and liq_below is None:
        return {
            "status": "MISSING",
            "reason": "Manual heatmap input not provided (use --liq-above / --liq-below or mobile UI).",
            "source": "manual",
            "liq_above_usd": None,
            "liq_below_usd": None,
            "above_dist_pct": None,
            "below_dist_pct": None,
            "nearest_side": None,
        }

    above_dist = None
    below_dist = None
    if spot_price and spot_price > 0:
        if liq_above is not None and liq_above > 0:
            above_dist = round((liq_above / spot_price - 1.0) * 100.0, 2)
        if liq_below is not None and liq_below > 0:
            below_dist = round((liq_below / spot_price - 1.0) * 100.0, 2)

    nearest = None
    if above_dist is not None and below_dist is not None:
        nearest = "ABOVE" if abs(above_dist) <= abs(below_dist) else "BELOW"
    elif above_dist is not None:
        nearest = "ABOVE"
    elif below_dist is not None:
        nearest = "BELOW"

    return {
        "status": "OK",
        "source": "manual (user heatmap input)",
        "liq_above_usd": round(liq_above, 2) if liq_above is not None else None,
        "liq_below_usd": round(liq_below, 2) if liq_below is not None else None,
        "above_dist_pct": above_dist,
        "below_dist_pct": below_dist,
        "nearest_side": nearest,
    }
