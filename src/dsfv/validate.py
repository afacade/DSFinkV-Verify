"""Stage A2 — field validation. Codes 107, 113–120, 123, 1100, 1113–1115, 1119–1122.

Each column gets a compiled checker: check(raw_text, line) -> converted value or None.
Converted values: str -> raw text (never stripped: ClientId must stay byte-exact),
int -> int, num -> int units of 10^-5, date/datetime/tsetime -> timeutil.TS, flag -> "0"/"1".
"""
from __future__ import annotations

import base64
import binascii
import re
from itertools import repeat

from .numbers import UNIT, truncate_to
from .timeutil import TSE_FORMAT_TEXT, TSE_RE, parse_date_or_datetime, parse_datetime

HEX_RE = re.compile(r"^[0-9A-Fa-f]+$")
B64_RE = re.compile(r"^[A-Za-z0-9+/]+={0,2}$")
# ASN.1 PrintableString characters, minus "/" (DSFinV-K 2.3: no "/" and no "_" in KASSE_SERIENNR)
PRINTABLE_RE = re.compile(r"^[A-Za-z0-9 '()+,\-.:=?]*$")


def is_base64(s: str) -> bool:
    if len(s) % 4 != 0 or not B64_RE.match(s):
        return False
    try:
        base64.b64decode(s, validate=True)
        return True
    except (binascii.Error, ValueError):
        return False


_MISS = object()
MEMO_PROBE = 4096          # cells seen before deciding whether a column's values repeat enough to cache
MEMO_LIMIT = 200_000       # max cached distinct values per column


class ColumnCheck:
    """Validates a whole column at once, checking each distinct clean value only once.

    A value whose check reported nothing (and had no side effect) maps to the same converted value
    wherever it occurs, so later occurrences are a dict lookup at C speed. Values that produce findings
    are checked at every occurrence, so every line gets its finding. Columns whose values hardly repeat
    (signatures, timestamps) switch the cache off after MEMO_PROBE cells. Cached values are immutable
    (str, int, TS — never mutated after parsing).
    """
    __slots__ = ("check", "cacheable", "findings", "clean", "seen", "new", "enabled")

    def __init__(self, check, findings, cacheable=None):
        self.check = check
        self.cacheable = cacheable
        self.findings = findings
        self.clean = {}
        self.seen = 0
        self.new = 0
        self.enabled = True

    def run(self, col, lines) -> list:
        check = self.check
        if not self.enabled:
            return list(map(check, col, lines))
        clean, f, cacheable = self.clean, self.findings, self.cacheable
        out = list(map(clean.get, col, repeat(_MISS)))
        i = -1
        while True:
            try:
                i = out.index(_MISS, i + 1)     # C-speed scan to the next value not seen before
            except ValueError:
                break
            s = col[i]
            v = clean.get(s, _MISS)
            if v is _MISS:
                self.new += 1
                n = f.adds
                v = check(s, lines[i])
                if f.adds == n and (cacheable is None or cacheable(v)) and len(clean) < MEMO_LIMIT:
                    clean[s] = v
            out[i] = v
        self.seen += len(col)
        if self.seen >= MEMO_PROBE and self.new * 4 > self.seen * 3:
            self.enabled = False      # mostly distinct values: caching only costs memory
            clean.clear()
        return out


def build_check(spec, file_label, ctx, parse_num):
    """(check(text, line) -> converted value, cacheable(value) -> bool or None) for one column."""
    return _make_checker(spec, file_label, ctx, parse_num)


def _ts_with_zone(v):
    return v is None or v.has_tz      # zone-less datetimes are counted for 1100 on every occurrence


def _make_checker(spec, file_label, ctx, parse_num):
    add = ctx.findings.add
    name = spec.name
    req = spec.req
    lenient = ctx.profile == "lenient"
    code_len = 1114 if lenient else 114
    code_dec = 1115 if lenient else 115
    code_tse = 1119 if lenient else 119
    mx = spec.max
    t = spec.type

    def empty(line):
        if req:
            add(113, name, file_label, line, file=file_label, line=line, field=name)
        return None

    def check_len(s, line):
        if mx is not None and len(s) > mx:
            add(code_len, name, mx, len(s), file_label, line, file=file_label, line=line, field=name)

    if t == "str":
        enum = spec.enum
        pattern = spec.pattern
        enc = spec.enc
        printable = spec.printable and ctx.version >= (2, 3)
        no_outer = spec.no_outer_spaces

        def check(s, line):
            if s is None:
                return None
            if not s.strip():
                return empty(line)
            check_len(s, line)
            if enum is not None and s not in enum:
                add(116, name, s, file_label, line, file=file_label, line=line, field=name)
            if pattern is not None and not pattern.match(s):
                add(120, name, spec.pattern_text, s, file_label, line, file=file_label, line=line, field=name)
            if no_outer and s != s.strip():
                add(120, name, "@no_outer_spaces", s, file_label, line,
                    file=file_label, line=line, field=name)
            if enc == "base64":
                if not is_base64(s):
                    add(117, name, s[:80], file_label, line, file=file_label, line=line, field=name)
                    return None
            elif enc == "hex":
                if not (HEX_RE.match(s) and len(s) % 2 == 0):
                    if is_base64(s):
                        hx = base64.b64decode(s).hex()
                        add(1120, name, s, hx, file_label, line, file=file_label, line=line, field=name)
                        return hx
                    add(120, name, "[0-9a-fA-F]+", s, file_label, line, file=file_label, line=line, field=name)
                    return None
            if printable and not PRINTABLE_RE.match(s):
                add(1122, name, s, file_label, line, file=file_label, line=line, field=name)
            return s
        return check, None

    if t in ("num", "int"):
        dec = 0 if t == "int" else spec.dec
        as_int = t == "int"

        def check(s, line):
            if s is None:
                return None
            if not s.strip():
                return empty(line)
            p = parse_num(s)
            if p is None:
                add(123, name, s, file_label, line, file=file_label, line=line, field=name)
                return None
            units = p.units
            if dec is not None and p.ndec > dec:
                if p.frac[dec:].strip("0") == "":
                    add(1113, name, dec, p.ndec, file_label, line, file=file_label, line=line, field=name)
                else:
                    add(code_dec, name, dec, p.ndec, file_label, line, file=file_label, line=line, field=name)
                    units = truncate_to(units, dec)
            if as_int:
                q = abs(units) // UNIT
                return q if units >= 0 else -q
            return units
        return check, None

    if t in ("date", "datetime"):
        parser = parse_date_or_datetime if t == "date" else parse_datetime
        tz_key = (file_label, name)

        def check(s, line):
            if s is None:
                return None
            if not s.strip():
                return empty(line)
            ts = parser(s.strip())
            if ts is None:
                add(118, name, s, file_label, line, file=file_label, line=line, field=name)
                return None
            check_len(s, line)
            if t == "datetime" and not ts.has_tz:
                rec = ctx.tz_missing.get(tz_key)
                if rec is None:
                    ctx.tz_missing[tz_key] = [1, s, line]
                else:
                    rec[0] += 1
            return ts
        return check, (_ts_with_zone if t == "datetime" else None)

    if t == "tsetime":
        def check(s, line):
            if s is None:
                return None
            if not s.strip():
                return empty(line)
            ts = parse_datetime(s.strip())
            if ts is None:
                add(118, name, s, file_label, line, file=file_label, line=line, field=name)
                return None
            check_len(s, line)
            if not TSE_RE.match(s):
                add(code_tse, name, TSE_FORMAT_TEXT, s, file_label, line, file=file_label, line=line, field=name)
            return ts
        return check, None

    if t == "flag":
        def check(s, line):
            if s is None:
                return None
            if not s.strip():
                return empty(line)
            if s not in ("0", "1"):
                add(116, name, s, file_label, line, file=file_label, line=line, field=name)
                return None
            return s
        return check, None

    raise ValueError(f"unknown field type {t} for {name}")


def make_row_rules(file_spec, col_index, file_label, ctx):
    """Row-level rules (one_of_required, conditional) -> list of callables(row, line)."""
    add = ctx.findings.add
    rules = []

    def val(row, col):
        i = col_index.get(col)
        if i is None or i >= len(row):
            return None
        return row[i]

    def filled(row, col):
        v = val(row, col)
        return v is not None and v.strip() != ""

    for group in file_spec.one_of_required:
        present = [c for c in group if c in col_index]
        if not present:
            continue
        label = "/".join(group)

        def rule(row, line, present=present, label=label):
            if not any(filled(row, c) for c in present):
                add(113, label, file_label, line, file=file_label, line=line, field=label)
        rules.append(rule)

    for cond in file_spec.conditional:
        target = cond["field"]
        if target not in col_index:
            continue
        if "required_if" in cond:
            (other, values), = cond["required_if"].items()
            values = set(values)

            def rule(row, line, target=target, other=other, values=values):
                if val(row, other) in values and not filled(row, target):
                    add(113, target, file_label, line, file=file_label, line=line, field=target)
            rules.append(rule)
        if "forbidden_unless" in cond:
            (other, values), = cond["forbidden_unless"].items()
            values = set(values)

            def rule(row, line, target=target, other=other, values=values):
                ov = val(row, other)
                if ov is not None and ov.strip() and ov not in values and filled(row, target):
                    add(107, target, file_label, line, file=file_label, line=line, field=target)
            rules.append(rule)
        if "required_unless_filled" in cond:
            other = cond["required_unless_filled"]

            def rule(row, line, target=target, other=other):
                if not filled(row, other) and not filled(row, target):
                    add(113, target, file_label, line, file=file_label, line=line, field=target)
            rules.append(rule)
        # required_if_foreign_currency needs the closing's base currency: checked in A4.
    return rules
