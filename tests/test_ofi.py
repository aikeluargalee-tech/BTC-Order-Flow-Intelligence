"""Offline unit tests for BTC Order Flow Intelligence (OFI) Layer 1.

Zero network calls. Fails loudly if any regime, override, math check, or HTML render breaks.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from ofi.classifier import classify_snapshot
from ofi.html_builder import build_static_bundle
from ofi.math_gex import bs_gamma, compute_deribit_gex
from ofi.sources import build_liq_dial, compute_spot_dial, parse_binance_klines
from ofi.timeutils import fmt_dual


def _ok_spot(price_6bar_pct: float, delta_share_6bar_pct: float, close: float = 47000.0) -> dict:
    return {
        "status": "OK",
        "source": "test",
        "last_bar_close": fmt_dual(1797674400000),
        "price_close": close,
        "price_1bar_pct": round(price_6bar_pct / 2.0, 3),
        "price_6bar_pct": price_6bar_pct,
        "cvd_6bar_btc": delta_share_6bar_pct * 100.0,
        "delta_share_6bar_pct": delta_share_6bar_pct,
        "divergence_6bar": "ALIGNED",
        "coinbase_premium_raw_pct": -0.05,
        "coinbase_premium_fx_adj_pct": 0.01,
        "usdt_usd_fx": 0.9994,
        "sparkline": [{"end_ms": 1797674400000 + i * 1000, "cum_delta_btc": float(i * 10)} for i in range(12)],
    }


def _ok_oi(oi_6bar_chg_pct: float) -> dict:
    return {
        "status": "OK",
        "source": "test",
        "oi_btc": 31500.0,
        "oi_1bar_chg_pct": round(oi_6bar_chg_pct / 2.0, 3),
        "oi_6bar_chg_pct": oi_6bar_chg_pct,
        "oi_1bar_chg_btc": 100.0,
        "oi_6bar_chg_btc": oi_6bar_chg_pct * 315.0,
        "sparkline": [{"ts_ms": 1797674400000 + i * 1000, "oi_btc": 31000.0 + i * 40.0} for i in range(12)],
    }


def _ok_funding(avg3_pct_8h: float) -> dict:
    return {
        "status": "OK",
        "source": "test",
        "latest_rate_pct_8h": avg3_pct_8h,
        "avg3_rate_pct_8h": avg3_pct_8h,
        "annualized_avg3_pct": round(avg3_pct_8h * 3 * 365, 2),
        "predicted_next_pct_8h": avg3_pct_8h,
    }


def _ok_gex(regime: str = "POSITIVE_GEX") -> dict:
    val = 12_500_000.0 if regime == "POSITIVE_GEX" else -9_800_000.0
    return {
        "status": "OK",
        "source": "test",
        "model_tag": "ESTIMATED_MODEL",
        "net_gex_usd_per_1pct": val,
        "regime": regime,
        "gamma_flip_strike": 46200.0,
        "gamma_flip_dist_pct": -1.7,
        "total_options_oi_btc": 240000.0,
        "top_positive_strikes": [{"strike": 50000.0, "gex_usd_per_1pct": 5_000_000.0}],
        "top_negative_strikes": [{"strike": 45000.0, "gex_usd_per_1pct": -4_000_000.0}],
    }


def _missing() -> dict:
    return {"status": "MISSING", "reason": "simulated outage", "source": "test"}


class TestTimeUtils(unittest.TestCase):
    def test_dual_timestamps_pinned_utc_and_sgt(self) -> None:
        # 2026-12-19 10:00 UTC == 2026-12-19 18:00 SGT (UTC+8)
        d = fmt_dual(1797674400000)
        self.assertEqual(d["utc"], "2026-12-19 10:00 UTC")
        self.assertEqual(d["sgt"], "2026-12-19 18:00 SGT (UTC+8)")
        self.assertIn("UTC+8", d["sgt"])


class TestSpotKlineParsing(unittest.TestCase):
    def test_drops_forming_bar_and_preserves_zero_taker_buy(self) -> None:
        step_ms = 4 * 3600 * 1000
        t0 = 1797660000000
        raw = [
            # Closed bar with VERIFIED zero taker buy volume (must survive!)
            [t0, "46000", "46500", "45900", "46100", "10.0", t0 + step_ms - 1, "461000.0", 50, "0.0", "0.0", "0"],
            # Forming bar (must be dropped!)
            [t0 + step_ms, "46100", "46200", "46000", "46150", "5.0", t0 + 2 * step_ms - 1, "230000.0", 20, "2.5", "115000.0", "0"],
        ]
        now_ms = t0 + step_ms + 30_000  # inside second bar
        bars = parse_binance_klines(raw, "4h", now_ms)
        self.assertEqual(len(bars), 1)
        self.assertEqual(bars[0]["taker_buy_btc"], 0.0)
        self.assertEqual(bars[0]["taker_sell_btc"], 10.0)
        self.assertEqual(bars[0]["delta_btc"], -10.0)

    def test_coinbase_fx_adjusted_premium(self) -> None:
        step_ms = 4 * 3600 * 1000
        t0 = 1797600000000
        raw = [
            [t0 + i * step_ms, "46600", "46700", "46500", "46626", "100.0", t0 + (i + 1) * step_ms - 1, "4662600.0", 1000, "55.0", "2564430.0", "0"]
            for i in range(8)
        ]
        bars = parse_binance_klines(raw, "4h", t0 + 10 * step_ms)
        # Raw CB $46,587 looks like discount vs live Binance $46,626, but with USDT/USD = 0.9992 it is nearly flat
        spot = compute_spot_dial(bars, 46587.07, 0.9992, "4h", binance_live_price=46626.0)
        self.assertEqual(spot["status"], "OK")
        self.assertEqual(spot["coinbase_ref_basis"], "live_ticker")
        self.assertLess(spot["coinbase_premium_raw_pct"], -0.05)
        self.assertGreater(spot["coinbase_premium_fx_adj_pct"], -0.01)

        # Even if closed bar is stale ($47,076), using live Binance ticker ($46,626) avoids fake discount
        stale_cb = compute_spot_dial(bars, 46587.07, 0.9992, "1d", binance_live_price=46626.0)
        self.assertEqual(stale_cb["coinbase_premium_fx_adj_pct"], spot["coinbase_premium_fx_adj_pct"])


class TestGexMath(unittest.TestCase):
    def test_bs_gamma_positive_and_valid(self) -> None:
        g = bs_gamma(46500.0, 46500.0, 30.0 / 365.25, 0.55)
        self.assertGreater(g, 0.0)
        self.assertEqual(bs_gamma(46500.0, 46500.0, 0.0, 0.55), 0.0)

    def test_gex_finds_gamma_flip(self) -> None:
        now_ms = 1797700000000
        exp_ms = now_ms + 14 * 24 * 3600 * 1000
        insts = [
            {"instrument_name": "BTC-CALL-50K", "strike": 50000.0, "option_type": "call", "expiration_timestamp": exp_ms, "contract_size": 1.0, "is_active": True},
            {"instrument_name": "BTC-PUT-42K", "strike": 42000.0, "option_type": "put", "expiration_timestamp": exp_ms, "contract_size": 1.0, "is_active": True},
        ]
        books = [
            {"instrument_name": "BTC-CALL-50K", "open_interest": 500.0, "mark_iv": 55.0},
            {"instrument_name": "BTC-PUT-42K", "open_interest": 500.0, "mark_iv": 55.0},
        ]
        res = compute_deribit_gex(books, insts, 46000.0, now_ms)
        self.assertEqual(res["model_tag"], "ESTIMATED_MODEL")
        self.assertIsNotNone(res["gamma_flip_strike"])
        self.assertGreater(res["gamma_flip_strike"], 42000.0)
        self.assertLess(res["gamma_flip_strike"], 50000.0)


class TestMatrixClassifier(unittest.TestCase):
    def test_all_seven_regimes(self) -> None:
        liq = build_liq_dial(49000.0, 45000.0, 47000.0)

        cases = [
            ("HEALTHY_SPOT_RALLY", _ok_spot(2.0, 4.0), _ok_oi(0.8), _ok_funding(0.008), _ok_gex("POSITIVE_GEX")),
            ("FRAGILE_PERP_PUMP", _ok_spot(2.5, -1.0), _ok_oi(4.0), _ok_funding(0.035), _ok_gex("NEGATIVE_GEX")),
            ("SPOT_BACKED_SQUEEZE", _ok_spot(3.0, 5.0), _ok_oi(-2.5), _ok_funding(-0.012), _ok_gex("NEGATIVE_GEX")),
            ("PASSIVE_ABSORPTION", _ok_spot(0.2, -5.5), _ok_oi(3.2), _ok_funding(-0.015), _ok_gex("POSITIVE_GEX")),
            ("QUIET_DISTRIBUTION", _ok_spot(0.1, -3.0), _ok_oi(2.8), _ok_funding(0.032), _ok_gex("POSITIVE_GEX")),
            ("AGGRESSIVE_SHORT_PRESS", _ok_spot(-2.5, -4.5), _ok_oi(2.8), _ok_funding(-0.010), _ok_gex("NEGATIVE_GEX")),
            ("LIQUIDATION_RESET", _ok_spot(-6.0, 1.0), _ok_oi(-7.5), _ok_funding(-0.030), _ok_gex("NEGATIVE_GEX")),
            # Exact Part A / Part B Short Squeeze Trap (Price up, OI down, Spot CVD down, Funding neutral)
            ("SHORT_COVERING_TRAP", _ok_spot(1.64, -2.5), _ok_oi(-2.1), _ok_funding(0.005), _ok_gex("NEGATIVE_GEX")),
            # Bear Trap Watch (Price down, OI down, Spot CVD rising)
            ("BEAR_TRAP_WATCH", _ok_spot(-2.0, 3.5), _ok_oi(-2.2), _ok_funding(0.002), _ok_gex("NEGATIVE_GEX")),
        ]
        for expected_id, spot, oi, fund, gex in cases:
            with self.subTest(expected=expected_id):
                out = classify_snapshot(spot, oi, fund, gex, liq)
                self.assertEqual(out["regime_id"], expected_id, msg=f"Got {out}")
                self.assertEqual(out["confidence"], "HIGH")

    def test_trap_and_volume_exhaustion_flags(self) -> None:
        liq = build_liq_dial(None, None, 47000.0)
        # Borderline drift (+0.801% / -1.665% / -1.00%): must stay calmly in MIXED_TRANSITIONAL (zero false alarm!)
        out_noise = classify_snapshot(_ok_spot(0.801, -1.0), _ok_oi(-1.665), _ok_funding(0.005), _ok_gex("POSITIVE_GEX"), liq)
        self.assertEqual(out_noise["regime_id"], "MIXED_TRANSITIONAL")
        self.assertEqual(out_noise["trap_flags"], [])

        # Moderate trap (+1.64% / -2.1% / FLAT): WATCH severity
        out_watch = classify_snapshot(_ok_spot(1.64, -1.0), _ok_oi(-2.1), _ok_funding(0.005), _ok_gex("NEGATIVE_GEX"), liq)
        self.assertEqual(out_watch["regime_id"], "SHORT_COVERING_TRAP")
        self.assertEqual(out_watch["trap_flags"][0]["severity"], "WATCH")

        # Strong trap (+1.64% / -2.1% / SELLING -2.5% + volume drop): HIGH severity
        s_trap = _ok_spot(1.64, -2.5)
        s_trap["vol_6bar_chg_pct"] = -22.5
        out = classify_snapshot(s_trap, _ok_oi(-2.1), _ok_funding(0.005), _ok_gex("NEGATIVE_GEX"), liq)
        flags = {t["id"]: t["severity"] for t in out["trap_flags"]}
        self.assertEqual(flags["BULL_TRAP_SHORT_COVERING"], "HIGH")
        self.assertEqual(flags["VOLUME_EXHAUSTION_UP"], "WATCH")
        self.assertEqual(out["bottom_line"]["stance"], "TRAP WARNING — DO NOT CHASE")

        # Bear trap flag (moderate -> WATCH)
        out_bt = classify_snapshot(_ok_spot(-1.8, 3.0), _ok_oi(-2.2), _ok_funding(0.001), _ok_gex("POSITIVE_GEX"), liq)
        self.assertEqual(out_bt["trap_flags"][0]["id"], "BEAR_TRAP_RISK")
        self.assertEqual(out_bt["trap_flags"][0]["severity"], "WATCH")
        self.assertEqual(out_bt["bottom_line"]["stance"], "BEAR TRAP WATCH — SPOT BUYING")

        # Liquidation reset retains precedence over Bear Trap Watch when plunging + collapsing OI + neg funding
        out_lr = classify_snapshot(_ok_spot(-6.0, 3.0), _ok_oi(-7.0), _ok_funding(-0.025), _ok_gex("NEGATIVE_GEX"), liq)
        self.assertEqual(out_lr["regime_id"], "LIQUIDATION_RESET")

        # Volume exhaustion helper in compute_spot_dial
        step_ms = 4 * 3600 * 1000
        t0 = 1797500000000
        raw = [
            # First 6 bars: 200 BTC each
            [t0 + i * step_ms, "46000", "46500", "45900", "46200", "200.0", t0 + (i + 1) * step_ms - 1, "9240000.0", 500, "100.0", "4620000.0", "0"]
            for i in range(6)
        ] + [
            # Last 6 bars: 100 BTC each (-50% volume exhaustion)
            [t0 + (i + 6) * step_ms, "46200", "47000", "46100", "46900", "100.0", t0 + (i + 7) * step_ms - 1, "4690000.0", 300, "48.0", "2251200.0", "0"]
            for i in range(6)
        ]
        bars = parse_binance_klines(raw, "4h", t0 + 15 * step_ms)
        spot_v = compute_spot_dial(bars, 46900.0, 1.0, "4h", binance_live_price=46900.0)
        self.assertAlmostEqual(spot_v["vol_6bar_chg_pct"], -50.0, places=2)

    def test_all_four_overrides(self) -> None:
        liq = build_liq_dial(None, None, 47000.0)
        # Override 1
        c1 = classify_snapshot(_ok_spot(2.0, -2.5), _ok_oi(3.5), _ok_funding(0.03), _ok_gex("NEGATIVE_GEX"), liq)
        self.assertIn("OVERRIDE_1_SPOT_VETOES_PERPS", [o["id"] for o in c1["overrides"]])
        # Override 2
        c2 = classify_snapshot(_ok_spot(0.1, -5.0), _ok_oi(3.0), _ok_funding(-0.015), _ok_gex("NEGATIVE_GEX"), liq)
        self.assertIn("OVERRIDE_2_ABSORPTION_VETOES_DIRECTION", [o["id"] for o in c2["overrides"]])
        # Override 3
        c3 = classify_snapshot(_ok_spot(-5.5, 0.5), _ok_oi(-6.5), _ok_funding(-0.025), _ok_gex("NEGATIVE_GEX"), liq)
        self.assertIn("OVERRIDE_3_RESET_BEATS_CONTINUATION", [o["id"] for o in c3["overrides"]])
        # Override 4
        c4 = classify_snapshot(_ok_spot(2.0, 4.0), _ok_oi(0.5), _ok_funding(0.005), _ok_gex("POSITIVE_GEX"), liq)
        self.assertIn("OVERRIDE_4_GEX_GOVERNS_TIMING", [o["id"] for o in c4["overrides"]])

    def test_missing_core_downgrades_confidence_never_fabricates(self) -> None:
        out = classify_snapshot(_ok_spot(1.5, 3.0), _missing(), _ok_funding(0.005), _missing(), build_liq_dial(None, None, 47000.0))
        self.assertEqual(out["regime_id"], "INSUFFICIENT_DATA")
        self.assertIn("LOW", out["confidence"])
        self.assertIn("Coin-OI", out["missing_core"])
        self.assertEqual(out["states"]["coin_oi"], "MISSING")
        self.assertEqual(out["states"]["net_gex"], "MISSING")

    def test_html_bundle_smoke_test(self) -> None:
        spot = _ok_spot(2.0, 4.0)
        oi = _ok_oi(0.8)
        fund = _ok_funding(0.008)
        gex = _ok_gex("POSITIVE_GEX")
        liq = build_liq_dial(None, None, 47000.0)
        cls = classify_snapshot(spot, oi, fund, gex, liq)
        payload = {
            "meta": {
                "app_name": "BTC Order Flow Intelligence (OFI)",
                "app_version": "1.0.0",
                "schema_version": "ofi-five-dial/1.0",
                "rules_version": "five-dial-rules/1.0",
                "source_mode": "UNIT TEST",
                "pack_no": 42,
                "generated_at": fmt_dual(1797674400000),
            },
            "timeframes": {
                "4h": {"interval": "4h", "dials": {"spot_cvd": spot, "coin_oi": oi, "funding": fund, "net_gex": gex, "liq_cluster": liq}, "classification": cls},
                "1d": {"interval": "1d", "dials": {"spot_cvd": spot, "coin_oi": oi, "funding": fund, "net_gex": gex, "liq_cluster": liq}, "classification": cls},
            },
        }
        self.assertIn("bottom_line", cls)
        self.assertEqual(cls["bottom_line"]["stance"], "HOLD / BID SHALLOW DIPS")
        with tempfile.TemporaryDirectory() as tmp:
            paths = build_static_bundle(payload, Path(tmp))
            self.assertTrue(paths["index"].exists())
            self.assertTrue(paths["text"].exists())
            self.assertTrue(paths["json"].exists())
            self.assertTrue(paths["nojekyll"].exists())
            html_txt = paths["index"].read_text(encoding="utf-8")
            self.assertIn("BTC Order Flow Intelligence (OFI)", html_txt)
            self.assertIn("Copy Data (AI)", html_txt)
            self.assertIn("Bottom-Line Summary", html_txt)
            self.assertIn("Next Auto-Update", html_txt)
            self.assertIn("DATA UNAVAILABLE", html_txt)
            self.assertIn("SGT (UTC+8)", html_txt)
            loaded = json.loads(paths["json"].read_text(encoding="utf-8"))
            self.assertEqual(loaded["meta"]["schema_version"], "ofi-five-dial/1.0")
            self.assertEqual(loaded["meta"]["pack_no"], 42)


if __name__ == "__main__":
    unittest.main()
