"""Stage A3 — build closings ("VerifyObject") from the rows. Codes 105, 108, 109, 112, 122, 129, 529, 9507."""
from __future__ import annotations

from collections import Counter
from operator import attrgetter

KEYS = ("Z_KASSE_ID", "Z_ERSTELLUNG", "Z_NR")


class Line:
    __slots__ = ("rec", "vat", "prices", "sub_vat_ids")

    def __init__(self, rec):
        self.rec = rec
        self.vat = []          # lines_vat records
        self.prices = []       # itemamounts records
        self.sub_vat_ids = []  # ZI_UST_SCHLUESSEL values


class Tx:
    __slots__ = ("rec", "vat", "pays", "refs", "tse", "lines", "has_alloc")

    def __init__(self, rec):
        self.rec = rec
        self.vat = []      # transactions_vat records
        self.pays = []     # datapayment records
        self.refs = []     # references records
        self.tse = []      # transactions_tse records
        self.lines = {}    # POS_ZEILE -> Line (insertion = file order)
        self.has_alloc = False

    @property
    def bon_id(self):
        return self.rec.BON_ID

    @property
    def is_beleg(self):
        return self.rec.BON_TYP == "Beleg"


class Closing:
    __slots__ = ("key", "head", "location", "register", "terminals", "agencies", "vat", "tses",
                 "bcases", "payments", "cash", "txs", "checkable", "reason", "dups")

    def __init__(self, key, head):
        self.key = key
        self.head = head
        self.location = None
        self.register = None
        self.terminals = {}
        self.agencies = {}
        self.vat = {}
        self.tses = {}
        self.bcases = []
        self.dups = {}         # attr -> rows dropped as duplicates (109); used to explain sum differences
        self.payments = []
        self.cash = []
        self.txs = {}          # BON_ID -> Tx (file order)
        self.checkable = True
        self.reason = None

    @property
    def label(self):
        return f"{self.key[0]} / Z_NR {self.key[2]} / {self.key[1]}"

    @property
    def base_currency(self):
        if self.register is not None and getattr(self.register, "KASSE_BASISWAEH_CODE", None):
            return self.register.KASSE_BASISWAEH_CODE
        return "EUR"


ckey = attrgetter("Z_KASSE_ID", "Z_ERSTELLUNG", "Z_NR")     # (Z_KASSE_ID, Z_ERSTELLUNG, Z_NR) of a record


def assemble(tables, ctx):
    f = ctx.findings
    closings: dict = {}
    orphan_keys = Counter()        # (unknown closing key, file) -> rows
    orphan_first = {}              # (unknown closing key, file) -> first line
    orphan_key_files = set()       # (Z_KASSE_ID, Z_NR, file) of rows with an unknown closing key
    orphan_children = []           # (closing key, file, row, missing line?) rows whose parent tx / line is missing

    def guess_closing(k):
        """The one known closing that matches the key parts that ARE filled (None = can't tell)."""
        if not closings or all(x is None for x in k):
            return None
        hits = [ck for ck in closings if all(x is None or x == y for x, y in zip(k, ck))]
        return hits[0] if len(hits) == 1 else None

    incomplete_tx_time = {}        # (Z_ERSTELLUNG, Z_NR, BON_ID) of a skipped receipt -> BON_ENDE / BON_START text

    def incomplete(r, file_label, k, missing):
        # Say WHICH key field is empty and which closing the row belongs to, so the report row is not
        # blank (Z_NR, closing date, BON_ID, receipt time, field, value). If no known closing matches,
        # show the row's own key parts: the Z_NR and Z_ERSTELLUNG written in the export.
        cl = cause = None
        if file_label != "cashpointclosing.csv":
            cl = guess_closing(k)
            if cl is None and any(x is not None for x in k):
                cl = tuple("" if x is None else x for x in k)
                if k[2] is not None:
                    same_nr = [ck for ck in closings if ck[2] == k[2] and (k[0] is None or ck[0] == k[0])]
                    # same Z_NR already in cashpointclosing with a full key -> these rows are a second copy;
                    # no closing with this Z_NR at all -> the closing itself is missing from the export
                    cause = "closing_second_copy" if same_nr else "closing_not_exported"
        bon = getattr(r, "BON_ID", None)
        when = None
        if bon is not None:
            if file_label == "transactions.csv":
                for t in (getattr(r, "BON_ENDE", None), getattr(r, "BON_START", None)):
                    if t is not None:
                        when = t.raw
                        break
                incomplete_tx_time[(k[1], k[2], bon)] = when
            else:
                when = incomplete_tx_time.get((k[1], k[2], bon))
        f.add(112, r.lineno, file_label, file=file_label, line=r.lineno, closing=cl, bon_id=bon,
              pos=getattr(r, "POS_ZEILE", None), when=when, cause=cause,
              field="+".join(missing), found="@exp_empty", expected="@exp_not_empty")

    def key_ok(r, file_label, extra=()):
        k = ckey(r)
        missing = [n for n, v in zip(KEYS, k) if v is None] + [x for x in extra if getattr(r, x, None) is None]
        if missing:
            incomplete(r, file_label, k, missing)
            return None
        return k

    def closing_for(r, file_label, extra=()):
        k = key_ok(r, file_label, extra)
        if k is None:
            return None
        c = closings.get(k)
        if c is None:
            orphan_keys[(k, file_label)] += 1
            orphan_first.setdefault((k, file_label), r.lineno)
            orphan_key_files.add((k[0], k[2], file_label))
        return c

    # 1. heads
    first_line = {}
    for r in tables["cashpointclosing.csv"]:
        k = key_ok(r, "cashpointclosing.csv")
        if k is None:
            continue
        if k in closings:
            f.add(108, "cashpointclosing.csv", first_line[k], file="cashpointclosing.csv", line=r.lineno, closing=k)
            continue
        closings[k] = Closing(k, r)
        first_line[k] = r.lineno

    # 2. exactly one per closing
    for fname, attr in (("location.csv", "location"), ("cashregister.csv", "register")):
        for r in tables[fname]:
            c = closing_for(r, fname)
            if c is None:
                continue
            existing = getattr(c, attr)
            if existing is not None:
                f.add(108, fname, existing.lineno, file=fname, line=r.lineno, closing=c.key)
                continue
            setattr(c, attr, r)

    # 3. keyed master data and Z module (duplicate sub-key -> 109)
    def attach_keyed(fname, field, target_attr):
        for r in tables[fname]:
            c = closing_for(r, fname)
            if c is None:
                continue
            sub = getattr(r, field, None)
            if sub is None:
                continue               # 113 already reported for the mandatory sub-key
            d = getattr(c, target_attr)
            if sub in d:
                f.add(109, field, sub, fname, r.lineno, file=fname, line=r.lineno, closing=c.key, field=field)
                continue
            d[sub] = r

    attach_keyed("slaves.csv", "TERMINAL_ID", "terminals")
    attach_keyed("pa.csv", "AGENTUR_ID", "agencies")
    attach_keyed("vat.csv", "UST_SCHLUESSEL", "vat")
    attach_keyed("tse.csv", "TSE_ID", "tses")

    def attach_list(fname, attr, subkey_fields):
        seen = {}
        for r in tables[fname]:
            c = closing_for(r, fname)
            if c is None:
                continue
            sk = (c.key,) + tuple(getattr(r, x, None) for x in subkey_fields)
            if sk in seen:
                label = "+".join(subkey_fields)
                val = "/".join("" if getattr(r, x, None) is None else str(getattr(r, x)) for x in subkey_fields)
                f.add(109, label, val, fname, r.lineno, file=fname, line=r.lineno, closing=c.key, field=label)
                c.dups.setdefault(attr, []).append(r)
                continue
            seen[sk] = r
            getattr(c, attr).append(r)

    attach_list("businesscases.csv", "bcases", ("GV_TYP", "GV_NAME", "AGENTUR_ID", "UST_SCHLUESSEL"))
    attach_list("payment.csv", "payments", ("ZAHLART_TYP", "ZAHLART_NAME"))
    attach_list("cash_per_currency.csv", "cash", ("ZAHLART_WAEH",))

    # 4. transactions
    for r in tables["transactions.csv"]:
        c = closing_for(r, "transactions.csv", ("BON_ID",))
        if c is None:
            continue
        if r.BON_ID in c.txs:
            f.add(109, "BON_ID", r.BON_ID, "transactions.csv", r.lineno, file="transactions.csv", line=r.lineno,
                  closing=c.key, bon_id=r.BON_ID, field="BON_ID")
            continue
        c.txs[r.BON_ID] = Tx(r)

    # 5. transaction children
    def tx_for(r, fname):
        c = closing_for(r, fname, ("BON_ID",))
        if c is None:
            return None, None
        tx = c.txs.get(r.BON_ID)
        if tx is None:
            orphan_children.append((c.key, fname, r, False))
        return c, tx

    def attach_tx_children(fname, attr, subkey_fields, keep_duplicates=False):
        """keep_duplicates: the row is still reported (109) but kept, because it is real money
        (e.g. two voucher redemptions of the same kind on one receipt, seen in a real export)."""
        for r in tables[fname]:
            c, tx = tx_for(r, fname)
            if tx is None:
                continue
            lst = getattr(tx, attr)
            if subkey_fields:
                sk = tuple(getattr(r, x, None) for x in subkey_fields)
                if any(tuple(getattr(o, x, None) for x in subkey_fields) == sk for o in lst):
                    label = "+".join(subkey_fields)
                    f.add(109, label, "/".join("" if v is None else str(v) for v in sk), fname, r.lineno,
                          file=fname, line=r.lineno, closing=c.key, bon_id=r.BON_ID, field=label)
                    if not keep_duplicates:
                        continue
            lst.append(r)

    attach_tx_children("transactions_vat.csv", "vat", ("UST_SCHLUESSEL",))
    attach_tx_children("datapayment.csv", "pays", ("ZAHLART_TYP", "ZAHLART_NAME", "ZAHLWAEH_CODE"),
                       keep_duplicates=True)
    attach_tx_children("references.csv", "refs", ())
    attach_tx_children("transactions_tse.csv", "tse", ("TSE_ID", "TSE_TANR"))
    for r in tables["allocation_groups.csv"]:
        c, tx = tx_for(r, "allocation_groups.csv")
        if tx is not None:
            tx.has_alloc = True

    # 6. lines and line children
    for r in tables["lines.csv"]:
        c, tx = tx_for(r, "lines.csv")
        if tx is None:
            continue
        pos = r.POS_ZEILE
        if pos is None:
            f.add(112, r.lineno, "lines.csv", file="lines.csv", line=r.lineno, closing=c.key, bon_id=r.BON_ID,
                  field="POS_ZEILE", found="@exp_empty", expected="@exp_not_empty")
            continue
        if pos in tx.lines:
            f.add(109, "POS_ZEILE", pos, "lines.csv", r.lineno, file="lines.csv", line=r.lineno, closing=c.key,
                  bon_id=r.BON_ID, pos=pos, field="POS_ZEILE")
            continue
        tx.lines[pos] = Line(r)

    # 9010: no line items at all although there are receipts. The line children (lines_vat, itemamounts,
    # subitems) then all lack their parent; that is one defect, reported once, not as 9507 per row.
    no_lines = not tables["lines.csv"] and any(tables[n] for n in ("transactions.csv",))
    if no_lines:
        n_tx = len(tables["transactions.csv"])
        n_children = sum(len(tables[n]) for n in ("lines_vat.csv", "itemamounts.csv", "subitems.csv"))
        f.add(9010, n_tx, n_children, file="lines.csv", count=1)

    def line_for(r, fname):
        c, tx = tx_for(r, fname)
        if tx is None:
            return None, None
        if r.POS_ZEILE is None:
            f.add(112, r.lineno, fname, file=fname, line=r.lineno, closing=c.key, bon_id=r.BON_ID,
                  field="POS_ZEILE", found="@exp_empty", expected="@exp_not_empty")
            return c, None
        ln = tx.lines.get(r.POS_ZEILE)
        if ln is None and not no_lines:
            orphan_children.append((c.key, fname, r, True))
        return c, ln

    for r in tables["lines_vat.csv"]:
        c, ln = line_for(r, "lines_vat.csv")
        if ln is None:
            continue
        if any(o.UST_SCHLUESSEL == r.UST_SCHLUESSEL for o in ln.vat):
            f.add(109, "UST_SCHLUESSEL", r.UST_SCHLUESSEL, "lines_vat.csv", r.lineno, file="lines_vat.csv",
                  line=r.lineno, closing=c.key, bon_id=r.BON_ID, pos=r.POS_ZEILE, field="UST_SCHLUESSEL")
            continue
        ln.vat.append(r)
    for r in tables["itemamounts.csv"]:
        c, ln = line_for(r, "itemamounts.csv")
        if ln is None:
            continue
        if any(o.TYP == r.TYP and o.UST_SCHLUESSEL == r.UST_SCHLUESSEL for o in ln.prices):
            f.add(109, "TYP+UST_SCHLUESSEL", f"{r.TYP}/{r.UST_SCHLUESSEL}", "itemamounts.csv", r.lineno,
                  file="itemamounts.csv", line=r.lineno, closing=c.key, bon_id=r.BON_ID, pos=r.POS_ZEILE,
                  field="TYP+UST_SCHLUESSEL")
            continue
        ln.prices.append(r)
    for r in tables["subitems.csv"]:
        c, ln = line_for(r, "subitems.csv")
        if ln is not None and getattr(r, "ZI_UST_SCHLUESSEL", None) is not None:
            ln.sub_vat_ids.append(r.ZI_UST_SCHLUESSEL)

    # 7. finalize
    if not closings:
        f.add(105)
    for c in closings.values():
        if c.location is None or c.register is None:
            miss = [n for n, v in (("location.csv", c.location), ("cashregister.csv", c.register)) if v is None]
            f.add(129, closing=c.key, file="cashpointclosing.csv", line=c.head.lineno,
                  found=f"@missing_rows|{', '.join(miss)}", expected="@exp_master_rows")
            c.checkable = False
            c.reason = "129"
    for (k, fname), n in orphan_keys.items():
        hint = _did_you_mean(k, closings)
        exp = f"@exp_closing_key|{hint.split('|')[1]}" if hint.startswith("@dym_erstellung|") else None
        f.add(122, f"{k[0]} | {k[1]} | {k[2]}", hint, closing=k, count=n, file=fname, line=orphan_first[(k, fname)],
              field="Z_ERSTELLUNG", found=k[1], expected=exp)
    # orphan child rows; not reported where a 122 already explains them, i.e. where the parent rows
    # (transactions.csv, or lines.csv for line children) of the same register + Z_NR could not be linked
    line_children = ("lines_vat.csv", "itemamounts.csv", "subitems.csv")
    for ck, fname, r, missing_line in orphan_children:
        parents = ("transactions.csv", "lines.csv") if fname in line_children else ("transactions.csv",)
        if any((ck[0], ck[2], pf) in orphan_key_files for pf in parents):
            continue
        pos = getattr(r, "POS_ZEILE", None) if missing_line else None
        te = getattr(r, "TSE_TA_ENDE", None)
        f.add(9507, fname, r.BON_ID, f"@line_item|{pos}" if pos is not None else "", file=fname, line=r.lineno,
              closing=ck, bon_id=r.BON_ID, pos=pos, field="POS_ZEILE" if missing_line else "BON_ID",
              found=r.BON_ID if not missing_line else f"{r.BON_ID} / {pos}",
              expected="@exp_parent_line" if missing_line else "@exp_parent_receipt",
              when=te.raw if te is not None else None)

    # Storno reference (529, DSFinV-K >= 2.3)
    if ctx.version >= (2, 3):
        for c in closings.values():
            for tx in c.txs.values():
                if tx.rec.BON_STORNO == "1" and not any(getattr(ref, "POS_ZEILE", None) is None for ref in tx.refs):
                    f.add(529, tx.bon_id, closing=c.key, bon_id=tx.bon_id, file="transactions.csv",
                          line=tx.rec.lineno)
    return sorted(closings.values(), key=lambda c: (c.key[0] or "", _znr_sort(c.key[2]), c.key[1] or ""))


def _znr_sort(z):
    return (0, int(z)) if z is not None and z.isdigit() else (1, z or "")


def _did_you_mean(k, closings) -> str:
    """122 diagnosis: a closing with the same Z_KASSE_ID and Z_NR but different Z_ERSTELLUNG."""
    cands = [c for c in closings if c[0] == k[0] and c[2] == k[2]]
    if len(cands) == 1:
        return f"@dym_erstellung|{cands[0][1]}|{k[1]}"
    return ""
