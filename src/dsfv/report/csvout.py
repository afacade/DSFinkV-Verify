"""CSV outputs: one row per issue group (summary) and one row per finding. UTF-8 with BOM for Excel."""
from __future__ import annotations

import csv

_FORMULA_START = ("=", "+", "@", "\t", "\r")


def safe(v):
    """Neutralise spreadsheet formulas in text taken from the export (CSV injection)."""
    if v is None:
        return ""
    s = str(v)
    if s.startswith(_FORMULA_START) or (s.startswith("-") and len(s) > 1 and not (s[1].isdigit() or s[1] == ".")):
        return "'" + s
    return s


def _write(path, header, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, delimiter=";", quoting=csv.QUOTE_MINIMAL)
        w.writerow(header)
        for r in rows:
            w.writerow([safe(x) for x in r])


def write_summary(view, path):
    L = view["L"]
    header = [L["col_sev"], L["col_code"], L["col_title"], L["col_field"], L["col_file"], L["col_cause"],
              L["col_count"], L["col_closings"], L["col_date"], L["col_risk"], L["col_scope"],
              L["col_meaning"], L["col_action"], L["col_owner"], L["col_example"]]
    rows = []
    for g in view["groups"] + view["not_checked"]:
        ex = g["examples"][0] if g["examples"] else None
        rows.append([g["sev_label"], g["code"], g["title"], g["field"], g["file"], g["cause"], g["count"],
                     g["n_closings"], g["dates"], g["risk_label"], g["scope_text"], g["meaning"], g["action"],
                     g["owner"], (ex["message"] + (f" ({ex['location']})" if ex["location"] else "")) if ex else ""])
    _write(path, header, rows)


FINDING_COLS = ("sev_label", "code", "title", "message", "file", "line", "kasse", "z_nr", "closing_date",
                "bon_id", "pos", "when", "field_shown", "found", "expected", "tse", "cause", "count")


def finding_header(L):
    return [L["col_sev"], L["col_code"], L["col_title"], L["col_message"], L["col_file"], L["col_line"],
            "Z_KASSE_ID", "Z_NR", L["col_closing_date"], "BON_ID", "POS_ZEILE", L["col_receipt_time"],
            L["col_field"], L["col_found"], L["col_expected"], "TSE_ID", L["col_cause"], L["col_count"]]


def write_findings(view, path):
    """Same findings as the XLSX (sheets.kept_codes): errors below 1000, found more than 4 times."""
    from .sheets import kept_codes
    keep = kept_codes(view)
    _write(path, finding_header(view["L"]),
           ([r[c] for c in FINDING_COLS] for r in view["findings"] if r["code"] in keep))
