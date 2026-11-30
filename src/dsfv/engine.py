"""Runs the stages in order and builds the language-neutral result (result.json)."""
from __future__ import annotations

import hashlib
import time
import traceback
from datetime import datetime, timezone

from . import __version__
from .arithmetic import DEFAULT_TOL, check_closing
from .assembly import assemble
from .certs import check_certificates
from .extended import check_extended
from .enrich import enrich
from .findings import Findings
from .loader import load_tables
from .numbers import fmt
from .schema import load_schema
from .source import Source, open_source
from .tsesig import check_signatures

PROFILES = ("full", "lenient", "quick")
DEFAULT_VERSION = (2, 4)


class Context:
    def __init__(self, profile="full", version=None, cap=2000):
        if profile not in PROFILES:
            raise ValueError(f"profile must be one of {PROFILES}")
        self.profile = profile
        self.schema = load_schema()
        self.findings = Findings(cap=cap)
        self.version = version or DEFAULT_VERSION
        self.version_source = "override" if version else "assumed"
        self.tz_missing = {}
        self.files_read = []
        self.file_rows = {}         # file label (path in the export) -> (table, first, end) in tables[table]
        self.tse_stats = {}
        self.tse_contexts = {}
        self.cert_info = []
        self.timings = {}
        self.progress = None        # optional callback(stage, done, total) for the web UI


def run_check(path, profile: str = "full", version=None, jobs=None, tolerances=None, log=None,
              progress=None, notes=()) -> dict:
    """Check one export (a path or an opened Source). Returns the result dict (see docs/output/report.md).

    progress(stage, done, total) is called when a stage starts (done/total None) and during signatures.
    notes are (code, params) findings from input discovery (9908, 9511), added to this export's result.
    """
    started = datetime.now(timezone.utc)
    ctx = Context(profile=profile, version=version)
    ctx.progress = progress
    for code, params in notes:
        ctx.findings.add(code, *params)
    t0 = time.perf_counter()

    def stage(name, fn, *args, guard=False):
        if progress:
            progress(name, None, None)
        t = time.perf_counter()
        try:
            out = fn(*args)
        except Exception:
            if not guard:
                raise
            # a later stage failing must not lose the findings so far (code 100)
            ctx.findings.add(100, f"{name}: " + traceback.format_exc(limit=3)[-300:])
            if log:
                log(f"{name}: FAILED\n{traceback.format_exc()}")
            out = None
        ctx.timings[name] = round(time.perf_counter() - t, 3)
        if log:
            log(f"{name}: {ctx.timings[name]:.2f}s")
        return out

    source = path if isinstance(path, Source) else open_source(path)
    tables = stage("read+validate", load_tables, source, ctx)
    closings = stage("assemble", assemble, tables, ctx)

    def arith():
        for c in closings:
            if not c.checkable:
                continue
            try:
                check_closing(c, ctx, tolerances or DEFAULT_TOL)
            except Exception:  # never let one closing stop the run (code 100)
                ctx.findings.add(100, traceback.format_exc(limit=3)[-300:], closing=c.key)
                if log:
                    log(f"arithmetic {c.key}: FAILED\n{traceback.format_exc()}")
    stage("arithmetic", arith, guard=True)
    items = []
    if profile != "quick":
        items = stage("signatures", check_signatures, closings, ctx, jobs, guard=True) or []
        stage("certificates", check_certificates, closings, ctx, guard=True)
    stage("extended", check_extended, closings, ctx, guard=True)
    stage("enrich", enrich, ctx.findings, closings, tables, ctx.file_rows, guard=True)
    ctx.timings["total"] = round(time.perf_counter() - t0, 3)
    return build_result(source, ctx, closings, items, started)


def _input_hash(source, ctx) -> str:
    h = hashlib.sha256()
    for fr in sorted(ctx.files_read, key=lambda x: x["name"]):
        data = source.read(fr["name"])
        fr["sha256"] = hashlib.sha256(data).hexdigest()
        h.update(fr["name"].encode() + b"\0" + bytes.fromhex(fr["sha256"]))
    return h.hexdigest()


def build_result(source, ctx, closings, items, started) -> dict:
    f = ctx.findings
    # per-closing status from findings
    status = {}
    for fd in f.items:
        if fd.closing is not None:
            status.setdefault(fd.closing, set()).add(fd.code)
    sig_by_closing = {}
    for it in items:
        s = sig_by_closing.setdefault(it.closing.key, [0, 0])
        if it.result is not None and it.result >= 0:
            s[0] += 1
        else:
            s[1] += 1
    closings_out = []
    entity = {}
    n_tx = n_lines = 0
    for c in closings:
        h = c.head
        if not entity:
            entity = {"name": getattr(h, "NAME", None), "street": getattr(h, "STRASSE", None),
                      "zip": getattr(h, "PLZ", None), "city": getattr(h, "ORT", None),
                      "stnr": getattr(h, "STNR", None), "ustid": getattr(h, "USTID", None)}
        n_tx += len(c.txs)
        n_lines += sum(len(tx.lines) for tx in c.txs.values())
        revenue = sum(tx.rec.UMS_BRUTTO or 0 for tx in c.txs.values() if tx.is_beleg)
        bdate = getattr(h, "Z_BUCHUNGSTAG", None)
        sig = sig_by_closing.get(c.key, [0, 0])
        closings_out.append({
            "key": list(c.key), "kasse": c.key[0], "z_nr": c.key[2], "erstellung": c.key[1],
            "date": (bdate.raw[:10] if bdate is not None else (c.key[1] or "")[:10]),
            "checkable": c.checkable, "receipts": len(c.txs), "revenue": fmt(revenue, 2),
            "cash_total": fmt(h.Z_SE_BARZAHLUNGEN, 2) if getattr(h, "Z_SE_BARZAHLUNGEN", None) is not None else None,
            "signatures_valid": sig[0], "signatures_invalid": sig[1],
            "codes": sorted(status.get(c.key, ())),
        })
    registers = sorted({(getattr(c.register, "KASSE_SERIENNR", None) or "", getattr(c.register, "KASSE_BRAND", None) or "",
                         getattr(c.register, "KASSE_SW_BRAND", None) or "") for c in closings if c.register is not None})
    tses = []
    seen_serial = set()
    for c in closings:
        for tid, row in c.tses.items():
            s = getattr(row, "TSE_SERIAL", None)
            if s and s not in seen_serial:
                seen_serial.add(s)
                tses.append({"serial": s, "algo": getattr(row, "TSE_SIG_ALGO", None),
                             "time_format": getattr(row, "TSE_ZEITFORMAT", None)})
    dates = sorted(co["date"] for co in closings_out if co["date"])
    ok = sum(1 for it in items if it.result is not None and it.result >= 0)
    return {
        "schema": "dsfv-result/1",
        "tool": {"name": "SuperVerify", "version": __version__, "ruleset": "dsfinvk-2.x@1"},
        "run": {"started": started.isoformat(), "profile": ctx.profile, "online_checks": False,
                "timings": ctx.timings},
        "input": {"path": source.label, "sha256": _input_hash(source, ctx),
                  "dsfinvk_version": ".".join(map(str, ctx.version)), "version_source": ctx.version_source,
                  "files": ctx.files_read},
        "entity": entity,
        "registers": [{"serial": r[0], "brand": r[1], "software": r[2]} for r in registers],
        "tses": tses,
        "period": {"from": dates[0] if dates else None, "to": dates[-1] if dates else None},
        "stats": {"closings": len(closings), "transactions": n_tx, "lines": n_lines,
                  "signatures_checked": len(items), "signatures_valid": ok,
                  "signatures_invalid": len(items) - ok, "findings_total": sum(f.total.values()),
                  "findings_by_code": {str(k): v for k, v in sorted(f.total.items())},
                  "findings_not_listed": {str(k): v for k, v in sorted(f.suppressed.items())}},
        "tse_stats": ctx.tse_stats,
        "certificates": ctx.cert_info,
        "closings": closings_out,
        "findings": [fd.to_dict() for fd in sorted(f.items, key=_sort_key)],
        "groups": _groups(f, closings_out),
    }


def _groups(f, closings_out) -> list:
    """Exact counts per (code, cause, field, file), with the closings and dates they affect."""
    date_of = {tuple(co["key"]): co["date"] for co in closings_out}
    out = []
    for (code, cause, field, file), (count, cks) in f.groups.items():
        dates = sorted(d for d in (date_of.get(k) for k in cks) if d)
        out.append({"code": code, "cause": cause, "field": field, "file": file, "count": count,
                    "closings": sorted([list(k) for k in cks], key=lambda k: (k[0] or "", _znr(k[2]), k[1] or "")),
                    "from": dates[0] if dates else None, "to": dates[-1] if dates else None})
    out.sort(key=lambda g: (g["code"], g["file"] or "", g["field"] or "", g["cause"] or ""))
    return out


def _sort_key(fd):
    return (fd.closing[0] if fd.closing else "", _znr(fd.closing[2]) if fd.closing else -1,
            fd.file or "", fd.line or 0, fd.code)


def _znr(z):
    return int(z) if z and z.isdigit() else -1
