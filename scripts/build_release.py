"""Build the Windows release folder "DSFinV-K Check" and its zip, as shipped to restaurants.

    python scripts/build_release.py                 # → dist/DSFinV-K Check <version>.zip
    python scripts/build_release.py --no-download   # only the dsfv wheel (offline; copy the other wheels yourself)

The release works offline on the restaurant's PC: install.ps1 runs `pip install --no-index --find-links wheels dsfv`,
so the wheels folder holds dsfv plus every dependency as a Windows wheel for each supported Python version.
Third-party wheels are downloaded here and never committed to Git.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHONS = ("3.10", "3.11", "3.12", "3.13", "3.14")
FOLDER = "DSFinV-K Check"


def version() -> str:
    text = (ROOT / "src" / "dsfv" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'__version__\s*=\s*"([^"]+)"', text).group(1)


def dependencies() -> list:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    block = re.search(r"^dependencies\s*=\s*\[(.*?)\]", text, re.S | re.M).group(1)
    return re.findall(r'"([^"]+)"', block)


def run(*cmd):
    print("  $", " ".join(cmd))
    subprocess.run(cmd, check=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(ROOT / "dist"), help="output folder (default: dist/)")
    ap.add_argument("--no-download", action="store_true", help="do not download dependency wheels")
    args = ap.parse_args(argv)

    v = version()
    out = Path(args.out)
    stage = out / f"{FOLDER} {v}"
    if stage.exists():
        shutil.rmtree(stage)
    target = stage / FOLDER
    wheels = target / "wheels"
    wheels.mkdir(parents=True)

    print(f"dsfv {v}: building the wheel")
    run(sys.executable, "-m", "pip", "wheel", "--no-deps", "-w", str(wheels), str(ROOT))

    if not args.no_download:
        deps = dependencies()
        for py in PYTHONS:
            print(f"Windows wheels for Python {py}")
            run(sys.executable, "-m", "pip", "download", "--only-binary=:all:", "--platform", "win_amd64",
                "--python-version", py, "--implementation", "cp", "-d", str(wheels), *deps)

    print("Launcher, installer and README")
    for f in (ROOT / "windows").rglob("*"):
        if f.is_file():
            dest = target / f.relative_to(ROOT / "windows")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)

    zpath = out / f"{FOLDER} {v}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(target.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(stage).as_posix())
    n = len(list(wheels.glob("*.whl")))
    print(f"\n{zpath}  ({n} wheels, {zpath.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
