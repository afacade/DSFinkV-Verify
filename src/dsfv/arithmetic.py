"""Stage A4 — tax & payment arithmetic. Codes 500–509, 518–523, 1300–1306 (+113 for ZAHLWAEH_BETRAG)."""
from __future__ import annotations

from collections import defaultdict

from .numbers import UNIT, fmt, mul_div_exact_str, mul_div_round2

DEFAULT_TOL = {"line": UNIT // 100, "tx": UNIT // 100, "closing": 5 * UNIT // 100}  # 0.01 / 0.01 / 0.05
# Differences below half a cent are not money differences: amounts may carry 5 decimals (e.g. 767.61990 vs
# 645.20000 + 122.42000) and such noise disappears when rounded to cents. They are never reported.
EPS = UNIT // 200


def money(units) -> str:
    return fmt(units, 2) if units is not None else "∅"


def money_pair(a, b):
    """Both amounts with as many decimals (2–5) as needed to show that they differ."""
    for places in (2, 3, 4, 5):
        x, y = fmt(a, places), fmt(b, places)
        if x != y:
            return x, y
    return fmt(a, 5), fmt(b, 5)


def differs(a, b) -> bool:
    return abs(a - b) >= EPS


def brutto_of(rec, b, n, u):
    """Gross amount of a VAT row: BRUTTO, or NETTO + UST (net method)."""
    vb = getattr(rec, b, None)
    if vb is not None:
        return vb
    vn, vu = getattr(rec, n, None), getattr(rec, u, None)
    if vn is not None and vu is not None:
        return vn + vu
    return None


def is_foreign(code, base):
    return bool(code) and code != base


def check_closing(c, ctx, tol=None):
    """Run all arithmetic checks for one closing."""
    tol = tol or DEFAULT_TOL
    f = ctx.findings
    k = c.key
    base = c.base_currency
    vat_ids = set(c.vat)

    acc_vat = defaultdict(int)     # UST id -> Σ BON_BRUTTO of Beleg txs
    acc_bar = 0
    acc_nonbar = 0
    acc_cash_cur = defaultdict(int)
    acc_cash_base = 0
    complete = True                # all amounts present -> closing sums are meaningful

    for tx in c.txs.values():
        r = tx.rec
        bon = r.BON_ID
        loc = dict(closing=k, bon_id=bon)

        # 500 / 501 on the receipt's VAT rows (all receipt types)
        for v in tx.vat:
            uid = v.UST_SCHLUESSEL
            if uid is not None and uid not in vat_ids:
                f.add(500, f"@receipt|{bon}", uid, file="transactions_vat.csv", line=v.lineno, **loc)
            if v.BON_BRUTTO is not None and v.BON_NETTO is not None and v.BON_UST is not None:
                if differs(v.BON_BRUTTO, v.BON_NETTO + v.BON_UST):
                    f.add(501, f"@receipt|{bon}", uid, *money_pair(v.BON_BRUTTO, v.BON_NETTO + v.BON_UST),
                          file="transactions_vat.csv", line=v.lineno, **loc)
        for ln in tx.lines.values():
            for lv in ln.vat:
                if lv.UST_SCHLUESSEL is not None and lv.UST_SCHLUESSEL not in vat_ids:
                    f.add(500, f"@receipt|{bon}", lv.UST_SCHLUESSEL, file="lines_vat.csv", line=lv.lineno, **loc)
            for p in ln.prices:
                if p.UST_SCHLUESSEL is not None and p.UST_SCHLUESSEL not in vat_ids:
                    f.add(500, f"@receipt|{bon}", p.UST_SCHLUESSEL, file="itemamounts.csv", line=p.lineno, **loc)
            for sid in ln.sub_vat_ids:
                if sid not in vat_ids:
                    f.add(500, f"@receipt|{bon}", sid, file="subitems.csv", **loc)

        # ZAHLWAEH_BETRAG is mandatory for foreign-currency payments (needs the base currency)
        for p in tx.pays:
            if is_foreign(p.ZAHLWAEH_CODE, base) and p.ZAHLWAEH_BETRAG is None:
                f.add(113, "ZAHLWAEH_BETRAG", "datapayment.csv", p.lineno, file="datapayment.csv",
                      line=p.lineno, field="ZAHLWAEH_BETRAG", **loc)
            if is_foreign(p.ZAHLWAEH_CODE, base) and p.ZAHLART_TYP not in (None, "Bar"):
                f.add(1305, bon, f"{p.ZAHLART_TYP} {p.ZAHLWAEH_CODE}", file="datapayment.csv", line=p.lineno, **loc)

        if not tx.is_beleg:
            continue

        # ---- receipt-level checks (Beleg only)
        ums = r.UMS_BRUTTO
        vat_sum = 0
        vat_ok = True
        for v in tx.vat:
            if v.BON_BRUTTO is None:
                vat_ok = False
            else:
                vat_sum += v.BON_BRUTTO
                acc_vat[v.UST_SCHLUESSEL] += v.BON_BRUTTO
        if not vat_ok:
            complete = False
        if ums is not None and vat_ok and differs(vat_sum, ums):
            f.add(504, bon, *money_pair(vat_sum, ums), file="transactions.csv", line=r.lineno, **loc)

        pay_sum = 0
        pay_ok = True
        for p in tx.pays:
            if p.BASISWAEH_BETRAG is None:
                pay_ok = False
                continue
            pay_sum += p.BASISWAEH_BETRAG
            if p.ZAHLART_TYP == "Bar":
                acc_bar += p.BASISWAEH_BETRAG
                if is_foreign(p.ZAHLWAEH_CODE, base):
                    if p.ZAHLWAEH_BETRAG is not None:
                        acc_cash_cur[p.ZAHLWAEH_CODE] += p.ZAHLWAEH_BETRAG
                else:
                    acc_cash_base += p.BASISWAEH_BETRAG
            elif p.ZAHLART_TYP is not None:
                acc_nonbar += p.BASISWAEH_BETRAG
        if not pay_ok:
            complete = False
        if ums is not None and pay_ok and differs(pay_sum, ums):
            f.add(505, bon, *money_pair(pay_sum, ums), file="transactions.csv", line=r.lineno, **loc)

        # lines
        tx_vat_ids = {v.UST_SCHLUESSEL for v in tx.vat}
        line_vat_sum = defaultdict(int)
        line_vat_ok = True
        missing_ids = set()
        missing_at = None      # (lines_vat line, POS_ZEILE) of the first line with a rate the receipt lacks
        for pos, ln in tx.lines.items():
            lr = ln.rec
            # 506: price components vs unit price
            if ln.prices and lr.STK_BR is not None:
                comps = [brutto_of(p, "PF_BRUTTO", "PF_NETTO", "PF_UST") for p in ln.prices]
                if None not in comps:
                    s = sum(comps)
                    d = abs(s - lr.STK_BR)
                    if d >= EPS:
                        if d <= tol["line"]:
                            f.add(1302, bon, pos, money(d), file="itemamounts.csv", line=ln.prices[0].lineno, pos=pos, **loc)
                        else:
                            f.add(506, bon, pos, money(s), fmt(lr.STK_BR, 5), file="itemamounts.csv",
                                  line=ln.prices[0].lineno, pos=pos, **loc)
            # 507: line VAT vs unit price × quantity / factor
            lsum = 0
            lok = bool(ln.vat)
            for lv in ln.vat:
                b = brutto_of(lv, "POS_BRUTTO", "POS_NETTO", "POS_UST")
                if b is None:
                    lok = False
                    line_vat_ok = False
                    continue
                lsum += b
                line_vat_sum[lv.UST_SCHLUESSEL] += b
                if lv.UST_SCHLUESSEL not in tx_vat_ids:
                    missing_ids.add(lv.UST_SCHLUESSEL)
                    if missing_at is None:
                        missing_at = (lv.lineno, pos)
            faktor = lr.FAKTOR
            if faktor is None:
                faktor = UNIT          # empty FAKTOR = 1
            elif faktor == 0:
                f.add(1306, bon, pos, file="lines.csv", line=lr.lineno, pos=pos, **loc)
                faktor = UNIT
            if lok and lr.STK_BR is not None and lr.MENGE is not None:
                expected = mul_div_round2(lr.STK_BR, lr.MENGE, faktor)
                d = abs(lsum - expected)
                if d >= EPS:
                    if d <= tol["line"]:
                        f.add(1303, bon, pos, money(d), file="lines_vat.csv", line=ln.vat[0].lineno, pos=pos, **loc)
                    else:
                        f.add(507, bon, pos, money(lsum),
                              f"{money(expected)} ({mul_div_exact_str(lr.STK_BR, lr.MENGE, faktor)})",
                              file="lines_vat.csv", line=ln.vat[0].lineno, pos=pos, **loc)
        if missing_ids:
            ids = ", ".join(str(i) for i in sorted(missing_ids))
            on_receipt = ", ".join(str(i) for i in sorted(tx_vat_ids, key=str)) or None
            f.add(508, bon, ids, file="lines_vat.csv", line=missing_at[0], pos=missing_at[1],
                  field="UST_SCHLUESSEL", found=ids, expected=on_receipt, **loc)
        if tx.lines and line_vat_ok:
            for v in tx.vat:
                if v.BON_BRUTTO is None:
                    continue
                ls = line_vat_sum.get(v.UST_SCHLUESSEL, 0)
                d = abs(ls - v.BON_BRUTTO)
                if d >= EPS:
                    if d <= tol["tx"]:
                        f.add(1304, bon, money(d), v.UST_SCHLUESSEL, file="transactions_vat.csv", line=v.lineno, **loc)
                    else:
                        f.add(509, bon, v.UST_SCHLUESSEL, *money_pair(ls, v.BON_BRUTTO),
                              file="transactions_vat.csv", line=v.lineno, **loc)

    # ---- closing-level checks (Kassenabschlussmodul)
    loc = dict(closing=k)
    head = c.head
    for b in c.bcases:
        uid = b.UST_SCHLUESSEL
        if uid is not None and uid not in vat_ids:
            f.add(500, "@closing_bc", uid, file="businesscases.csv", line=b.lineno, **loc)
        if b.Z_UMS_BRUTTO is not None and b.Z_UMS_NETTO is not None and b.Z_UST is not None:
            if differs(b.Z_UMS_BRUTTO, b.Z_UMS_NETTO + b.Z_UST):
                f.add(501, "@closing_bc", uid, *money_pair(b.Z_UMS_BRUTTO, b.Z_UMS_NETTO + b.Z_UST),
                      file="businesscases.csv", line=b.lineno, **loc)

    pay_bar = sum(p.Z_ZAHLART_BETRAG for p in c.payments if p.ZAHLART_TYP == "Bar" and p.Z_ZAHLART_BETRAG is not None)
    pay_nonbar = sum(p.Z_ZAHLART_BETRAG for p in c.payments
                     if p.ZAHLART_TYP not in (None, "Bar") and p.Z_ZAHLART_BETRAG is not None)
    pay_amounts_ok = all(p.Z_ZAHLART_BETRAG is not None for p in c.payments)

    se_bar = getattr(head, "Z_SE_BARZAHLUNGEN", None)
    if se_bar is not None and pay_amounts_ok and differs(pay_bar, se_bar):
        f.add(502, *money_pair(pay_bar, se_bar), file="cashpointclosing.csv", line=head.lineno, **loc)

    bc_sum = sum(b.Z_UMS_BRUTTO for b in c.bcases if b.Z_UMS_BRUTTO is not None)
    bc_ok = all(b.Z_UMS_BRUTTO is not None for b in c.bcases)
    se_all = getattr(head, "Z_SE_ZAHLUNGEN", None)
    if se_all is not None and bc_ok:
        d = abs(bc_sum - se_all)
        if d >= EPS:
            if d <= tol["closing"]:
                f.add(1301, money(d), file="cashpointclosing.csv", line=head.lineno, **loc)
            else:
                bc_all = bc_sum + sum(b.Z_UMS_BRUTTO for b in c.dups.get("bcases", ()) if b.Z_UMS_BRUTTO is not None)
                cause = "duplicate_rows" if c.dups.get("bcases") and not differs(bc_all, se_all) else None
                f.add(503, *money_pair(bc_sum, se_all), file="cashpointclosing.csv", line=head.lineno,
                      cause=cause, **loc)

    if not complete or not bc_ok:
        return
    bc_by_id = defaultdict(int)
    for b in c.bcases:
        bc_by_id[b.UST_SCHLUESSEL] += b.Z_UMS_BRUTTO
    for uid in sorted(set(bc_by_id) | set(acc_vat), key=lambda x: (x is None, x)):
        calc, given = acc_vat.get(uid, 0), bc_by_id.get(uid, 0)
        d = abs(calc - given)
        if d >= EPS:
            if d <= tol["closing"]:
                f.add(1300, uid, money(d), file="businesscases.csv", **loc)
            else:
                dup = sum(b.Z_UMS_BRUTTO for b in c.dups.get("bcases", ())
                          if b.UST_SCHLUESSEL == uid and b.Z_UMS_BRUTTO is not None)
                cause = "duplicate_rows" if dup and not differs(calc, given + dup) else None
                f.add(518, uid, *money_pair(calc, given), file="businesscases.csv", cause=cause, **loc)
    if pay_amounts_ok:
        if differs(acc_bar, pay_bar):
            f.add(519, *money_pair(acc_bar, pay_bar), file="payment.csv", **loc)
        if differs(acc_nonbar, pay_nonbar):
            f.add(520, *money_pair(acc_nonbar, pay_nonbar), file="payment.csv", **loc)
    cash = {}
    for row in c.cash:
        if row.ZAHLART_WAEH is not None and row.ZAHLART_BETRAG_WAEH is not None:
            cash[row.ZAHLART_WAEH] = row.ZAHLART_BETRAG_WAEH
    for cur, amt in sorted(acc_cash_cur.items()):
        if cur not in cash:
            f.add(521, cur, file="cash_per_currency.csv", **loc)
        elif differs(cash[cur], amt):
            f.add(522, cur, *money_pair(amt, cash[cur]), file="cash_per_currency.csv", **loc)
    if c.cash and differs(cash.get(base, 0), acc_cash_base):
        diff = cash.get(base, 0) - acc_cash_base
        cause, detail = None, ""
        vn = voucher_noncash(c)
        if vn and vn[0] > 0 and not differs(vn[0], diff):
            cause = "voucher_noncash_as_cash"
            detail = f"@voucher_part|{money(vn[0])}|{', '.join(vn[1])}"
        line = next((r.lineno for r in c.cash if r.ZAHLART_WAEH == base), None)
        f.add(523, *money_pair(acc_cash_base, cash.get(base, 0)), detail, file="cash_per_currency.csv", line=line,
              field="ZAHLART_BETRAG_WAEH", found=money(cash.get(base, 0)), expected=money(acc_cash_base),
              cause=cause, **loc)


VOUCHER_SALE = ("MehrzweckgutscheinKauf", "EinzweckgutscheinKauf")
SUBSET_MAX_STATES = 200_000


def voucher_receipts(c) -> dict:
    """{BON_ID: amount} of the voucher sales in a closing.

    From lines.csv (GV_TYP …gutscheinKauf) when the export has lines; otherwise (lines.csv empty, seen in
    real exports) the receipts whose VAT rows only use the VAT ids of the voucher business cases and
    that together make up exactly the voucher sales in businesscases.csv.
    """
    out = {}
    if any(tx.lines for tx in c.txs.values()):
        for bon, tx in c.txs.items():
            amt = sum(v.POS_BRUTTO for ln in tx.lines.values() if getattr(ln.rec, "GV_TYP", None) in VOUCHER_SALE
                      for v in ln.vat if v.POS_BRUTTO is not None)
            if amt > 0:
                out[bon] = amt
        return out
    target, ids = 0, set()
    for b in c.bcases:
        if b.GV_TYP in VOUCHER_SALE and b.Z_UMS_BRUTTO:
            target += b.Z_UMS_BRUTTO
            ids.add(b.UST_SCHLUESSEL)
    if target <= 0:
        return out
    cands = []
    for bon, tx in c.txs.items():
        vs = [v for v in tx.vat if v.BON_BRUTTO]
        if vs and all(v.UST_SCHLUESSEL in ids for v in vs):
            a = sum(v.BON_BRUTTO for v in vs)
            if a > 0:
                cands.append((bon, a))
    pick = _subset_sum(cands, target)
    return {bon: a for bon, a in cands if bon in pick} if pick is not None else out


def _subset_sum(cands, target):
    """Set of BON_IDs whose amounts add up to target exactly (first found), or None."""
    reach = {0: ()}
    for bon, a in cands:
        new = {}
        for total, path in reach.items():
            t = total + a
            if t <= target and t not in reach and t not in new:
                new[t] = path + (bon,)
        reach.update(new)
        if target in reach:
            return set(reach[target])
        if len(reach) > SUBSET_MAX_STATES:
            return None
    return set(reach[target]) if target in reach else None


def voucher_noncash(c):
    """(amount of voucher sales paid without cash, [BON_IDs]) for a closing, or None without voucher sales."""
    vr = voucher_receipts(c)
    if not vr:
        return None
    total, bons = 0, []
    for bon, amt in vr.items():
        nc = sum(p.BASISWAEH_BETRAG for p in c.txs[bon].pays
                 if p.ZAHLART_TYP not in (None, "Bar") and p.BASISWAEH_BETRAG is not None)
        part = min(amt, max(nc, 0))
        if part:
            total += part
            bons.append(str(bon))
    return total, bons
