"""Turns result.json into a localized view model shared by the HTML, XLSX and CSV renderers.

Rules (docs/output/report.md):
- groups = exact counts per (code, cause, field, file), sorted by audit risk, severity, count;
- area light: red = any risk H; yellow = any risk M, any error, or the area only partly checked;
  green = only low-risk warnings / notes; grey = area not checked (quick profile);
- TSE errors (areas signatures and certificates) are risk M at most (catalog.yaml, since 30 Nov 2026): they are
  usually a defect of the POS export (e.g. CUKCUK), not of the TSE data; a risk-H code with a known cause is
  labelled "cause found, fixable in the export";
- 9901 (cause summary) is folded into the 517 group and the TSE table, not listed as an issue of its own;
- systematic = the group hits >= 80 % of the receipts (or closings) it could hit.
"""
from __future__ import annotations

from collections import Counter, defaultdict

from .. import i18n
from ..enrich import display_field
from ..i18n import AREAS, dec, fill_ui, fmt_date, fmt_datetime, fmt_int, fmt_money, fmt_pct

RISK_ORDER = {"H": 0, "M": 1, "L": 2, "-": 3}
SEV_ORDER = {"E": 0, "W": 1, "I": 2}
LIGHT_ORDER = {"red": 0, "yellow": 1, "green": 2, "grey": 3}
SYMBOL = {"E": "✖", "W": "!", "ok": "✔", "none": "–"}
SYSTEMATIC_SHARE = 0.8
EXAMPLES = 3


def checked_areas(result) -> set:
    if result.get("run", {}).get("profile") == "quick":
        return {"structure", "sums", "completeness"}
    return set(AREAS)


def effective_risk(code, cause, m) -> str:
    return m["risk"]


FOLDED = {9901}       # shown through other groups, still listed in the findings sheet / CSV


def finding_sev(fd) -> str:
    return fd.get("sev") or i18n.meta(fd["code"])["sev"]


def location_text(fd, L, lang="en") -> str:
    bits = []
    if fd.get("file"):
        bits.append(fd["file"] + (f" {L['col_line'].lower()} {fd['line']}" if fd.get("line") else ""))
    if fd.get("closing"):
        bits.append(f"Z_NR {fd['closing'][2]}")
    if fd.get("bon_id") is not None:
        bits.append(f"BON_ID {fd['bon_id']}" + (f" ({fmt_datetime(fd['when'], lang)})" if fd.get("when") else ""))
    if fd.get("pos") is not None:
        bits.append(f"POS_ZEILE {fd['pos']}")
    if fd.get("field"):
        bits.append(fd["field"])
    return ", ".join(bits)


def _gkey(fd):
    return (fd["code"], fd.get("cause"), fd.get("field"), fd.get("file"))


def build_view(result: dict, lang: str) -> dict:
    i18n.check_lang(lang)
    L = i18n.ui(lang)
    stats = result.get("stats", {})
    closings = result.get("closings", [])
    findings = result.get("findings", [])
    areas_checked = checked_areas(result)
    receipts_of = {tuple(c["key"]): c.get("receipts", 0) for c in closings}
    date_of = {tuple(c["key"]): c.get("date") for c in closings}
    n_closings = len(closings)

    # ------------------------------------------------------------ findings (localized rows)
    rows = []
    listed_by_group = defaultdict(list)
    per_closing_count = Counter()
    for fd in findings:
        code = fd["code"]
        m = i18n.meta(code)
        sev = finding_sev(fd)
        row = {
            "sev": sev, "sev_label": L["sev"][sev], "code": code,
            "title": i18n.text(code, lang, "title"),
            "message": i18n.message(code, fd.get("params", []), lang),
            "file": fd.get("file") or "", "line": fd.get("line"),
            "kasse": fd["closing"][0] if fd.get("closing") else "",
            "z_nr": fd["closing"][2] if fd.get("closing") else "",
            "erstellung": fd["closing"][1] if fd.get("closing") else "",
            "bon_id": fd.get("bon_id") or "", "pos": fd.get("pos") if fd.get("pos") is not None else "",
            "field": fd.get("field") or "", "tse": fd.get("tse") or "",
            "cause": i18n.cause_text(fd.get("cause"), lang), "count": fd.get("count", 1),
            "area": m["area"], "owner": L["owner"].get(m["owner"], m["owner"]),
            "location": location_text(fd, L, lang),
            "when": fmt_datetime(fd.get("when"), lang),
            "closing_date": fmt_date(date_of.get(tuple(fd["closing"])) or fd["closing"][1], lang) if fd.get("closing") else "",
            "found": i18n.term(fd.get("found"), lang) if fd.get("found") is not None else "",
            "expected": i18n.term(fd.get("expected"), lang) if fd.get("expected") is not None else "",
            "field_shown": display_field(code, fd.get("field")),
        }
        rows.append(row)
        listed_by_group[_gkey(fd)].append(row)
        if fd.get("closing"):
            per_closing_count[tuple(fd["closing"])] += fd.get("count", 1)

    # ------------------------------------------------------------ groups
    groups = []
    for g in result.get("groups", []):
        code, cause = g["code"], g.get("cause")
        m = i18n.meta(code)
        listed = listed_by_group.get((code, cause, g.get("field"), g.get("file")), [])
        sev = listed[0]["sev"] if listed else m["sev"]
        risk = effective_risk(code, cause, m)
        gcl = [tuple(k) for k in g.get("closings", [])]
        scope = None
        if not m["env"] and g["count"] >= 5:
            if any(r["bon_id"] for r in listed):
                denom = sum(receipts_of.get(k, 0) for k in gcl)
                if denom and g["count"] / denom >= SYSTEMATIC_SHARE:
                    scope = "systematic"
                elif denom:
                    scope = "isolated"
            elif len(gcl) >= 3 and n_closings and len(gcl) / n_closings >= SYSTEMATIC_SHARE:
                scope = "systematic"
        listed_count = sum(r["count"] for r in listed)
        date_from, date_to = g.get("from"), g.get("to")
        groups.append({
            "code": code, "sev": sev, "sev_label": L["sev"][sev], "risk": risk,
            "risk_label": L["risk_explained"] if (cause and risk == "H") else L["risk"][risk],
            "area": m["area"], "env": m["env"],
            "title": i18n.text(code, lang, "title"),
            "cause": i18n.cause_text(cause, lang), "cause_key": cause,
            "count": g["count"], "count_text": fmt_int(g["count"], lang),
            "n_closings": len(gcl),
            "dates": (fmt_date(date_from, lang) + ("" if date_to == date_from else " – " + fmt_date(date_to, lang)))
            if date_from else "",
            "field": g.get("field") or "", "file": g.get("file") or "",
            "meaning": i18n.text(code, lang, "explain"),
            "action": i18n.cause_action(cause, lang) or i18n.text(code, lang, "action"),
            "owner": L["owner"].get(m["owner"], m["owner"]),
            "scope": scope, "scope_text": L["scope_" + scope] if scope else "",
            "examples": [{"message": r["message"],
                          "location": "" if r["file"] and r["file"] in r["message"] else r["location"]}
                         for r in listed[:EXAMPLES]],
            "more": max(0, len(listed) - EXAMPLES),
            "not_listed": max(0, g["count"] - listed_count),
        })
    groups.sort(key=lambda x: (RISK_ORDER.get(x["risk"], 9), SEV_ORDER.get(x["sev"], 9), -x["count"], x["code"]))

    # ------------------------------------------------------------ area lights
    worst = {a: "green" for a in AREAS}
    partial = set()
    counts = {a: Counter() for a in AREAS}
    for g in groups:
        a = g["area"]
        if a not in worst:
            continue
        if g["env"]:
            partial.add(a)
            continue
        counts[a][g["sev"]] += g["count"]
        if g["risk"] == "H":
            level = "red"
        elif g["risk"] == "M" or g["sev"] == "E":
            level = "yellow"
        else:
            level = "green"
        if LIGHT_ORDER[level] < LIGHT_ORDER[worst[a]]:
            worst[a] = level
    for a in partial:
        if worst[a] == "green":
            worst[a] = "yellow"
    areas = []
    for a in AREAS:
        light = worst[a] if a in areas_checked else "grey"
        areas.append({"area": a, "label": L["areas"][a], "light": light, "light_text": L["lights"][light],
                      "errors": counts[a]["E"], "warnings": counts[a]["W"], "partial": a in partial})
    lit = [x["light"] for x in areas if x["light"] != "grey"]
    overall = min(lit, key=lambda v: LIGHT_ORDER[v]) if lit else "grey"

    # ------------------------------------------------------------ key figures
    by_sev = Counter()
    for code, n in stats.get("findings_by_code", {}).items():
        by_sev[i18n.meta(int(code))["sev"]] += n
    sums_bad = set()
    for c in closings:
        for code in c.get("codes", []):
            m = i18n.meta(code)
            if m["area"] == "sums" and m["sev"] == "E":
                sums_bad.add(tuple(c["key"]))
    checkable = [c for c in closings if c.get("checkable", True)]
    sums_ok = sum(1 for c in checkable if tuple(c["key"]) not in sums_bad)
    sig_checked, sig_valid = stats.get("signatures_checked", 0), stats.get("signatures_valid", 0)
    sig_on = "signatures" in areas_checked
    key_figures = [
        (L["kf_signatures"], fill_ui(L["kf_signatures_val"], valid=fmt_int(sig_valid, lang),
                                     checked=fmt_int(sig_checked, lang), pct=fmt_pct(sig_valid, sig_checked, lang))
         if sig_on else L["lights"]["grey"]),
        (L["kf_not_signed"], fmt_int(max(0, stats.get("transactions", 0) - sig_checked), lang)
         if sig_on else L["lights"]["grey"]),
        (L["kf_sums"], fill_ui(L["kf_sums_val"], ok=fmt_int(sums_ok, lang), total=fmt_int(len(closings), lang))),
        (L["kf_issues"], fill_ui(L["kf_issues_val"], E=fmt_int(by_sev["E"], lang), W=fmt_int(by_sev["W"], lang),
                                 I=fmt_int(by_sev["I"], lang))),
    ]

    # ------------------------------------------------------------ closings table
    closing_rows = []
    for c in closings:
        st = {}
        for a in AREAS:
            st[a] = "ok" if a in areas_checked else "none"
        if not c.get("checkable", True):
            st = {a: "none" for a in AREAS}
            st["structure"] = "E"
        for code in c.get("codes", []):
            m = i18n.meta(code)
            if m["env"] or st.get(m["area"]) == "none":
                continue
            cur = st[m["area"]]
            if m["sev"] == "E" or (cur != "E" and m["sev"] == "W"):
                st[m["area"]] = "E" if m["sev"] == "E" else "W"
        closing_rows.append({
            "date": fmt_date(c.get("date"), lang), "date_iso": c.get("date") or "",
            "kasse": c.get("kasse") or "", "z_nr": c.get("z_nr") or "",
            "erstellung": c.get("erstellung") or "",
            "receipts": c.get("receipts", 0), "receipts_text": fmt_int(c.get("receipts", 0), lang),
            "revenue": c.get("revenue"), "revenue_text": fmt_money(c.get("revenue"), lang),
            "cash": c.get("cash_total"), "cash_text": fmt_money(c.get("cash_total"), lang),
            "sig_valid": c.get("signatures_valid", 0), "sig_invalid": c.get("signatures_invalid", 0),
            "status": st, "symbols": {a: SYMBOL[v] for a, v in st.items()},
            "issues": per_closing_count.get(tuple(c["key"]), 0),
        })

    # ------------------------------------------------------------ not checked
    not_checked = [g for g in groups if g["env"]]
    skipped_areas = [L["areas"][a] for a in AREAS if a not in areas_checked]

    # ------------------------------------------------------------ TSEs and certificates
    tse_rows = {}
    for key, s in (result.get("tse_stats") or {}).items():
        serial = s.get("serial") or key
        r = tse_rows.setdefault(serial, {"serial": serial, "algo": s.get("algo") or "", "ok": 0, "fail": 0,
                                         "skipped": 0, "blocked": 0, "explained": 0, "causes": Counter(),
                                         "closings": 0, "keys": set()})
        r["closings"] += 1
        r["keys"].add(key)
        for k in ("ok", "fail", "skipped", "blocked", "explained"):
            r[k] += s.get(k, 0) or 0
        for cname, n in (s.get("causes") or {}).items():
            r["causes"][cname] += n
    serial_of_key = {k: r["serial"] for r in tse_rows.values() for k in r["keys"]}
    tses = []
    for r in tse_rows.values():
        tses.append({"serial": r["serial"], "algo": r["algo"], "closings": r["closings"],
                     "ok": r["ok"], "fail": r["fail"], "not_checked": r["skipped"] + r["blocked"],
                     "causes": "; ".join(f"{i18n.cause_text(c, lang)} ({fmt_int(n, lang)})"
                                         for c, n in r["causes"].most_common())})
    certs = []
    for e in result.get("certificates") or []:
        ck = e.get("closing") or ["", "", ""]
        serial = serial_of_key.get(f"{ck[0]}|{ck[2]}|{e.get('tse_id')}", "")
        chain = e.get("certs") or []
        leaf = chain[0] if chain else {}
        certs.append({"serial": serial, "tse_id": e.get("tse_id"),
                      "subject": leaf.get("subject", ""),
                      "valid": (fmt_date(leaf.get("not_before"), lang) + " – " + fmt_date(leaf.get("not_after"), lang))
                      if leaf else "",
                      "chain": len(chain), "status": L["cert_status"].get(e.get("status"), e.get("status") or "")})

    # ------------------------------------------------------------ header
    ent = result.get("entity") or {}
    run, inp, tool = result.get("run", {}), result.get("input", {}), result.get("tool", {})
    period = result.get("period") or {}
    address = ", ".join(x for x in [ent.get("street"), " ".join(x for x in [ent.get("zip"), ent.get("city")] if x)] if x)
    header = {
        "name": ent.get("name") or "",
        "address": address,
        "tax_ids": " / ".join(x for x in [ent.get("stnr"), ent.get("ustid")] if x),
        "registers": ", ".join(" ".join(x for x in [r.get("serial"), f"({r.get('brand')}, {r.get('software')})"
                                                   if r.get("brand") or r.get("software") else ""] if x)
                               for r in result.get("registers", [])),
        "tses": ", ".join(f"{(t.get('serial') or '')[:16]}… ({t.get('algo') or '?'})" for t in result.get("tses", [])),
        "period": (fmt_date(period.get("from"), lang) + " – " + fmt_date(period.get("to"), lang)) if period.get("from") else "",
        "counts": fill_ui(L["counts"], closings=fmt_int(stats.get("closings", 0), lang),
                          receipts=fmt_int(stats.get("transactions", 0), lang), lines=fmt_int(stats.get("lines", 0), lang)),
        "version": f"{inp.get('dsfinvk_version', '')} ({L['version_source'].get(inp.get('version_source'), inp.get('version_source', ''))})",
        "profile": L["profiles"].get(run.get("profile"), run.get("profile", "")),
        "online": L["online_no"],
        "tool": f"{tool.get('name', 'SuperVerify')} {tool.get('version', '')} · {tool.get('ruleset', '')}",
        "generated": fmt_date(run.get("started"), lang) + " " + (run.get("started") or "")[11:16] + " UTC",
        "duration": dec(f"{(run.get('timings') or {}).get('total', 0):.1f}", lang) + " s",
        "sha256": inp.get("sha256", ""),
        "path": inp.get("path", ""),
    }
    return {
        "lang": lang, "L": L, "header": header, "areas": areas, "overall": overall,
        "overall_text": L["overall_text"][overall], "overall_label": L["lights"][overall],
        "key_figures": key_figures, "groups": [g for g in groups if not g["env"] and g["code"] not in FOLDED],
        "not_checked": not_checked, "skipped_areas": skipped_areas,
        "closings": closing_rows, "tses": tses, "certs": certs, "findings": rows,
        "result": result,
    }


def exit_code(result: dict) -> int:
    """0 = clean, 1 = warnings only, 2 = errors (docs/01-architecture.md). Notes (I) do not count."""
    sev = Counter()
    for code, n in result.get("stats", {}).get("findings_by_code", {}).items():
        sev[i18n.meta(int(code))["sev"]] += n
    if sev["E"]:
        return 2
    if sev["W"]:
        return 1
    return 0
