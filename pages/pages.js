/* SuperVerify on GitHub Pages: the transport app.js uses instead of the local server (DSFV.transport).
   Python (dsfv.web.browser) runs in worker.js; this side only passes messages, keeps the latest progress so the
   page can poll while Python is busy, and turns downloads and report pages into blob URLs. */
(() => {
  "use strict";
  const D = window.DSFV;
  const worker = new Worker("worker.js?v=" + encodeURIComponent(D.build), { type: "module" });
  let seq = 0;
  const waiting = new Map();
  let ready = false;
  let failed = null;
  let stage = "runtime";
  let running = 0;                 // run() calls the worker is busy with
  const snaps = {};                // job id -> latest full job pushed by Python
  let listSnap = [];
  const blobs = new Map();         // api path -> Promise<blob URL>

  // ---------------------------------------------------------------- engine status line
  const S = () => D.strings[document.documentElement.lang] || D.strings[D.lang];
  function renderEngine() {
    const box = document.getElementById("engine");
    if (!box) return;
    if (ready) { box.hidden = true; return; }
    box.hidden = false;
    box.classList.toggle("failed", !!failed);
    const t = failed ? S().engine_failed.replace("{error}", failed) : S()["engine_" + stage] || "…";
    document.getElementById("engine-text").textContent = t;
  }
  document.addEventListener("click", (e) => {
    if (e.target.closest && e.target.closest("#lang-switch")) setTimeout(renderEngine, 0);
  });
  document.addEventListener("DOMContentLoaded", renderEngine);
  renderEngine();

  function die(msg) {
    if (failed) return;
    failed = msg || "error";
    for (const w of waiting.values()) w.reject(new Error(failed));
    waiting.clear();
    renderEngine();
  }

  worker.onmessage = (ev) => {
    const m = ev.data;
    if (m.type === "status") { stage = m.stage; return renderEngine(); }
    if (m.type === "ready") { ready = true; return renderEngine(); }
    if (m.type === "fatal") return die(m.error);
    if (m.type === "job") { snaps[m.job.id] = m.job; listSnap = m.list; return; }
    const w = waiting.get(m.id);
    if (!w) return;
    waiting.delete(m.id);
    if (m.ok) w.resolve(m); else w.reject(new Error(m.error));
  };
  worker.onerror = (e) => { e.preventDefault(); die(e.message || "worker error"); };

  function call(msg, transfer) {
    if (failed) return Promise.reject(new Error(failed));
    return new Promise((resolve, reject) => {
      const id = ++seq;
      waiting.set(id, { resolve, reject });
      worker.postMessage(Object.assign({ id }, msg), transfer || []);
    });
  }
  function check(r) {
    if (r.status >= 400) {
      let m = String(r.status);
      try { m = JSON.parse(r.text).error || m; } catch (_) { /* keep status */ }
      throw new Error(m);
    }
    return r;
  }

  function startRun(jid) {
    running++;
    call({ op: "run", job: jid }).catch(() => { /* the job shows failed; a dead engine shows the banner */ })
      .finally(() => { running--; });
  }

  async function api(method, path, body) {
    const p = path.split("?")[0];
    if (method === "GET") {
      // Python is busy checking: answer polls from what it pushed
      if (p === "/api/jobs" && (running || !ready)) return listSnap;
      const m = p.match(/^\/api\/jobs\/([^/]+)$/);
      if (m && running && snaps[m[1]]) return snaps[m[1]];
    }
    const r = check(await call({ op: "api", method, path, body: body === undefined ? null : JSON.stringify(body) }));
    const out = JSON.parse(r.text);
    const start = method === "POST" && p.match(/^\/api\/jobs\/([^/]+)\/start$/);
    if (start) { snaps[start[1]] = out; startRun(start[1]); }
    if (method === "DELETE") forget(p.split("/")[3]);
    return out;
  }

  function addFiles(jid, files) {
    // File objects go to the worker as they are; it reads them in place (nothing is copied or sent anywhere)
    return call({ op: "files", job: jid, files: files.map((f) => ({ path: f.path, file: f.file })) }).then(check);
  }

  function blobFor(path) {          // -> Promise<{url, filename}>
    if (!blobs.has(path)) {
      const p = call({ op: "api", method: "GET", path, body: null }).then(check).then((r) => ({
        url: URL.createObjectURL(new Blob([r.bytes || r.text], { type: r.ctype + (r.bytes ? "" : ";charset=utf-8") })),
        filename: r.filename,
      }));
      p.catch(() => blobs.delete(path));
      blobs.set(path, p);
    }
    return blobs.get(path);
  }
  const blobUrl = (path) => blobFor(path).then((b) => b.url);
  function forget(jid) {
    for (const [k, p] of blobs) {
      if (k.startsWith(`/api/jobs/${jid}/`)) { p.then((b) => URL.revokeObjectURL(b.url), () => {}); blobs.delete(k); }
    }
    delete snaps[jid];
  }
  async function download(path, name) {
    let b;
    try { b = await blobFor(path); } catch (e) { alert(e.message); return; }
    const a = document.createElement("a");
    a.href = b.url;
    a.download = name || b.filename || "download";
    document.body.append(a);
    a.click();
    a.remove();
  }
  function openTab(path) {
    const w = window.open("about:blank", "_blank");   // opened inside the click, so it is not blocked
    blobUrl(path).then((u) => { if (w) w.location.href = u; else window.open(u, "_blank"); },
      (e) => { if (w) w.close(); alert(e.message); });
  }

  D.transport = { api, addFiles, blobUrl, download, openTab, dead: () => !!failed };
})();
