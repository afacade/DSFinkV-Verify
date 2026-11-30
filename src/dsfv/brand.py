"""SuperVerify brand: the mark, the typeface and the colours shared by the browser app and the HTML reports.

Design system (docs/output/design.md): black / white / signal red, Inter Tight, square corners, 2 px rules.
The app serves the files in web/static; reports and dashboards are single files, so they get the mark as inline
SVG and the typeface as data: URIs (latin + vietnamese subsets of Inter Tight, about 75 KB together).
"""
from __future__ import annotations

import base64
from functools import lru_cache
from importlib import resources

from markupsafe import Markup

INK = "#111111"
PAPER = "#FFFFFF"
SIGNAL = "#E2231A"

FONT_FAMILY = "Inter Tight"
FONT_STACK = '"Inter Tight","Segoe UI","Helvetica Neue",Arial,sans-serif'
MONO_STACK = 'ui-monospace,Consolas,"DejaVu Sans Mono",monospace'

# one @font-face per subset; the browser loads a file only when the page uses a character in its range
FONTS = (
    ("inter-tight-latin.woff2",
     "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,"
     "U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"),
    ("inter-tight-vietnamese.woff2",
     "U+0102-0103,U+0110-0111,U+0128-0129,U+0168-0169,U+01A0-01A1,U+01AF-01B0,U+0300-0301,U+0303-0304,"
     "U+0308-0309,U+0323,U+0329,U+1EA0-1EF9,U+20AB"),
)


def static_bytes(name: str) -> bytes:
    return resources.files("dsfv.web").joinpath("static", name).read_bytes()


def font_face_css(base_url: str | None = None) -> str:
    """@font-face rules for Inter Tight. With base_url the files are linked (app), without it embedded (reports)."""
    out = []
    for name, rng in FONTS:
        if base_url is None:
            src = "data:font/woff2;base64," + base64.b64encode(static_bytes(name)).decode("ascii")
        else:
            src = base_url + name
        out.append(f'@font-face{{font-family:"{FONT_FAMILY}";font-style:normal;font-weight:100 900;'
                   f'font-display:swap;src:url({src}) format("woff2");unicode-range:{rng}}}')
    return "\n".join(out)


@lru_cache(maxsize=1)
def embedded_font_css() -> Markup:
    return Markup(font_face_css())


def mark_svg(uid: str = "sv", label: str = "") -> Markup:
    """The mark as inline SVG: square + check that breaks the frame (Design: "Super Verify Logo").

    Colours come from CSS classes, so a page can recolour it (for example white on black):
    .mk-sq (square, ink), .mk-ck (check inside the square, paper), .mk-tip (check outside, signal red)."""
    aria = f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"'
    return Markup(
        f'<svg class="mark" viewBox="0 -24 156 144" {aria} focusable="false">'
        f'<defs><clipPath id="{uid}-sq"><rect x="0" y="0" width="120" height="120"/></clipPath></defs>'
        f'<rect class="mk-sq" x="0" y="0" width="120" height="120"/>'
        f'<polyline class="mk-tip" points="26,58 50,82 148,-16"/>'
        f'<polyline class="mk-ck" points="26,58 50,82 148,-16" clip-path="url(#{uid}-sq)"/>'
        f'</svg>')


# CSS that draws the mark from the classes above; part of every page that shows mark_svg()
MARK_CSS = (".mark{display:block;overflow:visible}"
            ".mark polyline{fill:none;stroke-width:18;stroke-linecap:butt;stroke-linejoin:miter}"
            ".mk-sq{fill:var(--ink)}.mk-ck{stroke:var(--paper)}.mk-tip{stroke:var(--signal)}")


def report_context() -> dict:
    """Variables every report / dashboard template gets (see report.html.j2, dashboard.html.j2)."""
    return {"brand_fonts": embedded_font_css(), "brand_mark": mark_svg("svr"), "brand_mark_css": Markup(MARK_CSS)}
