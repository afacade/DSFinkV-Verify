"""Local web app (dsfv serve): guards, upload handling and the job flow, over real HTTP on 127.0.0.1."""
import http.client
import io
import json
import os
import threading
import time
import zipfile

import pytest

from dsfv.synth import generate
from dsfv.web.server import make_server, safe_rel


@pytest.fixture(scope="module")
def export_dir(tmp_path_factory):
    folder = tmp_path_factory.mktemp("export")
    generate(str(folder), days=4, receipts_per_day=3, seed=21)
    return str(folder)


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    app, httpd, url = make_server(0, workdir=str(tmp_path_factory.mktemp("work")), jobs=1)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield app, httpd.server_address[1]
    httpd.shutdown()
    httpd.server_close()
    app.close()


class Client:
    def __init__(self, port, token, host=None):
        self.port, self.token = port, token
        self.host = host or f"127.0.0.1:{port}"

    def req(self, method, path, body=None, token=True, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        h = {"Host": self.host}
        if token:
            h["X-DSFV-Token"] = self.token
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
            h["Content-Type"] = "application/json"
        if body is not None:
            h["Content-Length"] = str(len(body))
        h.update(headers or {})
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, dict(r.getheaders()), data

    def json(self, method, path, body=None, **kw):
        st, hd, data = self.req(method, path, body, **kw)
        return st, (json.loads(data) if data and hd.get("Content-Type", "").startswith("application/json") else data)


@pytest.fixture(scope="module")
def client(server):
    app, port = server
    return Client(port, app.token)


def _wait(client, jid, timeout=120):
    t0 = time.time()
    while time.time() - t0 < timeout:
        st, job = client.json("GET", f"/api/jobs/{jid}")
        assert st == 200
        if job["state"] in ("done", "failed"):
            return job
        time.sleep(0.2)
    raise AssertionError("job did not finish")


def _zip(folder, prefix=""):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(os.listdir(folder)):
            z.write(os.path.join(folder, n), prefix + n)
    return buf.getvalue()


# ------------------------------------------------------------------------------------------------- guards
def test_safe_rel():
    assert safe_rel("a/b/c.csv") == "a/b/c.csv"
    assert safe_rel("../../etc/passwd") == "etc/passwd"
    assert safe_rel("C:\\Users\\x\\..\\y.zip") == "C_/Users/x/y.zip"
    assert safe_rel("/abs/./p") == "abs/p"
    assert safe_rel("a\x00b") == "a_b"
    with pytest.raises(ValueError):
        safe_rel("../..")


def test_index_page(client):
    st, hd, body = client.req("GET", "/", token=False)
    assert st == 200 and b"window.DSFV" in body
    assert client.token.encode() in body
    assert "frame-ancestors 'none'" in hd["Content-Security-Policy"]
    assert hd["Cache-Control"] == "no-store"


def test_static_files(client):
    for name in ("app.js", "app.css"):
        st, hd, body = client.req("GET", f"/static/{name}", token=False)
        assert st == 200 and body
    # typeface and logo (design system): served with their own types, every file the page links exists
    for name, ctype in (("inter-tight-latin.woff2", "font/woff2"), ("inter-tight-vietnamese.woff2", "font/woff2"),
                        ("favicon.svg", "image/svg+xml"), ("apple-touch-icon.png", "image/png"), ("mark.svg", "image/svg+xml")):
        st, hd, body = client.req("GET", f"/static/{name}", token=False)
        assert st == 200 and body and hd["Content-Type"] == ctype, name
    st, hd, body = client.req("GET", "/favicon.ico", token=False)
    assert st == 200 and hd["Content-Type"] == "image/x-icon" and body[:4] == b"\x00\x00\x01\x00"
    st, _, page = client.req("GET", "/", token=False)
    for ref in ("/static/favicon.svg", "/static/inter-tight-latin.woff2", "/static/app.css", 'class="mark"'):
        assert ref.encode() in page
    for name in ("../server.py", "index.html", "nope.woff2"):
        st, _, _ = client.req("GET", f"/static/{name}", token=False)
        assert st == 404, name


def test_wrong_host_rejected(server):
    app, port = server
    for host in ("evil.example", f"evil.example:{port}", f"127.0.0.1:{port + 1}"):
        st, _, _ = Client(port, app.token, host=host).req("GET", "/")
        assert st == 403


def test_localhost_host_allowed(server):
    app, port = server
    st, _, _ = Client(port, app.token, host=f"localhost:{port}").req("GET", "/", token=False)
    assert st == 200


def test_token_required(client):
    assert client.req("GET", "/api/jobs", token=False)[0] == 401
    assert client.req("GET", "/api/jobs", token=False, headers={"X-DSFV-Token": "nope"})[0] == 401
    assert client.req("GET", f"/api/jobs?t={client.token}", token=False)[0] == 200      # read-only GET
    assert client.req("POST", "/api/jobs", {"kind": "zip"}, token=False)[0] == 401
    # a query token is not enough to change anything
    assert client.req("POST", f"/api/jobs?t={client.token}", {"kind": "zip"}, token=False)[0] == 401
    assert client.req("DELETE", f"/api/jobs/x?t={client.token}", token=False)[0] == 401


def test_bad_requests(client):
    assert client.json("POST", "/api/jobs", {"kind": "exe"})[0] == 400
    assert client.json("POST", "/api/jobs", {"kind": "zip", "profile": "nope"})[0] == 400
    assert client.json("GET", "/api/jobs/doesnotexist")[0] == 404
    assert client.json("GET", "/api")[0] == 404
    st, job = client.json("POST", "/api/jobs", {"kind": "zip", "label": "x.zip"})
    assert st == 201
    assert client.json("POST", f"/api/jobs/{job['id']}/start")[0] == 400               # nothing uploaded
    assert client.json("GET", f"/api/jobs/{job['id']}/exports/-1/sheets")[0] == 404
    assert client.json("GET", f"/api/jobs/{job['id']}/exports/abc/sheets")[0] == 404
    st, _, _ = client.req("PUT", f"/api/jobs/{job['id']}/files?path=..%2F..", b"x")
    assert st == 400
    client.req("DELETE", f"/api/jobs/{job['id']}")


def test_upload_path_stays_inside(client, server):
    app, _ = server
    st, job = client.json("POST", "/api/jobs", {"kind": "folder", "label": "f"})
    jid = job["id"]
    st, r = client.json("PUT", f"/api/jobs/{jid}/files?path=..%2F..%2Foutside.txt", b"hello")
    assert st == 200 and r["path"] == "outside.txt"
    files_dir = app.jobs[jid].files_dir
    assert os.path.isfile(os.path.join(files_dir, "outside.txt"))
    assert not os.path.exists(os.path.join(os.path.dirname(os.path.dirname(files_dir)), "outside.txt"))
    client.req("DELETE", f"/api/jobs/{jid}")
    assert not os.path.exists(files_dir)


# ---------------------------------------------------------------------------------------------- job flow
def test_zip_of_zips_flow(client, export_dir):
    outer = io.BytesIO()
    with zipfile.ZipFile(outer, "w") as z:
        z.writestr("DSFinK_2022.zip", _zip(export_dir))
        z.writestr("DSFinK_2023.zip", _zip(export_dir))
    st, job = client.json("POST", "/api/jobs", {"kind": "zip", "label": "drive.zip", "name": "Test Shop"})
    jid = job["id"]
    assert client.json("PUT", f"/api/jobs/{jid}/files?path=drive.zip", outer.getvalue())[0] == 200
    assert client.json("POST", f"/api/jobs/{jid}/start")[0] == 200
    # no more uploads once started
    assert client.json("PUT", f"/api/jobs/{jid}/files?path=late.zip", b"x")[0] == 409
    job = _wait(client, jid)
    assert job["state"] == "done", job
    assert [e["name"] for e in job["exports"]] == ["DSFinK_2022", "DSFinK_2023"]
    e0 = job["exports"][0]
    assert e0["state"] == "done" and e0["origin"] == "inner"

    st, sh = client.json("GET", f"/api/jobs/{jid}/exports/0/sheets?lang=en")
    assert st == 200 and sh["sheets"][0]["id"] == "summary"
    assert not any(s["id"] == "code-9908" for s in sh["sheets"])     # 9000s are not in the findings file
    st, one = client.json("GET", f"/api/jobs/{jid}/exports/0/sheets/closings?lang=vi")
    assert st == 200 and len(one["tables"][0]["rows"]) == 4

    st, hd, body = client.req("GET", f"/api/jobs/{jid}/exports/0/dashboard?lang=vi")
    assert st == 200 and b"Test Shop" in body and "frame-ancestors 'self'" in hd["Content-Security-Policy"]
    st, hd, body = client.req("GET", f"/api/jobs/{jid}/exports/1/report?lang=en")
    assert st == 200 and body.startswith(b"<!DOCTYPE html>")

    xlsx = [f for f in e0["files"] if f.endswith("_vi.xlsx")][0]
    st, hd, body = client.req("GET", f"/api/jobs/{jid}/exports/0/files/{xlsx}")
    assert st == 200 and body[:2] == b"PK" and "attachment" in hd["Content-Disposition"]
    assert client.req("GET", f"/api/jobs/{jid}/exports/0/files/..%2F..%2Fsecret")[0] == 404
    st, hd, body = client.req("GET", f"/api/jobs/{jid}/exports/0/zip")
    assert st == 200
    assert sorted(zipfile.ZipFile(io.BytesIO(body)).namelist()) == sorted(e0["files"])

    st, lst = client.json("GET", "/api/jobs")
    assert jid in [j["id"] for j in lst]
    assert client.json("DELETE", f"/api/jobs/{jid}")[0] == 200
    assert client.json("GET", f"/api/jobs/{jid}")[0] == 404


def test_folder_upload_flow(client, server, export_dir):
    """What the browser sends for 'choose folder': one PUT per file, keeping the relative path."""
    app, _ = server
    st, job = client.json("POST", "/api/jobs", {"kind": "folder", "label": "Export 2024", "profile": "quick"})
    jid = job["id"]
    for n in sorted(os.listdir(export_dir)):
        with open(os.path.join(export_dir, n), "rb") as fh:
            assert client.json("PUT", f"/api/jobs/{jid}/files?path=Export%202024%2F{n}", fh.read())[0] == 200
    files_dir = app.jobs[jid].files_dir
    client.json("POST", f"/api/jobs/{jid}/start")
    job = _wait(client, jid)
    assert job["state"] == "done", job
    assert len(job["exports"]) == 1 and job["exports"][0]["origin"] == "input"
    assert not os.path.exists(files_dir)                          # upload removed after the check
    client.req("DELETE", f"/api/jobs/{jid}")


def test_nothing_found_fails_cleanly(client):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("photos/a.jpg", b"x")
    st, job = client.json("POST", "/api/jobs", {"kind": "zip", "label": "x.zip"})
    jid = job["id"]
    client.json("PUT", f"/api/jobs/{jid}/files?path=x.zip", buf.getvalue())
    client.json("POST", f"/api/jobs/{jid}/start")
    job = _wait(client, jid)
    assert job["state"] == "failed" and "No DSFinV-K files" in job["error"]
    client.req("DELETE", f"/api/jobs/{jid}")


def test_several_zips_flow(client, server, tmp_path):
    """'Choose zip files' with several: each zip is discovered on its own (a Drive zip of zips among them still
    works), a zip without an export is listed instead of failing the job, and every export says which upload it
    came from and its period, which the page groups by year."""
    from datetime import date
    folders = {}
    for year in (2022, 2023, 2024):
        f = tmp_path / str(year)
        generate(str(f), days=2, receipts_per_day=2, seed=year, start=date(year, 3, 1))
        folders[year] = str(f)
    drive = io.BytesIO()
    with zipfile.ZipFile(drive, "w") as z:
        z.writestr("Kasse_2023.zip", _zip(folders[2023]))
        z.writestr("Kasse_2024.zip", _zip(folders[2024]))
    junk = io.BytesIO()
    with zipfile.ZipFile(junk, "w") as z:
        z.writestr("photos/a.jpg", b"x")
    st, job = client.json("POST", "/api/jobs", {"kind": "zips", "label": "3 zip files", "profile": "quick"})
    assert st == 201
    jid = job["id"]
    for name, body in (("DSFinK_2022.zip", _zip(folders[2022])), ("drive-download.zip", drive.getvalue()),
                       ("photos.zip", junk.getvalue())):
        assert client.json("PUT", f"/api/jobs/{jid}/files?path={name}", body)[0] == 200
    client.json("POST", f"/api/jobs/{jid}/start")
    job = _wait(client, jid)
    assert job["state"] == "done", job
    got = sorted((e["name"], e["upload"], e["origin"], e["summary"]["period"]["from"][:4]) for e in job["exports"])
    assert got == [("DSFinK_2022", "DSFinK_2022.zip", "input", "2022"),
                   ("Kasse_2023", "drive-download.zip", "inner", "2023"),
                   ("Kasse_2024", "drive-download.zip", "inner", "2024")]
    assert {"path": "photos.zip", "reason": "no_export"} in job["skipped"]
    assert [e["idx"] for e in job["exports"]] == [0, 1, 2]
    assert client.json("GET", f"/api/jobs/{jid}/exports/2/sheets?lang=de")[0] == 200
    assert not os.path.exists(server[0].jobs[jid].files_dir)
    client.req("DELETE", f"/api/jobs/{jid}")


def test_several_zips_none_usable(client):
    st, job = client.json("POST", "/api/jobs", {"kind": "zips", "label": "2 zip files"})
    jid = job["id"]
    for name in ("a.zip", "b.zip"):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("readme.txt", b"x")
        client.json("PUT", f"/api/jobs/{jid}/files?path={name}", buf.getvalue())
    client.json("POST", f"/api/jobs/{jid}/start")
    job = _wait(client, jid)
    assert job["state"] == "failed" and "a.zip" in job["error"] and "b.zip" in job["error"]
    client.req("DELETE", f"/api/jobs/{jid}")
