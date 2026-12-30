"""Zero-dependency static HTML HUD + monospace text view generator for GitHub Pages."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from .classifier import MATRIX_ROWS, RULES
from .report import render_markdown_report


def build_static_bundle(payload: dict[str, Any], out_dir: Path) -> dict[str, Path]:
    """Write docs/index.html, docs/text.html, docs/five_dial_latest.json, and .nojekyll."""
    out_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / "five_dial_latest.json"
    index_path = out_dir / "index.html"
    text_path = out_dir / "text.html"
    nojekyll_path = out_dir / ".nojekyll"

    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    index_path.write_text(render_index_html(payload), encoding="utf-8")
    text_path.write_text(render_text_html(payload), encoding="utf-8")
    nojekyll_path.write_text("", encoding="utf-8")

    return {
        "json": json_path,
        "index": index_path,
        "text": text_path,
        "nojekyll": nojekyll_path,
    }


def render_text_html(payload: dict[str, Any]) -> str:
    md = render_markdown_report(payload)
    esc = html.escape(md)
    title = html.escape(payload["meta"]["app_name"])
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} — Text HUD</title>
<style>
  :root {{ color-scheme: dark; }}
  body {{
    margin: 0; padding: 14px; background: #0b0f14; color: #dbe4ee;
    font: 13px/1.5 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  }}
  a {{ color: #67e8f9; text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
  pre {{
    white-space: pre-wrap; word-break: break-word;
    background: #121821; border: 1px solid #1f2a38; border-radius: 8px;
    padding: 14px; overflow-x: auto;
  }}
  .bar {{ display: flex; gap: 14px; margin-bottom: 10px; font-size: 12px; }}
</style>
</head>
<body>
<div class="bar">
  <a href="./index.html">← Visual HUD</a>
  <a href="./five_dial_latest.json">Raw JSON</a>
</div>
<pre>{esc}</pre>
</body>
</html>
"""


def render_index_html(payload: dict[str, Any]) -> str:
    embedded_json = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")
    matrix_json = json.dumps(MATRIX_ROWS, separators=(",", ":")).replace("</", "<\\/")
    rules_json = json.dumps(RULES, separators=(",", ":")).replace("</", "<\\/")

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0b0f14">
<title>BTC Order Flow Intelligence (OFI) — Five-Dial HUD</title>
<style>
  :root {{
    color-scheme: dark;
    --bg: #0b0f14;
    --card: #121821;
    --card-2: #171f2b;
    --border: #223041;
    --text: #e6edf5;
    --muted: #8ea0b5;
    --bull: #22c55e;
    --bull-bg: rgba(34,197,94,.14);
    --bear: #ef4444;
    --bear-bg: rgba(239,68,68,.14);
    --warn: #f59e0b;
    --warn-bg: rgba(245,158,11,.15);
    --info: #38bdf8;
    --info-bg: rgba(56,189,248,.14);
    --neut: #94a3b8;
    --neut-bg: rgba(148,163,184,.14);
    --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, system-ui, sans-serif;
  }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0; background: var(--bg); color: var(--text);
    font-family: var(--sans); -webkit-font-smoothing: antialiased;
    overflow-x: hidden;
  }}
  .wrap {{ max-width: 1220px; margin: 0 auto; padding: 12px 12px 48px; }}
  header.top {{
    position: sticky; top: 0; z-index: 30;
    background: rgba(11,15,20,.92); backdrop-filter: blur(8px);
    border-bottom: 1px solid var(--border);
  }}
  .top-inner {{
    max-width: 1220px; margin: 0 auto; padding: 10px 12px;
    display: flex; flex-wrap: wrap; align-items: center; gap: 8px; justify-content: space-between;
  }}
  .brand {{ display: flex; align-items: center; gap: 8px; min-width: 0; }}
  .brand-dot {{ width: 9px; height: 9px; border-radius: 50%; background: var(--info); box-shadow: 0 0 10px var(--info); flex: none; }}
  .brand-title {{ font-weight: 700; font-size: 14px; letter-spacing: .2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .brand-sub {{ font-size: 11px; color: var(--muted); white-space: nowrap; }}
  .controls {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
  .seg {{
    display: inline-flex; background: var(--card); border: 1px solid var(--border);
    border-radius: 9px; padding: 2px;
  }}
  .seg button {{
    min-height: 36px; min-width: 48px; border: 0; background: transparent; color: var(--muted);
    font: 600 12px var(--mono); border-radius: 7px; cursor: pointer; padding: 0 10px;
  }}
  .seg button.active {{ background: #223041; color: var(--text); }}
  .btn {{
    min-height: 40px; padding: 0 12px; border-radius: 9px; border: 1px solid var(--border);
    background: var(--card); color: var(--text); font: 600 12px var(--sans); cursor: pointer;
    display: inline-flex; align-items: center; gap: 6px;
  }}
  .btn:hover {{ background: var(--card-2); }}
  .btn.primary {{ border-color: rgba(56,189,248,.45); background: rgba(56,189,248,.12); color: #bae6fd; }}
  .btn.ai {{ border-color: rgba(34,197,94,.45); background: rgba(34,197,94,.13); color: #bbf7d0; }}
  .btn:disabled {{ opacity: .55; cursor: wait; }}
  .bottom-line {{
    background: linear-gradient(135deg, rgba(18,24,33,1) 0%, rgba(20,30,43,1) 100%);
    border: 1px solid #2b3f57; border-left: 4px solid var(--info); border-radius: 14px;
    padding: 13px 14px; margin-top: 10px;
  }}
  .bottom-line.bull {{ border-left-color: var(--bull); }}
  .bottom-line.bear {{ border-left-color: var(--bear); }}
  .bottom-line.warn {{ border-left-color: var(--warn); }}
  .bl-head {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 8px; }}
  .bl-label {{ font: 700 11px var(--mono); color: var(--muted); text-transform: uppercase; letter-spacing: .5px; }}
  .bl-grid {{ display: grid; grid-template-columns: 1fr; gap: 7px; font-size: 12.8px; line-height: 1.45; color: #dbe4ee; }}
  @media (min-width: 820px) {{ .bl-grid {{ grid-template-columns: repeat(3, 1fr); gap: 12px; }} }}
  .bl-item strong {{ display: block; font: 700 10.5px var(--mono); color: var(--muted); text-transform: uppercase; letter-spacing: .35px; margin-bottom: 2px; }}
  .pill-soon {{
    font: 600 10px var(--mono); color: var(--muted); border: 1px dashed var(--border);
    padding: 4px 8px; border-radius: 999px; white-space: nowrap;
  }}
  .card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 14px;
    padding: 14px; margin-top: 12px;
  }}
  .hero-top {{ display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px; }}
  .badge {{
    display: inline-flex; align-items: center; gap: 6px;
    font: 700 11px var(--mono); letter-spacing: .3px; text-transform: uppercase;
    padding: 4px 9px; border-radius: 999px; border: 1px solid transparent;
  }}
  .badge.bull {{ background: var(--bull-bg); color: var(--bull); border-color: rgba(34,197,94,.35); }}
  .badge.bear {{ background: var(--bear-bg); color: var(--bear); border-color: rgba(239,68,68,.35); }}
  .badge.warn {{ background: var(--warn-bg); color: var(--warn); border-color: rgba(245,158,11,.35); }}
  .badge.info {{ background: var(--info-bg); color: var(--info); border-color: rgba(56,189,248,.35); }}
  .badge.neutral {{ background: var(--neut-bg); color: var(--neut); border-color: rgba(148,163,184,.3); }}
  .badge.missing {{ background: var(--bear-bg); color: #fca5a5; border-color: rgba(239,68,68,.45); }}
  .hero-regime {{ font-size: 22px; font-weight: 800; margin: 8px 0 4px; letter-spacing: -.2px; }}
  .hero-bias {{ font-size: 13.5px; color: #cbd5e1; margin: 0; line-height: 1.45; max-width: 720px; }}
  .price-box {{ text-align: right; min-width: 160px; }}
  .price-val {{ font: 800 26px var(--mono); letter-spacing: -.5px; }}
  .price-chg {{ font: 600 12px var(--mono); margin-top: 3px; color: var(--muted); }}
  .pos {{ color: var(--bull); }}
  .neg {{ color: var(--bear); }}
  .overrides {{ margin-top: 10px; display: flex; flex-direction: column; gap: 6px; }}
  .override-item {{
    background: var(--warn-bg); border: 1px solid rgba(245,158,11,.4);
    border-radius: 10px; padding: 8px 11px; font-size: 12.5px; color: #fde68a;
  }}
  .fresh-bar {{
    margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--border);
    display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: center;
    font: 500 11.5px var(--mono); color: var(--muted);
  }}
  .grid {{
    display: grid; gap: 10px; margin-top: 12px;
    grid-template-columns: 1fr;
  }}
  @media (min-width: 680px) {{ .grid {{ grid-template-columns: repeat(2, 1fr); }} }}
  @media (min-width: 1040px) {{ .grid {{ grid-template-columns: repeat(3, 1fr); }} }}
  .dial {{
    background: var(--card); border: 1px solid var(--border); border-radius: 14px;
    padding: 13px; display: flex; flex-direction: column; gap: 8px;
  }}
  .dial-head {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; }}
  .dial-title {{ font: 700 11.5px var(--mono); color: var(--muted); text-transform: uppercase; letter-spacing: .35px; }}
  .dial-val {{ font: 800 20px var(--mono); line-height: 1.2; }}
  .dial-sub {{ font: 500 11.5px var(--mono); color: var(--muted); line-height: 1.45; }}
  .dial-meta {{ font-size: 11px; color: #71859c; margin-top: auto; padding-top: 6px; border-top: 1px dashed rgba(34,48,65,.8); display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap; }}
  .spark {{ width: 100%; height: 42px; display: block; }}
  .liq-inputs {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 2px; }}
  .liq-inputs label {{ font: 600 10.5px var(--mono); color: var(--muted); display: flex; flex-direction: column; gap: 4px; }}
  input[type="number"], input[type="url"] {{
    width: 100%; min-height: 40px; padding: 0 10px; border-radius: 8px;
    border: 1px solid var(--border); background: #0d131b; color: var(--text);
    font: 600 13px var(--mono);
  }}
  .liq-actions {{ display: flex; gap: 6px; margin-top: 2px; }}
  .liq-actions .btn {{ flex: 1; justify-content: center; min-height: 38px; }}
  details.drawer {{
    background: var(--card); border: 1px solid var(--border); border-radius: 14px;
    margin-top: 10px; overflow: hidden;
  }}
  details.drawer > summary {{
    list-style: none; cursor: pointer; padding: 13px 14px; min-height: 46px;
    display: flex; align-items: center; justify-content: space-between;
    font-weight: 700; font-size: 13.5px; user-select: none;
  }}
  details.drawer > summary::-webkit-details-marker {{ display: none; }}
  details.drawer > summary::after {{ content: "+"; font: 700 16px var(--mono); color: var(--muted); }}
  details.drawer[open] > summary::after {{ content: "−"; }}
  .drawer-body {{ padding: 0 14px 14px; border-top: 1px solid var(--border); }}
  .q-list {{ display: flex; flex-direction: column; gap: 8px; margin-top: 12px; }}
  .q-row {{ background: var(--card-2); border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px; }}
  .q-head {{ display: flex; justify-content: space-between; gap: 8px; align-items: center; font-size: 12.5px; font-weight: 700; }}
  .q-ans {{ margin-top: 4px; font-size: 12.5px; color: #cbd5e1; line-height: 1.45; }}
  .table-wrap {{ overflow-x: auto; margin-top: 12px; }}
  table {{ width: 100%; border-collapse: collapse; min-width: 680px; font-size: 12px; }}
  th, td {{ padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }}
  th {{ font: 700 10.5px var(--mono); text-transform: uppercase; color: var(--muted); letter-spacing: .3px; }}
  tr.active-row td {{ background: rgba(56,189,248,.11); }}
  pre.copy-box {{
    margin: 12px 0 8px; padding: 12px; background: #0d131b; border: 1px solid var(--border);
    border-radius: 10px; font: 12px/1.45 var(--mono); white-space: pre-wrap; word-break: break-word; color: #dbe4ee;
  }}
  .links {{ display: flex; flex-wrap: wrap; gap: 12px; margin-top: 10px; font-size: 12px; }}
  .links a {{ color: #67e8f9; text-decoration: none; }}
  .links a:hover {{ text-decoration: underline; }}
  .notice {{ font-size: 12px; color: var(--muted); line-height: 1.5; margin-top: 10px; }}
  .status-line {{ font: 600 11.5px var(--mono); color: var(--info); margin-top: 6px; min-height: 16px; }}
  @media (max-width: 520px) {{
    .price-box {{ text-align: left; }}
    .hero-regime {{ font-size: 20px; }}
    .price-val {{ font-size: 23px; }}
  }}
</style>
</head>
<body>
<header class="top">
  <div class="top-inner">
    <div class="brand">
      <span class="brand-dot"></span>
      <div>
        <div class="brand-title">BTC Order Flow Intelligence (OFI)</div>
        <div class="brand-sub">Layer 1 · Five-Dial Fake Out Filter · Read-Only</div>
      </div>
    </div>
    <div class="controls">
      <div class="seg" role="tablist" aria-label="Timeframe">
        <button id="tf-4h" class="active" data-tf="4h">4H</button>
        <button id="tf-1d" data-tf="1d">1D</button>
      </div>
      <button id="btn-copy-ai" class="btn ai" title="Copy Pack #, timestamps, and full JSON for AI Q&A">⧉ Copy Data (AI)</button>
      <button id="btn-refresh" class="btn primary">↻ Live Refresh</button>
      <span class="pill-soon" title="Planned next layer inside this repo">OFA 1m Zoom-In · v1.1</span>
    </div>
  </div>
</header>

<main class="wrap">
  <section class="card" id="hero-card">
    <div class="hero-top">
      <div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
          <span class="badge info" id="hero-pack">PACK #—</span>
          <span class="badge neutral" id="hero-conf">CONFIDENCE</span>
          <span class="badge info" id="hero-source">SOURCE</span>
          <span class="badge warn" id="hero-stale" style="display:none;">STALE</span>
        </div>
        <div class="hero-regime" id="hero-regime">Loading…</div>
        <p class="hero-bias" id="hero-bias"></p>
      </div>
      <div class="price-box">
        <div class="price-val" id="hero-price">—</div>
        <div class="price-chg" id="hero-chg">—</div>
      </div>
    </div>
    <div class="overrides" id="hero-overrides"></div>
    <div class="fresh-bar" id="hero-fresh"></div>
    <div class="status-line" id="refresh-status"></div>
  </section>

  <section class="bottom-line" id="bottom-line-card">
    <div class="bl-head">
      <span class="bl-label">Bottom-Line Summary</span>
      <span class="badge neutral" id="bl-stance">—</span>
    </div>
    <div class="bl-grid" id="bl-grid"></div>
  </section>

  <section class="grid" id="dials-grid"></section>

  <details class="drawer" open>
    <summary>Pre-Order 4-Question Sanity Check</summary>
    <div class="drawer-body">
      <div class="q-list" id="sanity-list"></div>
    </div>
  </details>

  <details class="drawer">
    <summary>Master 7-Row Lookup Matrix</summary>
    <div class="drawer-body">
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Regime</th>
              <th>BTC Price</th>
              <th>Spot CVD</th>
              <th>Coin-OI &amp; Funding</th>
              <th>Net GEX &amp; Liq</th>
              <th>Operational Read</th>
            </tr>
          </thead>
          <tbody id="matrix-body"></tbody>
        </table>
      </div>
    </div>
  </details>

  <details class="drawer">
    <summary>Tap-to-Copy Summary (Notes / Telegram / ChatGPT)</summary>
    <div class="drawer-body">
      <pre class="copy-box" id="copy-box"></pre>
      <button class="btn primary" id="btn-copy">Copy Summary</button>
    </div>
  </details>

  <details class="drawer">
    <summary>Settings, Optional CORS Proxy &amp; Data Integrity</summary>
    <div class="drawer-body">
      <div class="notice">
        <strong>Hybrid Live Refresh:</strong> Direct browser calls fetch <strong>Dial 1</strong> (Binance Vision Spot + Coinbase BTC-USD / USDT-USD),
        <strong>Dial 3</strong> (OKX Funding, where CORS permits), and <strong>Dial 4</strong> (Deribit Net GEX).
        <strong>Dial 2</strong> (OKX Coin-OI History) omits browser CORS headers by default — configure an optional personal Cloudflare Worker
        proxy URL below (stored locally in your browser only), or it cleanly preserves the last snapshot and marks the card
        <code>SNAPSHOT (CORS)</code>.
      </div>
      <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap;align-items:flex-end;">
        <label style="flex:1;min-width:220px;font:600 11px var(--mono);color:var(--muted);display:flex;flex-direction:column;gap:4px;">
          OPTIONAL CORS PROXY PREFIX (e.g. https://your-worker.workers.dev/?url=)
          <input type="url" id="proxy-input" placeholder="Empty = direct + snapshot fallback">
        </label>
        <button class="btn" id="btn-save-proxy">Save Proxy</button>
      </div>
      <div class="notice">
        <strong>Honest Limits:</strong> Deribit Net GEX is an <em>estimated dealer model</em> (standard long-call / short-put convention),
        not observed dealer books. Dial 5 (Liquidation Clusters) has no free public API — enter heatmap levels manually or leave empty
        (<code>MISSING</code>). Coinbase Premium adjusts <code>BTC-USD</code> by live <code>USDT-USD</code> so stablecoin drift is never
        mistaken for institutional demand. Timezones are strictly pinned to <strong>UTC</strong> and <strong>SGT / MYT (UTC+8)</strong>.
      </div>
      <div class="links">
        <a href="./text.html">Monospace Text HUD</a>
        <a href="./five_dial_latest.json">Raw JSON Snapshot</a>
      </div>
    </div>
  </details>
</main>

<script>
(() => {{
  const INITIAL_DATA = {embedded_json};
  const MATRIX_ROWS = {matrix_json};
  const RULES = {rules_json};

  const LS_LIQ_ABOVE = "ofi_five_dial_liq_above";
  const LS_LIQ_BELOW = "ofi_five_dial_liq_below";
  const LS_PROXY = "ofi_five_dial_cors_proxy";
  const LS_TF = "ofi_five_dial_tf";

  let state = JSON.parse(JSON.stringify(INITIAL_DATA));
  let activeTf = localStorage.getItem(LS_TF) === "1d" ? "1d" : "4h";
  let sourceMode = state.meta && state.meta.source_mode ? state.meta.source_mode : "SNAPSHOT";

  const $ = (id) => document.getElementById(id);

  function esc(s) {{
    return String(s ?? "").replace(/[&<>"']/g, (c) => ({{ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }}[c]));
  }}

  function fmtDual(ms) {{
    if (ms === null || ms === undefined || Number.isNaN(ms)) return {{ utc_ms: null, utc: "MISSING", sgt: "MISSING" }};
    const d = new Date(ms);
    const pad = (n) => String(n).padStart(2, "0");
    const utc = `${{d.getUTCFullYear()}}-${{pad(d.getUTCMonth()+1)}}-${{pad(d.getUTCDate())}} ${{pad(d.getUTCHours())}}:${{pad(d.getUTCMinutes())}} UTC`;
    const sd = new Date(ms + 8 * 3600 * 1000);
    const sgt = `${{sd.getUTCFullYear()}}-${{pad(sd.getUTCMonth()+1)}}-${{pad(sd.getUTCDate())}} ${{pad(sd.getUTCHours())}}:${{pad(sd.getUTCMinutes())}} SGT (UTC+8)`;
    return {{ utc_ms: ms, iso_utc: d.toISOString(), utc, sgt }};
  }}

  function fmtUsdM(v) {{
    if (v === null || v === undefined || Number.isNaN(v)) return "MISSING";
    const m = v / 1e6;
    return `${{m >= 0 ? "+" : "-"}}$${{Math.abs(m).toFixed(2)}}M`;
  }}

  function fmtNum(v, dec = 2, sign = false) {{
    if (v === null || v === undefined || Number.isNaN(v)) return "MISSING";
    const s = Number(v).toLocaleString("en-US", {{ minimumFractionDigits: dec, maximumFractionDigits: dec }});
    return sign && v > 0 ? `+${{s}}` : s;
  }}

  function getSavedLiq() {{
    const a = parseFloat(localStorage.getItem(LS_LIQ_ABOVE) || "");
    const b = parseFloat(localStorage.getItem(LS_LIQ_BELOW) || "");
    return {{
      above: Number.isFinite(a) && a > 0 ? a : null,
      below: Number.isFinite(b) && b > 0 ? b : null,
    }};
  }}

  function buildLiqDial(above, below, spotPrice) {{
    if (above === null && below === null) {{
      return {{
        status: "MISSING",
        reason: "Manual heatmap input not provided.",
        source: "manual",
        liq_above_usd: null,
        liq_below_usd: null,
        above_dist_pct: null,
        below_dist_pct: null,
        nearest_side: null,
      }};
    }}
    const ad = (above !== null && spotPrice > 0) ? Math.round((above / spotPrice - 1) * 10000) / 100 : null;
    const bd = (below !== null && spotPrice > 0) ? Math.round((below / spotPrice - 1) * 10000) / 100 : null;
    let nearest = null;
    if (ad !== null && bd !== null) nearest = Math.abs(ad) <= Math.abs(bd) ? "ABOVE" : "BELOW";
    else if (ad !== null) nearest = "ABOVE";
    else if (bd !== null) nearest = "BELOW";
    return {{
      status: "OK",
      source: "manual (localStorage)",
      liq_above_usd: above,
      liq_below_usd: below,
      above_dist_pct: ad,
      below_dist_pct: bd,
      nearest_side: nearest,
    }};
  }}

  function classify(spot, oi, funding, gex, liq) {{
    const pOk = spot.status === "OK";
    const oOk = oi.status === "OK";
    const fOk = funding.status === "OK";
    const gOk = gex.status === "OK";
    const lOk = liq.status === "OK";

    const pState = !pOk ? "MISSING" : spot.price_6bar_pct <= RULES.price_plunge_pct ? "PLUNGING" : spot.price_6bar_pct <= RULES.price_down_pct ? "FALLING" : spot.price_6bar_pct >= RULES.price_up_pct ? "RISING" : "SIDEWAYS";
    const cState = !pOk ? "MISSING" : spot.delta_share_6bar_pct >= RULES.spot_cvd_delta_share_pos_pct ? "RISING" : spot.delta_share_6bar_pct <= RULES.spot_cvd_heavy_neg_pct ? "HEAVY_SELLING" : spot.delta_share_6bar_pct <= RULES.spot_cvd_delta_share_neg_pct ? "SELLING" : "FLAT";
    const oState = !oOk ? "MISSING" : oi.oi_6bar_chg_pct <= RULES.oi_collapsing_pct ? "COLLAPSING" : oi.oi_6bar_chg_pct <= RULES.oi_falling_pct ? "FALLING" : oi.oi_6bar_chg_pct >= RULES.oi_surging_pct ? "SURGING" : oi.oi_6bar_chg_pct >= RULES.oi_modest_high_pct ? "RISING" : "MODEST";
    const fState = !fOk ? "MISSING" : funding.avg3_rate_pct_8h >= RULES.funding_high_pos_pct_8h ? "HIGH_POSITIVE" : funding.avg3_rate_pct_8h <= RULES.funding_deep_neg_pct_8h ? "DEEP_NEGATIVE" : funding.avg3_rate_pct_8h <= RULES.funding_neg_pct_8h ? "NEGATIVE" : "NEUTRAL";
    const gState = gOk ? gex.regime : "MISSING";

    const missingCore = [];
    if (!pOk) missingCore.push("Spot CVD");
    if (!oOk) missingCore.push("Coin-OI");
    if (!fOk) missingCore.push("Funding");
    const missingOpt = [];
    if (!gOk) missingOpt.push("Net GEX");
    if (!lOk) missingOpt.push("Liq Cluster");

    let confidence = !pOk ? "UNAVAILABLE" : missingCore.length ? "LOW (PARTIAL)" : missingOpt.length ? "MEDIUM" : "HIGH";
    let regimeId = "MIXED_TRANSITIONAL", regimeName = "Mixed / Transitional", regimeTone = "neutral";
    let bias = "Dials conflict or lack textbook alignment — sit on your hands and wait for a clearer setup.";

    const p6Raw = (pOk && spot.price_6bar_pct !== null && spot.price_6bar_pct !== undefined) ? spot.price_6bar_pct : null;
    const oi6Raw = (oOk && oi.oi_6bar_chg_pct !== null && oi.oi_6bar_chg_pct !== undefined) ? oi.oi_6bar_chg_pct : null;
    const bullTrapHit = pOk && oOk && p6Raw !== null && oi6Raw !== null && p6Raw >= RULES.trap_price_min_pct && oi6Raw <= RULES.trap_oi_max_pct && ["FLAT","SELLING","HEAVY_SELLING"].includes(cState);
    const bearTrapHit = pOk && oOk && p6Raw !== null && oi6Raw !== null && p6Raw <= -RULES.trap_price_min_pct && oi6Raw <= RULES.trap_oi_max_pct && cState === "RISING";

    if (!pOk || !oOk || !fOk) {{
      regimeId = "INSUFFICIENT_DATA"; regimeName = "Insufficient Core Data"; regimeTone = "warn";
      bias = `Missing core feed(s): ${{missingCore.join(", ")}}. Verdict withheld (zero fabrication).`;
    }} else {{
      if (pState === "PLUNGING" && ["FLAT","RISING"].includes(cState) && oState === "COLLAPSING" && ["DEEP_NEGATIVE","NEGATIVE"].includes(fState)) regimeId = "LIQUIDATION_RESET";
      else if (pState === "RISING" && ["FLAT","SELLING","HEAVY_SELLING"].includes(cState) && (["SURGING","RISING"].includes(oState) || fState === "HIGH_POSITIVE")) regimeId = "FRAGILE_PERP_PUMP";
      else if (bullTrapHit) regimeId = "SHORT_COVERING_TRAP";
      else if (pState === "RISING" && cState === "RISING" && ["FALLING","COLLAPSING"].includes(oState) && ["NEGATIVE","DEEP_NEGATIVE"].includes(fState)) regimeId = "SPOT_BACKED_SQUEEZE";
      else if (pState === "RISING" && cState === "RISING" && ["MODEST","FALLING"].includes(oState) && ["NEUTRAL","NEGATIVE"].includes(fState)) regimeId = "HEALTHY_SPOT_RALLY";
      else if (pState === "SIDEWAYS" && ["HEAVY_SELLING","SELLING"].includes(cState) && ["RISING","SURGING"].includes(oState) && ["NEGATIVE","DEEP_NEGATIVE"].includes(fState)) regimeId = "PASSIVE_ABSORPTION";
      else if (pState === "SIDEWAYS" && ["SELLING","HEAVY_SELLING"].includes(cState) && ["RISING","SURGING"].includes(oState) && fState === "HIGH_POSITIVE") regimeId = "QUIET_DISTRIBUTION";
      else if (["FALLING","PLUNGING"].includes(pState) && ["SELLING","HEAVY_SELLING"].includes(cState) && ["RISING","SURGING"].includes(oState) && ["NEGATIVE","DEEP_NEGATIVE"].includes(fState)) regimeId = "AGGRESSIVE_SHORT_PRESS";
      else if (bearTrapHit) regimeId = "BEAR_TRAP_WATCH";

      const m = MATRIX_ROWS.find((r) => r.id === regimeId);
      if (m) {{ regimeName = m.name; regimeTone = m.tone; bias = m.read; }}
    }}

    const overrides = [];
    if (pOk && oOk && fOk && pState === "RISING" && ["SELLING","HEAVY_SELLING","FLAT"].includes(cState) && (["SURGING","RISING"].includes(oState) || fState === "HIGH_POSITIVE")) {{
      overrides.push({{ id:"OVERRIDE_1_SPOT_VETOES_PERPS", title:"Override 1 — Spot Vetoes Perps", detail:"Price rose while leverage/funding expanded without confirming spot CVD. Avoid chasing paper-led moves." }});
    }}
    if (pOk && oOk && fOk && pState === "SIDEWAYS" && ["HEAVY_SELLING","SELLING"].includes(cState) && ["RISING","SURGING"].includes(oState) && ["NEGATIVE","DEEP_NEGATIVE"].includes(fState)) {{
      overrides.push({{ id:"OVERRIDE_2_ABSORPTION_VETOES_DIRECTION", title:"Override 2 — Passive Absorption Vetoes Direction", detail:"Heavy selling and rising short-leaning OI failed to push price down. Watch passive bids before turning bearish." }});
    }}
    if (regimeId === "LIQUIDATION_RESET") {{
      overrides.push({{ id:"OVERRIDE_3_RESET_BEATS_CONTINUATION", title:"Override 3 — Reset Beats Continuation", detail:"Leverage flush completed while spot stabilized. Favor post-reset stabilization over mid-rally breakouts." }});
    }}
    if (gOk && gState === "POSITIVE_GEX") {{
      overrides.push({{ id:"OVERRIDE_4_GEX_GOVERNS_TIMING", title:"Override 4 — GEX Governs Timing", detail:"Estimated Positive Net GEX favors pinning/chop near high-gamma strikes until expiry or Gamma Flip breaks." }});
    }}

    const trapFlags = [];
    if (bullTrapHit) {{
      const sev = (p6Raw >= RULES.trap_high_price_pct || oi6Raw <= RULES.trap_high_oi_pct || ["SELLING","HEAVY_SELLING"].includes(cState)) ? "HIGH" : "WATCH";
      trapFlags.push({{ id:"BULL_TRAP_SHORT_COVERING", severity:sev, title:`Bull Trap Risk · ${{sev}} (Short Covering)`, detail:"Price rose >= +1.2% while Coin-OI fell <= -2.0% and spot CVD stayed flat/negative. Forced buyers can start a rally; willing spot buyers must sustain it." }});
    }}
    if (bearTrapHit) {{
      const sev = (p6Raw <= -RULES.trap_high_price_pct || oi6Raw <= RULES.trap_high_oi_pct) ? "HIGH" : "WATCH";
      trapFlags.push({{ id:"BEAR_TRAP_RISK", severity:sev, title:`Bear Trap Watch · ${{sev}} (Spot Buying Into Flush)`, detail:"Price fell <= -1.2% while Coin-OI dropped <= -2.0% and spot CVD turned positive. Watch for sellers exhausting before panicking out." }});
    }}
    const volChg6 = pOk && spot.vol_6bar_chg_pct !== null && spot.vol_6bar_chg_pct !== undefined ? spot.vol_6bar_chg_pct : null;
    if (pOk && pState === "RISING" && volChg6 !== null && volChg6 <= RULES.vol_exhaustion_pct) {{
      const sev = volChg6 <= -30.0 ? "HIGH" : "WATCH";
      trapFlags.push({{ id:"VOLUME_EXHAUSTION_UP", severity:sev, title:`Volume Exhaustion · ${{sev}} (${{fmtNum(volChg6,1,true)}}%)`, detail:`Price rose over 6 bars while spot volume dropped ${{fmtNum(volChg6,1,true)}}% vs. the prior 6 bars.` }});
    }}

    const q1 = !pOk ? {{ q:"1. Is Spot confirming or fighting this candle?", status:"MISSING", answer:"Spot CVD unavailable." }}
      : (pState === "RISING" && cState === "RISING") ? {{ q:"1. Is Spot confirming or fighting this candle?", status:"YES", answer:`Confirming — 6-bar Spot delta share is ${{fmtNum(spot.delta_share_6bar_pct,2,true)}}% alongside rising price.` }}
      : (pState === "RISING" && ["FLAT","SELLING","HEAVY_SELLING"].includes(cState)) ? {{ q:"1. Is Spot confirming or fighting this candle?", status:"CAUTION", answer:`Fighting / lagging — price rose while 6-bar Spot delta share is ${{fmtNum(spot.delta_share_6bar_pct,2,true)}}%. Do not chase.` }}
      : (pState === "SIDEWAYS" && ["SELLING","HEAVY_SELLING"].includes(cState)) ? {{ q:"1. Is Spot confirming or fighting this candle?", status:"CAUTION", answer:`Divergent — aggressive spot selling (${{fmtNum(spot.delta_share_6bar_pct,2,true)}}%) without downward follow-through.` }}
      : {{ q:"1. Is Spot confirming or fighting this candle?", status:"NEUTRAL", answer:`6-bar Price: ${{pState}} | Spot delta share: ${{fmtNum(spot.delta_share_6bar_pct,2,true)}}% (${{cState}}).` }};

    const q2 = (!oOk || !fOk) ? {{ q:"2. Has leverage expanded or reset?", status:"MISSING", answer:"Coin-OI or Funding data unavailable." }}
      : ["COLLAPSING","FALLING"].includes(oState) ? {{ q:"2. Has leverage expanded or reset?", status:"YES", answer:`Resetting — Coin-OI ${{fmtNum(oi.oi_6bar_chg_pct,2,true)}}% (6-bar), 3p avg funding ${{fmtNum(funding.avg3_rate_pct_8h,4,true)}}%.` }}
      : (["SURGING","RISING"].includes(oState) && fState === "HIGH_POSITIVE") ? {{ q:"2. Has leverage expanded or reset?", status:"CAUTION", answer:`Crowded expansion — Coin-OI ${{fmtNum(oi.oi_6bar_chg_pct,2,true)}}% with high funding (${{fmtNum(funding.avg3_rate_pct_8h,4,true)}}%).` }}
      : {{ q:"2. Has leverage expanded or reset?", status:"NEUTRAL", answer:`Coin-OI ${{fmtNum(oi.oi_6bar_chg_pct,2,true)}}% (${{oState}}) · Funding avg ${{fmtNum(funding.avg3_rate_pct_8h,4,true)}}% (${{fState}}).` }};

    const liqParts = [];
    if (lOk && liq.liq_above_usd !== null) liqParts.push(`Above: $${{fmtNum(liq.liq_above_usd,0)}} (${{fmtNum(liq.above_dist_pct,2,true)}}%)`);
    if (lOk && liq.liq_below_usd !== null) liqParts.push(`Below: $${{fmtNum(liq.liq_below_usd,0)}} (${{fmtNum(liq.below_dist_pct,2,true)}}%)`);
    const q3 = !lOk
      ? {{ q:"3. Where is the nearest liquidation magnet?", status:"MISSING", answer:"Not provided (no free API). Enter Liq Above / Below on Dial 5 to score limit placement." }}
      : {{ q:"3. Where is the nearest liquidation magnet?", status:"INFO", answer:`${{liqParts.join(" · ")}} — Nearest: ${{liq.nearest_side}}. Stage limits past swept pockets, not in front.` }};

    const flipTxt = (gOk && gex.gamma_flip_strike !== null) ? `Gamma Flip ≈ $${{fmtNum(gex.gamma_flip_strike,0)}} (${{fmtNum(gex.gamma_flip_dist_pct,2,true)}}%)` : "No nearby Gamma Flip detected";
    const q4 = !gOk ? {{ q:"4. Is Net GEX pinning or accelerating price?", status:"MISSING", answer:"Deribit options GEX unavailable." }}
      : gState === "POSITIVE_GEX" ? {{ q:"4. Is Net GEX pinning or accelerating price?", status:"PINNING", answer:`Positive Net GEX (${{fmtUsdM(gex.net_gex_usd_per_1pct)}} / 1%, model est.) — expect chop/mean reversion. ${{flipTxt}}.` }}
      : {{ q:"4. Is Net GEX pinning or accelerating price?", status:"ACCEL", answer:`Negative Net GEX (${{fmtUsdM(gex.net_gex_usd_per_1pct)}} / 1%, model est.) — expect faster follow-through/wicks. ${{flipTxt}}.` }};

    // Deterministic Bottom-Line Summary (mirrors ofi/classifier.py)
    const stanceMap = {{
      INSUFFICIENT_DATA: ["CHECK DATA FIRST", "warn"],
      HEALTHY_SPOT_RALLY: ["HOLD / BID SHALLOW DIPS", "bull"],
      FRAGILE_PERP_PUMP: ["DO NOT CHASE — CAUTION", "warn"],
      SHORT_COVERING_TRAP: ["TRAP WARNING — DO NOT CHASE", "warn"],
      BEAR_TRAP_WATCH: ["BEAR TRAP WATCH — SPOT BUYING", "info"],
      SPOT_BACKED_SQUEEZE: ["CONSTRUCTIVE — WAIT RETEST", "bull"],
      PASSIVE_ABSORPTION: ["WATCH SUPPORT — COILED UP", "bull"],
      QUIET_DISTRIBUTION: ["DEFENSIVE — TIGHTEN TARGETS", "bear"],
      AGGRESSIVE_SHORT_PRESS: ["STAND ASIDE — DOWNTREND", "bear"],
      LIQUIDATION_RESET: ["WAIT STABILIZATION", "info"],
      MIXED_TRANSITIONAL: ["WAIT / NO EDGE YET", "neutral"],
    }};
    const [blStance, blTone] = stanceMap[regimeId] || ["WAIT / NO EDGE YET", regimeTone];
    let blWhy, blWatch;
    if (!pOk || !oOk || !fOk) {{
      blWhy = `Core data missing (${{missingCore.join(", ")}}). Do not act on an incomplete read.`;
      blWatch = "Wait for the missing feed(s) to recover on the next refresh.";
    }} else {{
      const volNote = volChg6 !== null ? `, spot vol ${{fmtNum(volChg6,1,true)}}% vs prior 6b` : "";
      const ovNote = overrides.length ? ` ${{overrides[0].title}} is active.` : "";
      const trapNote = trapFlags.length ? ` Flags: ${{trapFlags.map((t)=>t.title).join("; ")}}.` : "";
      blWhy = `Over 6 bars: price ${{fmtNum(spot.price_6bar_pct,2,true)}}% (${{pState.toLowerCase()}}), spot delta share ${{fmtNum(spot.delta_share_6bar_pct,2,true)}}% (${{cState.toLowerCase().replace(/_/g," ")}}${{volNote}}), Coin-OI ${{fmtNum(oi.oi_6bar_chg_pct,2,true)}}% (${{oState.toLowerCase()}}), funding avg ${{fmtNum(funding.avg3_rate_pct_8h,4,true)}}% (${{fState.toLowerCase().replace(/_/g," ")}}).${{ovNote}}${{trapNote}}`;
      blWatch = regimeId === "HEALTHY_SPOT_RALLY" ? "Watch for spot delta share dropping below 0% or OI surging above +3% with high funding."
        : regimeId === "FRAGILE_PERP_PUMP" ? "Only trust upside if spot delta share turns decisively positive (>= +2%) while funding cools."
        : regimeId === "SHORT_COVERING_TRAP" ? "Wait for spot delta share to turn >= +2%, volume to rebuild, and Coin-OI to stabilize before chasing."
        : regimeId === "BEAR_TRAP_WATCH" ? "Watch for selling pressure to stall and price to stop making lower lows while spot delta stays positive."
        : regimeId === "PASSIVE_ABSORPTION" ? "Watch for price closing below support (invalidates absorption) or spot CVD flipping positive."
        : regimeId === "QUIET_DISTRIBUTION" ? "Breakdown risk stays elevated until spot selling stops and high positive funding resets."
        : regimeId === "AGGRESSIVE_SHORT_PRESS" ? "Wait for OI to stop rising / flush or for heavy selling to stall sideways before bidding."
        : regimeId === "LIQUIDATION_RESET" ? "Wait for Coin-OI to stabilize and spot CVD to flatten or curl upward before scaling in."
        : regimeId === "SPOT_BACKED_SQUEEZE" ? "Look for the first higher-low retest backed by continued positive spot delta share."
        : "Watch for spot delta share (>= +2% or <= -2%) to align cleanly with price and Coin-OI.";
    }}
    let blExec = gOk && gState === "POSITIVE_GEX" ? "Positive GEX (est.) — expect range chop/pinning; avoid chasing wicks."
      : gOk && gState === "NEGATIVE_GEX" ? "Negative GEX (est.) — expect faster moves & wider wicks; widen limit spacing."
      : "Options GEX unavailable — tape-speed guidance withheld.";
    if (lOk && liq.nearest_side) blExec += ` Nearest manual liq magnet: ${{liq.nearest_side}}.`;

    return {{
      regime_id: regimeId, regime_name: regimeName, regime_tone: regimeTone,
      operational_bias: bias, confidence, missing_core: missingCore, missing_optional: missingOpt,
      states: {{ price: pState, spot_cvd: cState, coin_oi: oState, funding: fState, net_gex: gState }},
      overrides, trap_flags: trapFlags, sanity_check: [q1, q2, q3, q4],
      bottom_line: {{ stance: blStance, tone: blTone, why: blWhy, execution: blExec, watch_next: blWatch }}
    }};
  }}

  function sparkSvg(vals, stroke = "#38bdf8") {{
    if (!vals || vals.length < 2) return "";
    const w = 220, h = 42, pad = 4;
    const min = Math.min(...vals), max = Math.max(...vals);
    const span = max - min || 1;
    const pts = vals.map((v, i) => {{
      const x = pad + (i / (vals.length - 1)) * (w - pad * 2);
      const y = h - pad - ((v - min) / span) * (h - pad * 2);
      return `${{x.toFixed(1)}},${{y.toFixed(1)}}`;
    }}).join(" ");
    const zeroLine = (min < 0 && max > 0)
      ? `<line x1="${{pad}}" y1="${{(h - pad - ((0 - min) / span) * (h - pad * 2)).toFixed(1)}}" x2="${{w - pad}}" y2="${{(h - pad - ((0 - min) / span) * (h - pad * 2)).toFixed(1)}}" stroke="#334155" stroke-dasharray="3,3" stroke-width="1"/>`
      : "";
    return `<svg class="spark" viewBox="0 0 ${{w}} ${{h}}" preserveAspectRatio="none">${{zeroLine}}<polyline fill="none" stroke="${{stroke}}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" points="${{pts}}"/></svg>`;
  }}

  function applyLocalLiqAndClassify(tfObj) {{
    const saved = getSavedLiq();
    const spotPrice = tfObj.dials.spot_cvd.status === "OK" ? tfObj.dials.spot_cvd.price_close : null;
    if (saved.above !== null || saved.below !== null) {{
      tfObj.dials.liq_cluster = buildLiqDial(saved.above, saved.below, spotPrice);
    }}
    tfObj.classification = classify(
      tfObj.dials.spot_cvd,
      tfObj.dials.coin_oi,
      tfObj.dials.funding,
      tfObj.dials.net_gex,
      tfObj.dials.liq_cluster
    );
  }}

  function nextAutoUpdateMs(nowMs = Date.now()) {{
    // Schedule: 7 */4 * * * (00:07, 04:07, 08:07, 12:07, 16:07, 20:07 UTC)
    const d = new Date(nowMs);
    const y = d.getUTCFullYear(), m = d.getUTCMonth(), day = d.getUTCDate();
    for (const h of [0, 4, 8, 12, 16, 20, 24]) {{
      const t = Date.UTC(y, m, day, h, 7, 0, 0);
      if (t > nowMs) return t;
    }}
    return Date.UTC(y, m, day + 1, 0, 7, 0, 0);
  }}

  function fmtCountdown(msLeft) {{
    const totalMin = Math.max(0, Math.ceil(msLeft / 60000));
    const h = Math.floor(totalMin / 60);
    const m = totalMin % 60;
    return h > 0 ? `${{h}}h ${{String(m).padStart(2, "0")}}m` : `${{m}}m`;
  }}

  function updateNextAutoBar() {{
    const el = $("next-update-txt");
    if (!el) return;
    const now = Date.now();
    const nxt = nextAutoUpdateMs(now);
    const f = fmtDual(nxt);
    const uShort = f.utc.slice(11, 16) + " UTC";
    const sShort = f.sgt.slice(11, 16) + " SGT (UTC+8)";
    el.textContent = `${{uShort}} / ${{sShort}} (in ${{fmtCountdown(nxt - now)}})`;
  }}

  function getPackLabel() {{
    const pn = state.meta && state.meta.pack_no ? `Pack #${{state.meta.pack_no}}` : "Pack #—";
    return pn;
  }}

  function buildAiPacketText() {{
    for (const tf of ["4h", "1d"]) {{
      if (state.timeframes[tf]) applyLocalLiqAndClassify(state.timeframes[tf]);
    }}
    const packLabel = getPackLabel();
    const gen = state.meta && state.meta.generated_at ? state.meta.generated_at : fmtDual(Date.now());
    const saved = getSavedLiq();
    const liqNote = (saved.above !== null || saved.below !== null)
      ? `Manual Liq Levels Included (localStorage): Above=${{saved.above ?? "—"}}, Below=${{saved.below ?? "—"}}`
      : "Manual Liq Levels: Not entered (MISSING)";

    return [
      `BTC Order Flow Intelligence (OFI) — ${{packLabel}}`,
      `Snapshot Time: ${{gen.utc}} | ${{gen.sgt}}`,
      `Source Mode: ${{sourceMode}} | Active View: ${{activeTf.toUpperCase()}} | ${{liqNote}}`,
      ``,
      `--- ANALYST INSTRUCTION (READ-ONLY · UNLEVERAGED BTC/USDT SPOT) ---`,
      `Act as my independent BTC/USDT spot analyst using this Five-Dial snapshot for interactive Q&A.`,
      `1. First verify freshness, completeness, and any MISSING feeds (never invent missing values).`,
      `2. Give a plain-English bottom-line read contrasting 4H vs 1D (spot participation vs perp OI/funding vs estimated Net GEX).`,
      `3. Surface the strongest contradiction or risk and explain what observable evidence would change your view.`,
      `4. Separate observations, calculations, and hypotheses. Stay ready for follow-up questions.`,
      `--- END INSTRUCTION ---`,
      ``,
      JSON.stringify(state, null, 2),
    ].join("\\n");
  }}

  function render() {{
    const tfObj = state.timeframes[activeTf];
    if (!tfObj) return;
    applyLocalLiqAndClassify(tfObj);

    $("tf-4h").classList.toggle("active", activeTf === "4h");
    $("tf-1d").classList.toggle("active", activeTf === "1d");

    const spot = tfObj.dials.spot_cvd;
    const oi = tfObj.dials.coin_oi;
    const fund = tfObj.dials.funding;
    const gex = tfObj.dials.net_gex;
    const liq = tfObj.dials.liq_cluster;
    const cls = tfObj.classification;

    $("hero-pack").textContent = getPackLabel().toUpperCase();
    $("hero-regime").textContent = cls.regime_name;
    $("hero-regime").className = `hero-regime ${{cls.regime_tone === "bull" ? "pos" : cls.regime_tone === "bear" ? "neg" : ""}}`;
    $("hero-bias").textContent = cls.operational_bias;

    const confEl = $("hero-conf");
    confEl.textContent = `CONF: ${{cls.confidence}}`;
    confEl.className = `badge ${{cls.confidence === "HIGH" ? "bull" : cls.confidence === "MEDIUM" ? "info" : "warn"}}`;
    $("hero-source").textContent = `SOURCE: ${{sourceMode}}`;

    if (spot.status === "OK") {{
      $("hero-price").textContent = `$${{fmtNum(spot.price_close, 2)}}`;
      const c1 = spot.price_1bar_pct >= 0 ? "pos" : "neg";
      const c6 = spot.price_6bar_pct >= 0 ? "pos" : "neg";
      $("hero-chg").innerHTML = `1-bar <span class="${{c1}}">${{fmtNum(spot.price_1bar_pct, 2, true)}}%</span> · 6-bar <span class="${{c6}}">${{fmtNum(spot.price_6bar_pct, 2, true)}}%</span>`;
    }} else {{
      $("hero-price").textContent = "MISSING";
      $("hero-chg").textContent = "Spot candle unavailable";
    }}

    const maxAgeHrs = activeTf === "4h" ? 5 : 26;
    const barCloseMs = spot.status === "OK" && spot.last_bar_close ? spot.last_bar_close.utc_ms : null;
    const ageHrs = barCloseMs ? (Date.now() - barCloseMs) / 3600000 : null;
    const staleEl = $("hero-stale");
    if (ageHrs !== null && ageHrs > maxAgeHrs) {{
      staleEl.style.display = "inline-flex";
      staleEl.textContent = `STALE (${{ageHrs.toFixed(1)}}h old)`;
    }} else {{
      staleEl.style.display = "none";
    }}

    $("hero-overrides").innerHTML = [
      ...cls.overrides.map((o) => `<div class="override-item"><strong>${{esc(o.title)}}:</strong> ${{esc(o.detail)}}</div>`),
      ...(cls.trap_flags || []).map((t) => {{
        const isHigh = t.severity === "HIGH";
        const st = isHigh
          ? "border-color:rgba(239,68,68,.5);background:rgba(239,68,68,.13);color:#fecaca;"
          : "border-color:rgba(245,158,11,.45);background:rgba(245,158,11,.12);color:#fde68a;";
        return `<div class="override-item" style="${{st}}"><strong>${{isHigh ? "🔴" : "🟡"}} ${{esc(t.title)}}:</strong> ${{esc(t.detail)}}</div>`;
      }}),
    ].join("");

    const barTxt = barCloseMs ? `${{spot.last_bar_close.utc}} | ${{spot.last_bar_close.sgt}}` : "MISSING";
    const runTxt = state.meta && state.meta.generated_at ? `${{state.meta.generated_at.utc}} | ${{state.meta.generated_at.sgt}}` : "MISSING";
    $("hero-fresh").innerHTML = `<span><strong>Closed ${{activeTf.toUpperCase()}} Bar:</strong> ${{esc(barTxt)}}</span><span><strong>Built:</strong> ${{esc(runTxt)}}</span><span><strong>Next Auto-Update:</strong> <span id="next-update-txt">—</span></span>`;
    updateNextAutoBar();

    // Bottom-Line Summary Card
    const bl = cls.bottom_line;
    const blCard = $("bottom-line-card");
    blCard.className = `bottom-line ${{bl.tone}}`;
    const blSt = $("bl-stance");
    blSt.textContent = bl.stance;
    blSt.className = `badge ${{bl.tone}}`;
    $("bl-grid").innerHTML = `
      <div class="bl-item"><strong>Why</strong>${{esc(bl.why)}}</div>
      <div class="bl-item"><strong>Tape Speed / Execution</strong>${{esc(bl.execution)}}</div>
      <div class="bl-item"><strong>What Changes This View</strong>${{esc(bl.watch_next)}}</div>
    `;

    // Render 5 dials
    const cards = [];

    // Dial 1
    if (spot.status === "OK") {{
      const cvdTone = spot.cvd_6bar_btc > 0 ? "bull" : spot.cvd_6bar_btc < 0 ? "bear" : "neutral";
      const cvdLine = spot.sparkline ? sparkSvg(spot.sparkline.map((x) => x.cum_delta_btc), spot.cvd_6bar_btc >= 0 ? "#22c55e" : "#ef4444") : "";
      const cbTxt = spot.coinbase_premium_fx_adj_pct !== null
        ? `CB Prem (FX-adj): ${{fmtNum(spot.coinbase_premium_fx_adj_pct,3,true)}}% · raw ${{fmtNum(spot.coinbase_premium_raw_pct,3,true)}}% (USDT/USD ${{fmtNum(spot.usdt_usd_fx,4)}})`
        : (spot.coinbase_premium_raw_pct !== null ? `CB Prem (raw, no FX): ${{fmtNum(spot.coinbase_premium_raw_pct,3,true)}}%` : "CB Prem: MISSING");
      cards.push(`<article class="dial">
        <div class="dial-head"><span class="dial-title">1 · Spot CVD (6-bar)</span><span class="badge ${{cvdTone}}">${{esc(cls.states.spot_cvd)}}</span></div>
        <div class="dial-val ${{spot.cvd_6bar_btc >= 0 ? "pos" : "neg"}}">${{fmtNum(spot.cvd_6bar_btc, 1, true)}} BTC</div>
        <div class="dial-sub">Δ share: <strong>${{fmtNum(spot.delta_share_6bar_pct, 2, true)}}%</strong> · Div: <code>${{esc(spot.divergence_6bar)}}</code><br>${{esc(cbTxt)}}</div>
        ${{cvdLine}}
        <div class="dial-meta"><span>${{esc(spot.source)}}</span><span>12-bar cum Δ</span></div>
      </article>`);
    }} else {{
      cards.push(`<article class="dial"><div class="dial-head"><span class="dial-title">1 · Spot CVD</span><span class="badge missing">DATA UNAVAILABLE</span></div><div class="dial-val">MISSING</div><div class="dial-sub">${{esc(spot.reason || "Unavailable")}}</div></article>`);
    }}

    // Dial 2
    if (oi.status === "OK") {{
      const oiTone = cls.states.coin_oi === "COLLAPSING" || cls.states.coin_oi === "FALLING" ? "info" : cls.states.coin_oi === "SURGING" ? "warn" : "neutral";
      const oiLine = oi.sparkline ? sparkSvg(oi.sparkline.map((x) => x.oi_btc), "#38bdf8") : "";
      const corsBadge = oi._from_snapshot_cors ? `<span class="badge warn">SNAPSHOT (CORS)</span>` : `<span class="badge ${{oiTone}}">${{esc(cls.states.coin_oi)}}</span>`;
      cards.push(`<article class="dial">
        <div class="dial-head"><span class="dial-title">2 · Coin-OI (BTC)</span>${{corsBadge}}</div>
        <div class="dial-val">${{fmtNum(oi.oi_btc, 0)}} BTC</div>
        <div class="dial-sub">1-bar: <strong>${{fmtNum(oi.oi_1bar_chg_pct, 2, true)}}%</strong> (${{fmtNum(oi.oi_1bar_chg_btc, 0, true)}} BTC)<br>6-bar: <strong>${{fmtNum(oi.oi_6bar_chg_pct, 2, true)}}%</strong> (${{fmtNum(oi.oi_6bar_chg_btc, 0, true)}} BTC)</div>
        ${{oiLine}}
        <div class="dial-meta"><span>${{esc(oi.source)}}</span><span>Never USD</span></div>
      </article>`);
    }} else {{
      cards.push(`<article class="dial"><div class="dial-head"><span class="dial-title">2 · Coin-OI (BTC)</span><span class="badge missing">DATA UNAVAILABLE</span></div><div class="dial-val">MISSING</div><div class="dial-sub">${{esc(oi.reason || "Unavailable")}}</div></article>`);
    }}

    // Dial 3
    if (fund.status === "OK") {{
      const fTone = cls.states.funding === "HIGH_POSITIVE" ? "warn" : cls.states.funding.includes("NEG") ? "info" : "neutral";
      const nextTxt = fund.predicted_next_pct_8h !== null ? `Next: ${{fmtNum(fund.predicted_next_pct_8h, 4, true)}}%` : "Next: —";
      cards.push(`<article class="dial">
        <div class="dial-head"><span class="dial-title">3 · Funding (8h)</span><span class="badge ${{fTone}}">${{esc(cls.states.funding)}}</span></div>
        <div class="dial-val">${{fmtNum(fund.latest_rate_pct_8h, 4, true)}}%</div>
        <div class="dial-sub">3-period avg: <strong>${{fmtNum(fund.avg3_rate_pct_8h, 4, true)}}%</strong> (${{fmtNum(fund.annualized_avg3_pct, 1, true)}}% ann.)<br>${{esc(nextTxt)}}</div>
        <div class="dial-meta"><span>${{esc(fund.source)}}</span><span>Settled perp</span></div>
      </article>`);
    }} else {{
      cards.push(`<article class="dial"><div class="dial-head"><span class="dial-title">3 · Funding (8h)</span><span class="badge missing">DATA UNAVAILABLE</span></div><div class="dial-val">MISSING</div><div class="dial-sub">${{esc(fund.reason || "Unavailable")}}</div></article>`);
    }}

    // Dial 4
    if (gex.status === "OK") {{
      const gTone = gex.regime === "POSITIVE_GEX" ? "bull" : "warn";
      const flipStr = gex.gamma_flip_strike !== null ? `$${{fmtNum(gex.gamma_flip_strike, 0)}} (${{fmtNum(gex.gamma_flip_dist_pct, 2, true)}}%)` : "None in ±45% grid";
      const topPos = (gex.top_positive_strikes && gex.top_positive_strikes[0]) ? `$${{fmtNum(gex.top_positive_strikes[0].strike,0)}}` : "—";
      const topNeg = (gex.top_negative_strikes && gex.top_negative_strikes[0]) ? `$${{fmtNum(gex.top_negative_strikes[0].strike,0)}}` : "—";
      cards.push(`<article class="dial">
        <div class="dial-head"><span class="dial-title">4 · Net GEX (Model Est.)</span><span class="badge ${{gTone}}">${{esc(gex.regime)}}</span></div>
        <div class="dial-val ${{gex.net_gex_usd_per_1pct >= 0 ? "pos" : "warn"}}">${{fmtUsdM(gex.net_gex_usd_per_1pct)}}</div>
        <div class="dial-sub">USD per 1% move · Flip: <strong>${{esc(flipStr)}}</strong><br>Top +Γ: ${{topPos}} · Top −Γ: ${{topNeg}} · OI: ${{fmtNum(gex.total_options_oi_btc,0)}} BTC</div>
        <div class="dial-meta"><span>${{esc(gex.source)}}</span><span>ESTIMATED_MODEL</span></div>
      </article>`);
    }} else {{
      cards.push(`<article class="dial"><div class="dial-head"><span class="dial-title">4 · Net GEX (Model Est.)</span><span class="badge missing">DATA UNAVAILABLE</span></div><div class="dial-val">MISSING</div><div class="dial-sub">${{esc(gex.reason || "Unavailable")}}</div></article>`);
    }}

    // Dial 5 (Interactive localStorage)
    const saved = getSavedLiq();
    const lStatusBadge = liq.status === "OK"
      ? `<span class="badge info">NEAREST: ${{esc(liq.nearest_side)}}</span>`
      : `<span class="badge missing">MISSING</span>`;
    const lDetail = liq.status === "OK"
      ? `Above: ${{liq.liq_above_usd !== null ? "$"+fmtNum(liq.liq_above_usd,0)+" ("+fmtNum(liq.above_dist_pct,2,true)+"%)" : "—"}} · Below: ${{liq.liq_below_usd !== null ? "$"+fmtNum(liq.liq_below_usd,0)+" ("+fmtNum(liq.below_dist_pct,2,true)+"%)" : "—"}}`
      : "No free API — enter clusters from your heatmap below (saved locally).";
    cards.push(`<article class="dial">
      <div class="dial-head"><span class="dial-title">5 · Nearest Liq Cluster</span>${{lStatusBadge}}</div>
      <div class="dial-sub">${{esc(lDetail)}}</div>
      <div class="liq-inputs">
        <label>LIQ ABOVE ($)<input type="number" step="1" id="liq-above" value="${{saved.above ?? (liq.liq_above_usd ?? "")}}" placeholder="e.g. 48500"></label>
        <label>LIQ BELOW ($)<input type="number" step="1" id="liq-below" value="${{saved.below ?? (liq.liq_below_usd ?? "")}}" placeholder="e.g. 45200"></label>
      </div>
      <div class="liq-actions">
        <button class="btn primary" id="btn-liq-apply">Apply</button>
        <button class="btn" id="btn-liq-clear">Clear</button>
      </div>
      <div class="dial-meta"><span>manual (localStorage)</span><span>Zero fabrication</span></div>
    </article>`);

    $("dials-grid").innerHTML = cards.join("");

    // Bind Dial 5 buttons
    $("btn-liq-apply").addEventListener("click", () => {{
      const a = $("liq-above").value.trim();
      const b = $("liq-below").value.trim();
      if (a) localStorage.setItem(LS_LIQ_ABOVE, a); else localStorage.removeItem(LS_LIQ_ABOVE);
      if (b) localStorage.setItem(LS_LIQ_BELOW, b); else localStorage.removeItem(LS_LIQ_BELOW);
      render();
    }});
    $("btn-liq-clear").addEventListener("click", () => {{
      localStorage.removeItem(LS_LIQ_ABOVE);
      localStorage.removeItem(LS_LIQ_BELOW);
      render();
    }});

    // Sanity check drawer
    $("sanity-list").innerHTML = cls.sanity_check.map((item) => {{
      const bt = item.status === "YES" || item.status === "PINNING" ? "bull"
        : item.status === "CAUTION" || item.status === "ACCEL" ? "warn"
        : item.status === "MISSING" ? "missing" : "neutral";
      return `<div class="q-row"><div class="q-head"><span>${{esc(item.q)}}</span><span class="badge ${{bt}}">${{esc(item.status)}}</span></div><div class="q-ans">${{esc(item.answer)}}</div></div>`;
    }}).join("");

    // Matrix drawer
    $("matrix-body").innerHTML = MATRIX_ROWS.map((r) => `
      <tr class="${{r.id === cls.regime_id ? "active-row" : ""}}">
        <td><strong>${{esc(r.name)}}</strong></td>
        <td>${{esc(r.price)}}</td>
        <td>${{esc(r.spot_cvd)}}</td>
        <td>${{esc(r.oi_funding)}}</td>
        <td>${{esc(r.gex_liq)}}</td>
        <td>${{esc(r.read)}}</td>
      </tr>
    `).join("");

    // Tap-to-copy summary
    const ovTxt = cls.overrides.length ? cls.overrides.map((o) => o.title).join("; ") : "None";
    const trapTxt = (cls.trap_flags && cls.trap_flags.length) ? cls.trap_flags.map((t) => t.title).join("; ") : "None";
    const copyTxt = [
      `BTC Order Flow Intelligence (OFI) · ${{getPackLabel()}} · ${{activeTf.toUpperCase()}} Five-Dial Check`,
      `Built: ${{runTxt}}`,
      `Bar Close: ${{barTxt}}`,
      `Source: ${{sourceMode}} | Confidence: ${{cls.confidence}}`,
      `Price: ${{spot.status === "OK" ? "$"+fmtNum(spot.price_close,2)+" (1b "+fmtNum(spot.price_1bar_pct,2,true)+"% | 6b "+fmtNum(spot.price_6bar_pct,2,true)+"%)" : "MISSING"}}`,
      `Regime: ${{cls.regime_name}}`,
      `Bottom Line: ${{bl.stance}} — ${{bl.why}}`,
      `Execution: ${{bl.execution}}`,
      `Watch Next: ${{bl.watch_next}}`,
      `Overrides: ${{ovTxt}}`,
      `Trap Flags: ${{trapTxt}}`,
      `1. Spot CVD (6b): ${{spot.status === "OK" ? fmtNum(spot.cvd_6bar_btc,1,true)+" BTC ("+fmtNum(spot.delta_share_6bar_pct,2,true)+"% share)" : "MISSING"}} | CB Prem FX-adj: ${{spot.coinbase_premium_fx_adj_pct !== null && spot.coinbase_premium_fx_adj_pct !== undefined ? fmtNum(spot.coinbase_premium_fx_adj_pct,3,true)+"%" : "MISSING"}}`,
      `2. Coin-OI (BTC): ${{oi.status === "OK" ? fmtNum(oi.oi_btc,0)+" BTC (1b "+fmtNum(oi.oi_1bar_chg_pct,2,true)+"% | 6b "+fmtNum(oi.oi_6bar_chg_pct,2,true)+"%)" : "MISSING"}}`,
      `3. Funding (8h): ${{fund.status === "OK" ? fmtNum(fund.latest_rate_pct_8h,4,true)+"% (3p avg "+fmtNum(fund.avg3_rate_pct_8h,4,true)+"%)" : "MISSING"}}`,
      `4. Net GEX (model est.): ${{gex.status === "OK" ? fmtUsdM(gex.net_gex_usd_per_1pct)+"/1% ("+gex.regime+")" : "MISSING"}}`,
      `5. Liq Cluster: ${{liq.status === "OK" ? "Above "+(liq.liq_above_usd ?? "—")+" | Below "+(liq.liq_below_usd ?? "—") : "MISSING"}}`,
    ].join("\\n");
    $("copy-box").textContent = copyTxt;
  }}

  // Pure JS Black-Scholes gamma matching ofi/math_gex.py
  function bsGamma(spot, strike, tYears, sigma) {{
    if (spot <= 0 || strike <= 0 || sigma <= 0 || tYears <= 0) return 0;
    const st = Math.sqrt(tYears), den = sigma * st;
    if (den <= 0) return 0;
    const d1 = (Math.log(spot / strike) + 0.5 * sigma * sigma * tYears) / den;
    return (Math.exp(-0.5 * d1 * d1) / Math.sqrt(2 * Math.PI)) / (spot * den);
  }}

  async function fetchJson(url) {{
    const r = await fetch(url, {{ cache: "no-store" }});
    if (!r.ok) throw new Error(`HTTP ${{r.status}}`);
    return r.json();
  }}

  async function liveRefresh() {{
    const btn = $("btn-refresh");
    const status = $("refresh-status");
    btn.disabled = true;
    status.textContent = "Refreshing live public feeds…";
    const nowMs = Date.now();
    const proxy = (localStorage.getItem(LS_PROXY) || "").trim();
    const notes = [];

    try {{
      // Shared Coinbase BTC-USD, USDT-USD & live Binance BTCUSDT ticker (for aligned CB Premium)
      let cbBtc = null, cbUsdt = null, bnLive = null;
      try {{
        const [a, b, c] = await Promise.all([
          fetchJson("https://api.coinbase.com/v2/prices/BTC-USD/spot"),
          fetchJson("https://api.coinbase.com/v2/prices/USDT-USD/spot"),
          fetchJson("https://data-api.binance.vision/api/v3/ticker/price?symbol=BTCUSDT"),
        ]);
        cbBtc = parseFloat(a.data.amount);
        cbUsdt = parseFloat(b.data.amount);
        bnLive = parseFloat(c.price);
      }} catch (_) {{ notes.push("Live CB/ticker partial"); }}

      // Shared Deribit Net GEX
      let freshGex = null;
      try {{
        const [idx, books, insts] = await Promise.all([
          fetchJson("https://www.deribit.com/api/v2/public/get_index_price?index_name=btc_usd"),
          fetchJson("https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=BTC&kind=option"),
          fetchJson("https://www.deribit.com/api/v2/public/get_instruments?currency=BTC&kind=option&expired=false"),
        ]);
        const S = parseFloat(idx.result.index_price);
        const imap = new Map();
        for (const it of insts.result) if (it.is_active !== false) imap.set(it.instrument_name, it);
        const contracts = [];
        const sMap = new Map();
        let netGex = 0, callGex = 0, putGex = 0, totalOi = 0;
        const msYr = 365.25 * 24 * 3600 * 1000;
        for (const b of books.result) {{
          const it = imap.get(b.instrument_name);
          if (!it || !b.open_interest || b.open_interest <= 0 || b.mark_iv === null || b.mark_iv === undefined) continue;
          const sigma = Number(b.mark_iv) / 100;
          const tY = Math.max(1 / (365.25 * 24 * 60), (it.expiration_timestamp - nowMs) / msYr);
          if (it.expiration_timestamp <= nowMs || sigma <= 0) continue;
          const sign = it.option_type === "call" ? 1 : -1;
          const cs = Number(it.contract_size || 1);
          const g = bsGamma(S, Number(it.strike), tY, sigma);
          const val = sign * g * Number(b.open_interest) * cs * S * S * 0.01;
          netGex += val; if (sign > 0) callGex += val; else putGex += val;
          totalOi += Number(b.open_interest);
          sMap.set(Number(it.strike), (sMap.get(Number(it.strike)) || 0) + val);
          contracts.push({{ strike: Number(it.strike), tY, sigma, oi: Number(b.open_interest), cs, sign }});
        }}
        // Flip scan
        const pts = 81, lo = S * 0.55, hi = S * 1.55, step = (hi - lo) / (pts - 1);
        const vals = [];
        for (let i = 0; i < pts; i++) {{
          const sp = lo + i * step;
          let sum = 0;
          for (const c of contracts) sum += c.sign * bsGamma(sp, c.strike, c.tY, c.sigma) * c.oi * c.cs * sp * sp * 0.01;
          vals.push([sp, sum]);
        }}
        const flips = [];
        for (let i = 0; i < vals.length - 1; i++) {{
          const [s0, v0] = vals[i], [s1, v1] = vals[i+1];
          if ((v0 < 0 && v1 > 0) || (v0 > 0 && v1 < 0)) flips.push(s0 + (-v0 / (v1 - v0)) * (s1 - s0));
        }}
        const flip = flips.length ? flips.reduce((a, b) => Math.abs(b - S) < Math.abs(a - S) ? b : a) : null;
        const near = Array.from(sMap.entries()).filter(([k]) => k >= 0.65 * S && k <= 1.35 * S);
        const topPos = near.filter(([,v]) => v > 0).sort((a,b) => b[1] - a[1]).slice(0,3).map(([k,v]) => ({{ strike: k, gex_usd_per_1pct: v }}));
        const topNeg = near.filter(([,v]) => v < 0).sort((a,b) => a[1] - b[1]).slice(0,3).map(([k,v]) => ({{ strike: k, gex_usd_per_1pct: v }}));
        freshGex = {{
          status: "OK", model_tag: "ESTIMATED_MODEL", source: "deribit.com/api/v2 (live)",
          index_price_usd: S, net_gex_usd_per_1pct: netGex, call_gex_usd_per_1pct: callGex, put_gex_usd_per_1pct: putGex,
          regime: netGex >= 0 ? "POSITIVE_GEX" : "NEGATIVE_GEX",
          gamma_flip_strike: flip, gamma_flip_dist_pct: flip ? (flip / S - 1) * 100 : null,
          total_options_oi_btc: totalOi, top_positive_strikes: topPos, top_negative_strikes: topNeg,
        }};
      }} catch (_) {{ notes.push("Deribit GEX kept snapshot"); }}

      // Shared OKX Funding (direct first, proxy fallback)
      let freshFund = null;
      try {{
        const target = "https://www.okx.com/api/v5/public/funding-rate-history?instId=BTC-USDT-SWAP&limit=9";
        const j = await fetchJson(proxy ? proxy + encodeURIComponent(target) : target);
        if (String(j.code) === "0" && j.data.length) {{
          const s = j.data.map((x) => [Number(x.fundingTime), Number(x.realizedRate || x.fundingRate)]).sort((a,b)=>a[0]-b[0]);
          const last3 = s.slice(-3).map((x) => x[1]);
          const avg3 = last3.reduce((a,b)=>a+b,0) / last3.length;
          freshFund = {{
            status: "OK", source: proxy ? "okx (proxy live)" : "okx (live)",
            last_settled_time: fmtDual(s[s.length-1][0]),
            latest_rate_pct_8h: s[s.length-1][1] * 100,
            avg3_rate_pct_8h: avg3 * 100,
            annualized_avg3_pct: avg3 * 100 * 3 * 365,
            predicted_next_pct_8h: null,
          }};
        }}
      }} catch (_) {{ notes.push("Funding kept snapshot (CORS)"); }}

      for (const tf of ["4h", "1d"]) {{
        const stepMs = tf === "4h" ? 4 * 3600 * 1000 : 24 * 3600 * 1000;
        const okxPeriod = tf === "4h" ? "4H" : "1Dutc";
        // Dial 1: Binance Vision
        try {{
          const raw = await fetchJson(`https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=${{tf}}&limit=20`);
          const bars = raw.filter((r) => Number(r[6]) < nowMs && Number(r[0]) + stepMs <= nowMs - 2000).map((r) => {{
            const vb = Number(r[5]), tbb = Number(r[9]), vu = Number(r[7]), tbu = Number(r[10]);
            return {{
              open_ms: Number(r[0]), end_ms: Number(r[0]) + stepMs,
              open: Number(r[1]), high: Number(r[2]), low: Number(r[3]), close: Number(r[4]),
              vol_btc: vb, delta_btc: 2 * tbb - vb, delta_usdt: 2 * tbu - vu,
            }};
          }});
          if (bars.length >= 7) {{
            const last = bars[bars.length-1], prev = bars[bars.length-2], w6 = bars.slice(-6), w12 = bars.slice(-12);
            const prev6 = bars.length >= 12 ? bars.slice(-12, -6) : [];
            const vol6 = w6.reduce((a,b)=>a+b.vol_btc,0), cvd6 = w6.reduce((a,b)=>a+b.delta_btc,0);
            const volPrev6 = prev6.length ? prev6.reduce((a,b)=>a+b.vol_btc,0) : null;
            const vol6ChgPct = (volPrev6 !== null && volPrev6 > 0) ? (vol6 / volPrev6 - 1) * 100 : null;
            const p1 = (last.close / prev.close - 1) * 100, p6 = (w6[w6.length-1].close / w6[0].open - 1) * 100;
            let cum = 0;
            const spark = w12.map((b) => {{ cum += b.delta_btc; return {{ end_ms: b.end_ms, cum_delta_btc: cum }}; }});
            const cbRef = (bnLive && bnLive > 0) ? bnLive : last.close;
            const cbRawPct = (cbBtc && cbRef > 0) ? (cbBtc / cbRef - 1) * 100 : null;
            const cbFxPct = (cbBtc && cbUsdt && cbRef > 0) ? ((cbBtc / cbUsdt) / cbRef - 1) * 100 : null;
            const div = (p6 > 0.3 && cvd6 < 0) ? "BEARISH_DIVERGENCE" : (p6 < -0.3 && cvd6 > 0) ? "BULLISH_DIVERGENCE" : (Math.abs(p6) <= 0.8 && cvd6 < -vol6 * 0.02) ? "SELLING_WITHOUT_DROP" : (Math.abs(p6) <= 0.8 && cvd6 > vol6 * 0.02) ? "BUYING_WITHOUT_LIFT" : "ALIGNED";
            state.timeframes[tf].dials.spot_cvd = {{
              status: "OK", source: "data-api.binance.vision (live)",
              last_bar_close: fmtDual(last.end_ms),
              price_close: last.close, price_1bar_pct: p1, price_6bar_pct: p6,
              vol_6bar_btc: vol6, vol_prev6_btc: volPrev6, vol_6bar_chg_pct: vol6ChgPct,
              cvd_6bar_btc: cvd6, delta_share_6bar_pct: vol6 > 0 ? (cvd6 / vol6) * 100 : null,
              divergence_6bar: div,
              coinbase_premium_raw_pct: cbRawPct,
              coinbase_premium_fx_adj_pct: cbFxPct,
              usdt_usd_fx: cbUsdt,
              sparkline: spark,
            }};
          }}
        }} catch (_) {{ notes.push(`${{tf.toUpperCase()}} Spot kept snapshot`); }}

        // Dial 2: OKX OI (requires proxy in most browsers)
        let oiUpdated = false;
        if (proxy) {{
          try {{
            const target = `https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history?instId=BTC-USDT-SWAP&period=${{okxPeriod}}&limit=20`;
            const j = await fetchJson(proxy + encodeURIComponent(target));
            if (String(j.code) === "0" && j.data.length >= 7) {{
              const rows = j.data.map((x) => [Number(x[0]), Number(x[2])]).filter(([t,v]) => v > 0 && t <= nowMs).sort((a,b)=>a[0]-b[0]);
              if (rows.length >= 7) {{
                const last = rows[rows.length-1], prev = rows[rows.length-2], b6 = rows[rows.length-7];
                state.timeframes[tf].dials.coin_oi = {{
                  status: "OK", source: `okx proxy (${{okxPeriod}})`,
                  oi_btc: last[1], oi_1bar_chg_pct: (last[1]/prev[1]-1)*100, oi_6bar_chg_pct: (last[1]/b6[1]-1)*100,
                  oi_1bar_chg_btc: last[1]-prev[1], oi_6bar_chg_btc: last[1]-b6[1],
                  sparkline: rows.slice(-12).map(([t,v]) => ({{ ts_ms: t, oi_btc: v }})),
                }};
                oiUpdated = true;
              }}
            }}
          }} catch (_) {{ notes.push(`${{tf.toUpperCase()}} OI proxy failed`); }}
        }}
        if (!oiUpdated && state.timeframes[tf].dials.coin_oi.status === "OK") {{
          state.timeframes[tf].dials.coin_oi._from_snapshot_cors = true;
        }}
        if (freshFund) state.timeframes[tf].dials.funding = freshFund;
        if (freshGex) state.timeframes[tf].dials.net_gex = freshGex;
      }}

      state.meta.generated_at = fmtDual(nowMs);
      sourceMode = "LIVE BROWSER (HYBRID)";
      status.textContent = notes.length ? `Updated (partial: ${{notes.join(", ")}})` : "Live refresh complete.";
    }} catch (err) {{
      status.textContent = `Refresh error: ${{err.message}} (snapshot retained)`;
    }} finally {{
      btn.disabled = false;
      render();
    }}
  }}

  // Events
  $("tf-4h").addEventListener("click", () => {{ activeTf = "4h"; localStorage.setItem(LS_TF, "4h"); render(); }});
  $("tf-1d").addEventListener("click", () => {{ activeTf = "1d"; localStorage.setItem(LS_TF, "1d"); render(); }});
  $("btn-refresh").addEventListener("click", liveRefresh);
  $("btn-copy-ai").addEventListener("click", async () => {{
    const btn = $("btn-copy-ai");
    const status = $("refresh-status");
    const txt = buildAiPacketText();
    const label = getPackLabel();
    try {{
      await navigator.clipboard.writeText(txt);
      btn.textContent = `✓ Copied ${{label}}`;
      status.textContent = `Copied ${{label}} (${{state.meta.generated_at.utc}} | ${{state.meta.generated_at.sgt}}) — paste into ChatGPT / AI for Q&A.`;
      setTimeout(() => (btn.textContent = "⧉ Copy Data (AI)"), 2200);
    }} catch (_) {{
      const ta = document.createElement("textarea");
      ta.value = txt;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try {{
        document.execCommand("copy");
        btn.textContent = `✓ Copied ${{label}}`;
        status.textContent = `Copied ${{label}} — paste into ChatGPT / AI for Q&A.`;
      }} catch (__) {{
        status.textContent = "Clipboard blocked — open Raw JSON link in Settings.";
      }}
      document.body.removeChild(ta);
      setTimeout(() => (btn.textContent = "⧉ Copy Data (AI)"), 2200);
    }}
  }});
  $("btn-copy").addEventListener("click", async () => {{
    try {{
      await navigator.clipboard.writeText($("copy-box").textContent);
      $("btn-copy").textContent = "Copied!";
      setTimeout(() => ($("btn-copy").textContent = "Copy Summary"), 1500);
    }} catch (_) {{
      $("btn-copy").textContent = "Select text manually";
      setTimeout(() => ($("btn-copy").textContent = "Copy Summary"), 2000);
    }}
  }});
  $("proxy-input").value = localStorage.getItem(LS_PROXY) || "";
  $("btn-save-proxy").addEventListener("click", () => {{
    const val = $("proxy-input").value.trim();
    if (val) localStorage.setItem(LS_PROXY, val); else localStorage.removeItem(LS_PROXY);
    $("refresh-status").textContent = val ? "CORS proxy prefix saved locally." : "CORS proxy cleared (direct + snapshot fallback).";
  }});

  render();
  setInterval(updateNextAutoBar, 30000);
}})();
</script>
</body>
</html>
"""
