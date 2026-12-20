"""Strict UTC and SGT/MYT (UTC+8) timestamp helpers.

Never relies on OS local timezone. Only emits UTC and SGT/MYT (UTC+8).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

UTC = timezone.utc
SGT = timezone(timedelta(hours=8), name="SGT")


def now_utc() -> datetime:
    return datetime.now(tz=UTC)


def now_utc_ms() -> int:
    return int(now_utc().timestamp() * 1000)


def ms_to_utc(ms: int) -> datetime:
    return datetime.fromtimestamp(ms / 1000.0, tz=UTC)


def fmt_utc(ms: int | None) -> str:
    if ms is None:
        return "MISSING"
    return ms_to_utc(ms).strftime("%Y-%m-%d %H:%M UTC")


def fmt_sgt(ms: int | None, label: str = "SGT") -> str:
    if ms is None:
        return "MISSING"
    dt = ms_to_utc(ms).astimezone(SGT)
    return f"{dt.strftime('%Y-%m-%d %H:%M')} {label} (UTC+8)"


def fmt_iso_utc(ms: int | None) -> str | None:
    if ms is None:
        return None
    return ms_to_utc(ms).strftime("%Y-%m-%dT%H:%M:%SZ")


def fmt_dual(ms: int | None, local_label: str = "SGT") -> dict[str, str | int | None]:
    if ms is None:
        return {
            "utc_ms": None,
            "iso_utc": None,
            "utc": "MISSING",
            "sgt": "MISSING",
        }
    return {
        "utc_ms": int(ms),
        "iso_utc": fmt_iso_utc(ms),
        "utc": fmt_utc(ms),
        "sgt": fmt_sgt(ms, label=local_label),
    }


def fmt_short_utc_sgt(ms: int | None, local_label: str = "SGT") -> str:
    if ms is None:
        return "MISSING"
    u = ms_to_utc(ms)
    s = u.astimezone(SGT)
    return f"{u.strftime('%d %b %H:%M')} UTC / {s.strftime('%H:%M')} {local_label}"
