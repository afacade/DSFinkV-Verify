"""Adds to every finding what the auditor needs to act on it:

- found / expected: the value in the export and what it should be (language-neutral; may be term tokens),
- when: the receipt's date-time (BON_ENDE as exported, else BON_START, else the TSE end time),
- the line number of the businesscases row for 518.

Findings that already carry found / expected (set where they are raised) are left as they are.
"""
from __future__ import annotations

_FIELD_CODES = {113, 114, 1114, 115, 1115, 1113, 116, 117, 118, 119, 1119, 120, 123, 1100, 1120, 1122, 107, 109}


def _expected_for_field(code, p):
    return {
        113: "@exp_not_empty", 107: "@exp_empty", 109: "@exp_unique", 116: "@exp_enum",
        117: "@exp_key_format", 118: "@exp_iso_date", 123: "@exp_number", 1100: "@exp_iso_date",
        114: f"@exp_max_len|{p[1]}" if len(p) > 1 else None, 1114: f"@exp_max_len|{p[1]}" if len(p) > 1 else None,
        115: f"@exp_decimals|{p[1]}" if len(p) > 1 else None, 1115: f"@exp_decimals|{p[1]}" if len(p) > 1 else None,
        1113: f"@exp_decimals|{p[1]}" if len(p) > 1 else None,
        119: p[1] if len(p) > 1 else None, 1119: p[1] if len(p) > 1 else None, 120: p[1] if len(p) > 1 else None,
    }.get(code)


def _found_for_field(code, p):
    if code in (114, 1114, 115, 1115, 1113):
        return p[2] if len(p) > 2 else None          # actual length / decimals
    if code in (119, 1119, 120):
        return p[2] if len(p) > 2 else None
    if code in (113, 107):
        return None
    return p[1] if len(p) > 1 else None


def _receipt_time(tx):
    r = tx.rec
    for ts in (getattr(r, "BON_ENDE", None), getattr(r, "BON_START", None)):
        if ts is not None:
            return ts.raw
    for t in tx.tse:
        te = getattr(t, "TSE_TA_ENDE", None)
        if te is not None:
            return te.raw
    return None


<<<<<<< Updated upstream
def _row_index(findings, tables):
    """(table, line) -> record, for the rows that findings point at by file and line only.

    Field checks run while a file is read, before receipts and closings exist, so they know the file and
    line but not the closing or receipt. A line is used only if it is unique in its table (an input with
    several files for one table could otherwise attach a row to the wrong receipt).
    """
    wanted = {}
    for f in findings.items:
        if f.file and isinstance(f.line, int) and (f.closing is None or f.bon_id is None):
            name = f.file.replace("\\", "/").rsplit("/", 1)[-1].lower()
            if name in (tables or {}):
                wanted.setdefault(name, set()).add(f.line)
    index = {}
    for name, lines in wanted.items():
        seen = {}
        for rec in tables[name]:
            ln = getattr(rec, "lineno", None)
            if ln in lines:
                seen[ln] = None if ln in seen else rec
        for ln, rec in seen.items():
            if rec is not None:
                index[(name, ln)] = rec
    return index


def _text(v):
    if v is None:
        return None
    raw = getattr(v, "raw", v)
    s = str(raw).strip()
    return s or None


def _locate(f, index, by_key):
    """Fill closing, BON_ID and POS_ZEILE of a finding from the row it points at."""
    name = f.file.replace("\\", "/").rsplit("/", 1)[-1].lower()
    rec = index.get((name, f.line))
    if rec is None:
        return
    if f.closing is None:
        key = tuple(_text(getattr(rec, k, None)) for k in ("Z_KASSE_ID", "Z_ERSTELLUNG", "Z_NR"))
        if all(key):
            # use the closing's own key when it exists, so the closing date can be looked up
            f.closing = next((c.key for c in by_key.values()
                              if tuple(_text(x) for x in c.key) == key), key)
    if f.bon_id is None:
        f.bon_id = _text(getattr(rec, "BON_ID", None))
    if f.pos is None:
        f.pos = _text(getattr(rec, "POS_ZEILE", None))


def enrich(findings, closings, tables) -> None:
    by_key = {c.key: c for c in closings}
    index = _row_index(findings, tables)
=======
def _locate_rows(findings, tables, by_key, file_rows) -> None:
    """Field checks (113-123, ...) run while the CSV is read, before rows belong to a closing, so they
    carry only file + line. Look the row up again and add its closing (Z_NR, closing date), BON_ID and
    POS_ZEILE, so the report row says exactly which closing / receipt / line to fix."""
    want = {}
    for f in findings.items:
        if f.file and f.line is not None and (f.closing is None or f.bon_id is None or f.pos is None):
            want.setdefault(f.file, {}).setdefault(f.line, []).append(f)
    for fname, by_line in want.items():
        part = file_rows.get(fname)
        if part is not None:
            rows = tables.get(part[0], [])[part[1]:part[2]]
        else:
            rows = tables.get(fname) or ()
        for r in rows:
            fs = by_line.get(r.lineno)
            if not fs:
                continue
            k = (getattr(r, "Z_KASSE_ID", None), getattr(r, "Z_ERSTELLUNG", None), getattr(r, "Z_NR", None))
            if None in k:
                continue          # incomplete key: 112 already names the empty field
            bon, pos = getattr(r, "BON_ID", None), getattr(r, "POS_ZEILE", None)
            for f in fs:
                if f.closing is None and k in by_key:   # only a real closing: Z_NR and date are then exact
                    f.closing = k
                if f.bon_id is None and bon is not None:
                    f.bon_id = bon
                if f.pos is None and pos is not None:
                    f.pos = pos


def enrich(findings, closings, tables, file_rows=None) -> None:
    by_key = {c.key: c for c in closings}
    _locate_rows(findings, tables, by_key, file_rows or {})
>>>>>>> Stashed changes

    for f in findings.items:
        code, p = f.code, [str(x) for x in f.params]
        if index and f.file and isinstance(f.line, int) and (f.closing is None or f.bon_id is None):
            _locate(f, index, by_key)
        c = by_key.get(f.closing) if f.closing else None
        if f.when is None and c is not None and f.bon_id is not None:
            tx = c.txs.get(f.bon_id)
            if tx is not None:
                f.when = _receipt_time(tx)
        if code == 518 and f.line is None and c is not None and p:
            lines = [b.lineno for b in c.bcases if str(b.UST_SCHLUESSEL) == p[0]]
            if lines:
                f.line = lines[0]
        if f.found is not None or f.expected is not None:
            continue
        # file and field are never changed here: they are part of the report's group key
        if code in _FIELD_CODES:
            f.found, f.expected = _found_for_field(code, p), _expected_for_field(code, p)
        elif code == 528:
            f.found, f.expected = "@no_tse_row", "@exp_tse_row"
        elif code == 529:
            f.found, f.expected = "@no_reference", "@exp_reference"
        elif code == 524:
            f.found, f.expected = p[1] if len(p) > 1 else None, "@exp_tse_id"
        elif code == 1307:
            f.found = p[1] if len(p) > 1 else None
        elif code in (502, 503, 519, 520):
            f.found, f.expected = p[1], p[0]
        elif code == 504:
            f.found, f.expected = p[2], p[1]
        elif code == 505:
            f.found, f.expected = p[1], p[2]
        elif code == 506:
            f.found, f.expected = p[3], p[2]
        elif code == 507:
            f.found, f.expected = p[2], p[3]
        elif code == 509:
            f.found, f.expected = p[3], p[2]
        elif code == 501:
            f.found, f.expected = p[2], p[3]
        elif code == 518:
            f.found, f.expected = p[2], p[1]
        elif code == 522:
            f.found, f.expected = p[2], p[1]
        elif code == 121:
            f.found, f.expected = p[1] if len(p) > 1 else None, "@exp_header"
        elif code == 9009:
            f.found, f.expected = (p[1] + "…") if len(p) > 1 else None, "@exp_key_format"


# column shown as "Field" where the finding itself names none
DEFAULT_FIELD = {
    502: "Z_SE_BARZAHLUNGEN", 503: "Z_SE_ZAHLUNGEN", 504: "UMS_BRUTTO", 505: "BASISWAEH_BETRAG",
    506: "STK_BR", 507: "POS_BRUTTO", 509: "BON_BRUTTO", 501: "Z_UMS_BRUTTO", 518: "Z_UMS_BRUTTO",
    519: "Z_ZAHLART_BETRAG", 520: "Z_ZAHLART_BETRAG", 522: "ZAHLART_BETRAG_WAEH", 523: "ZAHLART_BETRAG_WAEH",
    524: "TSE_ID", 528: "transactions_tse.csv", 529: "BON_STORNO", 1307: "TSE_TA_FEHLER", 9009: "TSE_PUBLIC_KEY",
    517: "TSE_TA_SIG",
}


def display_field(code, field):
    return field or DEFAULT_FIELD.get(code, "")
