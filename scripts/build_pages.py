"""Build the GitHub Pages site: SuperVerify in the browser, with no server (see docs/output/pages.md).

    python scripts/build_pages.py            # → site/  (deployed by .github/workflows/pages.yml)
    python scripts/build_pages.py --serve    # build, then serve site/ on http://127.0.0.1:8000 to try it

The site is static: the page and app.js (the same front end as `dsfv serve`), pages.js (the transport) and
worker.js, which starts Pyodide from site/pyodide/ (hosted with the site, nothing from other servers) and installs
three wheels from site/wheels/: dsfv itself and the two pure-Python dependencies Pyodide does not ship (XlsxWriter,
defusedxml). cryptography, PyYAML, Jinja2 and tzdata come with Pyodide. Everything is downloaded at build time
(cached in .cache/) and never committed to Git.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PAGES = ROOT / "pages"
STATIC = SRC / "dsfv" / "web" / "static"

# Pyodide 314.x = CPython 3.14; it ships cryptography 47, PyYAML, Jinja2, MarkupSafe and tzdata.
# It is hosted on the site itself (site/pyodide/), so the page loads nothing from other servers:
# the runtime comes from the npm package, the package wheels from the Pyodide CDN (checked against the
# sha256 in pyodide-lock.json). Downloads are cached in .cache/pyodide/.
PYODIDE = "314.0.8"
PYODIDE_NPM = f"https://registry.npmjs.org/pyodide/-/pyodide-{PYODIDE}.tgz"
PYODIDE_CDN = f"https://cdn.jsdelivr.net/pyodide/v{PYODIDE}/full/"
CORE = ("pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json")
PY_PACKAGES = ("micropip", "cryptography", "pyyaml", "jinja2", "markupsafe", "tzdata")   # + their dependencies
PURE_DEPS = ("XlsxWriter", "defusedxml")
CACHE = ROOT / ".cache" / "pyodide" / PYODIDE

# the front end's own files besides app.js / app.css: typeface (Inter Tight, OFL) and logo (docs/output/design.md)
ASSETS = ("inter-tight-latin.woff2", "inter-tight-vietnamese.woff2", "OFL-InterTight.txt",
          "favicon.svg", "favicon.ico", "apple-touch-icon.png", "mark.svg")

CSP = ("default-src 'self'; "
       # inline script: the dashboard and report pages, shown as blob: documents, inherit this policy
       "script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'; "
       # data: fonts: the dashboard and report embed the typeface so they also work as single files
       "style-src 'self' 'unsafe-inline'; font-src 'self' data:; img-src 'self' data: blob:; frame-src 'self' blob:; "
       "worker-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'")


def fetch(url: str) -> bytes:
    print("  get", url)
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def cached(name: str, url: str, sha256: str | None = None) -> bytes:
    p = CACHE / name
    if p.exists():
        data = p.read_bytes()
    else:
        data = fetch(url)
        CACHE.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    if sha256 and hashlib.sha256(data).hexdigest() != sha256:
        p.unlink(missing_ok=True)
        raise SystemExit(f"{name}: sha256 does not match pyodide-lock.json")
    return data


def pyodide(dest: Path) -> list:
    """Copy the Pyodide runtime and the packages the checker needs into dest. Returns the file names."""
    dest.mkdir(parents=True)
    tgz = cached(f"pyodide-{PYODIDE}.tgz", PYODIDE_NPM)
    with tarfile.open(fileobj=io.BytesIO(tgz), mode="r:gz") as t:
        for name in CORE:
            (dest / name).write_bytes(t.extractfile(f"package/{name}").read())
    lock = json.loads((dest / "pyodide-lock.json").read_text(encoding="utf-8"))
    pkgs = {k.lower(): v for k, v in lock["packages"].items()}
    need, todo = set(), [p.lower() for p in PY_PACKAGES]
    while todo:
        n = todo.pop()
        if n in need:
            continue
        if n not in pkgs:
            raise SystemExit(f"Pyodide {PYODIDE} has no package {n}")
        need.add(n)
        todo += [d.lower() for d in pkgs[n].get("depends", [])]
    files = list(CORE)
    for n in sorted(need):
        fn = pkgs[n]["file_name"]
        (dest / fn).write_bytes(cached(fn, PYODIDE_CDN + fn, pkgs[n].get("sha256")))
        files.append(fn)
    return files


def run(*cmd):
    print("  $", " ".join(cmd))
    subprocess.run(cmd, check=True)


def build(out: Path) -> None:
    sys.path.insert(0, str(SRC))
    from dsfv import __version__
    from dsfv.i18n import DEFAULT_LANG, LANGS, ui_all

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
    for p in sorted([*wheels.glob("*.whl"), *PAGES.iterdir(), STATIC / "app.js", STATIC / "app.css",
                     *(STATIC / a for a in ASSETS)]):
        h.update(p.name.encode())
        h.update(p.read_bytes())
    build_id = h.hexdigest()[:12]

    print("pyodide")
    pyo_files = pyodide(out / "pyodide")

    print("page")
    strings = {}
    for lg in LANGS:
        s = dict(ui_all()[lg]["web"])
        for k in [k for k in s if k.startswith("pages_")]:
            s[k[len("pages_"):]] = s.pop(k)          # pages_privacy → privacy, pages_engine_runtime → engine_runtime
        strings[lg] = s
    config = {"token": "", "version": __version__, "lang": DEFAULT_LANG, "strings": strings, "build": build_id}
    (out / "config.js").write_text("window.DSFV = " + json.dumps(config, ensure_ascii=False) + ";\n",
                                   encoding="utf-8")

    from jinja2 import Environment, FileSystemLoader, select_autoescape
    env = Environment(loader=FileSystemLoader(str(PAGES)), autoescape=select_autoescape(["html", "j2"]))
    html = env.get_template("index.html.j2").render(lang=DEFAULT_LANG, langs=list(LANGS), version=__version__,
                                                    build=build_id, csp=CSP)
    (out / "index.html").write_text(html, encoding="utf-8")
    shutil.copyfile(STATIC / "app.js", out / "app.js")
    shutil.copyfile(STATIC / "app.css", out / "app.css")
    for a in ASSETS:
        shutil.copyfile(STATIC / a, out / a)
    shutil.copyfile(PAGES / "pages.js", out / "pages.js")
    worker = (PAGES / "worker.js").read_text(encoding="utf-8")
    worker_cfg = {"pyodide": "pyodide/", "version": __version__,
                  "wheels": [f"wheels/{n}?v={build_id}" for n in names]}
    marker = "/*CONFIG*/ {}"
    if marker not in worker:
        raise SystemExit("worker.js: CONFIG marker missing")
    (out / "worker.js").write_text(worker.replace(marker, json.dumps(worker_cfg)), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    print(f"site built in {out} (dsfv {__version__}, Pyodide {PYODIDE}, build {build_id})")
    for n in names:
        print("  wheels/" + n)
    size = sum((out / "pyodide" / f).stat().st_size for f in pyo_files)
    print(f"  pyodide/: {len(pyo_files)} files, {size / 1e6:.1f} MB")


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
