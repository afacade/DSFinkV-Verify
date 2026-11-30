"""Report rendering: result.json → HTML, XLSX, CSV in Vietnamese and English."""
from __future__ import annotations

import json
import os
import re
import unicodedata

from ..i18n import LANGS
from .model import build_view, exit_code

FORMATS = ("html", "xlsx", "csv", "json")
_FOLD = str.maketrans({"đ": "d", "Đ": "D", "ß": "ss", "Ø": "O", "ø": "o", "Æ": "AE", "æ": "ae"})


def slug(text: str, maxlen: int = 40) -> str:
    """ASCII file-name part: 'Nhà hàng Hoa Sen GmbH' → 'Nha-hang-Hoa-Sen-GmbH'."""
    t = unicodedata.normalize("NFKD", (text or "").translate(_FOLD))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    t = re.sub(r"[^A-Za-z0-9]+", "-", t).strip("-")
    return (t[:maxlen].rstrip("-") or "export")


def stem(result: dict) -> str:
    name = slug((result.get("entity") or {}).get("name") or "")
    p = result.get("period") or {}
    if p.get("from"):
        return f"{name}_{p['from'].replace('-', '')}-{p['to'].replace('-', '')}"
    return name


def render_all(result: dict, out_dir: str, langs=LANGS, formats=FORMATS) -> list:
    """Write the requested files; returns the paths written."""
    from . import csvout, dashboard, html, xlsx
    os.makedirs(out_dir, exist_ok=True)
    base = stem(result)
    written = []
    if "json" in formats:
        p = os.path.join(out_dir, f"result_{base}.json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=1)
        written.append(p)
    for lang in langs:
        view = build_view(result, lang)
        if "html" in formats:
            report_name = f"report_{base}_{lang}.html"
            dash_name = f"dashboard_{base}_{lang}.html"
            p = os.path.join(out_dir, report_name)
            html.write(dict(view, dashboard_href=dash_name), p)
            written.append(p)
            p = os.path.join(out_dir, dash_name)
            dashboard.write(view, p, report_href=report_name)
            written.append(p)
        if "xlsx" in formats:
            p = os.path.join(out_dir, f"findings_{base}_{lang}.xlsx")
            xlsx.write(view, p)
            written.append(p)
        if "csv" in formats:
            p1 = os.path.join(out_dir, f"summary_{base}_{lang}.csv")
            p2 = os.path.join(out_dir, f"findings_{base}_{lang}.csv")
            csvout.write_summary(view, p1)
            csvout.write_findings(view, p2)
            written += [p1, p2]
    return written


__all__ = ["FORMATS", "build_view", "exit_code", "render_all", "slug", "stem"]
