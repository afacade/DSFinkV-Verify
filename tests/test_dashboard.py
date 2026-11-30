"""Dashboard: rendered from the report's view model, both languages, every profile."""
import copy
import json
import re

import pytest

from dsfv import i18n
from dsfv.engine import run_check
from dsfv.report import build_view, render_all
from dsfv.report import dashboard
from dsfv.synth import generate


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    folder = tmp_path_factory.mktemp("export")
    generate(str(folder), days=40, receipts_per_day=6, seed=3)
    return run_check(str(folder), profile="full", log=lambda *_: None)


def _render(result, lang, href="report.html"):
    return dashboard.render(build_view(result, lang), report_href=href)


def test_ui_keys_match_between_languages():
    assert set(i18n.ui("en")["dash"]) == set(i18n.ui("vi")["dash"])
    for lang in i18n.LANGS:
        d = i18n.ui(lang)["dash"]
        assert len(d["months"]) == 12 and len(d["weekdays"]) == 7


@pytest.mark.parametrize("lang", i18n.LANGS)
def test_clean_export(result, lang):
    html = _render(result, lang)
    D = i18n.ui(lang)["dash"]
    assert html.startswith("<!DOCTYPE html>")
    assert 'href="report.html"' in html
    assert D["cal_title"] in html and D["rev_title"] in html
    assert D["sig_all_ok"].split("{n}")[0] in html          # all signatures valid → ✓ line, no chart
    assert 'class="seg-' not in html
    assert not re.search(r"\{[a-z_]+\}", html)              # no unfilled placeholders
    assert "http://" not in html and "https://" not in html  # self-contained


def test_lights_match_report(result):
    view = build_view(result, "en")
    html = dashboard.render(view)
    for a in view["areas"]:
        assert f'class="light {a["light"]}"' in html
    assert f'class="light big {view["overall"]}"' in html


def test_missing_tse_data_shows_unsigned_chart(result):
    r = copy.deepcopy(result)
    for c in r["closings"]:
        c["signatures_valid"] = c["signatures_invalid"] = 0
    r["stats"]["signatures_valid"] = r["stats"]["signatures_checked"] = 0
    html = _render(r, "vi")
    assert 'class="seg-mis"' in html and 'class="seg-inv"' not in html
    assert i18n.ui("vi")["dash"]["sig_missing"] in html


def test_invalid_signatures_stack(result):
    r = copy.deepcopy(result)
    c = r["closings"][0]
    c["signatures_invalid"], c["signatures_valid"] = 2, c["receipts"] - 2
    html = _render(r, "en")
    assert 'class="seg-inv"' in html


def test_quick_profile_greys_signatures(result):
    r = copy.deepcopy(result)
    r["run"]["profile"] = "quick"
    html = _render(r, "en")
    D = i18n.ui("en")["dash"]
    assert D["sig_title"] not in html
    assert 'class="light grey"' in html
    assert D["nc_profile"].split("{area}")[1].strip() in html


def test_empty_result_renders():
    r = {"schema": "dsfv-result/1", "run": {"profile": "full"}, "stats": {}, "closings": [], "findings": [],
         "groups": []}
    html = dashboard.render(build_view(r, "en"))
    assert '<svg class="cal"' not in html and '<svg class="chart"' not in html     # no charts, only the logo
    assert html.count("<svg") == 1 and 'class="mark"' in html


def test_render_all_links_report_and_dashboard(result, tmp_path):
    written = render_all(result, str(tmp_path), langs=["vi"], formats=["html"])
    names = sorted(p.split("/")[-1].split("\\")[-1] for p in written)
    dash = [n for n in names if n.startswith("dashboard_")]
    rep = [n for n in names if n.startswith("report_")]
    assert len(dash) == 1 and len(rep) == 1
    assert dash[0] in (tmp_path / rep[0]).read_text(encoding="utf-8")
    assert rep[0] in (tmp_path / dash[0]).read_text(encoding="utf-8")


def test_result_json_roundtrip(result):
    """dsfv render works from the JSON file, not only from the in-memory result."""
    r = json.loads(json.dumps(result))
    assert _render(r, "en") == _render(result, "en")


def test_brand_in_dashboard_and_report(result):
    """Design system: the mark and the typeface (as data: URIs) are in both single-file pages."""
    from dsfv.report import html as report_html
    from dsfv.web.server import CSP_REPORT
    view = build_view(result, "vi")
    for page in (dashboard.render(view, report_href="r.html"), report_html.render(dict(view, dashboard_href=""))):
        assert page.count("data:font/woff2;base64,") == 2                # latin + vietnamese subsets
        assert 'class="mark"' in page and 'class="mk-tip"' in page and "super verify" in page
        assert "http://" not in page and "https://" not in page
    assert "font-src data:" in CSP_REPORT


def test_no_who_needs_to_act_section(result):
    for lang in i18n.LANGS:
        html = _render(result, lang)
        assert "Who needs to act" not in html and "Ai cần xử lý" not in html and "Wer handeln muss" not in html
        assert "who_title" not in i18n.ui(lang)["dash"]


def test_tse_errors_are_medium_risk(tmp_path):
    """TSE errors (signatures, certificates) are risk M at most: no TSE data on any receipt gives yellow, not red."""
    for code, e in i18n.catalog()["codes"].items():
        if e["area"] in ("signatures", "certificates"):
            assert str(e["risk"]) != "H", code
    folder = tmp_path / "export"
    generate(str(folder), days=5, receipts_per_day=4, seed=8)
    tse = folder / "transactions_tse.csv"
    tse.write_text(tse.read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
    r = run_check(str(folder), profile="full", log=lambda *_: None)
    v = build_view(r, "en")
    g528 = [g for g in v["groups"] if g["code"] == 528]
    assert g528 and all(g["risk"] == "M" for g in g528)
    sig = next(a for a in v["areas"] if a["area"] == "signatures")
    assert sig["light"] == "yellow"
