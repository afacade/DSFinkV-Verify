"""Timestamp parsing for DSFinV-K fields (ISO 8601 / RFC 3339 forms)."""
from __future__ import annotations

import re
import sys
from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    LOCAL_TZ = ZoneInfo("Europe/Berlin")
except Exception:  # pragma: no cover - zoneinfo data missing (Windows without tzdata)
    LOCAL_TZ = None

UTC = timezone.utc

DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
DT_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,9}))?(Z|z|[+-]\d{2}:\d{2})?$"
)
# The fixed TSE log-time format of transactions_tse.csv (DSFinV-K): YYYY-MM-DDThh:mm:ss.fffZ
TSE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")
TSE_FORMAT_TEXT = "YYYY-MM-DDThh:mm:ss.fffZ"


class TS:
    """A parsed timestamp. `dt` is timezone-aware when `has_tz`, else naive (local)."""
    __slots__ = ("raw", "dt", "has_tz", "frac_digits")

    def __init__(self, raw: str, dt: datetime, has_tz: bool, frac_digits: int):
        self.raw = raw
        self.dt = dt
        self.has_tz = has_tz
        self.frac_digits = frac_digits

    def utc(self, assume_tz=None) -> datetime:
        """UTC instant. Zone-less values are read in `assume_tz` (default Europe/Berlin)."""
        if self.has_tz:
            return self.dt.astimezone(UTC)
        tz = assume_tz if assume_tz is not None else (LOCAL_TZ or UTC)
        return self.dt.replace(tzinfo=tz).astimezone(UTC)

    def as_if_utc(self) -> datetime:
        """The wall-clock value interpreted as UTC (used when a zone-less value is meant as UTC)."""
        if self.has_tz:
            return self.dt.astimezone(UTC)
        return self.dt.replace(tzinfo=UTC)


_FROMISO = sys.version_info >= (3, 11)     # fromisoformat accepts 'Z' and any fraction length from 3.11


def parse_datetime(text: str) -> TS | None:
    m = DT_RE.match(text)
    if not m:
        return None
    y, mo, d, h, mi, s, frac, tz = m.groups()
    if _FROMISO and tz != "z":
        # the regex fixed the shape; fromisoformat (C) does the calendar checks
        if tz is not None and tz != "Z" and (int(tz[1:3]) > 23 or int(tz[4:6]) > 59):
            return None
        try:
            return TS(text, datetime.fromisoformat(text), tz is not None, len(frac or ""))
        except ValueError:
            return None
    us = int((frac or "").ljust(6, "0")[:6]) if frac else 0
    try:
        dt = datetime(int(y), int(mo), int(d), int(h), int(mi), int(s), us)
    except ValueError:
        return None
    has_tz = tz is not None
    if has_tz:
        if tz in ("Z", "z"):
            off = timedelta(0)
        else:
            sign = 1 if tz[0] == "+" else -1
            hh, mm = int(tz[1:3]), int(tz[4:6])
            if hh > 23 or mm > 59:
                return None
            off = sign * timedelta(hours=hh, minutes=mm)
        dt = dt.replace(tzinfo=timezone(off))
    return TS(text, dt, has_tz, len(frac or ""))


def parse_date_or_datetime(text: str) -> TS | None:
    m = DATE_RE.match(text)
    if m:
        try:
            d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
        return TS(text, datetime(d.year, d.month, d.day), False, 0)
    return parse_datetime(text)
