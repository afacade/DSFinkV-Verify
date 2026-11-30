"""The checker in a browser tab with no server: the GitHub Pages build (see docs/output/pages.md).

Pyodide runs this module inside a Web Worker (pages/worker.js). It keeps the same jobs and returns the same JSON
as `dsfv serve` (server.py), without HTTP and without threads:

- `api(method, path, body_json)` answers what app.js would ask the local server, as
  (status, content type, payload, file name); payload is str (JSON, HTML) or bytes (downloads);
- `add_files(job_id, items_json)` registers the files the user picked; the worker then mounts them read-only
  (WORKERFS) at `upload_dir(job_id)`, so nothing is copied and nothing leaves the computer;
- `run(job_id)` checks a started job; progress goes to the page through the notify callback (a JSON string),
  because the worker cannot answer polls while Python is busy.
"""
from __future__ import annotations

import json
import os
import shutil
import threading
import time
import urllib.parse
import zipfile

from .server import MAX_FILES, App, safe_rel

REPORT_LINK = "#dsfv-report"     # the dashboard's "open the full report" link; the page opens the report itself
NOTIFY_EVERY = 0.15              # seconds between progress messages (state changes are always sent)


class BrowserApp(App):
    def __init__(self, workdir="/dsfv-work", notify=None):
        # no worker thread: Pyodide cannot start threads, the page calls run() instead
        os.makedirs(workdir, exist_ok=True)
        self.root = workdir
        self.token = ""
        self.jobs = {}
        self.order = []
        self.lock = threading.Lock()
        self.q = None
        self.sig_jobs = 1             # no process pool in the browser
        self.worker = None
        self._cb = notify
        self._last = 0.0

    # ------------------------------------------------------------------ jobs
    def start(self, job):
        if job.state != "uploading":
            raise ValueError("already started")
        if job.n_files == 0:
            raise ValueError("nothing uploaded")
        job.state = "queued"

    def upload_dir(self, jid) -> str:
        return self.get(jid).files_dir

    def add_files(self, jid, items_json) -> str:
        """items: [[path, size], …] as picked in the browser. Returns the cleaned paths as JSON, None where a
        file is skipped (same cleaned path twice). The worker mounts the files under these names."""
        job = self.get(jid)
        if job.state != "uploading":
            raise ValueError("upload already finished")
        out, seen = [], set(job.paths)
        for path, size in json.loads(items_json):
            rel = safe_rel(path)
            if rel in seen:
                out.append(None)
                continue
            if job.n_files >= MAX_FILES:
                raise ValueError("upload too large")
            seen.add(rel)
            job.n_files += 1
            job.size += int(size or 0)
            job.paths.append(rel)
            out.append(rel)
        return json.dumps(out)

    def run(self, jid):
        job = self.get(jid)
        if job.state != "queued":
            return
        try:
            self._run(job)
        except Exception as e:          # same rule as the server's worker: never lose the page
            job.state = "failed"
            job.error = f"{type(e).__name__}: {e}"
        self._notify(job, True)

    def drop_upload(self, jid):
        """After the worker unmounted the picked files: remove the (now empty) upload folder."""
        job = self.jobs.get(jid)
        if job:
            shutil.rmtree(job.files_dir, ignore_errors=True)

    def list(self):
        return [self.jobs[j].to_dict(full=False) for j in self.order if j in self.jobs]

    def _notify(self, job, force=False):
        if not self._cb or job.state == "deleted":
            return
        now = time.monotonic()
        if not force and now - self._last < NOTIFY_EVERY:
            return
        self._last = now
        self._cb(json.dumps({"job": job.to_dict(), "list": self.list()}, ensure_ascii=False))

    # ------------------------------------------------------------------ the API of server.py, without HTTP
    def api(self, method, path, body_json=None):
        u = urllib.parse.urlsplit(path)
        parts = [urllib.parse.unquote(p) for p in u.path.split("/") if p]
        q = dict(urllib.parse.parse_qsl(u.query))
        try:
            if parts[:1] != ["api"]:
                raise KeyError(path)
            p = parts[1:]
            if method == "GET":
                return self._get(p, q)
            if method == "POST" and p == ["jobs"]:
                b = json.loads(body_json or "{}")
                job = self.new_job(b.get("kind"), b.get("label"), b.get("profile", "full"), b.get("name"))
                return _json(job.to_dict(), 201)
            if method == "POST" and len(p) == 3 and p[0] == "jobs" and p[2] == "start":
                job = self.get(p[1])
                self.start(job)
                return _json(job.to_dict())
            if method == "DELETE" and len(p) == 2 and p[0] == "jobs":
                self.delete(p[1])
                return _json({"ok": True})
            raise KeyError(path)
        except (KeyError, IndexError):
            return _json({"error": "not found"}, 404)
        except ValueError as e:
            return _json({"error": str(e)}, 400)

    def _get(self, p, q):
        if p == ["jobs"]:
            return _json(self.list())
        if len(p) < 2 or p[0] != "jobs":
            raise KeyError("/".join(p))
        job = self.get(p[1])
        if len(p) == 2:
            return _json(job.to_dict())
        if p[2] != "exports" or len(p) < 5 or not p[3].isdigit():
            raise KeyError("/".join(p))
        es = job.exports[int(p[3])]
        if es.state != "done":
            return _json({"error": "export not checked yet"}, 409)
        from ..i18n import DEFAULT_LANG, LANGS
        lang = q.get("lang", DEFAULT_LANG)
        if lang not in LANGS:
            lang = DEFAULT_LANG
        what = p[4]
        if what == "sheets" and len(p) == 5:
            sheets = es.sheets(lang)
            out = [{"id": s["id"], "name": s["name"], "kind": s["kind"], "title": s.get("title"),
                    "short_title": s.get("short_title"), "sev": s.get("sev"), "code": s.get("code"),
                    "count": sum(len(t["rows"]) for t in s.get("tables", []))} for s in sheets]
            return _json({"sheets": out, "summary": sheets[0]})
        if what == "sheets" and len(p) == 6:
            for s in es.sheets(lang):
                if s["id"] == p[5]:
                    return _json(s)
            raise KeyError(p[5])
        if what == "dashboard" and len(p) == 5:
            from ..report import dashboard
            return 200, "text/html", dashboard.render(es.view(lang), report_href=REPORT_LINK), None
        if what == "report" and len(p) == 5:
            from ..report import html
            return 200, "text/html", html.render(dict(es.view(lang), dashboard_href="")), None
        if what == "files" and len(p) == 6:
            name = p[5]
            if name not in es.files:
                raise KeyError(name)
            with open(os.path.join(es.out, name), "rb") as fh:
                return 200, _ctype(name), fh.read(), name
        if what == "zip" and len(p) == 5:
            from ..report import stem
            zpath = os.path.join(job.dir, f"export-{es.idx}.zip")
            if not os.path.exists(zpath):
                with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
                    for n in es.files:
                        z.write(os.path.join(es.out, n), n)
            with open(zpath, "rb") as fh:
                return 200, "application/zip", fh.read(), f"SuperVerify_{stem(es.result)}.zip"
        raise KeyError("/".join(p))


def _json(obj, status=200):
    return status, "application/json", json.dumps(obj, ensure_ascii=False), None


def _ctype(name):
    ext = name.rsplit(".", 1)[-1].lower()
    return {"html": "text/html", "json": "application/json", "csv": "text/csv",
            "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}.get(ext,
                                                                                          "application/octet-stream")


def make_app():
    """Used by pages/worker.js: progress goes to the worker's global dsfvNotify(json)."""
    try:
        import js                       # only inside Pyodide
        cb = js.dsfvNotify
    except Exception:
        cb = None
    return BrowserApp(notify=cb)
