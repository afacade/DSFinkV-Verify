"""GitHub Pages build: dsfv.web.browser without Pyodide. The worker's WORKERFS mount is replaced by copying."""
import io
import json
import os
import shutil
import zipfile

import pytest

from dsfv.synth import generate
from dsfv.web.browser import REPORT_LINK, BrowserApp


@pytest.fixture(scope="module")
def export_dir(tmp_path_factory):
    folder = tmp_path_factory.mktemp("export")
    generate(str(folder), days=4, receipts_per_day=3, seed=21)
    return str(folder)


def _pick(app, jid, items):
    """What worker.js does: register the picked files, then make them readable under the cleaned names."""
    names = json.loads(app.add_files(jid, json.dumps([[p, os.path.getsize(src)] for p, src in items])))
    base = app.upload_dir(jid)
    for name, (_, src) in zip(names, items):
        if name:
            os.makedirs(os.path.dirname(os.path.join(base, name)), exist_ok=True)
            shutil.copy(src, os.path.join(base, name))
    return names


def _ok(r, status=200):
    st, ctype, payload, _ = r
    assert st == status, payload
    return json.loads(payload) if ctype == "application/json" else payload


def test_folder_flow(tmp_path, export_dir):
    seen = []
    app = BrowserApp(workdir=str(tmp_path / "work"), notify=lambda s: seen.append(json.loads(s)))
    job = _ok(app.api("POST", "/api/jobs", json.dumps({"kind": "folder", "label": "exp", "profile": "full",
                                                         "name": "Test GmbH"})), 201)
    items = []
    for root, _, files in os.walk(export_dir):
        for f in files:
            src = os.path.join(root, f)
            items.append(("exp/" + os.path.relpath(src, export_dir).replace(os.sep, "/"), src))
    names = _pick(app, job["id"], items)
    assert all(n and n.startswith("exp/") for n in names)
    started = _ok(app.api("POST", f"/api/jobs/{job['id']}/start"))
    assert started["state"] == "queued"
    app.run(job["id"])

    # progress was pushed while it ran, and the last message is the finished job
    assert any(m["job"]["state"] == "running" for m in seen)
    assert seen[-1]["job"]["state"] == "done" and seen[-1]["list"][0]["id"] == job["id"]

    j = _ok(app.api("GET", f"/api/jobs/{job['id']}"))
    assert j["state"] == "done" and len(j["exports"]) == 1
    e = j["exports"][0]
    assert e["summary"]["name"] == "Test GmbH" and e["summary"]["receipts"] > 0
    base = f"/api/jobs/{job['id']}/exports/0"
    for lang in ("en", "vi", "de"):
        sh = _ok(app.api("GET", f"{base}/sheets?lang={lang}"))
        assert sh["sheets"][0]["kind"] == "summary"
        one = _ok(app.api("GET", f"{base}/sheets/{sh['sheets'][-1]['id']}?lang={lang}"))
        assert "tables" in one
        dash = _ok(app.api("GET", f"{base}/dashboard?lang={lang}"))
        assert dash.lstrip().lower().startswith("<!doctype html") and REPORT_LINK in dash
        rep = _ok(app.api("GET", f"{base}/report?lang={lang}"))
        assert "<html" in rep.lower()
    # downloads: the findings workbook in every language and result.json, nothing else
    assert sorted(f.rsplit("_", 1)[-1] if f.endswith(".xlsx") else "json" for f in e["files"]) == \
        ["de.xlsx", "en.xlsx", "json", "vi.xlsx"]
    assert all(f.startswith("findings_") for f in e["files"] if f.endswith(".xlsx"))
    for name in e["files"]:
        st, ctype, data, fname = app.api("GET", f"{base}/files/{name}")
        assert st == 200 and isinstance(data, bytes) and data and fname == name
    st, ctype, data, fname = app.api("GET", f"{base}/zip")
    assert st == 200 and ctype == "application/zip" and fname.startswith("SuperVerify_")
    assert sorted(zipfile.ZipFile(io.BytesIO(data)).namelist()) == sorted(e["files"])
    assert not os.path.exists(app.upload_dir(job["id"])) or not os.listdir(app.upload_dir(job["id"]))

    _ok(app.api("DELETE", f"/api/jobs/{job['id']}"))
    assert _ok(app.api("GET", "/api/jobs")) == []
    assert _ok(app.api("GET", f"/api/jobs/{job['id']}"), 404)


def test_zip_flow_and_guards(tmp_path, export_dir):
    zpath = tmp_path / "export.zip"
    with zipfile.ZipFile(zpath, "w") as z:
        for root, _, files in os.walk(export_dir):
            for f in files:
                src = os.path.join(root, f)
                z.write(src, os.path.relpath(src, export_dir))
    app = BrowserApp(workdir=str(tmp_path / "work"))
    job = _ok(app.api("POST", "/api/jobs", json.dumps({"kind": "zip", "label": "export.zip"})), 201)
    # nothing picked yet → cannot start
    assert app.api("POST", f"/api/jobs/{job['id']}/start")[0] == 400
    # paths are cleaned like the server's uploads; the same cleaned path twice is skipped
    names = _pick(app, job["id"], [("../../export.zip", str(zpath)), ("export.zip", str(zpath))])
    assert names == ["export.zip", None]
    _ok(app.api("POST", f"/api/jobs/{job['id']}/start"))
    assert app.api("POST", f"/api/jobs/{job['id']}/start")[0] == 400       # already started
    with pytest.raises(ValueError):
        app.add_files(job["id"], json.dumps([["late.csv", 1]]))
    app.run(job["id"])
    j = _ok(app.api("GET", f"/api/jobs/{job['id']}"))
    assert j["state"] == "done", j
    # unknown routes and bad input
    assert app.api("GET", "/api/nope")[0] == 404
    assert app.api("GET", f"/api/jobs/{job['id']}/exports/9/sheets")[0] == 404
    assert app.api("GET", f"/api/jobs/{job['id']}/exports/0/files/../../etc")[0] == 404
    assert app.api("POST", "/api/jobs", json.dumps({"kind": "rar"}))[0] == 400


def test_nothing_found(tmp_path):
    f = tmp_path / "notes.txt"
    f.write_text("hello")
    app = BrowserApp(workdir=str(tmp_path / "work"))
    job = _ok(app.api("POST", "/api/jobs", json.dumps({"kind": "folder", "label": "x"})), 201)
    _pick(app, job["id"], [("x/notes.txt", str(f))])
    _ok(app.api("POST", f"/api/jobs/{job['id']}/start"))
    app.run(job["id"])
    j = _ok(app.api("GET", f"/api/jobs/{job['id']}"))
    assert j["state"] == "failed" and j["error"]
