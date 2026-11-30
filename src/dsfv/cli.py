"""Command line.

  python -m dsfv check  <export folder | .zip | .tar> [options]
  python -m dsfv render <result.json> [options]          # re-render without re-checking
  python -m dsfv demo   <folder> [--days N]              # write a synthetic test export
  python -m dsfv serve  [--port 8765]                    # the checker in the browser (this PC only)

Exit codes: 0 = clean, 1 = warnings only, 2 = errors, 3 = could not run.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
from datetime import datetime

from . import __version__
from .i18n import DEFAULT_LANG, LANGS, dec, fill_ui, fmt_int, ui

EXIT_COULD_NOT_RUN = 3


def _langs(text: str) -> list:
    out = []
    for part in text.split(","):
        p = part.strip().lower()
        if not p:
            continue
        if p not in LANGS:
            raise argparse.ArgumentTypeError(f"unknown language '{p}' (use {', '.join(LANGS)})")
        if p not in out:
            out.append(p)
    if not out:
        raise argparse.ArgumentTypeError("no language given")
    return out


def _formats(text: str) -> list:
    from .report import FORMATS
    out = []
    for part in text.split(","):
        p = part.strip().lower()
        if not p:
            continue
        if p not in FORMATS:
            raise argparse.ArgumentTypeError(f"unknown format '{p}' (use {', '.join(FORMATS)})")
        if p not in out:
            out.append(p)
    if not out:
        raise argparse.ArgumentTypeError("no format given")
    return out


def _version(text: str):
    if text.lower() == "auto":
        return None
    try:
        major, minor = (int(x) for x in text.split(".")[:2])
    except ValueError:
        raise argparse.ArgumentTypeError("use auto or a version like 2.4") from None
    return (major, minor)


def _positive(text: str) -> int:
    n = int(text)
    if n < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return n


class _Parser(argparse.ArgumentParser):
    """Usage errors exit with 3 ('could not run'), not argparse's 2 (which means 'errors found' here)."""

    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(EXIT_COULD_NOT_RUN, f"{self.prog}: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    p = _Parser(prog="dsfv", description="SuperVerify: check a DSFinV-K cash register export and write a "
                                "summary error report in English, Vietnamese and German.")
    p.add_argument("--version", action="version", version=f"dsfv {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    def out_opts(sp, default_formats):
        sp.add_argument("--lang", type=_langs, default=list(LANGS), help="report languages, e.g. en,vi (default: en,vi,de)")
        sp.add_argument("--format", type=_formats, default=default_formats,
                        help="html,xlsx,csv,json (default: %(default)s)")
        sp.add_argument("--out", default="dsfv-report", help="output folder (default: %(default)s)")
        sp.add_argument("--quiet", action="store_true", help="print only errors")
        sp.add_argument("--name", help="business name to show in the reports and file names "
                                       "(default: NAME from cashpointclosing.csv)")

    c = sub.add_parser("check", help="check an export and write the reports")
    c.add_argument("path", help="export folder, .zip or .tar")
    c.add_argument("--profile", choices=("full", "lenient", "quick"), default="full",
                   help="full (default) | lenient: length/decimal/TSE-time format problems as warnings | "
                        "quick: no signature and certificate checks")
    c.add_argument("--dsfinvk-version", type=_version, default=None, metavar="auto|2.x",
                   help="DSFinV-K version to check against (default: auto, from TAXONOMIE_VERSION)")
    c.add_argument("--threads", "--jobs", dest="jobs", type=_positive, default=None,
                   help="processes for signature checks (default: all CPUs for large exports)")
    c.add_argument("--offline", action="store_true", help="accepted for compatibility; this version is always offline")
    out_opts(c, ["html", "xlsx", "csv", "json"])

    r = sub.add_parser("render", help="write reports again from a result.json, without re-checking")
    r.add_argument("result", help="result_*.json written by 'check'")
    out_opts(r, ["html", "xlsx", "csv"])

    s = sub.add_parser("serve", help="open the checker in the browser (this PC only; nothing is kept)")
    s.add_argument("--port", type=int, default=8765, help="port on 127.0.0.1 (default: %(default)s; another free "
                                                          "port is used if it is taken)")
    s.add_argument("--no-browser", action="store_true", help="do not open the browser")
    s.add_argument("--lang", choices=LANGS, default=DEFAULT_LANG, help="language the page opens in (default: en)")
    s.add_argument("--threads", "--jobs", dest="jobs", type=_positive, default=None,
                   help="processes for signature checks (default: all CPUs for large exports)")

    d = sub.add_parser("demo", help="write a synthetic DSFinV-K export (signed by a software test TSE)")
    d.add_argument("folder")
    d.add_argument("--days", type=_positive, default=3)
    d.add_argument("--receipts", type=_positive, default=8, help="receipts per day")
    d.add_argument("--seed", type=int, default=7)
    return p


class RunLog:
    """dsfv-<timestamp>.log in the output folder; always written, also when the run fails."""

    def __init__(self, folder: str):
        os.makedirs(folder, exist_ok=True)
        self.path = os.path.join(folder, f"dsfv-{datetime.now().strftime('%Y%m%d-%H%M%S')}.log")
        self.fh = open(self.path, "a", encoding="utf-8")

    def __call__(self, msg: str) -> None:
        self.fh.write(f"{datetime.now().isoformat(timespec='seconds')} {msg}\n")
        self.fh.flush()

    def close(self):
        self.fh.close()


def _say(args, msg, err=False):
    if err or not args.quiet:
        print(msg, file=sys.stderr if err else sys.stdout)


def _console_utf8():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv=None) -> int:
    _console_utf8()
    args = build_parser().parse_args(argv)
    if args.cmd == "demo":
        from .synth import generate
        generate(args.folder, days=args.days, receipts_per_day=args.receipts, seed=args.seed)
        print(args.folder)
        return 0

    if args.cmd == "serve":
        from .web.server import serve
        return serve(port=args.port, open_browser=not args.no_browser, jobs=args.jobs, lang=args.lang)

    L = ui(args.lang[0])
    try:
        log = RunLog(args.out)
    except OSError as e:
        _say(args, fill_ui(L["cli_input_error"], msg=e), err=True)
        return EXIT_COULD_NOT_RUN
    log(f"dsfv {__version__} · python {sys.version.split()[0]} · {sys.platform}")
    log("args: " + " ".join(sys.argv[1:] if argv is None else argv))
    try:
        if args.cmd == "check":
            from .engine import run_check
            from .exports import discover
            from .source import InputError
            try:
                found = discover(args.path)
            except (InputError, OSError) as e:
                log(f"input error: {e}")
                _say(args, fill_ui(L["cli_input_error"], msg=e), err=True)
                _say(args, fill_ui(L["cli_log"], log=log.path), err=True)
                return EXIT_COULD_NOT_RUN
            try:
                many = len(found.exports) > 1
                worst = 0
                for i, ex in enumerate(found.exports, 1):
                    if many:
                        _say(args, f"[{i}/{len(found.exports)}] {ex.name}")
                    log(f"export {i}: {ex.name} ({ex.source.label})")
                    try:
                        result = run_check(ex.source, profile=args.profile, version=args.dsfinvk_version,
                                           jobs=args.jobs, log=log, notes=found.notes(ex))
                    except (InputError, OSError) as e:
                        log(f"input error: {e}")
                        _say(args, fill_ui(L["cli_input_error"], msg=e), err=True)
                        worst = max(worst, EXIT_COULD_NOT_RUN)
                        continue
                    out = os.path.join(args.out, _safe(ex.name)) if many else args.out
                    worst = max(worst, _finish(args, L, log, result, out))
                return worst
            finally:
                found.cleanup()
        else:
            try:
                with open(args.result, encoding="utf-8") as fh:
                    result = json.load(fh)
                if not isinstance(result, dict) or result.get("schema") != "dsfv-result/1":
                    raise ValueError("not a dsfv result file (schema dsfv-result/1)")
            except (OSError, ValueError) as e:
                log(f"input error: {e}")
                _say(args, fill_ui(L["cli_input_error"], msg=e), err=True)
                return EXIT_COULD_NOT_RUN
        return _finish(args, L, log, result, args.out)
    except KeyboardInterrupt:
        log("interrupted")
        return EXIT_COULD_NOT_RUN
    except Exception:
        log("internal error\n" + traceback.format_exc())
        _say(args, fill_ui(L["cli_internal_error"], log=log.path), err=True)
        return EXIT_COULD_NOT_RUN
    finally:
        log.close()


def _safe(name: str) -> str:
    import re
    return (re.sub(r'[\\/:*?"<>|]+', "_", name).strip(" .") or "export")[:80]


def _finish(args, L, log, result, out_dir) -> int:
    """Write the reports of one checked export and print the summary; returns its exit code."""
    from .report import exit_code, render_all
    if args.name:
        ent = result.setdefault("entity", {})
        ent.setdefault("name_in_export", ent.get("name"))
        ent["name"] = args.name
    written = render_all(result, out_dir, langs=args.lang, formats=args.format)
    code = exit_code(result)
    st = result.get("stats", {})
    from .i18n import meta
    sev = {"E": 0, "W": 0}
    for c, n in st.get("findings_by_code", {}).items():
        s = meta(int(c))["sev"]
        if s in sev:
            sev[s] += n
    lang = args.lang[0]
    secs = f"{(result.get('run', {}).get('timings') or {}).get('total', 0):.1f}"
    _say(args, fill_ui(L["cli_done"], closings=fmt_int(st.get("closings", 0), lang),
                       receipts=fmt_int(st.get("transactions", 0), lang),
                       secs=dec(secs, lang),
                       E=fmt_int(sev["E"], lang), W=fmt_int(sev["W"], lang)))
    _say(args, L["cli_written"])
    for w in written:
        _say(args, "  " + w)
    log(f"written: {written}; exit {code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
