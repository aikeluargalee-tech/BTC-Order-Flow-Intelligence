"""Minimal stdlib HTTP JSON client with bounded retries and explicit errors."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any


USER_AGENT = "BTC-Order-Flow-Intelligence/1.0 (+read-only)"


class FetchError(RuntimeError):
    """Raised when an external public API cannot be fetched or parsed cleanly."""


def fetch_json(
    url: str,
    *,
    timeout: float = 15.0,
    retries: int = 2,
    backoff_sec: float = 1.0,
) -> Any:
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw)
        except urllib.error.HTTPError as exc:
            snippet = ""
            try:
                snippet = exc.read().decode("utf-8", errors="replace")[:160].strip()
            except Exception:
                pass
            last_err = FetchError(f"HTTP {exc.code} from {url}: {snippet}")
            # Do not hammer 4xx geo-block / client errors
            if 400 <= exc.code < 500 and exc.code != 429:
                raise last_err from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            last_err = FetchError(f"{type(exc).__name__} from {url}: {exc}")

        if attempt < retries:
            time.sleep(backoff_sec * (2 ** attempt))

    raise last_err or FetchError(f"Failed fetching {url}")
