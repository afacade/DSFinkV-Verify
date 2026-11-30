"""The content of the findings workbook as plain data: one definition for the XLSX file and the browser table.

build_sheets(view) returns a list of sheets. Every sheet has an id, a tab name and a kind:

- "summary": header lines, verdict, area lights, key figures, the issue table and the disclaimer
- "table":   one or more tables (columns + rows)

A table is {"columns": [{"key", "label", "width", "type"}], "rows": [[cell, ...], ...]}. Cell types:
text, int, money (number as string with "."), sev ({"t": label, "sev": "E|W|I"}),
status ({"t": symbol, "s": "E|W|ok|none"}), code ({"t": code, "sheet": sheet id or None}).
Values come from the export: the XLSX writer never turns them into formulas or links.
"""
from __future__ import annotations


def _col(key, label, width, typ="text"):
    return {"key": key, "label": label, "width": width, "type": typ}


NA = "—"


def _or_na(v):
    """An empty cell reads as missing data; most are values that do not apply to the finding (no receipt
    for a closing-level error, no line item for a receipt-level one, no cause found). Show them as a dash."""
    return NA if v is None or v == "" else v


# What the findings file (XLSX, the browser's Findings tab, findings CSV) lists: errors only, codes below 1000
# (no 1000s warnings, no 9000s audit checks), and only codes found more than 4 times. The HTML report, the
# dashboard, the summary CSV and result.json keep every finding; so do the verdict and the area lights.
FINDINGS_MAX_CODE = 1000
FINDINGS_MIN_COUNT = 5


def code_counts(view: dict) -> dict:
    """code -> number of findings (from the run's statistics, so the per-code row cap does not matter)."""
    st = (view.get("result") or {}).get("stats", {}).get("findings_by_code") or {}
    out = {int(c): int(n) for c, n in st.items()}
    for row in view["findings"]:
        out.setdefault(row["code"], 0)
    if not st:
        for row in view["findings"]:
            out[row["code"]] += 1
    return out


def in_findings_file(code, count) -> bool:
    return int(code) < FINDINGS_MAX_CODE and count >= FINDINGS_MIN_COUNT


def kept_codes(view: dict) -> set:
    counts = code_counts(view)
    for g in view["groups"] + view["not_checked"]:
        counts.setdefault(g["code"], g["count"])
    return {c for c, n in counts.items() if in_findings_file(c, n)}


def build_sheets(view: dict) -> list:
    L = view["L"]
    sheets = []
    keep = kept_codes(view)

    # ---------------------------------------------------------------- one sheet per code (built first: the
    # summary links to them)
    by_code = {}
    for row in view["findings"]:
        if row["code"] in keep:
            by_code.setdefault(row["code"], []).append(row)
    order = [g["code"] for g in view["groups"] + view["not_checked"]]
    order += [c for c in by_code if c not in order]
    seen = set()
    order = [c for c in order if c in by_code and not (c in seen or seen.add(c))]
    code_cols = [_col("file", L["col_file"], 22), _col("line", L["col_line"], 8, "int"), _col("z_nr", "Z_NR", 7),
                 _col("closing_date", L["col_closing_date"], 12), _col("bon_id", "BON_ID", 22),
                 _col("pos", "POS_ZEILE", 8), _col("when", L["col_receipt_time"], 20),
                 _col("field_shown", L["col_field"], 24), _col("found", L["col_found"], 40),
                 _col("expected", L["col_expected"], 40), _col("message", L["col_message"], 70),
                 _col("cause", L["col_cause"], 40)]
    code_sheets = []
    for code in order:
        rows = sorted(by_code[code], key=lambda r: (r["file"], r["line"] if isinstance(r["line"], int) else 0))
        first = rows[0]
        code_sheets.append({
            "id": f"code-{code}", "name": str(code), "kind": "table", "code": code, "sev": first["sev"],
            "title": f"{code} — {first['title']} ({len(rows)})", "short_title": first["title"],
            "tables": [{"columns": code_cols,
                        "rows": [[_or_na(r[c["key"]]) for c in code_cols] for r in rows]}],
        })
    sheet_of = {s["code"]: s["id"] for s in code_sheets}

    # ---------------------------------------------------------------- summary
    hd = view["header"]
    info = [(L["business"], hd["name"]), (L["address"], hd["address"]), (L["tax_ids"], hd["tax_ids"]),
            (L["registers"], hd["registers"]), (L["tses"], hd["tses"]), (L["period"], hd["period"]),
            (L["data"], hd["counts"]), (L["dsfinvk_version"], hd["version"]),
            (L["profile"], hd["profile"]), (L["online"], hd["online"]),
            (L["generated"], hd["generated"]), (L["tool"], hd["tool"]), (L["input_hash"], hd["sha256"])]
    counts = code_counts(view)
    left = {c: n for c, n in counts.items() if n and c not in keep}
    info.append((L["findings_scope"], L["findings_scope_text"]
                 .replace("{min}", str(FINDINGS_MIN_COUNT)).replace("{max}", str(FINDINGS_MAX_CODE))
                 .replace("{n}", str(sum(left.values()))).replace("{codes}", str(len(left)))))
    areas = []
    for a in view["areas"]:
        txt = a["light_text"] if a["light"] == "grey" else \
            f"{a['light_text']} ({L['sev']['E']}: {a['errors']} · {L['sev']['W']}: {a['warnings']})"
        areas.append({"label": a["label"], "text": txt, "light": a["light"]})
    issue_cols = [_col("sev", L["col_sev"], 7, "sev"), _col("code", L["col_code"], 7, "code"),
                  _col("title", L["col_title"], 34), _col("field", L["col_field"], 18),
                  _col("count", L["col_count"], 9, "int"), _col("closings", L["col_closings"], 9, "int"),
                  _col("dates", L["col_date"], 22), _col("risk", L["col_risk"], 16),
                  _col("cause", L["col_cause"], 30), _col("scope", L["col_scope"], 30),
                  _col("meaning", L["col_meaning"], 50), _col("action", L["col_action"], 50),
                  _col("owner", L["col_owner"], 20), _col("example", L["col_example"], 60)]
    issue_rows = []
    for g in view["groups"] + view["not_checked"]:
        if g["code"] not in keep:
            continue
        ex = g["examples"][0] if g["examples"] else None
        issue_rows.append([
            {"t": g["sev_label"], "sev": g["sev"]}, {"t": g["code"], "sheet": sheet_of.get(g["code"])},
            g["title"], _or_na(g["field"]), g["count"], g["n_closings"], _or_na(g["dates"]), g["risk_label"],
            _or_na(g["cause"]), _or_na(g["scope_text"]), g["meaning"], g["action"], g["owner"],
            (ex["message"] + (f" ({ex['location']})" if ex["location"] else "")) if ex else ""])
    sheets.append({
        "id": "summary", "name": L["sheet_summary"][:31], "kind": "summary", "title": L["report_title"],
        "info": info,
        "verdict": {"label": L["verdict"], "text": f"{view['overall_label']} — {view['overall_text']}",
                    "light": view["overall"]},
        "areas": areas,
        "key_figures_title": L["key_figures"], "key_figures": list(view["key_figures"]),
        "issues_title": L["top_issues"], "no_issues": L["no_issues"],
        "tables": [{"columns": issue_cols, "rows": issue_rows}],
        "disclaimer": L["disclaimer"],
    })
    sheets += code_sheets

    # ---------------------------------------------------------------- closings
    va = view["areas"]
    cl_cols = ([_col("date", L["col_date"], 11), _col("kasse", "Z_KASSE_ID", 16), _col("z_nr", "Z_NR", None),
                _col("erstellung", "Z_ERSTELLUNG", 26), _col("receipts", L["col_receipts"], 11, "int"),
                _col("revenue", L["col_revenue"], 11, "money"), _col("cash", L["col_cash"], 11, "money"),
                _col("sig_valid", L["tse_valid"], 11, "int"), _col("sig_invalid", L["tse_invalid"], 11, "int")]
               + [_col("area_" + a["area"], a["label"], 14, "status") for a in va]
               + [_col("issues", L["col_issues"], 14, "int")])
    cl_rows = []
    for c in view["closings"]:
        cl_rows.append([c["date_iso"], c["kasse"], c["z_nr"], c["erstellung"], c["receipts"], c["revenue"],
                        c["cash"], c["sig_valid"], c["sig_invalid"]]
                       + [{"t": c["symbols"][a["area"]], "s": c["status"][a["area"]]} for a in va]
                       + [c["issues"]])
    sheets.append({"id": "closings", "name": L["sheet_closings"][:31], "kind": "table",
                   "title": L["sheet_closings"], "tables": [{"columns": cl_cols, "rows": cl_rows}]})

    # ---------------------------------------------------------------- TSE & certificates
    tse_cols = [_col("serial", L["tse_serial"], 66), _col("algo", L["tse_algo"], 24),
                _col("closings", L["tse_closings"], 16, "int"), _col("ok", L["tse_valid"], 16, "int"),
                _col("fail", L["tse_invalid"], 16, "int"), _col("not_checked", L["tse_skipped"], 16, "int"),
                _col("causes", L["tse_causes"], 16)]
    tse_rows = [[t["serial"], t["algo"], t["closings"], t["ok"], t["fail"], t["not_checked"], t["causes"]]
                for t in view["tses"]]
    cert_cols = [_col("serial", L["tse_serial"], 66), _col("tse_id", "TSE_ID", 24),
                 _col("subject", L["cert_subject"], 50), _col("valid", L["cert_valid"], 16),
                 _col("chain", L["cert_chain"], 16, "int"), _col("status", L["col_status"], 16)]
    cert_rows = [[c["serial"], c["tse_id"], c["subject"], c["valid"], c["chain"], c["status"]] for c in view["certs"]]
    sheets.append({"id": "tse", "name": L["sheet_tse"][:31], "kind": "table", "title": L["sheet_tse"],
                   "tables": [{"columns": tse_cols, "rows": tse_rows}, {"columns": cert_cols, "rows": cert_rows}]})

    # ---------------------------------------------------------------- run info
    res = view["result"]
    run, inp, tool = res.get("run", {}), res.get("input", {}), res.get("tool", {})
    items = [(L["tool"], f"{tool.get('name')} {tool.get('version')}"), ("ruleset", tool.get("ruleset")),
             ("started (UTC)", run.get("started")), (L["profile"], run.get("profile")),
             (L["online"], L["word_yes"] if run.get("online_checks") else L["word_no"]),
             (L["dsfinvk_version"], f"{inp.get('dsfinvk_version')} ({inp.get('version_source')})"),
             ("path", inp.get("path")), (L["input_hash"], inp.get("sha256"))]
    for k, v in (run.get("timings") or {}).items():
        items.append((L["stage_time"].replace("{stage}", k), v))
    run_cols = [_col("setting", L["run_setting"], 40), _col("value", L["run_value"], 70, "auto")]
    file_cols = [_col("file", L["files_read"], 40), _col("sha256", "SHA-256", 70)]
    sheets.append({"id": "run", "name": L["sheet_run"][:31], "kind": "table", "title": L["sheet_run"],
                   "tables": [{"columns": run_cols, "rows": [[k, v] for k, v in items]},
                              {"columns": file_cols,
                               "rows": [[fr.get("name"), fr.get("sha256")] for fr in inp.get("files", [])]}]})
    return sheets
