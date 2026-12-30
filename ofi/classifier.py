"""Deterministic Five-Dial Master Matrix classifier, 4 Overrides, and 4Q Sanity Check.

Keep all numeric thresholds in `RULES` so Python and client-side JS stay 100% aligned.
"""

from __future__ import annotations

from typing import Any

RULES: dict[str, Any] = {
    "version": "five-dial-rules/1.2",
    "price_up_pct": 0.8,
    "price_down_pct": -0.8,
    "price_plunge_pct": -4.0,
    "spot_cvd_delta_share_pos_pct": 2.0,
    "spot_cvd_delta_share_neg_pct": -2.0,
    "spot_cvd_heavy_neg_pct": -4.0,
    "oi_modest_high_pct": 2.0,
    "oi_surging_pct": 3.0,
    "oi_falling_pct": -1.5,
    "oi_collapsing_pct": -5.0,
    "funding_high_pos_pct_8h": 0.025,
    "funding_neg_pct_8h": -0.005,
    "funding_deep_neg_pct_8h": -0.02,
    "vol_exhaustion_pct": -15.0,
    "trap_price_min_pct": 1.2,
    "trap_oi_max_pct": -2.0,
    "trap_high_price_pct": 2.5,
    "trap_high_oi_pct": -3.5,
}

MATRIX_ROWS: list[dict[str, str]] = [
    {
        "id": "HEALTHY_SPOT_RALLY",
        "name": "Healthy Spot Rally",
        "price": "Rising",
        "spot_cvd": "Rising",
        "oi_funding": "OI modest · Funding Neutral",
        "gex_liq": "Any GEX · Short liqs above",
        "read": "Real spot demand leading without excess crowding; hold exposure or bid shallow pullbacks.",
        "tone": "bull",
    },
    {
        "id": "FRAGILE_PERP_PUMP",
        "name": "Fragile Perp Pump",
        "price": "Rising",
        "spot_cvd": "Flat / Down",
        "oi_funding": "OI surging · Funding high +",
        "gex_liq": "Neg GEX · Long liqs below",
        "read": "Leveraged longs chasing thin air while spot sits out; avoid chasing, scale sells into resistance.",
        "tone": "warn",
    },
    {
        "id": "SPOT_BACKED_SQUEEZE",
        "name": "Spot-Backed Squeeze",
        "price": "Rising",
        "spot_cvd": "Rising",
        "oi_funding": "OI falling · Funding negative",
        "gex_liq": "Neg GEX · Short liqs above",
        "read": "Shorts forcibly closed while spot steps in; constructive reset, wait for first higher-low retest.",
        "tone": "bull",
    },
    {
        "id": "PASSIVE_ABSORPTION",
        "name": "Passive Absorption",
        "price": "Sideways",
        "spot_cvd": "Heavy selling",
        "oi_funding": "OI rising · Funding negative",
        "gex_liq": "Pos GEX · Short liqs above",
        "read": "Large limit bids soaking up aggressive selling at support; coiled upside watch, prime accumulation check.",
        "tone": "bull",
    },
    {
        "id": "QUIET_DISTRIBUTION",
        "name": "Quiet Distribution",
        "price": "Sideways",
        "spot_cvd": "Selling",
        "oi_funding": "OI rising · Funding high +",
        "gex_liq": "Pos GEX · Long liqs below",
        "read": "Spot holders unloading into leveraged FOMO; high breakdown risk, tighten upside targets.",
        "tone": "bear",
    },
    {
        "id": "AGGRESSIVE_SHORT_PRESS",
        "name": "Aggressive Short Press",
        "price": "Falling",
        "spot_cvd": "Falling",
        "oi_funding": "OI rising · Funding negative",
        "gex_liq": "Neg GEX · Long liqs below",
        "read": "Spot selling and fresh perp shorts aligned downward; stand aside until absorption or flush appears.",
        "tone": "bear",
    },
    {
        "id": "LIQUIDATION_RESET",
        "name": "Liquidation Reset",
        "price": "Plunging",
        "spot_cvd": "Flat / Turning",
        "oi_funding": "OI collapsing · Funding deep -",
        "gex_liq": "Neg GEX · Liq cluster swept",
        "read": "Excess leverage scrubbed clean into forced selling; watch for stabilization before staging bids.",
        "tone": "info",
    },
    {
        "id": "SHORT_COVERING_TRAP",
        "name": "Short-Covering Trap (Bull Trap Risk)",
        "price": "Rising",
        "spot_cvd": "Flat / Down",
        "oi_funding": "OI falling · Any funding",
        "gex_liq": "Any GEX · Retest pending",
        "read": "Forced short-covering without confirming spot demand; vulnerable to reversal once covering ends.",
        "tone": "warn",
    },
    {
        "id": "BEAR_TRAP_WATCH",
        "name": "Bear Trap Watch",
        "price": "Falling",
        "spot_cvd": "Rising",
        "oi_funding": "OI falling · Any funding",
        "gex_liq": "Any GEX · Watch support hold",
        "read": "Leveraged flush while spot buyers quietly accumulate; avoid panic-selling and watch for base.",
        "tone": "info",
    },
]

MATRIX_BY_ID = {row["id"]: row for row in MATRIX_ROWS}


def _classify_price(price_6bar_pct: float | None) -> str:
    if price_6bar_pct is None:
        return "MISSING"
    if price_6bar_pct <= RULES["price_plunge_pct"]:
        return "PLUNGING"
    if price_6bar_pct <= RULES["price_down_pct"]:
        return "FALLING"
    if price_6bar_pct >= RULES["price_up_pct"]:
        return "RISING"
    return "SIDEWAYS"


def _classify_cvd(delta_share_6_pct: float | None) -> str:
    if delta_share_6_pct is None:
        return "MISSING"
    if delta_share_6_pct >= RULES["spot_cvd_delta_share_pos_pct"]:
        return "RISING"
    if delta_share_6_pct <= RULES["spot_cvd_heavy_neg_pct"]:
        return "HEAVY_SELLING"
    if delta_share_6_pct <= RULES["spot_cvd_delta_share_neg_pct"]:
        return "SELLING"
    return "FLAT"


def _classify_oi(oi_6_pct: float | None) -> str:
    if oi_6_pct is None:
        return "MISSING"
    if oi_6_pct <= RULES["oi_collapsing_pct"]:
        return "COLLAPSING"
    if oi_6_pct <= RULES["oi_falling_pct"]:
        return "FALLING"
    if oi_6_pct >= RULES["oi_surging_pct"]:
        return "SURGING"
    if oi_6_pct >= RULES["oi_modest_high_pct"]:
        return "RISING"
    return "MODEST"


def _classify_funding(avg3_pct_8h: float | None) -> str:
    if avg3_pct_8h is None:
        return "MISSING"
    if avg3_pct_8h >= RULES["funding_high_pos_pct_8h"]:
        return "HIGH_POSITIVE"
    if avg3_pct_8h <= RULES["funding_deep_neg_pct_8h"]:
        return "DEEP_NEGATIVE"
    if avg3_pct_8h <= RULES["funding_neg_pct_8h"]:
        return "NEGATIVE"
    return "NEUTRAL"


def classify_snapshot(
    spot: dict[str, Any],
    oi: dict[str, Any],
    funding: dict[str, Any],
    gex: dict[str, Any],
    liq: dict[str, Any],
) -> dict[str, Any]:
    """Classify the current closed-candle state deterministically."""
    p_ok = spot.get("status") == "OK"
    o_ok = oi.get("status") == "OK"
    f_ok = funding.get("status") == "OK"
    g_ok = gex.get("status") == "OK"
    l_ok = liq.get("status") == "OK"

    p_state = _classify_price(spot.get("price_6bar_pct")) if p_ok else "MISSING"
    c_state = _classify_cvd(spot.get("delta_share_6bar_pct")) if p_ok else "MISSING"
    o_state = _classify_oi(oi.get("oi_6bar_chg_pct")) if o_ok else "MISSING"
    f_state = _classify_funding(funding.get("avg3_rate_pct_8h")) if f_ok else "MISSING"
    g_state = gex.get("regime", "MISSING") if g_ok else "MISSING"

    missing_core = []
    if not p_ok:
        missing_core.append("Spot CVD")
    if not o_ok:
        missing_core.append("Coin-OI")
    if not f_ok:
        missing_core.append("Funding")

    missing_optional = []
    if not g_ok:
        missing_optional.append("Net GEX")
    if not l_ok:
        missing_optional.append("Liq Cluster")

    # Core completeness / confidence
    if not p_ok:
        confidence = "UNAVAILABLE"
    elif missing_core:
        confidence = "LOW (PARTIAL)"
    elif missing_optional:
        confidence = "MEDIUM"
    else:
        confidence = "HIGH"

    regime_id = "MIXED_TRANSITIONAL"
    regime_name = "Mixed / Transitional"
    regime_tone = "neutral"
    operational_bias = (
        "Dials conflict or lack textbook alignment — sit on your hands and wait for a clearer setup."
    )

    p6_raw = spot.get("price_6bar_pct") if p_ok else None
    oi6_raw = oi.get("oi_6bar_chg_pct") if o_ok else None
    bull_trap_hit = (
        p_ok
        and o_ok
        and p6_raw is not None
        and oi6_raw is not None
        and p6_raw >= RULES["trap_price_min_pct"]
        and oi6_raw <= RULES["trap_oi_max_pct"]
        and c_state in ("FLAT", "SELLING", "HEAVY_SELLING")
    )
    bear_trap_hit = (
        p_ok
        and o_ok
        and p6_raw is not None
        and oi6_raw is not None
        and p6_raw <= -RULES["trap_price_min_pct"]
        and oi6_raw <= RULES["trap_oi_max_pct"]
        and c_state == "RISING"
    )

    if not p_ok or not o_ok or not f_ok:
        regime_id = "INSUFFICIENT_DATA"
        regime_name = "Insufficient Core Data"
        regime_tone = "warn"
        operational_bias = (
            f"Missing core feed(s): {', '.join(missing_core)}. Verdict withheld (zero fabrication)."
        )
    else:
        # 1. Liquidation Reset
        if (
            p_state == "PLUNGING"
            and c_state in ("FLAT", "RISING")
            and o_state == "COLLAPSING"
            and f_state in ("DEEP_NEGATIVE", "NEGATIVE")
        ):
            regime_id = "LIQUIDATION_RESET"
        # 2. Fragile Perp Pump
        elif (
            p_state == "RISING"
            and c_state in ("FLAT", "SELLING", "HEAVY_SELLING")
            and (o_state in ("SURGING", "RISING") or f_state == "HIGH_POSITIVE")
        ):
            regime_id = "FRAGILE_PERP_PUMP"
        # 2b. Short-Covering Trap (tightened: Price >= +1.2%, OI <= -2.0%, Spot flat/down)
        elif bull_trap_hit:
            regime_id = "SHORT_COVERING_TRAP"
        # 3. Spot-Backed Squeeze
        elif (
            p_state == "RISING"
            and c_state == "RISING"
            and o_state in ("FALLING", "COLLAPSING")
            and f_state in ("NEGATIVE", "DEEP_NEGATIVE")
        ):
            regime_id = "SPOT_BACKED_SQUEEZE"
        # 4. Healthy Spot Rally
        elif (
            p_state == "RISING"
            and c_state == "RISING"
            and o_state in ("MODEST", "FALLING")
            and f_state in ("NEUTRAL", "NEGATIVE")
        ):
            regime_id = "HEALTHY_SPOT_RALLY"
        # 5. Passive Absorption
        elif (
            p_state == "SIDEWAYS"
            and c_state in ("HEAVY_SELLING", "SELLING")
            and o_state in ("RISING", "SURGING")
            and f_state in ("NEGATIVE", "DEEP_NEGATIVE")
        ):
            regime_id = "PASSIVE_ABSORPTION"
        # 6. Quiet Distribution
        elif (
            p_state == "SIDEWAYS"
            and c_state in ("SELLING", "HEAVY_SELLING")
            and o_state in ("RISING", "SURGING")
            and f_state == "HIGH_POSITIVE"
        ):
            regime_id = "QUIET_DISTRIBUTION"
        # 7. Aggressive Short Press
        elif (
            p_state in ("FALLING", "PLUNGING")
            and c_state in ("SELLING", "HEAVY_SELLING")
            and o_state in ("RISING", "SURGING")
            and f_state in ("NEGATIVE", "DEEP_NEGATIVE")
        ):
            regime_id = "AGGRESSIVE_SHORT_PRESS"
        # 8. Bear Trap Watch (tightened: Price <= -1.2%, OI <= -2.0%, Spot rising)
        elif bear_trap_hit:
            regime_id = "BEAR_TRAP_WATCH"

        if regime_id in MATRIX_BY_ID:
            row = MATRIX_BY_ID[regime_id]
            regime_name = row["name"]
            regime_tone = row["tone"]
            operational_bias = row["read"]

    # Evaluate the 4-tier Override Hierarchy (explicitly auditable)
    overrides: list[dict[str, str]] = []

    if (
        p_ok
        and o_ok
        and f_ok
        and p_state == "RISING"
        and c_state in ("SELLING", "HEAVY_SELLING", "FLAT")
        and (o_state in ("SURGING", "RISING") or f_state == "HIGH_POSITIVE")
    ):
        overrides.append(
            {
                "id": "OVERRIDE_1_SPOT_VETOES_PERPS",
                "title": "Override 1 — Spot Vetoes Perps",
                "detail": "Price rose while leverage/funding expanded without confirming spot CVD. Avoid chasing paper-led moves.",
            }
        )

    if (
        p_ok
        and o_ok
        and f_ok
        and p_state == "SIDEWAYS"
        and c_state in ("HEAVY_SELLING", "SELLING")
        and o_state in ("RISING", "SURGING")
        and f_state in ("NEGATIVE", "DEEP_NEGATIVE")
    ):
        overrides.append(
            {
                "id": "OVERRIDE_2_ABSORPTION_VETOES_DIRECTION",
                "title": "Override 2 — Passive Absorption Vetoes Direction",
                "detail": "Heavy selling and rising short-leaning OI failed to push price down. Watch passive bids before turning bearish.",
            }
        )

    if regime_id == "LIQUIDATION_RESET":
        overrides.append(
            {
                "id": "OVERRIDE_3_RESET_BEATS_CONTINUATION",
                "title": "Override 3 — Reset Beats Continuation",
                "detail": "Leverage flush completed while spot stabilized. Favor post-reset stabilization checks over chasing mid-rally breakouts.",
            }
        )

    if g_ok and g_state == "POSITIVE_GEX":
        overrides.append(
            {
                "id": "OVERRIDE_4_GEX_GOVERNS_TIMING",
                "title": "Override 4 — GEX Governs Timing",
                "detail": "Estimated Positive Net GEX favors pinning/chop near high-gamma strikes until expiry or Gamma Flip breaks.",
            }
        )

    # Explicit Trap & Exhaustion Flags (tightened thresholds + WATCH / HIGH severity)
    trap_flags: list[dict[str, str]] = []
    if bull_trap_hit:
        sev = (
            "HIGH"
            if (
                p6_raw >= RULES["trap_high_price_pct"]
                or oi6_raw <= RULES["trap_high_oi_pct"]
                or c_state in ("SELLING", "HEAVY_SELLING")
            )
            else "WATCH"
        )
        trap_flags.append(
            {
                "id": "BULL_TRAP_SHORT_COVERING",
                "severity": sev,
                "title": f"Bull Trap Risk · {sev} (Short Covering)",
                "detail": "Price rose >= +1.2% while Coin-OI fell <= -2.0% and spot CVD stayed flat/negative. Forced buyers can start a rally; willing spot buyers must sustain it.",
            }
        )
    if bear_trap_hit:
        sev = (
            "HIGH"
            if (p6_raw <= -RULES["trap_high_price_pct"] or oi6_raw <= RULES["trap_high_oi_pct"])
            else "WATCH"
        )
        trap_flags.append(
            {
                "id": "BEAR_TRAP_RISK",
                "severity": sev,
                "title": f"Bear Trap Watch · {sev} (Spot Buying Into Flush)",
                "detail": "Price fell <= -1.2% while Coin-OI dropped <= -2.0% and spot CVD turned positive. Watch for sellers exhausting before panicking out.",
            }
        )
    vol_chg_6 = spot.get("vol_6bar_chg_pct") if p_ok else None
    if p_ok and p_state == "RISING" and vol_chg_6 is not None and vol_chg_6 <= RULES["vol_exhaustion_pct"]:
        sev = "HIGH" if vol_chg_6 <= -30.0 else "WATCH"
        trap_flags.append(
            {
                "id": "VOLUME_EXHAUSTION_UP",
                "severity": sev,
                "title": f"Volume Exhaustion · {sev} ({vol_chg_6:+.1f}%)",
                "detail": f"Price rose over 6 bars while spot volume dropped {vol_chg_6:+.1f}% vs. the prior 6 bars.",
            }
        )

    # 4-Question Pre-Order Sanity Check
    q1 = _build_q1_spot(p_ok, p_state, c_state, spot)
    q2 = _build_q2_leverage(o_ok, f_ok, o_state, f_state, oi, funding)
    q3 = _build_q3_liq(l_ok, liq)
    q4 = _build_q4_gex(g_ok, g_state, gex)

    bottom_line = _build_bottom_line(
        regime_id=regime_id,
        regime_tone=regime_tone,
        p_ok=p_ok,
        o_ok=o_ok,
        f_ok=f_ok,
        g_ok=g_ok,
        l_ok=l_ok,
        p_state=p_state,
        c_state=c_state,
        o_state=o_state,
        f_state=f_state,
        g_state=g_state,
        missing_core=missing_core,
        spot=spot,
        oi=oi,
        funding=funding,
        gex=gex,
        liq=liq,
        overrides=overrides,
        trap_flags=trap_flags,
    )

    return {
        "rules_version": RULES["version"],
        "regime_id": regime_id,
        "regime_name": regime_name,
        "regime_tone": regime_tone,
        "operational_bias": operational_bias,
        "confidence": confidence,
        "missing_core": missing_core,
        "missing_optional": missing_optional,
        "states": {
            "price": p_state,
            "spot_cvd": c_state,
            "coin_oi": o_state,
            "funding": f_state,
            "net_gex": g_state,
        },
        "overrides": overrides,
        "trap_flags": trap_flags,
        "sanity_check": [q1, q2, q3, q4],
        "bottom_line": bottom_line,
    }


def _build_bottom_line(
    *,
    regime_id: str,
    regime_tone: str,
    p_ok: bool,
    o_ok: bool,
    f_ok: bool,
    g_ok: bool,
    l_ok: bool,
    p_state: str,
    c_state: str,
    o_state: str,
    f_state: str,
    g_state: str,
    missing_core: list[str],
    spot: dict[str, Any],
    oi: dict[str, Any],
    funding: dict[str, Any],
    gex: dict[str, Any],
    liq: dict[str, Any],
    overrides: list[dict[str, str]],
    trap_flags: list[dict[str, str]],
) -> dict[str, str]:
    """Deterministic one-glance plain-English bottom-line summary."""
    stance_map = {
        "INSUFFICIENT_DATA": ("CHECK DATA FIRST", "warn"),
        "HEALTHY_SPOT_RALLY": ("HOLD / BID SHALLOW DIPS", "bull"),
        "FRAGILE_PERP_PUMP": ("DO NOT CHASE — CAUTION", "warn"),
        "SHORT_COVERING_TRAP": ("TRAP WARNING — DO NOT CHASE", "warn"),
        "BEAR_TRAP_WATCH": ("BEAR TRAP WATCH — SPOT BUYING", "info"),
        "SPOT_BACKED_SQUEEZE": ("CONSTRUCTIVE — WAIT RETEST", "bull"),
        "PASSIVE_ABSORPTION": ("WATCH SUPPORT — COILED UP", "bull"),
        "QUIET_DISTRIBUTION": ("DEFENSIVE — TIGHTEN TARGETS", "bear"),
        "AGGRESSIVE_SHORT_PRESS": ("STAND ASIDE — DOWNTREND", "bear"),
        "LIQUIDATION_RESET": ("WAIT STABILIZATION", "info"),
        "MIXED_TRANSITIONAL": ("WAIT / NO EDGE YET", "neutral"),
    }
    stance, tone = stance_map.get(regime_id, ("WAIT / NO EDGE YET", regime_tone))

    if not p_ok or not o_ok or not f_ok:
        why = f"Core data missing ({', '.join(missing_core)}). Do not act on an incomplete read."
        watch = "Wait for the missing feed(s) to recover on the next refresh."
    else:
        p6 = spot.get("price_6bar_pct")
        ds6 = spot.get("delta_share_6bar_pct")
        oi6 = oi.get("oi_6bar_chg_pct")
        f3 = funding.get("avg3_rate_pct_8h")
        vol6_chg = spot.get("vol_6bar_chg_pct")
        vol_note = f", spot vol {vol6_chg:+.1f}% vs prior 6b" if vol6_chg is not None else ""
        ov_note = f" {overrides[0]['title']} is active." if overrides else ""
        trap_note = f" Flags: {'; '.join(t['title'] for t in trap_flags)}." if trap_flags else ""
        why = (
            f"Over 6 bars: price {p6:+.2f}% ({p_state.lower()}), spot delta share {ds6:+.2f}% "
            f"({c_state.lower().replace('_', ' ')}{vol_note}), Coin-OI {oi6:+.2f}% ({o_state.lower()}), "
            f"funding avg {f3:+.4f}% ({f_state.lower().replace('_', ' ')}).{ov_note}{trap_note}"
        )
        if regime_id == "HEALTHY_SPOT_RALLY":
            watch = "Watch for spot delta share dropping below 0% or OI surging above +3% with high funding."
        elif regime_id == "FRAGILE_PERP_PUMP":
            watch = "Only trust upside if spot delta share turns decisively positive (>= +2%) while funding cools."
        elif regime_id == "SHORT_COVERING_TRAP":
            watch = "Wait for spot delta share to turn >= +2%, volume to rebuild, and Coin-OI to stabilize before chasing."
        elif regime_id == "BEAR_TRAP_WATCH":
            watch = "Watch for selling pressure to stall and price to stop making lower lows while spot delta stays positive."
        elif regime_id == "PASSIVE_ABSORPTION":
            watch = "Watch for price closing below support (invalidates absorption) or spot CVD flipping positive."
        elif regime_id == "QUIET_DISTRIBUTION":
            watch = "Breakdown risk stays elevated until spot selling stops and high positive funding resets."
        elif regime_id == "AGGRESSIVE_SHORT_PRESS":
            watch = "Wait for OI to stop rising / flush or for heavy selling to stall sideways before bidding."
        elif regime_id == "LIQUIDATION_RESET":
            watch = "Wait for Coin-OI to stabilize and spot CVD to flatten or curl upward before scaling in."
        elif regime_id == "SPOT_BACKED_SQUEEZE":
            watch = "Look for the first higher-low retest backed by continued positive spot delta share."
        else:
            watch = "Watch for spot delta share (>= +2% or <= -2%) to align cleanly with price and Coin-OI."

    if g_ok and g_state == "POSITIVE_GEX":
        exec_note = "Positive GEX (est.) — expect range chop/pinning; avoid chasing wicks."
    elif g_ok and g_state == "NEGATIVE_GEX":
        exec_note = "Negative GEX (est.) — expect faster moves & wider wicks; widen limit spacing."
    else:
        exec_note = "Options GEX unavailable — tape-speed guidance withheld."

    if l_ok and liq.get("nearest_side"):
        exec_note += f" Nearest manual liq magnet: {liq['nearest_side']}."

    return {
        "stance": stance,
        "tone": tone,
        "why": why,
        "execution": exec_note,
        "watch_next": watch,
    }


def _build_q1_spot(p_ok: bool, p_state: str, c_state: str, spot: dict[str, Any]) -> dict[str, str]:
    if not p_ok:
        return {"q": "1. Is Spot confirming or fighting this candle?", "status": "MISSING", "answer": "Spot CVD unavailable."}
    ds = spot.get("delta_share_6bar_pct")
    if p_state == "RISING" and c_state == "RISING":
        return {"q": "1. Is Spot confirming or fighting this candle?", "status": "YES", "answer": f"Confirming — 6-bar Spot delta share is {ds:+.2f}% alongside rising price."}
    if p_state == "RISING" and c_state in ("FLAT", "SELLING", "HEAVY_SELLING"):
        return {"q": "1. Is Spot confirming or fighting this candle?", "status": "CAUTION", "answer": f"Fighting / lagging — price rose while 6-bar Spot delta share is {ds:+.2f}%. Do not chase."}
    if p_state == "SIDEWAYS" and c_state in ("SELLING", "HEAVY_SELLING"):
        return {"q": "1. Is Spot confirming or fighting this candle?", "status": "CAUTION", "answer": f"Divergent — aggressive spot selling ({ds:+.2f}% delta share) without downward follow-through."}
    return {"q": "1. Is Spot confirming or fighting this candle?", "status": "NEUTRAL", "answer": f"6-bar Price: {p_state} | Spot delta share: {ds:+.2f}% ({c_state})."}


def _build_q2_leverage(
    o_ok: bool, f_ok: bool, o_state: str, f_state: str, oi: dict[str, Any], funding: dict[str, Any]
) -> dict[str, str]:
    if not o_ok or not f_ok:
        return {"q": "2. Has leverage expanded or reset?", "status": "MISSING", "answer": "Coin-OI or Funding data unavailable."}
    oi_chg = oi.get("oi_6bar_chg_pct")
    f_avg = funding.get("avg3_rate_pct_8h")
    if o_state in ("COLLAPSING", "FALLING"):
        return {"q": "2. Has leverage expanded or reset?", "status": "YES", "answer": f"Resetting — Coin-OI {oi_chg:+.2f}% (6-bar), 3-period avg funding {f_avg:+.4f}%."}
    if o_state in ("SURGING", "RISING") and f_state == "HIGH_POSITIVE":
        return {"q": "2. Has leverage expanded or reset?", "status": "CAUTION", "answer": f"Crowded expansion — Coin-OI {oi_chg:+.2f}% with elevated funding ({f_avg:+.4f}%). Avoid bidding highs."}
    return {"q": "2. Has leverage expanded or reset?", "status": "NEUTRAL", "answer": f"Coin-OI {oi_chg:+.2f}% ({o_state}) · Funding avg {f_avg:+.4f}% ({f_state})."}


def _build_q3_liq(l_ok: bool, liq: dict[str, Any]) -> dict[str, str]:
    if not l_ok:
        return {
            "q": "3. Where is the nearest liquidation magnet?",
            "status": "MISSING",
            "answer": "Not provided (no free API). Enter Liq Above / Below from a heatmap to stage limit orders.",
        }
    ab = liq.get("liq_above_usd")
    bl = liq.get("liq_below_usd")
    parts = []
    if ab is not None:
        parts.append(f"Above: ${ab:,.0f} ({liq.get('above_dist_pct'):+.2f}%)")
    if bl is not None:
        parts.append(f"Below: ${bl:,.0f} ({liq.get('below_dist_pct'):+.2f}%)")
    return {
        "q": "3. Where is the nearest liquidation magnet?",
        "status": "INFO",
        "answer": " · ".join(parts) + f" — Nearest: {liq.get('nearest_side')}. Stage limits past swept pockets, not in front.",
    }


def _build_q4_gex(g_ok: bool, g_state: str, gex: dict[str, Any]) -> dict[str, str]:
    if not g_ok:
        return {"q": "4. Is Net GEX pinning or accelerating price?", "status": "MISSING", "answer": "Deribit options GEX unavailable."}
    net_m = gex.get("net_gex_usd_per_1pct") / 1e6
    net_str = f"+${net_m:.2f}M" if net_m >= 0 else f"-${abs(net_m):.2f}M"
    flip = gex.get("gamma_flip_strike")
    flip_txt = f"Gamma Flip ≈ ${flip:,.0f} ({gex.get('gamma_flip_dist_pct'):+.2f}%)" if flip is not None else "No nearby Gamma Flip detected"
    if g_state == "POSITIVE_GEX":
        return {"q": "4. Is Net GEX pinning or accelerating price?", "status": "PINNING", "answer": f"Positive Net GEX ({net_str} / 1% move, model est.) — expect chop/mean reversion. {flip_txt}."}
    return {"q": "4. Is Net GEX pinning or accelerating price?", "status": "ACCEL", "answer": f"Negative Net GEX ({net_str} / 1% move, model est.) — expect faster follow-through/wicks. {flip_txt}."}
