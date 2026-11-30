"""Build the GitHub Pages site: DSFinV-K Check in the browser, with no server (see docs/output/pages.md).

    python scripts/build_pages.py            # → site/  (deployed by .github/workflows/pages.yml)
    python scripts/build_pages.py --serve    # build, then serve site/ on http://127.0.0.1:8000 to try it

The site is static: the page and app.js (the same front end as `dsfv serve`), pages.js (the transport) and
worker.js, which loads Pyodide from the jsDelivr CDN and installs three wheels from site/wheels/: dsfv itself and
the two pure-Python dependencies Pyodide does not ship (XlsxWriter, defusedxml). cryptography, PyYAML, Jinja2 and
tzdata come with Pyodide. Third-party wheels are downloaded here and never committed to Git.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PAGES = ROOT / "pages"
STATIC = SRC / "dsfv" / "web" / "static"

# Pyodide 314.x = CPython 3.14; it ships cryptography 47, PyYAML, Jinja2, MarkupSafe and tzdata.
PYODIDE = "314.0.8"
PYODIDE_URL = f"https://cdn.jsdelivr.net/pyodide/v{PYODIDE}/full/"
PURE_DEPS = ("XlsxWriter", "defusedxml")

CSP = ("default-src 'self'; "
       # inline script: the dashboard and report pages, shown as blob: documents, inherit this policy
       f"script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' https://cdn.jsdelivr.net; "
       "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-src 'self' blob:; "
       "worker-src 'self'; connect-src 'self' https://cdn.jsdelivr.net; object-src 'none'; base-uri 'none'; "
       "form-action 'none'")


def run(*cmd):
    print("  $", " ".join(cmd))
    subprocess.run(cmd, check=True)


def build(out: Path) -> None:
    sys.path.insert(0, str(SRC))
    from dsfv import __version__
    from dsfv.i18n import LANGS, ui_all

    if out.exists():
        shutil.rmtree(out)
    wheels = out / "wheels"
    wheels.mkdir(parents=True)

    print("wheels")
    run(sys.executable, "-m", "pip", "wheel", str(ROOT), "--no-deps", "-q", "-w", str(wheels))
    run(sys.executable, "-m", "pip", "download", *PURE_DEPS, "--no-deps", "--only-binary=:all:", "-q",
        "-d", str(wheels))
    names = sorted(p.name for p in wheels.glob("*.whl"))
    missing = [d for d in ("dsfv", *PURE_DEPS) if not any(n.lower().startswith(d.lower() + "-") for n in names)]
    if missing:
        raise SystemExit(f"wheel missing: {missing}")

    # one hash over everything the browser caches, so a new build is never mixed with an old one
    h = hashlib.sha256()
    for p in sorted([*wheels.glob("*.whl"), *PAGES.iterdir(), STATIC / "app.js", STATIC / "app.css"]):
        h.update(p.name.encode())
        h.update(p.read_bytes())
    build_id = h.hexdigest()[:12]

    print("page")
    strings = {}
    for lg in LANGS:
        s = dict(ui_all()[lg]["web"])
        for k in [k for k in s if k.startswith("pages_")]:
            s[k[len("pages_"):]] = s.pop(k)          # pages_privacy → privacy, pages_engine_runtime → engine_runtime
        strings[lg] = s
    config = {"token": "", "version": __version__, "lang": "vi", "strings": strings, "build": build_id}
    (out / "config.js").write_text("window.DSFV = " + json.dumps(config, ensure_ascii=False) + ";\n",
                                   encoding="utf-8")

    from jinja2 import Environment, FileSystemLoader, select_autoescape
    env = Environment(loader=FileSystemLoader(str(PAGES)), autoescape=select_autoescape(["html", "j2"]))
    html = env.get_template("index.html.j2").render(lang="vi", langs=list(LANGS), version=__version__,
                                                    build=build_id, csp=CSP)
    (out / "index.html").write_text(html, encoding="utf-8")
    shutil.copyfile(STATIC / "app.js", out / "app.js")
    shutil.copyfile(STATIC / "app.css", out / "app.css")
    shutil.copyfile(PAGES / "pages.js", out / "pages.js")
    worker = (PAGES / "worker.js").read_text(encoding="utf-8")
    worker_cfg = {"pyodide": PYODIDE_URL, "version": __version__,
                  "wheels": [f"wheels/{n}?v={build_id}" for n in names]}
    marker = "/*CONFIG*/ {}"
    if marker not in worker:
        raise SystemExit("worker.js: CONFIG marker missing")
    (out / "worker.js").write_text(worker.replace(marker, json.dumps(worker_cfg)), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    print(f"site built in {out} (dsfv {__version__}, Pyodide {PYODIDE}, build {build_id})")
    for n in names:
        print("  wheels/" + n)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=str(ROOT / "site"))
    ap.add_argument("--serve", action="store_true", help="serve the site on http://127.0.0.1:8000 after building")
    a = ap.parse_args(argv)
    out = Path(a.out)
    build(out)
    if a.serve:
        run(sys.executable, "-m", "http.server", "8000", "--bind", "127.0.0.1", "--directory", str(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
