"""Languages: en (default), vi and de have the same texts, the same placeholders and their own formats."""
import re

from dsfv import i18n

PH = re.compile(r"\{(\w+)\}")


def _flat(d, pre=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(_flat(v, f"{pre}{k}."))
        else:
            out[f"{pre}{k}"] = v
    return out


def test_languages_and_default():
    assert i18n.LANGS[0] == i18n.DEFAULT_LANG == "en"
    assert set(i18n.LANGS) == {"en", "vi", "de"}


def test_every_code_in_every_language():
    for code, e in i18n.catalog()["codes"].items():
        for lang in i18n.LANGS:
            assert set(e[lang]) >= set(i18n.TEXT_KEYS), (code, lang)
            for key in i18n.TEXT_KEYS:
                assert e[lang][key].strip(), (code, lang, key)
                assert i18n.placeholders(e[lang][key]) == i18n.placeholders(e["en"][key]), (code, lang, key)


def test_terms_and_causes_in_every_language():
    cat = i18n.catalog()
    for key, t in cat["terms"].items():
        for lang in i18n.LANGS:
            assert i18n.placeholders(t[lang]) == i18n.placeholders(t["en"]), (key, lang)
            assert t[lang][:1] == t["en"][:1] or t["en"][:1].isalnum() or t["en"][:1] == "{", (key, lang)
    for key, c in cat["causes"].items():
        for lang in i18n.LANGS:
            assert c[lang], (key, lang)
            if "action_en" in c:
                assert c[f"action_{lang}"], (key, lang)


def test_ui_labels_in_every_language():
    en = _flat(i18n.ui("en"))
    for lang in i18n.LANGS:
        other = _flat(i18n.ui(lang))
        assert set(other) == set(en), (lang, set(other) ^ set(en))
        for k, v in en.items():
            if isinstance(v, str):
                assert set(PH.findall(other[k])) == set(PH.findall(v)), (lang, k)
            elif isinstance(v, list):
                assert len(other[k]) == len(v), (lang, k)


def test_german_formats():
    assert i18n.fmt_int(1234567, "de") == "1.234.567"
    assert i18n.fmt_money("-1234.5", "de") == "-1.234,50"
    assert i18n.fmt_date("2026-01-05T10:00:00Z", "de") == "05.01.2026"
    assert i18n.fmt_datetime("2024-09-06T17:18:50Z", "de") == "06.09.2024 17:18:50 UTC"
    assert i18n.fmt_pct(1, 3, "de") == "33,3 %"
    assert i18n.fmt_money("1234.5", "en") == "1,234.50" and i18n.fmt_date("2026-01-05", "en") == "2026-01-05"
    assert i18n.message(503, ["10.00", "12.00"], "de").startswith("Summe der Geschäftsvorfälle")
