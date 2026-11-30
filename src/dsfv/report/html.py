"""Self-contained HTML summary report (jinja2, autoescaped)."""
from __future__ import annotations

from functools import lru_cache

from jinja2 import Environment, PackageLoader, StrictUndefined, select_autoescape

from ..brand import report_context


@lru_cache(maxsize=1)
def _env() -> Environment:
    return Environment(loader=PackageLoader("dsfv.report", "templates"),
                       autoescape=select_autoescape(["html", "j2"], default=True),
                       undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)


def render(view: dict) -> str:
    registers = {c["kasse"] for c in view["closings"]}
    return _env().get_template("report.html.j2").render(**view, multi_register=len(registers) > 1,
                                                        **report_context())


def write(view: dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(render(view))
