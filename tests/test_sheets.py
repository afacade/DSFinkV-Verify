"""The findings workbook as data (build_sheets): the browser grid and the XLSX file show the same thing."""
import os

import openpyxl
import pytest

from dsfv import i18n
from dsfv.engine import run_check
from dsfv.report import build_view, xlsx
from dsfv.report.sheets import build_sheets
from dsfv.synth import generate

CELL_TYPES = {"text", "int", "money", "sev", "status", "code", "auto"}


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    """A small export with real findings: TSE rows removed (528) and trailing delimiters (9510)."""
    folder = str(tmp_path_factory.mktemp("export"))
    generate(folder, days=6, receipts_per_day=4, seed=5)
    tse = os.path.join(folder, "transactions_tse.csv")
    with open(tse, encoding="utf-8") as fh:
        head = fh.readline()
    with open(tse, "w", encoding="utf-8") as fh:
        fh.write(head)
    p = os.path.join(folder, "location.csv")
    with open(p, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("\n".join(l + ";" for l in lines) + "\n")
    return run_check(folder, profile="full", log=lambda *_: None)


@pytest.fixture(scope="module", params=i18n.LANGS)
def view(request, result):
    return build_view(result, request.param)


def test_has_findings(result):
    codes = {f["code"] for f in result["findings"]}
    assert 528 in codes


def test_structure(view):
    sheets = build_sheets(view)
    ids = [s["id"] for s in sheets]
    assert ids[0] == "summary" and ids[-3:] == ["closings", "tse", "run"]
    assert len(ids) == len(set(ids))
    names = [s["name"] for s in sheets]
    assert len(names) == len(set(names)) and all(len(n) <= 31 for n in names)   # Excel limits
    for s in sheets:
        for t in s.get("tables", []):
            assert all(c["type"] in CELL_TYPES for c in t["columns"])
            assert all(len(r) == len(t["columns"]) for r in t["rows"])


def test_code_sheets_match_findings(view, result):
    sheets = build_sheets(view)
    code_sheets = [s for s in sheets if s["id"].startswith("code-")]
    per_code = {}
    for f in result["findings"]:
        per_code[f["code"]] = per_code.get(f["code"], 0) + 1
    # the findings file lists every error below 1000, however rare, with every row; 1000s and 9000s stay out
    expected = {c: n for c, n in per_code.items() if c < 1000}
    assert expected, "the fixture must have at least one code that is kept"
    assert {s["code"]: len(s["tables"][0]["rows"]) for s in code_sheets} == expected
    assert any(n < 5 for n in expected.values()), "a rare error (fewer than 5 rows) is kept too"
    assert any(c >= 1000 for c in per_code), "and at least one code is left out"
    sev_order = [s["sev"] for s in code_sheets]
    assert sev_order == sorted(sev_order, key="EWI".index)          # errors first, then warnings, then notes


def test_summary_links_point_to_sheets(view):
    sheets = build_sheets(view)
    ids = {s["id"] for s in sheets}
    t = sheets[0]["tables"][0]
    j = [c["key"] for c in t["columns"]].index("code")
    targets = [r[j]["sheet"] for r in t["rows"] if r[j]["sheet"]]
    assert targets and all(x in ids for x in targets)


def test_closings_rows(view):
    cl = next(s for s in build_sheets(view) if s["id"] == "closings")
    rows = cl["tables"][0]["rows"]
    assert len(rows) == len(view["closings"]) == 6
    status = [c for c in cl["tables"][0]["columns"] if c["type"] == "status"]
    assert status and all(r[-2]["s"] in ("E", "W", "ok", "none") for r in rows)


def test_xlsx_matches_sheets(view, tmp_path):
    """Every cell the XLSX writer puts in a code sheet comes from the same rows the browser shows."""
    path = str(tmp_path / "f.xlsx")
    xlsx.write(view, path)
    sheets = build_sheets(view)
    wb = openpyxl.load_workbook(path, read_only=True)
    assert wb.sheetnames == [s["name"] for s in sheets]
    for s in sheets:
        if not s["id"].startswith("code-"):
            continue
        ws = wb[s["name"]]
        got = [list(r) for r in ws.iter_rows(min_row=1, values_only=True)]
        assert got[0][0] == s["title"]
        t = s["tables"][0]
        assert list(got[1][:len(t["columns"])]) == [c["label"] for c in t["columns"]]
        assert len(got) - 2 == len(t["rows"])
        for want, have in zip(t["rows"], got[2:]):
            norm = [("" if v is None else v) for v in want]
            have = [("" if v is None else v) for v in have[:len(want)]]
            assert [str(v) for v in have] == [str(v) for v in norm]
    # summary: the issues table header and the first code are where the sheet model says
    ws = wb[sheets[0]["name"]]
    flat = [v for r in ws.iter_rows(values_only=True) for v in r if v is not None]
    for c in sheets[0]["tables"][0]["columns"]:
        assert c["label"] in flat
    wb.close()


def test_no_formulas_in_xlsx(tmp_path, result):
    """Values from the export are written as text, never as formulas."""
    r = dict(result)
    r["entity"] = dict(result.get("entity") or {}, name="=HYPERLINK(\"http://x\",\"y\")")
    view = build_view(r, "en")
    path = str(tmp_path / "f.xlsx")
    xlsx.write(view, path)
    wb = openpyxl.load_workbook(path)            # not read_only: keeps data_type
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                assert c.data_type != "f", (ws.title, c.coordinate, c.value)


def test_findings_file_scope(view, result, tmp_path):
    """Summary issue list, code sheets and findings CSV all follow sheets.in_findings_file; the summary says so."""
    from dsfv.report import csvout
    from dsfv.report.sheets import FINDINGS_MAX_CODE, code_counts, in_findings_file
    counts = code_counts(view)
    assert in_findings_file(503, 1) and in_findings_file(101, 1)
    assert not in_findings_file(FINDINGS_MAX_CODE, 99) and not in_findings_file(9510, 99) and not in_findings_file(1100, 1)
    sheets = build_sheets(view)
    t = sheets[0]["tables"][0]
    j = [c["key"] for c in t["columns"]].index("code")
    listed = {r[j]["t"] for r in t["rows"]}
    assert listed and all(in_findings_file(c, counts[c]) for c in listed)
    scope = dict(sheets[0]["info"])[view["L"]["findings_scope"]]
    left = sum(n for c, n in counts.items() if not in_findings_file(c, n))
    assert str(left) in scope and "{" not in scope
    p = tmp_path / "f.csv"
    csvout.write_findings(view, str(p))
    rows = p.read_text(encoding="utf-8-sig").splitlines()[1:]
    assert len(rows) == sum(n for c, n in counts.items() if in_findings_file(c, n))
    # the verdict still comes from every finding
    assert sheets[0]["verdict"]["light"] == view["overall"]
