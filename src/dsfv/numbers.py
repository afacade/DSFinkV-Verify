"""Exact fixed-point numbers. Every amount is an int in units of 10^-5 (SCALE=5).

DSFinV-K amounts have at most 5 decimals, quantities 3, so one scale covers all fields.
Never use float for money.
"""
from __future__ import annotations

import re

SCALE = 5
UNIT = 10 ** SCALE


class ParsedNumber:
    __slots__ = ("units", "ndec", "frac")

    def __init__(self, units: int, ndec: int, frac: str):
        self.units = units      # value * 10^5, digits beyond 5 decimals truncated
        self.ndec = ndec        # number of decimal digits written in the file
        self.frac = frac        # the decimal digits as written


_parser_cache: dict = {}


def number_parser(dec_sym: str = ".", grp_sym: str | None = ","):
    """Return parse(text) -> ParsedNumber | None for the given symbols.

    Accepted: optional sign, digits (optionally grouped in threes with grp_sym),
    optional decimal part. Rejected: exponent, empty parts, stray characters.
    """
    key = (dec_sym, grp_sym)
    if key in _parser_cache:
        return _parser_cache[key]
    d = re.escape(dec_sym)
    if grp_sym and grp_sym != dec_sym:
        g = re.escape(grp_sym)
        rx = re.compile(rf"^([+-]?)(\d+|\d{{1,3}}(?:{g}\d{{3}})+)(?:{d}(\d+))?$")
    else:
        rx = re.compile(rf"^([+-]?)(\d+)(?:{d}(\d+))?$")
    strip_grp = grp_sym if grp_sym and grp_sym != dec_sym else None

    def parse(text: str) -> ParsedNumber | None:
        m = rx.match(text.strip())
        if not m:
            return None
        sign, ip, fp = m.groups()
        if strip_grp:
            ip = ip.replace(strip_grp, "")
        fp = fp or ""
        units = int(ip) * UNIT + int((fp + "00000")[:SCALE])
        if sign == "-":
            units = -units
        return ParsedNumber(units, len(fp), fp)

    _parser_cache[key] = parse
    return parse


def truncate_to(units: int, places: int) -> int:
    """Truncate (toward zero) to `places` decimals, result still at SCALE."""
    if places >= SCALE:
        return units
    step = 10 ** (SCALE - places)
    q = abs(units) // step * step
    return q if units >= 0 else -q


def div_round_half_away(n: int, d: int) -> int:
    """n / d rounded half away from zero (kaufmännisch). d > 0."""
    q, r = divmod(abs(n), d)
    if 2 * r >= d:
        q += 1
    return q if n >= 0 else -q


def round_units(units: int, places: int) -> int:
    """Round half away from zero to `places` decimals; result at SCALE."""
    if places >= SCALE:
        return units
    step = 10 ** (SCALE - places)
    return div_round_half_away(units, step) * step


def fmt(units: int, places: int = 2) -> str:
    """Format with exactly `places` decimals, '.' separator, '-' for negatives, never '-0.00'."""
    step = 10 ** (SCALE - places)
    v = div_round_half_away(units, step)
    sign = "-" if v < 0 else ""
    v = abs(v)
    if places == 0:
        return f"{sign}{v}"
    p = 10 ** places
    return f"{sign}{v // p}.{v % p:0{places}d}"


def fmt_min(units: int, max_places: int = 3) -> str:
    """Truncate to max_places decimals, then print with the minimal number of decimals."""
    t = truncate_to(units, max_places)
    s = fmt(t, max_places)
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    if s in ("-0", ""):
        s = "0"
    return s


def mul_div_round2(a: int, b: int, c: int) -> int:
    """(a * b / c) for three SCALE values, rounded half away to 2 decimals; result at SCALE.

    a, b, c are units of 10^-5. Real value = a*b/(c*10^5). In cents: a*b*100/(c*10^5).
    """
    if c == 0:
        raise ZeroDivisionError
    num = a * b * 100
    den = c * UNIT
    if den < 0:
        num, den = -num, -den
    cents = div_round_half_away(num, den)
    return cents * 10 ** (SCALE - 2)


def mul_div_exact_str(a: int, b: int, c: int, places: int = 5) -> str:
    """a*b/c as a decimal string with `places` decimals (rounded), for messages."""
    num = a * b * 10 ** places
    den = c * UNIT
    if den < 0:
        num, den = -num, -den
    v = div_round_half_away(num, den)
    sign = "-" if v < 0 else ""
    v = abs(v)
    p = 10 ** places
    return f"{sign}{v // p}.{v % p:0{places}d}"
