"""XLSX workbook: Summary, one sheet per code, Closings, TSE & certificates, Run info.

The content comes from sheets.build_sheets(view), the same data the browser shows; this module only lays it out.
"""
from __future__ import annotations

import xlsxwriter

from .sheets import build_sheets

FILL = {"red": "#F8D7D5", "yellow": "#FFF1C2", "green": "#DDF0DE", "grey": "#EEEEEE"}
STATUS_LIGHT = {"E": "red", "W": "yellow", "ok": "green", "none": "grey"}
MAX_CELL = 32000          # Excel limit is 32 767 characters per cell


def _s(v):
    if v is None:
        return ""
    s = str(v)
    return s if len(s) <= MAX_CELL else s[:MAX_CELL] + "…"


def write(view: dict, path: str) -> None:
    sheets = build_sheets(view)
    # strings are never turned into formulas or links: values come from the export
    wb = xlsxwriter.Workbook(path, {"strings_to_formulas": False, "strings_to_urls": False,
                                    "strings_to_numbers": False})
    F = _formats(wb)
    by_id = {s["id"]: s for s in sheets}
    written = {}
    for s in sheets:
        if s["kind"] == "summary":
            written[s["id"]] = _summary(wb, F, s, by_id)
        elif s["id"].startswith("code-"):
            written[s["id"]] = _code_sheet(wb, F, s)
        elif s["id"] == "closings":
            written[s["id"]] = _closings(wb, F, s)
        elif s["id"] == "tse":
            written[s["id"]] = _tse(wb, F, s)
        elif s["id"] == "run":
            written[s["id"]] = _run(wb, F, s)
    for sid in ("summary", "closings", "tse", "run"):
        sheet = written.get(sid)
        if sheet is not None:
            sheet.set_landscape()
            sheet.set_paper(9)            # A4
    for sid in ("closings", "tse", "run"):
        written[sid].fit_to_pages(1, 0)   # narrow sheets: one page wide when printed (the HTML is the print report)
    written["closings"].repeat_rows(0)
    wb.close()


def _formats(wb):
    F = {"bold": wb.add_format({"bold": True}), "h1": wb.add_format({"bold": True, "font_size": 14}),
         "head": wb.add_format({"bold": True, "bg_color": "#E9ECEF", "border": 1, "text_wrap": True, "valign": "top"}),
         "wrap": wb.add_format({"text_wrap": True, "valign": "top"}), "top": wb.add_format({"valign": "top"}),
         "money": wb.add_format({"num_format": "#,##0.00"})}
    F["light"] = {k: wb.add_format({"bg_color": v, "bold": True, "valign": "top", "text_wrap": True})
                  for k, v in FILL.items()}
    F["sev"] = {"E": wb.add_format({"font_color": "#B71C1C", "bold": True, "valign": "top"}),
                "W": wb.add_format({"font_color": "#8A5A00", "bold": True, "valign": "top"}),
                "I": wb.add_format({"font_color": "#0B5394", "valign": "top"})}
    return F


def _summary(wb, F, s, by_id):
    ws = wb.add_worksheet(s["name"])
    table = s["tables"][0]
    cols = table["columns"]
    for j, c in enumerate(cols):
        ws.set_column(j, j, 40 if j == 0 else c["width"])     # column A also holds the header labels
    last = len(cols) - 1

    def line(r, label, val, fmt=None):
        ws.write_string(r, 0, _s(label), F["bold"])
        ws.merge_range(r, 1, r, last, _s(val), fmt or F["wrap"])

    r = 0
    ws.write_string(r, 0, s["title"], F["h1"])
    r += 2
    for label, val in s["info"]:
        line(r, label, val)
        r += 1
    r += 1
    v = s["verdict"]
    line(r, v["label"], v["text"], F["light"][v["light"]])
    r += 1
    for a in s["areas"]:
        line(r, a["label"], a["text"], F["light"][a["light"]])
        r += 1
    r += 1
    ws.write_string(r, 0, s["key_figures_title"], F["h1"])
    r += 1
    for label, val in s["key_figures"]:
        line(r, label, val)
        r += 1
    r += 1
    ws.write_string(r, 0, s["issues_title"], F["h1"])
    r += 1
    for j, c in enumerate(cols):
        ws.write_string(r, j, c["label"], F["head"])
    r += 1
    for row in table["rows"]:
        for j, (c, v) in enumerate(zip(cols, row)):
            if c["type"] == "sev":
                ws.write_string(r, j, _s(v["t"]), F["sev"].get(v["sev"], F["top"]))
            elif c["type"] == "code":
                if v["sheet"] in by_id:
                    ws.write_url(r, j, f"internal:'{by_id[v['sheet']]['name']}'!A1", string=str(v["t"]))
                else:
                    ws.write_number(r, j, v["t"], F["top"])
            elif isinstance(v, int):
                ws.write_number(r, j, v, F["top"])
            else:
                ws.write_string(r, j, _s(v), F["wrap"])
        r += 1
    if not table["rows"]:
        ws.write_string(r, 0, s["no_issues"])
        r += 1
    r += 1
    ws.merge_range(r, 0, r, last, s["disclaimer"], F["wrap"])
    ws.set_row(r, 45)
    return ws


def _code_sheet(wb, F, s):
    sh = wb.add_worksheet(s["name"])
    table = s["tables"][0]
    cols, rows = table["columns"], table["rows"]
    sh.write_string(0, 0, s["title"], F["sev"].get(s["sev"], F["bold"]))
    for j, c in enumerate(cols):
        sh.write_string(1, j, c["label"], F["head"])
        sh.set_column(j, j, c["width"])
    for i, row in enumerate(rows, start=2):
        for j, (c, v) in enumerate(zip(cols, row)):
            if c["type"] == "int" and isinstance(v, int):
                sh.write_number(i, j, v)
            else:
                sh.write_string(i, j, _s(v))
    sh.autofilter(1, 0, max(len(rows) + 1, 2), len(cols) - 1)
    sh.freeze_panes(2, 0)
    return sh


def _closings(wb, F, s):
    wc = wb.add_worksheet(s["name"])
    table = s["tables"][0]
    cols, rows = table["columns"], table["rows"]
    for j, c in enumerate(cols):
        wc.write_string(0, j, c["label"], F["head"])
        if c["width"]:
            wc.set_column(j, j, c["width"])
    for i, row in enumerate(rows, start=1):
        for j, (c, v) in enumerate(zip(cols, row)):
            t = c["type"]
            if t == "int":
                wc.write_number(i, j, v)
            elif t == "money":
                try:
                    wc.write_number(i, j, float(v), F["money"])
                except (TypeError, ValueError):
                    wc.write_string(i, j, _s(v))
            elif t == "status":
                wc.write_string(i, j, v["t"], F["light"][STATUS_LIGHT[v["s"]]])
            else:
                wc.write_string(i, j, _s(v))
    wc.autofilter(0, 0, max(len(rows), 1), len(cols) - 1)
    wc.freeze_panes(1, 0)
    return wc


def _tse(wb, F, s):
    wt = wb.add_worksheet(s["name"])
    tses, certs = s["tables"]
    for j, c in enumerate(tses["columns"]):
        wt.write_string(0, j, c["label"], F["head"])
    i = 1
    for row in tses["rows"]:
        for j, (c, v) in enumerate(zip(tses["columns"], row)):
            if c["type"] == "int":
                wt.write_number(i, j, v)
            else:
                wt.write_string(i, j, _s(v), F["wrap"] if c["key"] == "causes" else None)
        i += 1
    i += 1
    for j, c in enumerate(certs["columns"]):
        wt.write_string(i, j, c["label"], F["head"])
    for row in certs["rows"]:
        i += 1
        for j, (c, v) in enumerate(zip(certs["columns"], row)):
            if c["type"] == "int":
                wt.write_number(i, j, v)
            else:
                wt.write_string(i, j, _s(v), F["wrap"] if c["key"] == "subject" else None)
    for j, w in ((0, 66), (1, 24), (2, 50)):
        wt.set_column(j, j, w)
    wt.set_column(3, 6, 16)
    return wt


def _run(wb, F, s):
    wr = wb.add_worksheet(s["name"])
    settings, files = s["tables"]
    for j, c in enumerate(settings["columns"]):
        wr.write_string(0, j, c["label"], F["head"])
    i = 1
    for k, v in settings["rows"]:
        wr.write_string(i, 0, _s(k))
        if isinstance(v, (int, float)):
            wr.write_number(i, 1, v)
        else:
            wr.write_string(i, 1, _s(v))
        i += 1
    i += 1
    for j, c in enumerate(files["columns"]):
        wr.write_string(i, j, c["label"], F["head"])
    for row in files["rows"]:
        i += 1
        for j, v in enumerate(row):
            wr.write_string(i, j, _s(v))
    wr.set_column(0, 0, 40)
    wr.set_column(1, 1, 70)
    return wr
