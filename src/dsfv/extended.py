"""Stage A10 — extra audit checks (beyond AmadeusVerify). Codes 9001, 9002, 9004, 9503, 9505."""
from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

DRIFT = timedelta(minutes=5)
# Exported times have whole seconds while the TSE logs milliseconds; start and end are often rounded
# differently, so an end one second "before" the start is rounding, not an anomaly.
ORDER_SLACK = timedelta(seconds=1)


def tse_row_real(r) -> bool:
    """False for rows that only record a TSE failure: TSE_TA_FEHLER filled, or placeholder values
    (e.g. 0001-01-01 times, signature counter 0) that some POS write instead of leaving fields empty."""
    if getattr(r, "TSE_TA_FEHLER", None):
        return False
    e = getattr(r, "TSE_TA_ENDE", None)
    if e is not None and e.dt.year < 2000:
        return False
    sigz = getattr(r, "TSE_TA_SIGZ", None)
    return sigz is None or sigz > 0


def check_extended(closings, ctx):
    f = ctx.findings
    # 9001 gaps / 9002 reused Z_NR, per register
    by_kasse = defaultdict(dict)
    for c in closings:
        kasse, erst, znr = c.key
        if znr is None or not znr.isdigit():
            continue
        n = int(znr)
        prev = by_kasse[kasse].get(n)
        if prev is not None and prev != erst:
            f.add(9002, kasse, n, prev, erst, closing=c.key, file="cashpointclosing.csv")
        by_kasse[kasse].setdefault(n, erst)
    for kasse, nums in by_kasse.items():
        s = sorted(nums)
        for a, b in zip(s, s[1:]):
            if b > a + 1:
                f.add(9001, kasse, a + 1 if b == a + 2 else f"{a + 1}–{b - 1}", b - a - 1,
                      file="cashpointclosing.csv", count=b - a - 1)

    # 9004 same signature counter twice for one TSE (TSE identified by its serial)
    seen = {}
    for c in closings:
        for tx in c.txs.values():
            for r in tx.tse:
                tse = c.tses.get(r.TSE_ID)
                serial = getattr(tse, "TSE_SERIAL", None) if tse is not None else None
                sigz = getattr(r, "TSE_TA_SIGZ", None)
                if not serial or sigz is None or not tse_row_real(r):
                    continue
                k = (serial, sigz)
                if k in seen and seen[k] != (c.key, tx.bon_id, r.TSE_TANR):
                    f.add(9004, serial[:16] + "…", sigz, seen[k][1], tx.bon_id, closing=c.key, bon_id=tx.bon_id,
                          file="transactions_tse.csv", line=r.lineno)
                else:
                    seen[k] = (c.key, tx.bon_id, r.TSE_TANR)

    # 9503 start after end, 9505 clock drift POS vs TSE (one finding per receipt)
    for c in closings:
        for tx in c.txs.values():
            r = tx.rec
            if r.BON_START is not None and r.BON_ENDE is not None and r.BON_START.utc() > r.BON_ENDE.utc() + ORDER_SLACK:
                f.add(9503, tx.bon_id, "BON_START", r.BON_START.raw, "BON_ENDE", r.BON_ENDE.raw,
                      closing=c.key, bon_id=tx.bon_id, file="transactions.csv", line=r.lineno,
                      field="BON_START / BON_ENDE", found=f"{r.BON_START.raw} / {r.BON_ENDE.raw}",
                      expected="@exp_start_before_end")
            for t in tx.tse:
                if not tse_row_real(t):
                    continue
                s, e = getattr(t, "TSE_TA_START", None), getattr(t, "TSE_TA_ENDE", None)
                if s is not None and s.dt.year < 2000:
                    s = None                       # placeholder start time (no StartTransaction time exported)
                if s is not None and e is not None and s.as_if_utc() > e.as_if_utc() + ORDER_SLACK:
                    f.add(9503, tx.bon_id, "TSE_TA_START", s.raw, "TSE_TA_ENDE", e.raw,
                          closing=c.key, bon_id=tx.bon_id, file="transactions_tse.csv", line=t.lineno,
                          field="TSE_TA_START / TSE_TA_ENDE", found=f"{s.raw} / {e.raw}",
                          expected="@exp_start_before_end")
                if e is not None and r.BON_ENDE is not None:
                    d = abs(r.BON_ENDE.utc() - e.as_if_utc())
                    if d > DRIFT:
                        minutes = f"{d.total_seconds() / 60:.1f}"
                        f.add(9505, tx.bon_id, r.BON_ENDE.raw, e.raw, minutes, closing=c.key, bon_id=tx.bon_id,
                              file="transactions.csv", line=r.lineno, field="BON_ENDE / TSE_TA_ENDE",
                              found=f"{r.BON_ENDE.raw} / {e.raw}", expected="@exp_max_drift")
