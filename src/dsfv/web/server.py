"""`dsfv serve`: the checker in the browser, on this PC only.

Runs Python's built-in threaded HTTP server on 127.0.0.1. Nothing leaves the computer and nothing is kept:
uploads, results and reports live in one temporary folder that is deleted when the server stops (and, if the
window was closed hard, at the next start).

Security for a local server:
- binds 127.0.0.1 and accepts only Host headers for 127.0.0.1 / localhost (blocks DNS rebinding);
- a random token per start: every API call needs it. Calls that change something (POST, PUT, DELETE) must send it
  in the X-DSFV-Token header, which other web pages cannot set without a CORS preflight this server never allows;
  read-only GETs (downloads, the dashboard in an iframe) may pass it as ?t=;
- uploaded paths are cleaned so nothing can be written outside the job folder.

API (all JSON unless noted):
  POST   /api/jobs                               {kind: zip|zips|folder, label, profile, name}  → job
                                                 (zips: several archives, each checked as if uploaded alone)
  PUT    /api/jobs/{id}/files?path=…             raw file body (streamed to disk)
  POST   /api/jobs/{id}/start                    → job (queued)
  GET    /api/jobs                               → [job summary, …]
  GET    /api/jobs/{id}                          → job with exports, progress, summaries
  DELETE /api/jobs/{id}
  GET    /api/jobs/{id}/exports/{n}/sheets?lang= → [{id, name, kind, count, sev}] + the summary sheet
  GET    /api/jobs/{id}/exports/{n}/sheets/{sheet}?lang= → one sheet (columns + rows)
  GET    /api/jobs/{id}/exports/{n}/dashboard?lang=&t=   → HTML
  GET    /api/jobs/{id}/exports/{n}/report?lang=&t=      → HTML
  GET    /api/jobs/{id}/exports/{n}/files/{name}?t=      → a report file as download
  GET    /api/jobs/{id}/exports/{n}/zip?t=               → all report files of the export as one zip
"""
from __future__ import annotations

import json
import mimetypes
import os
import posixpath
import queue
import re
import secrets
import shutil
import signal
import socket
import tempfile
import threading
import time
import traceback
import urllib.parse
import webbrowser
import zipfile
from functools import lru_cache
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources

from .. import __version__
from ..i18n import DEFAULT_LANG, LANGS

MAX_UPLOAD = 8 * 1024 ** 3          # all files of one job together
MAX_FILES = 20000
CHUNK = 1024 * 1024
TMP_PREFIX = "dsfv-web-"
STALE_SECONDS = 6 * 3600
# What the browser app offers as downloads: the findings workbook per language and result.json.
# The dashboard and the full report are rendered on request (tabs, "Open the full report"), not as files.
WEB_FORMATS = ("xlsx", "json")
STAGES = ("read+validate", "assemble", "arithmetic", "signatures", "certificates", "extended", "enrich", "reports")


# ---------------------------------------------------------------------------------------------------- jobs
class ExportState:
    def __init__(self, idx, ex):
        self.idx = idx
        self.name = ex.name
        self.origin = ex.origin
        self.inner_path = ex.inner_path
        self.upload = getattr(ex, "upload", None)
        self.n_files = ex.n_files
        self.size = ex.size
        self.state = "queued"          # queued | running | done | failed
        self.stage = None
        self.done = None
        self.total = None
        self.error = None
        self.result = None
        self.files = []                # report file names in self.out
        self.out = None
        self.seconds = None
        self._views = {}
        self._sheets = {}
        self.lock = threading.Lock()

    def view(self, lang):
        from ..report import build_view
        with self.lock:
            if lang not in self._views:
                self._views[lang] = build_view(self.result, lang)
            return self._views[lang]

    def sheets(self, lang):
        from ..report.sheets import build_sheets
        v = self.view(lang)
        with self.lock:
            if lang not in self._sheets:
                self._sheets[lang] = build_sheets(v)
            return self._sheets[lang]

    def summary(self):
        if not self.result:
            return None
        from ..i18n import meta
        from ..report import exit_code
        r = self.result
        st = r.get("stats", {})
        sev = {"E": 0, "W": 0, "I": 0}
        for c, n in st.get("findings_by_code", {}).items():
            s = meta(int(c))["sev"]
            sev[s] = sev.get(s, 0) + n
        v = self.view("en")
        return {"name": (r.get("entity") or {}).get("name"), "period": r.get("period"),
                "registers": [x.get("serial") for x in r.get("registers", [])],
                "closings": st.get("closings", 0), "receipts": st.get("transactions", 0),
                "errors": sev["E"], "warnings": sev["W"], "notes": sev["I"],
                "overall": v["overall"], "exit_code": exit_code(r)}

    def to_dict(self):
        return {"idx": self.idx, "name": self.name, "origin": self.origin, "inner_path": self.inner_path,
                "upload": self.upload,
                "n_files": self.n_files, "size": self.size, "state": self.state, "stage": self.stage,
                "done": self.done, "total": self.total, "error": self.error, "seconds": self.seconds,
                "files": self.files, "summary": self.summary() if self.state == "done" else None}


class Job:
    def __init__(self, jid, root, kind, label, profile, name):
        self.id = jid
        self.dir = os.path.join(root, jid)
        self.files_dir = os.path.join(self.dir, "upload")
        os.makedirs(self.files_dir)
        self.kind = kind               # zip | zips | folder
        self.label = label             # the zip's file name or the folder's name, as the user picked it
        self.profile = profile
        self.name = name
        self.created = time.time()
        self.state = "uploading"       # uploading | queued | discovering | running | done | failed
        self.error = None
        self.n_files = 0
        self.size = 0
        self.paths = []
        self.exports = []
        self.skipped = []
        self.discovery = None
        self.lock = threading.Lock()

    def to_dict(self, full=True):
        d = {"id": self.id, "kind": self.kind, "label": self.label, "profile": self.profile, "name": self.name,
             "created": self.created, "state": self.state, "error": self.error, "n_files": self.n_files,
             "size": self.size, "n_exports": len(self.exports)}
        if full:
            d["exports"] = [e.to_dict() for e in self.exports]
            d["skipped"] = [{"path": s.path, "reason": s.reason} for s in self.skipped]
            d["sample_paths"] = self.paths[:30]
        else:
            d["overall"] = [e.summary()["overall"] for e in self.exports if e.state == "done"]
        return d


class App:
    def __init__(self, workdir=None, jobs=None):
        self.root = workdir or tempfile.mkdtemp(prefix=TMP_PREFIX)
        self.token = secrets.token_urlsafe(24)
        self.jobs = {}
        self.order = []
        self.lock = threading.Lock()
        self.q = queue.Queue()
        self.sig_jobs = jobs
        self.worker = threading.Thread(target=self._work, name="dsfv-worker", daemon=True)
        self.worker.start()

    # ------------------------------------------------------------------ job lifecycle
    def new_job(self, kind, label, profile, name):
        if kind not in ("zip", "zips", "folder"):
            raise ValueError("kind must be zip, zips or folder")
        if profile not in ("full", "lenient", "quick"):
            raise ValueError("unknown profile")
        jid = secrets.token_hex(6)
        job = Job(jid, self.root, kind, (label or "")[:200], profile, (name or "").strip()[:120] or None)
        with self.lock:
            self.jobs[jid] = job
            self.order.append(jid)
        return job

    def get(self, jid):
        job = self.jobs.get(jid)
        if job is None:
            raise KeyError(jid)
        return job

    def delete(self, jid):
        with self.lock:
            job = self.jobs.pop(jid, None)
            if jid in self.order:
                self.order.remove(jid)
        if job:
            job.state = "deleted"
            if job.discovery:
                job.discovery.cleanup()
            shutil.rmtree(job.dir, ignore_errors=True)

    def start(self, job):
        if job.state != "uploading":
            raise ValueError("already started")
        if job.n_files == 0:
            raise ValueError("nothing uploaded")
        job.state = "queued"
        self.q.put(job.id)

    def input_path(self, job):
        top = sorted(os.listdir(job.files_dir))
        if job.kind == "zips":          # several archives: every uploaded file, each discovered on its own
            return [os.path.join(job.files_dir, n) for n in top if os.path.isfile(os.path.join(job.files_dir, n))]
        if job.kind == "zip":
            files = [os.path.join(job.files_dir, n) for n in top if os.path.isfile(os.path.join(job.files_dir, n))]
            if len(files) == 1:
                return files[0]
        if len(top) == 1 and os.path.isdir(os.path.join(job.files_dir, top[0])):
            return os.path.join(job.files_dir, top[0])
        return job.files_dir

    def _work(self):
        while True:
            jid = self.q.get()
            job = self.jobs.get(jid)
            if job is None or job.state == "deleted":
                continue
            try:
                self._run(job)
            except Exception as e:      # never let the worker die
                job.state = "failed"
                job.error = f"{type(e).__name__}: {e}"
                traceback.print_exc()

    def _run(self, job):
        from ..engine import run_check
        from ..exports import discover, discover_many
        from ..report import render_all
        from ..source import InputError
        job.state = "discovering"
        try:
            path = self.input_path(job)
            d = discover_many(path, job.label) if isinstance(path, list) else discover(path)
        except (InputError, OSError) as e:
            job.state = "failed"
            job.error = str(e)
            return
        job.discovery = d
        job.skipped = d.skipped
        job.exports = [ExportState(i, ex) for i, ex in enumerate(d.exports)]
        job.state = "running"
        self._notify(job, True)
        try:
            for es, ex in zip(job.exports, d.exports):
                if job.state == "deleted":
                    return
                es.state = "running"
                t0 = time.perf_counter()

                def progress(stage, done, total, es=es):
                    es.stage, es.done, es.total = stage, done, total
                    self._notify(job)
                try:
                    result = run_check(ex.source, profile=job.profile, jobs=self.sig_jobs, progress=progress,
                                       notes=d.notes(ex))
                except (InputError, OSError) as e:
                    es.state, es.error = "failed", str(e)
                    self._notify(job, True)
                    continue
                except Exception as e:
                    es.state, es.error = "failed", f"{type(e).__name__}: {e}"
                    traceback.print_exc()
                    self._notify(job, True)
                    continue
                if job.name:
                    ent = result.setdefault("entity", {})
                    ent.setdefault("name_in_export", ent.get("name"))
                    ent["name"] = job.name
                es.result = result
                progress("reports", None, None)
                es.out = os.path.join(job.dir, f"export-{es.idx}")
                written = render_all(result, es.out, langs=list(LANGS), formats=list(WEB_FORMATS))
                es.files = [os.path.basename(p) for p in written]
                es.seconds = round(time.perf_counter() - t0, 1)
                es.stage = None
                es.state = "done"
                self._notify(job, True)
        finally:
            d.cleanup()                 # temporary copies of inner archives
            shutil.rmtree(job.files_dir, ignore_errors=True)   # the upload is not needed any more
        if job.state != "deleted":
            job.state = "done" if any(e.state == "done" for e in job.exports) else "failed"
            if job.state == "failed" and not job.error:
                job.error = "; ".join(e.error for e in job.exports if e.error) or "failed"

    def _notify(self, job, force=False):
        """Called on progress and state changes. The server is polled instead; the browser build pushes."""

    def close(self):
        for jid in list(self.jobs):
            self.delete(jid)
        shutil.rmtree(self.root, ignore_errors=True)


def clean_stale(tmp=None):
    """Remove work folders of earlier runs that were not shut down cleanly."""
    tmp = tmp or tempfile.gettempdir()
    now = time.time()
    try:
        names = os.listdir(tmp)
    except OSError:
        return
    for n in names:
        if n.startswith(TMP_PREFIX):
            p = os.path.join(tmp, n)
            try:
                if now - os.path.getmtime(p) > STALE_SECONDS:
                    shutil.rmtree(p, ignore_errors=True)
            except OSError:
                pass


def safe_rel(path: str) -> str:
    """A browser-supplied relative path, cleaned: no drive, no root, no '..', no control characters."""
    p = (path or "").replace("\\", "/")
    parts = []
    for part in p.split("/"):
        part = re.sub(r'[\x00-\x1f<>:"|?*]', "_", part).strip()
        if part in ("", ".", ".."):
            continue
        parts.append(part[:200])
    if not parts:
        raise ValueError("empty path")
    return "/".join(parts[:12])


# ---------------------------------------------------------------------------------------------------- HTTP
@lru_cache(maxsize=None)
def static(name: str) -> bytes:
    return resources.files("dsfv.web").joinpath("static", name).read_bytes()


def index_html(app, lang) -> bytes:
    from jinja2 import Environment, PackageLoader, select_autoescape
    from ..i18n import ui_all
    env = Environment(loader=PackageLoader("dsfv.web", "static"), autoescape=select_autoescape(["html"]))
    strings = {lg: ui_all()[lg]["web"] for lg in LANGS}
    return env.get_template("index.html").render(
        token=app.token, version=__version__, lang=lang, langs=list(LANGS),
        strings=strings).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    server_version = f"dsfv/{__version__}"
    protocol_version = "HTTP/1.1"
    app: App = None
    port: int = 0

    def log_message(self, fmt, *args):      # quiet console; errors are printed by the worker
        pass

    # --------------------------------------------------------------- helpers
    def _host_ok(self):
        host = (self.headers.get("Host") or "").lower()
        return host in (f"127.0.0.1:{self.port}", f"localhost:{self.port}")

    def _send(self, code, body=b"", ctype="application/json; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def _err(self, code, msg):
        self._json({"error": msg}, code)

    def _file(self, path, download_name=None, inline=False):
        size = os.path.getsize(path)
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype == "application/json":
            ctype += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        name = download_name or os.path.basename(path)
        disp = "inline" if inline else "attachment"
        self.send_header("Content-Disposition", f"{disp}; filename*=UTF-8''{urllib.parse.quote(name)}")
        self.end_headers()
        with open(path, "rb") as fh:
            shutil.copyfileobj(fh, self.wfile, CHUNK)

    def _parse(self):
        u = urllib.parse.urlsplit(self.path)
        return [urllib.parse.unquote(p) for p in u.path.split("/") if p], dict(urllib.parse.parse_qsl(u.query))

    def _auth(self, q, header_only):
        tok = self.headers.get("X-DSFV-Token")
        if tok and secrets.compare_digest(tok, self.app.token):
            return True
        if not header_only and q.get("t") and secrets.compare_digest(q["t"], self.app.token):
            return True
        return False

    def _body_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 64 * 1024:
            raise ValueError("request too large")
        return json.loads(self.rfile.read(n) or b"{}")

    def _lang(self, q):
        lang = q.get("lang", DEFAULT_LANG)
        return lang if lang in LANGS else DEFAULT_LANG

    # --------------------------------------------------------------- routing
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self._host_ok():
            return self._err(403, "forbidden host")
        parts, q = self._parse()
        try:
            if not parts:
                return self._send(200, index_html(self.app, self._lang(q)), "text/html; charset=utf-8",
                                  {"Content-Security-Policy": CSP})
            if parts[0] == "static" and len(parts) == 2 and parts[1] in STATIC_FILES:
                return self._send(200, static(parts[1]), STATIC_FILES[parts[1]])
            if parts == ["favicon.ico"]:
                return self._send(200, static("favicon.ico"), STATIC_FILES["favicon.ico"])
            if parts[0] != "api":
                return self._err(404, "not found")
            if not self._auth(q, header_only=False):
                return self._err(401, "missing or wrong token")
            return self._get_api(parts[1:], q)
        except (KeyError, IndexError, ValueError):
            return self._err(404, "not found")
        except (BrokenPipeError, ConnectionResetError):
            return None

    def _get_api(self, p, q):
        app = self.app
        if p == ["jobs"]:
            return self._json([app.jobs[j].to_dict(full=False) for j in app.order if j in app.jobs])
        if len(p) >= 2 and p[0] == "jobs":
            job = app.get(p[1])
            if len(p) == 2:
                return self._json(job.to_dict())
            if p[2] == "exports" and len(p) >= 5:
                if not p[3].isdigit():
                    raise KeyError(p[3])
                es = job.exports[int(p[3])]
                if es.state != "done":
                    return self._err(409, "export not checked yet")
                lang = self._lang(q)
                what = p[4]
                if what == "sheets" and len(p) == 5:
                    sheets = es.sheets(lang)
                    out = []
                    for s in sheets:
                        m = {"id": s["id"], "name": s["name"], "kind": s["kind"], "title": s.get("title"),
                             "short_title": s.get("short_title"), "sev": s.get("sev"), "code": s.get("code"),
                             "count": sum(len(t["rows"]) for t in s.get("tables", []))}
                        out.append(m)
                    return self._json({"sheets": out, "summary": sheets[0]})
                if what == "sheets" and len(p) == 6:
                    for s in es.sheets(lang):
                        if s["id"] == p[5]:
                            return self._json(s)
                    raise KeyError(p[5])
                if what in ("dashboard", "report"):
                    from ..report import dashboard, html
                    tq = urllib.parse.quote(app.token)
                    if what == "dashboard":
                        href = f"/api/jobs/{job.id}/exports/{es.idx}/report?lang={lang}&t={tq}"
                        body = dashboard.render(es.view(lang), report_href=href)
                    else:
                        v = dict(es.view(lang), dashboard_href="")
                        body = html.render(v)
                    return self._send(200, body.encode("utf-8"), "text/html; charset=utf-8",
                                      {"Content-Security-Policy": CSP_REPORT})
                if what == "files" and len(p) == 6:
                    name = p[5]
                    if name not in es.files:
                        raise KeyError(name)
                    return self._file(os.path.join(es.out, name))
                if what == "zip":
                    from ..report import stem
                    zpath = os.path.join(job.dir, f"export-{es.idx}.zip")
                    if not os.path.exists(zpath):
                        tmp = zpath + ".part"
                        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
                            for n in es.files:
                                z.write(os.path.join(es.out, n), n)
                        os.replace(tmp, zpath)
                    return self._file(zpath, f"SuperVerify_{stem(es.result)}.zip")
        raise KeyError("/".join(p))

    def do_POST(self):
        if not self._host_ok():
            return self._err(403, "forbidden host")
        parts, q = self._parse()
        if parts[:1] != ["api"] or not self._auth(q, header_only=True):
            return self._err(401, "missing or wrong token")
        p = parts[1:]
        try:
            if p == ["jobs"]:
                b = self._body_json()
                job = self.app.new_job(b.get("kind"), b.get("label"), b.get("profile", "full"), b.get("name"))
                return self._json(job.to_dict(), 201)
            if len(p) == 3 and p[0] == "jobs" and p[2] == "start":
                job = self.app.get(p[1])
                self.app.start(job)
                return self._json(job.to_dict())
            return self._err(404, "not found")
        except KeyError:
            return self._err(404, "not found")
        except ValueError as e:
            return self._err(400, str(e))

    def do_PUT(self):
        if not self._host_ok():
            return self._err(403, "forbidden host")
        parts, q = self._parse()
        if parts[:1] != ["api"] or not self._auth(q, header_only=True):
            return self._err(401, "missing or wrong token")
        p = parts[1:]
        try:
            if len(p) == 3 and p[0] == "jobs" and p[2] == "files":
                job = self.app.get(p[1])
                if job.state != "uploading":
                    return self._err(409, "upload already finished")
                n = int(self.headers.get("Content-Length") or -1)
                if n < 0:
                    return self._err(411, "Content-Length required")
                rel = safe_rel(q.get("path", ""))
                with job.lock:
                    if job.n_files >= MAX_FILES or job.size + n > MAX_UPLOAD:
                        return self._err(413, "upload too large")
                    job.n_files += 1
                    job.size += n
                    job.paths.append(rel)
                target = os.path.join(job.files_dir, *rel.split("/"))
                if not os.path.abspath(target).startswith(os.path.abspath(job.files_dir) + os.sep):
                    return self._err(400, "bad path")
                os.makedirs(os.path.dirname(target), exist_ok=True)
                left = n
                with open(target, "wb") as fh:
                    while left > 0:
                        chunk = self.rfile.read(min(CHUNK, left))
                        if not chunk:
                            break
                        fh.write(chunk)
                        left -= len(chunk)
                if left:
                    return self._err(400, "upload interrupted")
                return self._json({"ok": True, "path": rel})
            return self._err(404, "not found")
        except KeyError:
            return self._err(404, "not found")
        except ValueError as e:
            return self._err(400, str(e))

    def do_DELETE(self):
        if not self._host_ok():
            return self._err(403, "forbidden host")
        parts, q = self._parse()
        if parts[:1] != ["api"] or not self._auth(q, header_only=True):
            return self._err(401, "missing or wrong token")
        p = parts[1:]
        if len(p) == 2 and p[0] == "jobs":
            self.app.delete(p[1])
            return self._json({"ok": True})
        return self._err(404, "not found")


CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data:; frame-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; "
       "form-action 'none'; frame-ancestors 'none'")
# reports and dashboards: own inline styles and script, shown inside the app's iframe or in a new tab;
# the typeface is embedded as data: URIs (brand.py)
CSP_REPORT = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; "
              "font-src data:; frame-ancestors 'self'; base-uri 'none'; form-action 'none'")
# the only files under /static/ (web/static): the front end, the typeface (Inter Tight, OFL) and the logo
STATIC_FILES = {
    "app.js": "text/javascript; charset=utf-8",
    "app.css": "text/css; charset=utf-8",
    "inter-tight-latin.woff2": "font/woff2",
    "inter-tight-vietnamese.woff2": "font/woff2",
    "OFL-InterTight.txt": "text/plain; charset=utf-8",
    "favicon.svg": "image/svg+xml",
    "favicon.ico": "image/x-icon",
    "apple-touch-icon.png": "image/png",
    "mark.svg": "image/svg+xml",
}


def _free_port(preferred):
    for port in (preferred, 0):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(("127.0.0.1", port))
            p = s.getsockname()[1]
            s.close()
            return p
        except OSError:
            s.close()
    raise OSError("no free port")


def make_server(port=8765, workdir=None, jobs=None):
    """Create (app, httpd, url) without starting it; used by `serve` and the tests."""
    clean_stale()
    app = App(workdir=workdir, jobs=jobs)
    port = _free_port(port)

    class H(Handler):
        pass
    H.app, H.port = app, port
    httpd = ThreadingHTTPServer(("127.0.0.1", port), H)
    httpd.daemon_threads = True
    return app, httpd, f"http://127.0.0.1:{port}/"


def serve(port=8765, open_browser=True, jobs=None, lang=DEFAULT_LANG) -> int:
    app, httpd, url = make_server(port, jobs=jobs)
    print(f"SuperVerify {__version__}")
    print(f"Đang chạy tại / Running at: {url}")
    print("Giữ cửa sổ này mở trong khi dùng. Đóng cửa sổ (hoặc Ctrl+C) để dừng và xóa mọi dữ liệu đã tải lên.")
    print("Keep this window open while you use it. Close it (or press Ctrl+C) to stop and delete all uploads.")
    keep = _install_stop_handlers(app)          # noqa: F841 - the Windows callback must stay referenced
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url + (f"?lang={lang}" if lang != DEFAULT_LANG else ""))).start()
    try:
        httpd.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        app.close()
        print("Đã dừng, dữ liệu tạm đã xóa / Stopped, temporary data deleted.")
    return 0


def _install_stop_handlers(app):
    """Stop cleanly on Ctrl+C, SIGTERM and Ctrl+Break, and delete the data when the console window is closed.

    Closing the window is how most users stop it on Windows. Python gets no exception for that (the process is
    ended a few seconds after CTRL_CLOSE_EVENT), so a console handler deletes the work folder right away."""
    def stop(*_):
        raise KeyboardInterrupt
    if signal.getsignal(signal.SIGINT) is signal.SIG_IGN:      # started from a shell that ignores Ctrl+C
        signal.signal(signal.SIGINT, signal.default_int_handler)
    for name in ("SIGTERM", "SIGBREAK"):
        if hasattr(signal, name):
            try:
                signal.signal(getattr(signal, name), stop)
            except (OSError, ValueError):
                pass
    if os.name != "nt":
        return None
    try:
        import ctypes
        HANDLER = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_uint)

        def on_console_event(event):
            if event in (2, 5, 6):          # CTRL_CLOSE_EVENT, CTRL_LOGOFF_EVENT, CTRL_SHUTDOWN_EVENT
                app.close()
            return 0                        # let the next handler (Python's Ctrl+C handling) run as well
        cb = HANDLER(on_console_event)
        ctypes.windll.kernel32.SetConsoleCtrlHandler(cb, True)
        return cb
    except Exception:                       # no console (pythonw) or no ctypes: the 6-hour cleanup still applies
        return None
