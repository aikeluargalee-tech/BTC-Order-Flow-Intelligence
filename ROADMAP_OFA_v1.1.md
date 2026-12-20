# Layer 2 Roadmap — OFA 1m Microscope & EAC (`v1.1`)

Once **Layer 1 (Five-Dial Fake Out Filter)** has proven daily value for 2–3 weeks on real swing decisions, Layer 2 slots cleanly inside this same repository without duplicating Spot CVD, OI, Funding, or dashboard infrastructure.

## Planned Modules (`ofi/microscope/`)
1. **1m Kline Archiver & SQLite Store (`ofa.db`)**: Primary key `(venue, market_type, symbol, interval, open_time_utc_ms)` keeping all 11 Binance kline fields across Spot & Perp.
   - *Important capability note observed on 20 Dec 2026 (`UTC+8`):* `fapi.binance.com` timed out from the local test network, while `data-api.binance.vision`, `www.okx.com`, `api.coinbase.com`, and `www.deribit.com` all returned HTTP 200 cleanly. Layer 2 should support **OKX `BTC-USDT-SWAP` 1m + 5m OI** alongside Binance `fapi` (when reachable) so the microscope works reliably anywhere.
2. **Event-Anchored Clock (EAC)**: Manual level/direction + trigger candle `T0`, post-trigger CVD reset to zero, `T+5 / +15 / +30 / +45 / +60m` checkpoints, failed-reclaim transitions, and `event_vwap`.
3. **Quick & Deep ChatGPT Packs**: `prompts/ofa-quick-v1.0.md` and `prompts/ofa-deep-v1.0.md` combining Part B's evidentiary guardrails with Part A's 7-question **Effort-vs-Result Trading-Floor Analyst Commentary**.
4. **Event Window Slicer**: Export a synchronized 10m / 30m / 60m minute ledger for blind-benchmark episode comparisons.
5. **Tab 2 (`Zoom-In · OFA`)** inside `docs/index.html`, unlocked from the `OFA 1m Zoom-In · v1.1` pill.
