"""Stage A5 — processData ("Daten des Vorgangs"): rebuild from the export, parse a given one.

Codes 512, 513, 514, 515, 526, 527, 600, 601, 1600–1607, 1610–1616.
Rules: DSFinV-K Anhang I (Kassenbeleg-V1, Bestellung-V1, SonstigerVorgang).
"""
from __future__ import annotations

import re
from collections import Counter

from .numbers import UNIT, fmt, fmt_min, truncate_to

PROCESS_TYPES = ("Kassenbeleg-V1", "Bestellung-V1", "SonstigerVorgang")

# Container per last digit of a VAT id < 1000 (Anhang I order: 19 %, 7 %, §24(1)3, §24(1)1, 0 %).
DIGIT_CONTAINER = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 4, 7: 4}
# Container per rate for VAT ids >= 1000 (current and historic rates). ⚠ open question Q13.
RATE_CONTAINER = {
    19 * UNIT: 0, 16 * UNIT: 0,
    7 * UNIT: 1, 5 * UNIT: 1,
    10_70000: 2, 9_50000: 2, 9_00000: 2, 8_40000: 2, 7_80000: 2,
    5_50000: 3,
    0: 4,
}

AMOUNT = r"-?(?:0|[1-9]\d*)\.\d{2}"
TAX_RE = re.compile(rf"^{AMOUNT}(?:_{AMOUNT}){{4}}$")
PAY_ENTRY_RE = re.compile(rf"^({AMOUNT}):(Bar|Unbar)(?::([A-Z]{{3}}))?$")
AMOUNT_RE = re.compile(rf"^{AMOUNT}$")
CUR_RE = re.compile(r"^[A-Z]{3}$")
QTY_RE = re.compile(r"^-?(?:0|[1-9]\d*)(?:\.\d*[1-9])?$")
PRICE_RE = re.compile(rf"^{AMOUNT}$")


class RebuildError(Exception):
    pass


def container(uid, vat, closing_label):
    """Tax container index for a VAT id; raises RebuildError with the AV code."""
    if uid is None:
        raise RebuildError(("526", "∅"))
    if uid < 1000:
        c = DIGIT_CONTAINER.get(uid % 10)
        if c is None:
            raise RebuildError(("526", uid))
        return c
    row = vat.get(uid)
    rate = getattr(row, "UST_SATZ", None) if row is not None else None
    c = RATE_CONTAINER.get(rate) if rate is not None else None
    if c is None:
        raise RebuildError(("527", fmt(rate, 2) if rate is not None else "∅"))
    return c


def rebuild_kassenbeleg(tx, closing, variant: str = "canonical") -> str:
    """Kassenbeleg-V1 processData from transactions_vat + datapayment.

    canonical (Anhang I): amounts with 2 decimals and '.', payments aggregated per (Bar/Unbar, currency),
    0.00 omitted, currency only if not the base currency, order: Bar base, Bar foreign A–Z,
    Unbar base, Unbar foreign A–Z.
    Variants (only used to diagnose failed signatures): file_order, no_aggregation, keep_zero, and
    net / net_keep0 — net amounts (BON_NETTO) in the tax part instead of gross; "net" also leaves out the
    0 % container when the receipt has taxed amounts (seen in real exports of older POS versions).
    """
    c = [0, 0, 0, 0, 0]
    amount_field = "BON_NETTO" if variant in ("net", "net_keep0") else "BON_BRUTTO"
    for v in tx.vat:
        amt = getattr(v, amount_field, None)
        if amt is None:
            raise RebuildError(("513", f"@missing_field|{amount_field}"))
        c[container(v.UST_SCHLUESSEL, closing.vat, closing.label)] += amt
    if variant == "net" and any(c[:4]):
        c[4] = 0
    steuer = "_".join(fmt(x, 2) for x in c)

    base = closing.base_currency
    entries = []            # (kind, currency or "", amount)
    for p in tx.pays:
        if p.ZAHLART_TYP is None:
            raise RebuildError(("513", "@missing_field|ZAHLART_TYP"))
        kind = "Bar" if p.ZAHLART_TYP == "Bar" else "Unbar"
        cur = p.ZAHLWAEH_CODE if p.ZAHLWAEH_CODE and p.ZAHLWAEH_CODE != base else ""
        if cur:
            if p.ZAHLWAEH_BETRAG is None:
                raise RebuildError(("513", f"@foreign_no_amount|{cur}"))
            amt = p.ZAHLWAEH_BETRAG
        else:
            if p.BASISWAEH_BETRAG is None:
                raise RebuildError(("513", "@missing_field|BASISWAEH_BETRAG"))
            amt = p.BASISWAEH_BETRAG
        entries.append((kind, cur, amt))

    if variant == "no_aggregation":
        items = entries
    else:
        agg = {}
        for kind, cur, amt in entries:
            agg[(kind, cur)] = agg.get((kind, cur), 0) + amt
        items = [(k, cu, a) for (k, cu), a in agg.items()]
    if variant != "keep_zero":
        items = [it for it in items if fmt(it[2], 2) not in ("0.00",)]
    if variant != "file_order":
        items.sort(key=lambda it: (0 if it[0] == "Bar" else 1, it[1] != "", it[1]))
    zahl = "_".join(f"{fmt(a, 2)}:{k}" + (f":{cu}" if cu else "") for k, cu, a in items)
    return f"{tx.rec.BON_TYP}^{steuer}^{zahl}"


def rebuild_bestellung(tx) -> str:
    """Bestellung-V1 processData from the receipt lines (Anhang I)."""
    out = []
    for ln in tx.lines.values():
        r = ln.rec
        if r.MENGE is None or r.STK_BR is None:
            raise RebuildError(("513", "@missing_field|MENGE/STK_BR"))
        menge = r.MENGE
        if r.FAKTOR not in (None, 0, UNIT):
            # Menge = MENGE / FAKTOR, truncated to 3 decimals without rounding
            q = (abs(r.MENGE) * UNIT) // abs(r.FAKTOR)
            menge = q if (r.MENGE >= 0) == (r.FAKTOR >= 0) else -q
        text = (r.ARTIKELTEXT or "").replace('"', '""')
        out.append(f'{fmt_min(menge, 3)};"{text}";{fmt(r.STK_BR, 2)}')
    if not out:
        raise RebuildError(("513", "@no_lines"))
    return "\r".join(out)


# ---------------------------------------------------------------- parsing a given processData

def parse_kassenbeleg(pd: str, warn) -> dict | None:
    """Parse Kassenbeleg-V1 processData. `warn(code, detail)` reports 16xx. Returns semantic dict or None."""
    parts = pd.split("^")
    if len(parts) != 3:
        warn(1600, None)
        return None
    typ, steuer, zahl = parts
    ok = True
    from .schema import load_schema
    if typ not in load_schema().enums["KASSENBELEG_TYP"]:
        warn(1601, typ)
        ok = False
    if not TAX_RE.match(steuer):
        warn(1602, steuer)
        ok = False
    pays = Counter()
    if zahl != "":
        for entry in zahl.split("_"):
            if not entry:
                warn(1603, zahl)
                ok = False
                continue
            bits = entry.split(":")
            if len(bits) not in (2, 3):
                warn(1606, entry)
                ok = False
                continue
            if not AMOUNT_RE.match(bits[0]):
                warn(1604, entry)
                ok = False
                continue
            if bits[1] not in ("Bar", "Unbar"):
                warn(1605, entry)
                ok = False
                continue
            if len(bits) == 3 and not CUR_RE.match(bits[2]):
                warn(1607, bits[2])
                ok = False
                continue
            pays[(bits[1], bits[2] if len(bits) == 3 else "", bits[0])] += 1
    if not ok:
        return None
    return {"typ": typ, "steuer": tuple(steuer.split("_")), "pays": pays}


def parse_bestellung(pd: str, warn) -> bool:
    if pd == "":
        warn(1610, None)
        return False
    ok = True
    for line in pd.split("\r"):
        if line == "" :
            continue
        parts = _split_bestellung(line)
        if parts is None:
            warn(1614, line)
            ok = False
            continue
        if len(parts) != 3:
            warn(1611, line)
            ok = False
            continue
        menge, name, preis = parts
        if not QTY_RE.match(menge):
            warn(1612, menge)
            ok = False
        if not (len(name) >= 2 and name[0] == '"' and name[-1] == '"'):
            warn(1613, name)
            ok = False
        elif re.search(r'(?<!")"(?!")', name[1:-1]):
            warn(1615, name)
            ok = False
        if not PRICE_RE.match(preis):
            warn(1616, preis)
            ok = False
    return ok


def _split_bestellung(line: str):
    """Split on ';' outside quotes; None if quotes are unbalanced."""
    out, cur, inq = [], [], False
    for ch in line:
        if ch == '"':
            inq = not inq
            cur.append(ch)
        elif ch == ";" and not inq:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    if inq:
        return None
    out.append("".join(cur))
    return out


def semantic_kassenbeleg(pd: str):
    """Semantic form for comparing two Kassenbeleg-V1 strings (order of payments ignored)."""
    parts = pd.split("^")
    if len(parts) != 3:
        return None
    typ, steuer, zahl = parts
    pays = Counter(e for e in zahl.split("_") if e) if zahl else Counter()
    return (typ, steuer, pays)


def candidates(tx, tse_row, closing, ctx, loc):
    """processData candidates to verify a signature with: [(label, pd)]. Emits A5 findings.

    Order: the given processData first (it is what the POS says it signed), then the canonical rebuild.
    """
    f = ctx.findings
    ptype = tse_row.TSE_TA_VORGANGSART
    given = getattr(tse_row, "TSE_VORGANGSDATEN", None)
    bon = tx.bon_id
    if ptype not in PROCESS_TYPES:
        f.add(601, bon, ptype, file="transactions_tse.csv", line=tse_row.lineno, **loc)
        return []

    def warn(code, detail):
        f.add(code, bon, *(() if detail is None else (detail,)), file="transactions_tse.csv",
              line=tse_row.lineno, **loc)

    out = []
    if given:
        if ptype == "Kassenbeleg-V1":
            if parse_kassenbeleg(given, warn) is None:
                f.add(600, bon, file="transactions_tse.csv", line=tse_row.lineno, **loc)
        elif ptype == "Bestellung-V1":
            if not parse_bestellung(given, warn):
                f.add(600, bon, file="transactions_tse.csv", line=tse_row.lineno, **loc)
        out.append(("given", given))

    if ptype == "SonstigerVorgang":
        if not given:
            f.add(512, bon, file="transactions_tse.csv", line=tse_row.lineno, **loc)
        return out

    rebuilt = None
    try:
        rebuilt = rebuild_kassenbeleg(tx, closing) if ptype == "Kassenbeleg-V1" else rebuild_bestellung(tx)
    except RebuildError as e:
        code, detail = e.args[0]
        if code == "526":
            f.add(526, bon, detail, file="transactions_vat.csv", **loc)
        elif code == "527":
            f.add(527, bon, detail, file="transactions_vat.csv", **loc)
        else:
            f.add(513, bon, detail, file="transactions_tse.csv", line=tse_row.lineno, **loc)
        if not given:
            f.add(514, bon, file="transactions_tse.csv", line=tse_row.lineno, **loc)
        return out

    if given and rebuilt != given:
        if ptype == "Kassenbeleg-V1":
            sg, sr = semantic_kassenbeleg(given), semantic_kassenbeleg(rebuilt)
            if sg is not None and sg == sr:
                f.add(9905, bon, given, rebuilt, file="transactions_tse.csv", line=tse_row.lineno, **loc)
            else:
                f.add(515, bon, given, rebuilt, file="transactions_tse.csv", line=tse_row.lineno, **loc)
        else:
            f.add(515, bon, given, rebuilt, file="transactions_tse.csv", line=tse_row.lineno, **loc)
    if rebuilt != given:
        out.append(("rebuilt", rebuilt))
    return out


def variant_candidates(tx, closing, ptype, variants=("file_order", "no_aggregation", "keep_zero")):
    """Extra processData variants for diagnosing a failed signature (never used to pass a check)."""
    if ptype != "Kassenbeleg-V1":
        return []
    out = []
    for v in variants:
        try:
            out.append((f"pd_{v}", rebuild_kassenbeleg(tx, closing, v)))
        except RebuildError:
            pass
    return out
