"""Compact terminal Markdown summary formatter for OFI Five-Dial snapshots."""

from __future__ import annotations

from typing import Any


def _fmt_num(val: Any, fmt: str, fallback: str = "MISSING") -> str:
    if val is None:
        return fallback
    return format(val, fmt)


def render_markdown_report(payload: dict[str, Any]) -> str:
    lines: list[str] = []
    meta = payload["meta"]
    pack_no = meta.get("pack_no")
    pack_label = f"Pack #{pack_no}" if pack_no is not None else "Pack #—"
    lines.append(f"# {meta['app_name']} — {pack_label} (Layer 1: Five-Dial Fake Out Filter)")
    lines.append(
        f"**Run Time:** {meta['generated_at']['utc']}  |  {meta['generated_at']['sgt']}"
    )
    lines.append(f"**Source Mode:** {meta['source_mode']}  |  **Rules:** `{meta['rules_version']}`")
    lines.append("")

    for tf_key in payload["timeframes"]:
        tf = payload["timeframes"][tf_key]
        label = tf_key.upper()
        spot = tf["dials"]["spot_cvd"]
        oi = tf["dials"]["coin_oi"]
        fund = tf["dials"]["funding"]
        gex = tf["dials"]["net_gex"]
        liq = tf["dials"]["liq_cluster"]
        cls = tf["classification"]

        lines.append(f"## Timeframe: {label}")
        if spot.get("status") == "OK":
            lines.append(
                f"- **Last Closed Candle:** {spot['last_bar_close']['utc']} | {spot['last_bar_close']['sgt']}"
            )
            lines.append(
                f"- **BTC/USDT Close:** `${spot['price_close']:,.2f}` "
                f"(1-bar `{spot['price_1bar_pct']:+.2f}%` | 6-bar `{spot['price_6bar_pct']:+.2f}%`)"
            )
        else:
            lines.append(f"- **Spot Candle:** `MISSING` ({spot.get('reason', 'unavailable')})")

        lines.append(
            f"- **Active Regime:** **{cls['regime_name']}** · Confidence: `{cls['confidence']}`"
        )
        lines.append(f"- **Bias:** {cls['operational_bias']}")
        bl = cls.get("bottom_line")
        if bl:
            lines.append(f"- **Bottom Line:** **{bl['stance']}** — {bl['why']}")
            lines.append(f"- **Execution / Tape Speed:** {bl['execution']}")
            lines.append(f"- **What Changes This View:** {bl['watch_next']}")

        if cls["overrides"]:
            lines.append("- **Active Overrides:** " + "; ".join(o["title"] for o in cls["overrides"]))
        if cls.get("trap_flags"):
            lines.append("- **Trap / Exhaustion Flags:** " + "; ".join(t["title"] for t in cls["trap_flags"]))
        lines.append("")
        lines.append("| Dial | Value | State | Source |")
        lines.append("| :--- | :--- | :--- | :--- |")

        if spot.get("status") == "OK":
            cb_fx = (
                f"CB Prem (FX-adj): `{spot['coinbase_premium_fx_adj_pct']:+.3f}%` "
                f"(raw `{spot['coinbase_premium_raw_pct']:+.3f}%`, USDT/USD `{spot['usdt_usd_fx']:.4f}`)"
                if spot.get("coinbase_premium_fx_adj_pct") is not None
                else (
                    f"CB Prem (raw): `{spot['coinbase_premium_raw_pct']:+.3f}%`"
                    if spot.get("coinbase_premium_raw_pct") is not None
                    else "CB Prem: `MISSING`"
                )
            )
            lines.append(
                f"| 1. Spot CVD (6-bar) | `{spot['cvd_6bar_btc']:+,.2f} BTC` (`{spot['delta_share_6bar_pct']:+.2f}%` share) · {cb_fx} "
                f"| `{cls['states']['spot_cvd']}` / `{spot['divergence_6bar']}` | {spot['source']} |"
            )
        else:
            lines.append(f"| 1. Spot CVD | `MISSING` | `MISSING` | {spot.get('source', '-')} |")

        if oi.get("status") == "OK":
            lines.append(
                f"| 2. Coin-OI (BTC) | `{oi['oi_btc']:,.2f} BTC` (1-bar `{oi['oi_1bar_chg_pct']:+.2f}%` · 6-bar `{oi['oi_6bar_chg_pct']:+.2f}%`) "
                f"| `{cls['states']['coin_oi']}` | {oi['source']} |"
            )
        else:
            lines.append(f"| 2. Coin-OI (BTC) | `MISSING` | `MISSING` | {oi.get('source', '-')} |")

        if fund.get("status") == "OK":
            pred = (
                f" · next `{fund['predicted_next_pct_8h']:+.4f}%`"
                if fund.get("predicted_next_pct_8h") is not None
                else ""
            )
            lines.append(
                f"| 3. Funding (8h) | Latest `{fund['latest_rate_pct_8h']:+.4f}%` · 3p avg `{fund['avg3_rate_pct_8h']:+.4f}%`{pred} "
                f"| `{cls['states']['funding']}` | {fund['source']} |"
            )
        else:
            lines.append(f"| 3. Funding (8h) | `MISSING` | `MISSING` | {fund.get('source', '-')} |")

        if gex.get("status") == "OK":
            flip_txt = (
                f"Flip ≈ `${gex['gamma_flip_strike']:,.0f}` (`{gex['gamma_flip_dist_pct']:+.2f}%`)"
                if gex.get("gamma_flip_strike") is not None
                else "Flip: none in grid"
            )
            net_m = gex["net_gex_usd_per_1pct"] / 1e6
            net_str = f"+${net_m:.2f}M" if net_m >= 0 else f"-${abs(net_m):.2f}M"
            lines.append(
                f"| 4. Net GEX (model est.) | `{net_str}` / 1% · {flip_txt} "
                f"| `{gex['regime']}` | {gex['source']} |"
            )
        else:
            lines.append(f"| 4. Net GEX (model est.) | `MISSING` | `MISSING` | {gex.get('source', '-')} |")

        if liq.get("status") == "OK":
            ab = _fmt_num(liq.get("liq_above_usd"), ",.0f")
            bl = _fmt_num(liq.get("liq_below_usd"), ",.0f")
            lines.append(
                f"| 5. Liq Cluster | Above `${ab}` · Below `${bl}` | Nearest `{liq['nearest_side']}` | manual |"
            )
        else:
            lines.append(f"| 5. Liq Cluster | `MISSING` (manual heatmap input not provided) | `MISSING` | manual |")

        lines.append("")
        lines.append("**Pre-Order 4-Question Sanity Check:**")
        for item in cls["sanity_check"]:
            lines.append(f"- {item['q']} **[{item['status']}]** {item['answer']}")
        lines.append("")

    return "\n".join(lines)
