/* SuperVerify on GitHub Pages: the checker engine (an ES module worker). Runs Pyodide (CPython for WebAssembly) and the dsfv
   package in this Web Worker, so the page stays responsive while an export is checked.
   Messages are handled one after the other; while run() is busy, progress goes out as {type: "job"}. */
const CONFIG = /*CONFIG*/ {};

const PACKAGES = ["micropip", "cryptography", "pyyaml", "jinja2", "markupsafe", "tzdata"];
let pyodide = null;
let app = null;
const mounted = {};               // job id -> mount point of the files the user picked

self.dsfvNotify = (s) => {        // called from Python during run()
  const m = JSON.parse(s);
  self.postMessage({ type: "job", job: m.job, list: m.list });
};

async function init() {
  self.postMessage({ type: "status", stage: "runtime" });
  const base = new URL(CONFIG.pyodide, self.location.href).href;   // hosted with the site: site/pyodide/
  // Pyodide 314 runs only in module workers (pages.js starts this one with type: "module")
  const { loadPyodide } = await import(base + "pyodide.mjs");
  pyodide = await loadPyodide({ indexURL: base });
  self.postMessage({ type: "status", stage: "packages" });
  await pyodide.loadPackage(PACKAGES);
  const micropip = pyodide.pyimport("micropip");
  const urls = CONFIG.wheels.map((w) => new URL(w, self.location.href).href);
  await micropip.install.callKwargs(pyodide.toPy(urls), { deps: false });
  micropip.destroy();
  self.postMessage({ type: "status", stage: "engine" });
  app = pyodide.runPython("from dsfv.web.browser import make_app\nmake_app()");
  self.postMessage({ type: "ready", version: CONFIG.version });
}

function reply(id, r, transfer) {
  self.postMessage(Object.assign({ id, ok: true }, r), transfer || []);
}

function unmount(jid) {
  const dir = mounted[jid];
  if (!dir) return;
  delete mounted[jid];
  try { pyodide.FS.unmount(dir); } catch (_) { /* was copied, not mounted */ }
}

async function pickFiles(jid, files) {
  const names = JSON.parse(app.add_files(jid, JSON.stringify(files.map((f) => [f.path, f.file.size]))));
  const dir = app.upload_dir(jid);
  const picked = [];
  names.forEach((n, i) => { if (n) picked.push({ name: n, data: files[i].file }); });
  const W = pyodide.FS.filesystems && pyodide.FS.filesystems.WORKERFS;
  if (W) {
    // read in place: Python reads slices of the File objects only when it needs them
    pyodide.FS.mount(W, { blobs: picked }, dir);
  } else {
    for (const b of picked) {   // fallback: copy into memory
      const p = dir + "/" + b.name;
      pyodide.FS.mkdirTree(p.slice(0, p.lastIndexOf("/")));
      pyodide.FS.writeFile(p, new Uint8Array(await b.data.arrayBuffer()));
    }
  }
  mounted[jid] = dir;
  return picked.length;
}

async function handle(m) {
  try {
    if (m.op === "api") {
      if (m.method === "DELETE") unmount(m.path.split("/")[3]);
      const r = app.api(m.method, m.path, m.body);
      const status = r.get(0), ctype = r.get(1), payload = r.get(2), filename = r.get(3);
      r.destroy();
      if (typeof payload === "string") return reply(m.id, { status, ctype, text: payload, filename });
      const buf = payload.getBuffer("u8");
      const bytes = buf.data.slice();    // copy out of WebAssembly memory
      buf.release();
      payload.destroy();
      return reply(m.id, { status, ctype, bytes, filename }, [bytes.buffer]);
    }
    if (m.op === "files") {
      const n = await pickFiles(m.job, m.files);
      return reply(m.id, { status: 200, ctype: "application/json", text: JSON.stringify({ ok: true, files: n }) });
    }
    if (m.op === "run") {
      try { app.run(m.job); } finally { unmount(m.job); app.drop_upload(m.job); }
      return reply(m.id, { status: 200 });
    }
    throw new Error("unknown op " + m.op);
  } catch (e) {
    self.postMessage({ id: m.id, ok: false, error: String((e && e.message) || e).split("\n").filter(Boolean).pop() });
  }
}

let chain = init().catch((e) => {
  const lines = String((e && e.message) || e).split("\n").map((l) => l.trim()).filter(Boolean);
  console.error(e);
  const useful = lines.filter((l) => !l.startsWith("See ") && !l.startsWith("Traceback"));
  self.postMessage({ type: "fatal", error: useful[useful.length - 1] || lines[0] || "error" });
  throw e;
});
self.onmessage = (ev) => { chain = chain.then(() => handle(ev.data)); chain.catch(() => {}); };
