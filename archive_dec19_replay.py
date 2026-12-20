"""One-off archiver for the real 19 Dec 2026 00:00–10:00 UTC (08:00–18:00 MYT) replay case.

Saves genuine public API observations into `archives/replay_2026-12-19/` (gitignored)
so the historical case is preserved before rolling 30-day OI retention expires.
Honesty rule: records exact failures (e.g., if `fapi.binance.com` times out) rather than substituting.
"""

from __future__ import annotations

import json
from pathlib import Path

from ofi.http_client import fetch_json
from ofi.timeutils import fmt_dual, now_utc_ms

# 2026-12-19 00:00:00 UTC .. 2026-12-19 10:00:00 UTC (bar ends)
START_MS = 1797638400000  # 2026-12-19 00:00 UTC
END_MS = 1797674400000    # 2026-12-19 10:00 UTC
PRE_MS = START_MS - 3600 * 1000  # 1h pre-history


def main() -> None:
    out_dir = Path("archives") / "replay_2026-12-19"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest: dict = {
        "captured_at": fmt_dual(now_utc_ms(), local_label="MYT"),
        "window_start": fmt_dual(START_MS, local_label="MYT"),
        "window_end": fmt_dual(END_MS, local_label="MYT"),
        "feeds": {},
    }

    # 1. Binance Vision Spot 1m (660 bars: 23:00 UTC Dec 18 -> 10:00 UTC Dec 19)
    try:
        url = (
            "https://data-api.binance.vision/api/v3/klines"
            f"?symbol=BTCUSDT&interval=1m&startTime={PRE_MS}&endTime={END_MS - 1}&limit=1000"
        )
        spot_1m = fetch_json(url, timeout=20)
        (out_dir / "binance_spot_1m.json").write_text(json.dumps(spot_1m), encoding="utf-8")
        manifest["feeds"]["binance_spot_1m"] = {"status": "OK", "rows": len(spot_1m)}
    except Exception as exc:
        manifest["feeds"]["binance_spot_1m"] = {"status": "ERROR", "reason": str(exc)}

    # 2. Binance Vision Spot 1h for exact reconciliation against the 10 reference closes
    try:
        url = (
            "https://data-api.binance.vision/api/v3/klines"
            f"?symbol=BTCUSDT&interval=1h&startTime={START_MS}&endTime={END_MS - 1}&limit=20"
        )
        spot_1h = fetch_json(url, timeout=15)
        (out_dir / "binance_spot_1h.json").write_text(json.dumps(spot_1h), encoding="utf-8")
        manifest["feeds"]["binance_spot_1h"] = {"status": "OK", "rows": len(spot_1h)}
    except Exception as exc:
        manifest["feeds"]["binance_spot_1h"] = {"status": "ERROR", "reason": str(exc)}

    # 3. Binance fapi OI 5m (attempt once with short timeout; record honestly if blocked)
    try:
        url = (
            "https://fapi.binance.com/futures/data/openInterestHist"
            f"?symbol=BTCUSDT&period=5m&startTime={PRE_MS}&endTime={END_MS}&limit=200"
        )
        bf_oi = fetch_json(url, timeout=8, retries=0)
        (out_dir / "binance_fapi_oi_5m.json").write_text(json.dumps(bf_oi), encoding="utf-8")
        manifest["feeds"]["binance_fapi_oi_5m"] = {"status": "OK", "rows": len(bf_oi)}
    except Exception as exc:
        manifest["feeds"]["binance_fapi_oi_5m"] = {"status": "UNAVAILABLE", "reason": str(exc)}

    # 4. OKX BTC-USDT-SWAP 5m OI (fallback cross-venue archive)
    try:
        url = (
            "https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history"
            f"?instId=BTC-USDT-SWAP&period=5m&begin={PRE_MS}&end={END_MS}&limit=100"
        )
        okx_oi = fetch_json(url, timeout=15)
        (out_dir / "okx_oi_5m_latest_page.json").write_text(json.dumps(okx_oi), encoding="utf-8")
        manifest["feeds"]["okx_oi_5m"] = {
            "status": "OK" if str(okx_oi.get("code")) == "0" else "ERROR",
            "rows": len(okx_oi.get("data", [])),
        }
    except Exception as exc:
        manifest["feeds"]["okx_oi_5m"] = {"status": "UNAVAILABLE", "reason": str(exc)}

    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
