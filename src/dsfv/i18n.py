"""Text for codes and labels (en / vi / de; English is the default). The engine never produces text; everything is rendered here.

Parameters in result.json are language-neutral. A parameter of the form "@key|arg|arg" is a term from
catalog.yaml `_terms`, rendered in the report language.
"""
from __future__ import annotations

import re
import string
from functools import lru_cache
from importlib import resources

import yaml

LANGS = ("en", "vi", "de")       # the first one is the default
DEFAULT_LANG = LANGS[0]
DECIMAL_COMMA = ("vi", "de")     # 1.234,56 instead of 1,234.56
SEVERITIES = ("E", "W", "I")
RISKS = ("H", "M", "L", "-")
AREAS = ("structure", "sums", "signatures", "certificates", "completeness")
OWNERS = ("POS", "OWN", "TSE", "ENV", "DEV", "TAX")
TEXT_KEYS = ("title", "msg", "explain", "action")
_PLACEHOLDER = re.compile(r"\{(\d+)\}")


def _load(name):
    return yaml.safe_load(resources.files("dsfv.data").joinpath(name).read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def catalog() -> dict:
    raw = _load("catalog.yaml")
    return {
        "codes": {k: v for k, v in raw.items() if isinstance(k, int)},
        "terms": raw.get("_terms", {}),
        "causes": raw.get("_causes", {}),
    }


@lru_cache(maxsize=None)
def ui_all() -> dict:
    return _load("ui.yaml")


def ui(lang: str) -> dict:
    return ui_all()[lang]


def check_lang(lang: str) -> str:
    if lang not in LANGS:
        raise ValueError(f"language must be one of {LANGS}, not {lang!r}")
    return lang


def meta(code: int) -> dict:
    """sev, area, owner, risk, env for a code (generic fallback for unknown codes)."""
    e = catalog()["codes"].get(code)
    if e is None:
        return {"sev": "E", "area": "structure", "owner": "DEV", "risk": "M", "env": False, "known": False}
    return {"sev": e["sev"], "area": e["area"], "owner": e["owner"], "risk": str(e["risk"]),
            "env": bool(e.get("env", False)), "known": True}


def placeholders(text: str) -> set:
    return {int(m) for m in _PLACEHOLDER.findall(text)}


def term(value, lang: str) -> str:
    """Render one parameter: "@key|a|b" → term text; anything else unchanged."""
    if value is None:
        return ""
    s = str(value)
    if not s.startswith("@"):
        return s
    key, *args = s[1:].split("|")
    t = catalog()["terms"].get(key)
    if t is None:
        return s
    empty = catalog()["terms"].get("empty_value")
    if empty is not None:
        args = [empty[lang] if a == "~" else a for a in args]     # "~" = an empty key part
    return _fill(t[lang], args)


def _fill(template: str, args) -> str:
    """Positional fill that never raises: missing parameters render as '?'."""
    def rep(m):
        i = int(m.group(1))
        return str(args[i]) if i < len(args) else "?"
    return _PLACEHOLDER.sub(rep, template)


def cause_text(cause, lang: str) -> str:
    if not cause:
        return ""
    c = catalog()["causes"].get(cause)
    return c[lang] if c else str(cause)


def text(code: int, lang: str, key: str) -> str:
    e = catalog()["codes"].get(code)
    if e is None:
        return {"title": f"Code {code}", "msg": "", "explain": "", "action": ""}[key]
    return e[lang][key]


def message(code: int, params, lang: str) -> str:
    """The localized one-line message of a finding."""
    e = catalog()["codes"].get(code)
    args = [term(p, lang) for p in params]
    if code == 9901 and len(args) > 1:          # second parameter is a cause key
        args[1] = cause_text(params[1], lang)
    if e is None:
        return f"{code}: " + " | ".join(args)
    return _fill(e[lang]["msg"], args)


# ---------------------------------------------------------------- locale formatting
def fmt_int(n, lang: str) -> str:
    s = f"{int(n):,}"
    return s.replace(",", ".") if lang in DECIMAL_COMMA else s


def fmt_money(value, lang: str) -> str:
    """value: decimal string as in result.json ('1234.50') or None."""
    if value in (None, ""):
        return ""
    neg = str(value).startswith("-")
    whole, _, frac = str(value).lstrip("-").partition(".")
    frac = (frac + "00")[:2]
    w = fmt_int(int(whole or 0), lang)
    s = f"{w},{frac}" if lang in DECIMAL_COMMA else f"{w}.{frac}"
    return ("-" if neg else "") + s


def fmt_pct(num, den, lang: str) -> str:
    if not den:
        return "–"
    p = 100.0 * num / den
    s = f"{p:.1f}" if p < 100 else "100"
    if p < 100 and s == "100.0":
        s = "99.9"                    # never round a shortfall up to 100 %
    return dec(s, lang) + " %"


def dec(s, lang: str) -> str:
    """A number already formatted with '.' as decimal point, in the language's decimal symbol."""
    return str(s).replace(".", ",") if lang in DECIMAL_COMMA else str(s)


def fmt_date(iso: str | None, lang: str) -> str:
    """'2026-01-05' (or longer ISO) → 2026-01-05 (en), 05/01/2026 (vi) or 05.01.2026 (de)."""
    if not iso:
        return ""
    d = str(iso)[:10]
    if len(d) == 10 and d[4] == "-" and d[7] == "-":
        if lang == "vi":
            return f"{d[8:10]}/{d[5:7]}/{d[0:4]}"
        if lang == "de":
            return f"{d[8:10]}.{d[5:7]}.{d[0:4]}"
        return d
    return str(iso)


def fill_ui(template: str, **kw) -> str:
    return string.Formatter().vformat(template, (), kw)


def fmt_datetime(raw, lang: str) -> str:
    """'2024-09-06T17:18:50+02:00' → '2024-09-06 17:18:50' (en), '06/09/2024 17:18:50' (vi), '06.09.2024 17:18:50' (de);
    UTC times get ' UTC'."""
    if not raw:
        return ""
    r = str(raw)
    if len(r) < 19 or r[10] not in "T ":
        return fmt_date(r, lang)
    out = fmt_date(r[:10], lang) + " " + r[11:19]
    return out + " UTC" if r.endswith("Z") else out


def cause_action(cause, lang: str) -> str:
    """Cause-specific 'what to do', if the catalog has one."""
    c = catalog()["causes"].get(cause) if cause else None
    return (c or {}).get(f"action_{lang}", "")
