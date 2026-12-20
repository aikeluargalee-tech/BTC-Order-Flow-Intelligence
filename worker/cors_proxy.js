/**
 * Minimal read-only CORS relay for BTC Order Flow Intelligence (OFI).
 * Whitelists ONLY public OKX v5 and Binance USD-M Futures GET endpoints.
 * Deploy to Cloudflare Workers and set ALLOWED_ORIGIN to your GitHub Pages origin.
 */
const ALLOWED_PREFIXES = [
  "https://www.okx.com/api/v5/",
  "https://fapi.binance.com/",
];

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    const allowedOrigin = env.ALLOWED_ORIGIN || "https://aikeluargalee-tech.github.io";
    const corsHeaders = {
      "Access-Control-Allow-Origin": origin === allowedOrigin ? origin : allowedOrigin,
      "Access-Control-Allow-Methods": "GET, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Vary": "Origin",
    };

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders });
    }
    if (request.method !== "GET") {
      return new Response("Method not allowed", { status: 405, headers: corsHeaders });
    }

    const reqUrl = new URL(request.url);
    const target = reqUrl.searchParams.get("url") || "";
    if (!ALLOWED_PREFIXES.some((prefix) => target.startsWith(prefix))) {
      return new Response("Target URL not whitelisted", { status: 403, headers: corsHeaders });
    }

    const upstream = await fetch(target, {
      method: "GET",
      headers: { "Accept": "application/json", "User-Agent": "OFI-CORS-Relay/1.0" },
    });
    const body = await upstream.text();
    return new Response(body, {
      status: upstream.status,
      headers: { ...corsHeaders, "Content-Type": "application/json", "Cache-Control": "no-store" },
    });
  },
};
