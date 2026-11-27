"""Stage A1 — CSV reading. Codes 101, 111, 121, 124 (110/1101 are raised by the loader)."""
from __future__ import annotations

import csv
import io
from collections import namedtuple
from itertools import repeat

_tuple_new = tuple.__new__

from .indexxml import show
from .numbers import number_parser
from .validate import ColumnCheck, build_check, make_row_rules

csv.field_size_limit(64 * 1024 * 1024)
CHUNK_ROWS = 50_000          # rows validated per batch (bounds memory on very large files)

_record_types: dict = {}

# Linking keys are kept as exact text (validated, but never replaced by a converted value),
# so a malformed Z_ERSTELLUNG still links rows that carry the same text.
RAW_KEYS = frozenset({"Z_KASSE_ID", "Z_ERSTELLUNG", "Z_NR", "BON_ID", "POS_ZEILE"})


def _raw_key(chk, numeric: bool, cacheable):
    """Validate a key column with its checker but keep the stripped text as the value.

    Returns (check, cacheable): the result may be cached only if the inner value could be
    (a zone-less Z_ERSTELLUNG must still be counted for 1100 at every occurrence).
    """
    last = [True]

    def wrapped(s, line):
        v = chk(s, line)
        last[0] = cacheable is None or cacheable(v)
        if s is None:
            return None
        t = s.strip()
        if not t:
            return None
        if numeric and t.isdigit():
            return str(int(t))
        return t
    return wrapped, (lambda _v: last[0])


def record_type(file_name: str, fields: tuple):
    key = (file_name, fields)
    rt = _record_types.get(key)
    if rt is None:
        rt = namedtuple("R_" + file_name.replace(".csv", ""), fields + ("lineno",))
        _record_types[key] = rt
    return rt


def sniff_record_delimiter(text: str, quote: str) -> str | None:
    """First line break outside quotes: '\\r\\n', '\\r' or '\\n'."""
    inq = False
    n = min(len(text), 1 << 20)
    for i in range(n):
        ch = text[i]
        if ch == quote:
            inq = not inq
        elif not inq and (ch == "\r" or ch == "\n"):
            if ch == "\r":
                return "\r\n" if text[i + 1:i + 2] == "\n" else "\r"
            return "\n"
    return None


def describe_header_diff(expected: list, found: list) -> str:
    """Language-neutral description (a term token, see i18n)."""
    missing = ", ".join(c for c in expected if c not in found)
    extra = ", ".join(c for c in found if c not in expected)
    if missing and extra:
        return f"@hdr_missing_extra|{missing}|{extra}"
    if missing:
        return f"@hdr_missing|{missing}"
    if extra:
        return f"@hdr_extra|{extra}"
    return "@hdr_order"


def _all_len(rows, n) -> bool:
    """True if every row has exactly n values (checked at C speed)."""
    lens = list(map(len, rows))
    return lens.count(n) == len(lens)


def _slow_records(text, fmt, bad):
    """Chunks of (rows, first physical line of each row); records may span lines. Bad records → bad."""
    reader = csv.reader(io.StringIO(text, newline=""), **fmt)
    prev = 0
    rows, lines = [], []
    while True:
        try:
            row = next(reader)
        except StopIteration:
            break
        except csv.Error as e:
            bad.append((prev + 1, str(e)))
            prev = reader.line_num
            continue
        rows.append(row)
        lines.append(prev + 1)
        prev = reader.line_num
        if len(rows) >= CHUNK_ROWS:
            yield rows, lines
            rows, lines = [], []
    if rows:
        yield rows, lines


def _fast_records(phys, fmt, bad):
    """Chunks of (rows, line numbers) when every physical line is exactly one record."""
    for a in range(0, len(phys), CHUNK_ROWS):
        part = phys[a:a + CHUNK_ROWS]
        try:
            rows = list(csv.reader(part, **fmt))
            yield rows, range(a + 1, a + 1 + len(rows))
        except csv.Error:
            # find the bad lines one by one; every other line of this chunk is kept
            rows, lines = [], []
            for k, text_line in enumerate(part):
                try:
                    rows.extend(csv.reader([text_line], **fmt))
                    lines.append(a + k + 1)
                except csv.Error as e:
                    bad.append((a + k + 1, str(e)))
            yield rows, lines


class _Records:
    """A chunk stream from which the header row is taken first; the rest is iterated in chunks."""

    def __init__(self, gen):
        self.gen = gen
        self.rest = None

    def take_header(self):
        """The first non-empty record (values stripped), or None if there is none."""
        for rows, lines in self.gen:
            for k, row in enumerate(rows):
                if row and any(c.strip() for c in row):
                    self.rest = (rows[k + 1:], lines[k + 1:])
                    return [c.strip() for c in row]
        return None

    def __iter__(self):
        if self.rest is not None and len(self.rest[0]):
            yield self.rest
        yield from self.gen


def read_table(data: bytes, file_label: str, file_spec, td, from_index: bool, ctx, keep=None):
    """Parse one CSV, validate every value, return (records, present_columns).

    keep: tuple of column names to keep in the records (None = all spec columns present).
    """
    add = ctx.findings.add
    # --- decode
    enc = "utf-8-sig" if td.encoding == "utf-8" else td.encoding
    try:
        text = data.decode(enc)
    except UnicodeDecodeError as e:
        add(101, file_label, "UTF-8", f"@bad_bytes|{e.start}", file=file_label)
        text = data.decode("cp1252", errors="replace")
    if not text.strip():
        return [], set()
    # --- record delimiter (AV 101: declared in index.xml vs used in the file)
    found = sniff_record_delimiter(text, td.quote)
    if found is not None and found != td.rec:
        add(101, file_label, show(td.rec), show(found), file=file_label)
    fmt = dict(delimiter=td.col, quotechar=td.quote, doublequote=True, strict=True)
    bad = []
    # Fast path when no record spans two physical lines (every line has an even number of quote
    # characters): each line is one record, so line numbers are exact and the C reader parses
    # whole chunks at once. Otherwise records are read one by one with the reader's line count.
    phys = io.StringIO(text, newline="").readlines()
    fast = not any(c & 1 for c in map(str.count, phys, repeat(td.quote)))
    stream = _Records(_fast_records(phys, fmt, bad) if fast else _slow_records(text, fmt, bad))
    # --- header: first non-empty record
    header = stream.take_header()
    if header is None:
        return [], set()
    # every line ends with the column delimiter → one extra, unnamed, empty column: a minor format
    # deviation (9510), not a header mismatch; the column is ignored
    trailing = 0
    while header and header[-1] == "" and len(header) > 1:
        header.pop()
        trailing += 1
    if trailing:
        add(9510, file_label, file=file_label)
    if from_index and td.columns and header != td.columns:
        add(121, file_label, describe_header_diff(td.columns, header), file=file_label)
    # map header names to spec columns (aliases + case-insensitive recovery)
    aliases = ctx.schema.aliases
    col_index = {}
    upper_spec = {c.upper(): c for c in file_spec.fields}
    for i, h in enumerate(header):
        canon = aliases.get(h, h)
        if file_spec.get(canon) is None:
            canon = upper_spec.get(canon.upper(), canon)
            canon = aliases.get(canon, canon)
        if file_spec.get(canon) is not None and canon not in col_index:
            col_index[canon] = i
    present = set(col_index)
    keep_fields = tuple(c for c in (keep if keep is not None else file_spec.fields) if c in col_index)
    if file_spec.name == "tse.csv":   # certificate parts III, IV, ... are dynamic
        keep_fields = tuple(dict.fromkeys(keep_fields + tuple(c for c in col_index if c.startswith("TSE_ZERTIFIKAT_"))))
    RT = record_type(file_spec.name, keep_fields)
    parse_num = number_parser(td.dec, td.grp)
    keep_pos = {c: k for k, c in enumerate(keep_fields)}
    checkers = []
    for col, i in col_index.items():
        spec = file_spec.get(col)
        chk, cacheable = build_check(spec, file_label, ctx, parse_num)
        if col in RAW_KEYS:
            chk, cacheable = _raw_key(chk, col == "Z_NR", cacheable)
        checkers.append((i, ColumnCheck(chk, ctx.findings, cacheable), keep_pos.get(col)))
    row_rules = make_row_rules(file_spec, col_index, file_label, ctx)
    ncols = len(header)
    spec_cols_by_pos = {i: c for c, i in col_index.items()}
    nkeep = len(keep_fields)
    records = []
    extra = 0
    rows, lines = [], []

    def flush():
        """Validate the buffered rows column by column and turn them into records."""
        if not rows:
            return
        cols = list(zip(*rows))
        out = [None] * nkeep
        for i, cc, kp in checkers:
            conv = cc.run(cols[i], lines)
            if kp is not None:
                out[kp] = conv
        if row_rules:
            for row, line in zip(rows, lines):
                for rule in row_rules:
                    rule(row, line)
        records.extend(map(_tuple_new, repeat(RT), zip(*out, lines)))   # = RT._make without per-row Python
        rows.clear()
        lines.clear()

    pad = [None] * ncols
    full = ncols + trailing          # length of a row whose line ends with the column delimiter
    for chunk_rows, chunk_lines in stream:
        if _all_len(chunk_rows, ncols) or (trailing and _all_len(chunk_rows, full)
                                           and not any(any(r[ncols:]) for r in chunk_rows)):
            rows.extend(chunk_rows)          # extra empty trailing values are never read (columns < ncols)
            lines.extend(chunk_lines)
        else:
            for row, line in zip(chunk_rows, chunk_lines):
                n = len(row)
                if n == 0 or (n == 1 and not row[0].strip()):
                    continue
                if ncols < n <= full and not any(row[ncols:]):
                    row = row[:ncols]        # the trailing delimiter's empty value
                    n = ncols
                if n < ncols:
                    for j in range(n, ncols):
                        col = spec_cols_by_pos.get(j)
                        if col is not None:
                            add(124, col, file_label, line, file=file_label, line=line, field=col)
                    row = row + pad[n:]
                elif n > ncols:
                    extra += 1
                    if len(bad) < 5:
                        bad.append((line, f"@n_values|{n}|{ncols}"))
                    row = row[:ncols]
                rows.append(row)
                lines.append(line)
        if len(rows) >= CHUNK_ROWS:
            flush()
    flush()
    nbad = len([b for b in bad if not b[1].startswith("@n_values|")]) + extra
    if nbad:
        ex = bad[0]
        add(111, file_label, nbad, ex[0], ex[1], file=file_label, count=1)
    return records, present
