"""Pure-stdlib Black-Scholes / Black-76 gamma & Net GEX calculator for Deribit options.

Standard dealer assumption (explicitly an estimated model, NOT observed dealer books):
- Dealers are modeled as NET LONG calls (+1) and NET SHORT puts (-1).
- GEX per 1% spot move for a contract:
      gex_1pct = sign * gamma * oi_btc * contract_size * (spot ** 2) * 0.01
"""

from __future__ import annotations

import math
from typing import Any

SQRT_2PI = math.sqrt(2.0 * math.pi)
MS_PER_YEAR = 365.25 * 24.0 * 3600.0 * 1000.0
MIN_TIME_YEARS = 1.0 / (365.25 * 24.0 * 60.0)  # 1 minute floor


def bs_gamma(spot: float, strike: float, t_years: float, sigma: float) -> float:
    """Black-Scholes gamma with r=0 (appropriate for Deribit inverse/forward options)."""
    if spot <= 0 or strike <= 0 or sigma <= 0 or t_years <= 0:
        return 0.0
    sqrt_t = math.sqrt(t_years)
    denom = sigma * sqrt_t
    if denom <= 0:
        return 0.0
    d1 = (math.log(spot / strike) + 0.5 * sigma * sigma * t_years) / denom
    pdf = math.exp(-0.5 * d1 * d1) / SQRT_2PI
    return pdf / (spot * denom)


def _net_gex_at_spot(contracts: list[dict[str, float]], spot: float) -> float:
    s2_01 = spot * spot * 0.01
    total = 0.0
    for c in contracts:
        g = bs_gamma(spot, c["strike"], c["t_years"], c["sigma"])
        total += c["sign"] * g * c["oi_btc"] * c["contract_size"] * s2_01
    return total


def compute_deribit_gex(
    book_summaries: list[dict[str, Any]],
    instruments: list[dict[str, Any]],
    index_price: float,
    now_ms: int,
    *,
    grid_points: int = 101,
) -> dict[str, Any]:
    """Compute strike-level Net GEX (USD per 1% move) and approximate Gamma Flip."""
    if not index_price or index_price <= 0:
        raise ValueError("index_price must be positive")

    inst_map: dict[str, dict[str, Any]] = {}
    for inst in instruments:
        name = inst.get("instrument_name")
        if name and inst.get("is_active", True):
            inst_map[name] = inst

    contracts: list[dict[str, float]] = []
    strike_gex: dict[float, float] = {}
    call_gex = 0.0
    put_gex = 0.0
    total_oi_btc = 0.0
    skipped_zero_oi = 0
    skipped_invalid = 0

    for row in book_summaries:
        name = row.get("instrument_name")
        inst = inst_map.get(name)
        if not inst:
            continue

        oi_raw = row.get("open_interest")
        if oi_raw is None:
            skipped_invalid += 1
            continue
        oi_btc = float(oi_raw)
        if oi_btc <= 0:
            skipped_zero_oi += 1
            continue

        mark_iv_pct = row.get("mark_iv")
        strike = inst.get("strike")
        exp_ms = inst.get("expiration_timestamp")
        opt_type = str(inst.get("option_type", "")).lower()
        contract_size = float(inst.get("contract_size", 1.0) or 1.0)

        if mark_iv_pct is None or strike is None or exp_ms is None:
            skipped_invalid += 1
            continue
        sigma = float(mark_iv_pct) / 100.0
        strike_f = float(strike)
        t_years = (float(exp_ms) - float(now_ms)) / MS_PER_YEAR
        if t_years <= 0 or sigma <= 0 or strike_f <= 0:
            skipped_invalid += 1
            continue
        if t_years < MIN_TIME_YEARS:
            t_years = MIN_TIME_YEARS

        if opt_type == "call":
            sign = 1.0
        elif opt_type == "put":
            sign = -1.0
        else:
            skipped_invalid += 1
            continue

        g = bs_gamma(index_price, strike_f, t_years, sigma)
        gex_val = sign * g * oi_btc * contract_size * (index_price ** 2) * 0.01

        if sign > 0:
            call_gex += gex_val
        else:
            put_gex += gex_val
        total_oi_btc += oi_btc
        strike_gex[strike_f] = strike_gex.get(strike_f, 0.0) + gex_val
        contracts.append(
            {
                "strike": strike_f,
                "t_years": t_years,
                "sigma": sigma,
                "oi_btc": oi_btc,
                "contract_size": contract_size,
                "sign": sign,
            }
        )

    if not contracts:
        raise ValueError("No valid active Deribit BTC option contracts with OI > 0")

    net_gex = call_gex + put_gex
    regime = "POSITIVE_GEX" if net_gex >= 0 else "NEGATIVE_GEX"

    # Find Gamma Flip strike closest to current spot over [0.55*S, 1.55*S]
    low_s = index_price * 0.55
    high_s = index_price * 1.55
    step = (high_s - low_s) / (grid_points - 1)
    spots = [low_s + i * step for i in range(grid_points)]
    vals = [_net_gex_at_spot(contracts, s) for s in spots]

    flips: list[float] = []
    for i in range(len(spots) - 1):
        v0, v1 = vals[i], vals[i + 1]
        if v0 == 0.0:
            flips.append(spots[i])
        elif (v0 < 0.0 < v1) or (v0 > 0.0 > v1):
            frac = -v0 / (v1 - v0)
            flips.append(spots[i] + frac * (spots[i + 1] - spots[i]))

    gamma_flip = min(flips, key=lambda x: abs(x - index_price)) if flips else None
    flip_dist_pct = ((gamma_flip / index_price - 1.0) * 100.0) if gamma_flip is not None else None

    # Top positive & negative gamma strikes near spot (±35%)
    near_strikes = [
        (k, v) for k, v in strike_gex.items() if 0.65 * index_price <= k <= 1.35 * index_price
    ]
    top_pos = sorted([(k, v) for k, v in near_strikes if v > 0], key=lambda x: -x[1])[:3]
    top_neg = sorted([(k, v) for k, v in near_strikes if v < 0], key=lambda x: x[1])[:3]

    return {
        "model_tag": "ESTIMATED_MODEL",
        "dealer_assumption": "standard (long calls +, short puts -)",
        "index_price_usd": round(index_price, 2),
        "net_gex_usd_per_1pct": round(net_gex, 2),
        "call_gex_usd_per_1pct": round(call_gex, 2),
        "put_gex_usd_per_1pct": round(put_gex, 2),
        "regime": regime,
        "gamma_flip_strike": round(gamma_flip, 2) if gamma_flip is not None else None,
        "gamma_flip_dist_pct": round(flip_dist_pct, 3) if flip_dist_pct is not None else None,
        "total_options_oi_btc": round(total_oi_btc, 2),
        "contracts_used": len(contracts),
        "contracts_skipped_zero_oi": skipped_zero_oi,
        "contracts_skipped_invalid": skipped_invalid,
        "top_positive_strikes": [
            {"strike": k, "gex_usd_per_1pct": round(v, 2)} for k, v in top_pos
        ],
        "top_negative_strikes": [
            {"strike": k, "gex_usd_per_1pct": round(v, 2)} for k, v in top_neg
        ],
    }
