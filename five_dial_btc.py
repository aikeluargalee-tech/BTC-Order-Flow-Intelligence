#!/usr/bin/env python3
"""BTC Order Flow Intelligence (OFI) — Layer 1: Five-Dial Fake Out Filter CLI.

Usage:
    python five_dial_btc.py --tf both --build-html --out-dir docs
    python five_dial_btc.py --tf 4h --liq-above 48500 --liq-below 45200 --save
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from ofi import APP_NAME, RULES_VERSION, SCHEMA_VERSION, __version__
from ofi.classifier import RULES, classify_snapshot
from ofi.html_builder import build_static_bundle
from ofi.report import render_markdown_report
from ofi.sources import (
    build_liq_dial,
    fetch_coin_oi_dial,
    fetch_funding_dial,
    fetch_gex_dial,
    fetch_spot_dial,
)
from ofi.timeutils import fmt_dual, now_utc_ms


def _parse_optional_float(val: str | float | None) -> float | None:
    if val is None or val == "":
        return None
    f = float(val)
    return f if f > 0 else None


def _next_pack_no(out_dir: Path, explicit: int | None) -> int:
    if explicit is not None and explicit > 0:
        return explicit
    existing = out_dir / "five_dial_latest.json"
    if existing.exists():
        try:
            prev = json.loads(existing.read_text(encoding="utf-8"))
            prev_no = prev.get("meta", {}).get("pack_no")
            if isinstance(prev_no, int) and prev_no >= 1:
                return prev_no + 1
        except Exception:
            pass
    return 1


def collect_payload(
    timeframes: list[str],
    *,
    liq_above: float | None = None,
    liq_below: float | None = None,
    source_mode: str = "LOCAL BUILD",
    pack_no: int = 1,
) -> dict[str, Any]:
    run_ms = now_utc_ms()

    # Shared across timeframes (evaluated once per run)
    funding = fetch_funding_dial(run_ms)
    gex = fetch_gex_dial(run_ms)

    tf_results: dict[str, Any] = {}
    for tf in timeframes:
        spot = fetch_spot_dial(tf, run_ms)
        spot_cutoff_ms = (
            spot["last_bar_close"]["utc_ms"] if spot.get("status") == "OK" else run_ms
        )
        oi = fetch_coin_oi_dial(tf, run_ms, max_ts_ms=spot_cutoff_ms)
        spot_price = spot.get("price_close") if spot.get("status") == "OK" else None
        liq = build_liq_dial(liq_above, liq_below, spot_price)
        classification = classify_snapshot(spot, oi, funding, gex, liq)

        tf_results[tf] = {
            "interval": tf,
            "dials": {
                "spot_cvd": spot,
                "coin_oi": oi,
                "funding": funding,
                "net_gex": gex,
                "liq_cluster": liq,
            },
            "classification": classification,
        }

    return {
        "meta": {
            "app_name": APP_NAME,
            "app_version": __version__,
            "schema_version": SCHEMA_VERSION,
            "rules_version": RULES_VERSION,
            "pack_no": pack_no,
            "source_mode": source_mode,
            "generated_at": fmt_dual(run_ms),
            "auto_update_cron_utc": "7 */4 * * *",
            "rules": RULES,
        },
        "timeframes": tf_results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="BTC Order Flow Intelligence (OFI) — Five-Dial Fake Out Filter"
    )
    parser.add_argument("--tf", choices=["4h", "1d", "both"], default="both")
    parser.add_argument("--build-html", action="store_true", help="Write static dashboard to --out-dir")
    parser.add_argument("--out-dir", default="docs", help="Output directory for HTML bundle (default: docs)")
    parser.add_argument("--save", action="store_true", help="Save JSON snapshot to output/five_dial_latest.json")
    parser.add_argument("--liq-above", default=os.environ.get("LIQ_ABOVE"), help="Optional manual short-liq cluster price above spot")
    parser.add_argument("--liq-below", default=os.environ.get("LIQ_BELOW"), help="Optional manual long-liq cluster price below spot")
    parser.add_argument(
        "--pack-no",
        type=int,
        default=None,
        help="Explicit Pack # (default: auto-increment from existing docs/five_dial_latest.json)",
    )
    parser.add_argument(
        "--source-mode",
        default="GH ACTIONS SNAPSHOT" if os.environ.get("GITHUB_ACTIONS") == "true" else "LOCAL BUILD",
        help="Attribution label shown in dashboard header",
    )
    args = parser.parse_args(argv)

    tfs = ["4h", "1d"] if args.tf == "both" else [args.tf]
    liq_above = _parse_optional_float(args.liq_above)
    liq_below = _parse_optional_float(args.liq_below)
    pack_no = _next_pack_no(Path(args.out_dir), args.pack_no)

    payload = collect_payload(
        tfs,
        liq_above=liq_above,
        liq_below=liq_below,
        source_mode=args.source_mode,
        pack_no=pack_no,
    )

    print(render_markdown_report(payload))

    if args.save:
        out_file = Path("output") / "five_dial_latest.json"
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"Saved JSON snapshot -> {out_file}")

    if args.build_html:
        paths = build_static_bundle(payload, Path(args.out_dir))
        print(
            "Built static bundle -> "
            + ", ".join(str(p) for p in paths.values())
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
