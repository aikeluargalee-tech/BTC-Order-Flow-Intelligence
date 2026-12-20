# BTC Order Flow Intelligence (OFI)

Read-only, zero-fake-data market intelligence companion for unleveraged **BTC/USDT** spot swing trading.
Built as **one unified repo & dashboard** with two zoom levels:

- **Layer 1 (Implemented · v1.0): Five-Dial Fake Out Filter (`4H` & `1D`)** — your 10-second daily gatekeeper combining Spot CVD, FX-adjusted Coinbase Premium, BTC-denominated Coin-OI, Perpetual Funding, Deribit Options Net GEX (estimated model), and manual Liquidation Clusters into a deterministic 7-row Master Matrix + 4-tier Override Protocol.
- **Layer 2 (Planned · v1.1): OFA 1m Microscope & EAC** — on-demand zoom-in tab inside this same repo for `1m–1H` Spot vs. Perp taker flow, Event-Anchored Clock (`T+5 → +60m`), and Quick/Deep ChatGPT "trading-floor analyst" packs.

> **Disclaimer:** Read-only decision support only. No API keys, no exchange credentials, no auto-execution.

---

## Quick Start (Python 3.11+, zero pip installs required)

```powershell
# Run offline unit tests
python -m unittest discover -s tests -p "test_*.py" -v

# Run live 4H + 1D check and build static GitHub Pages HUD in docs/
python five_dial_btc.py --tf both --build-html --out-dir docs

# Optional: include manual liquidation clusters read from a heatmap
python five_dial_btc.py --tf both --liq-above 48500 --liq-below 45200 --build-html --out-dir docs --save
```

Preview locally:

```powershell
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open `http://127.0.0.1:8000/` (visual mobile-first HUD) or `http://127.0.0.1:8000/text.html` (lightweight monospace view).

---

## Five-Dial Sources & Data Integrity

| Dial | Source | Free Public API | Browser Live Refresh | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **1. Spot CVD & CB Premium** | Binance Vision Spot (`data-api.binance.vision`) + Coinbase v2 (`BTC-USD`, `USDT-USD`) | Yes | Direct CORS | Closed candles only; reports **both raw and `USDT/USD` FX-adjusted** Coinbase Premium. |
| **2. Coin-OI % (BTC)** | OKX `BTC-USDT-SWAP` (`4H` & `1Dutc`) → Binance `fapi` fallback | Yes | Optional Worker proxy | Strictly **BTC-denominated** (never USD). Preserves snapshot with `SNAPSHOT (CORS)` badge if no proxy is set. |
| **3. Funding Rate (8h)** | OKX `BTC-USDT-SWAP` → Binance `fapi` fallback | Yes | Direct CORS (or proxy) | Settled rate, 3-period avg, annualized %, and live predicted next rate. |
| **4. Net GEX & Gamma Flip** | Deribit public v2 BTC options | Yes | Direct CORS | Pure-stdlib Black-Scholes Gamma × OI (`ESTIMATED_MODEL`, standard long-call / short-put convention). |
| **5. Nearest Liq Cluster** | Manual input only | No free API | `localStorage` UI | Explicitly `MISSING` when omitted — never fabricated. |

### Non-Negotiable Principles
- **Zero fabrication:** Missing feeds become `MISSING` / `DATA UNAVAILABLE` and downgrade confidence. Real zeros are preserved.
- **Closed candles only:** Forming bars are dropped using exchange timestamps so readings never repaint.
- **Timezone rule:** All data stored in **UTC**; all displays pinned explicitly to **UTC** and **SGT / MYT (`UTC+8`)**.
- **Deterministic math:** Exact matrix thresholds live in `ofi/classifier.py` (`RULES`) and are mirrored in `docs/index.html`.

---

## Optional Cloudflare Worker CORS Proxy (`worker/cors_proxy.js`)

For full live browser refresh of **Dial 2 (OKX Coin-OI)** on GitHub Pages, deploy `worker/cors_proxy.js` to Cloudflare Workers, set `ALLOWED_ORIGIN` to your GitHub Pages origin, and paste `https://<your-worker>.workers.dev/?url=` into the dashboard's **Settings** drawer. It whitelists *only* read-only `www.okx.com/api/v5/` and `fapi.binance.com/` GET requests.

---

## GitHub Pages Deployment

1. Create a new GitHub repo (e.g., `BTC-Order-Flow-Intelligence`) and push this directory.
2. Under **Settings → Pages**, set Source to **Deploy from a branch** → `main` / `/docs`.
3. Enable Actions permissions (`Read and write`) so `.github/workflows/update_hud.yml` commits fresh snapshots every 4H UTC close (`7 */4 * * *`) and supports manual runs with optional `liq_above` / `liq_below` inputs.
