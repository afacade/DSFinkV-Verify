/* SuperVerify — browser front end for `dsfv serve`. No libraries; every text from an export is set as text.
   The GitHub Pages build sets DSFV.transport (pages/pages.js): the same API answered by Python in a Web Worker,
   with files read in place instead of uploaded, and downloads / report pages as blob URLs. */
(() => {
  "use strict";
  const D = window.DSFV;
  const T = D.transport || null;
  const qs = new URLSearchParams(location.search);
  let lang = D.strings[qs.get("lang")] ? qs.get("lang") : D.lang;
  const S = () => D.strings[lang];
  const fill = (s, o) => String(s).replace(/\{(\w+)\}/g, (m, k) => (k in o ? o[k] : m));
  const TQ = "t=" + encodeURIComponent(D.token);
  const ROWH = 32;
  const ICON = { red: "✕", yellow: "!", green: "✓", grey: "–" };
  const ARROW = "↓";

  // ------------------------------------------------------------------ DOM helper (text only, never innerHTML)
  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") el.className = v;
      else if (k === "text") el.textContent = v;
      else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else if (k === "style") el.style.cssText = v;
      else el.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat()) {
      if (kid === null || kid === undefined || kid === false) continue;
      el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
    }
    return el;
  }
  const $ = (id) => document.getElementById(id);
  // design system: a file-type tag (ZIP, XLSX, …) or a folder glyph instead of emoji; numbered section labels
  const tag = (text) => h("span", { class: "tag", text });
  const kindTag = (kind) => (kind === "zip" || kind === "zips" ? tag("ZIP") : h("span", { class: "tag folder", "aria-hidden": "true" }));
  const kindText = (kind) => S()["kind_" + kind] || kind;
  // several zips: the label is "3 zip files" in the language shown now, not the one used when uploading
  const jobLabel = (job, n) => (job.kind === "zips" ? fill(S().zips_label, { n: fmtInt(n ?? job.n_files) }) : job.label);
  const kicker = (n, ...label) => h("div", { class: "kicker" }, h("span", { class: "kn", text: n }), h("span", {}, ...label));

  // ------------------------------------------------------------------ formatting
  const COMMA = ["vi", "de"].includes.bind(["vi", "de"]);            // languages with 1.234,56
  const nf = () => new Intl.NumberFormat(COMMA(lang) ? "de-DE" : "en-US");
  const fmtInt = (n) => (n === null || n === undefined || n === "" ? "" : nf().format(n));
  function fmtMoney(v) {
    const x = Number(v);
    if (v === null || v === undefined || v === "" || Number.isNaN(x)) return v ?? "";
    return new Intl.NumberFormat(COMMA(lang) ? "de-DE" : "en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(x);
  }
  function fmtSize(b) {
    if (!b && b !== 0) return "";
    const u = ["B", "KB", "MB", "GB"];
    let i = 0;
    while (b >= 1024 && i < u.length - 1) { b /= 1024; i++; }
    const s = (i ? b.toFixed(b < 10 ? 1 : 0) : String(b));
    return (COMMA(lang) ? s.replace(".", ",") : s) + " " + u[i];
  }
  function fmtDate(iso) {
    if (!iso) return "";
    const [y, m, d] = iso.slice(0, 10).split("-");
    return lang === "vi" ? `${d}/${m}/${y}` : lang === "de" ? `${d}.${m}.${y}` : `${y}-${m}-${d}`;
  }
  const filesText = (n) => (n === 1 ? S().files_1 : fill(S().files_n, { n: fmtInt(n) }));
  const fold = (s) => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[đĐ]/g, "d").toLowerCase();

  // ------------------------------------------------------------------ API
  let gone = false;
  function serverGone() {
    if (gone) return;
    gone = true;
    const b = $("banner");
    b.textContent = S().server_gone;
    b.hidden = false;
  }
  async function api(method, path, body) {
    if (T) {
      try { return await T.api(method, path, body); } catch (e) { if (T.dead()) serverGone(); throw e; }
    }
    const opt = { method, headers: { "X-DSFV-Token": D.token } };
    if (body !== undefined) { opt.headers["Content-Type"] = "application/json"; opt.body = JSON.stringify(body); }
    let r;
    try { r = await fetch(path, opt); } catch (e) { serverGone(); throw e; }
    if (!r.ok) {
      let m = r.statusText;
      try { m = (await r.json()).error || m; } catch (_) { /* keep status text */ }
      throw new Error(m);
    }
    return r.json();
  }
  function putFile(jobId, path, file, onProgress) {
    return new Promise((resolve, reject) => {
      const x = new XMLHttpRequest();
      x.open("PUT", `/api/jobs/${jobId}/files?path=${encodeURIComponent(path)}`);
      x.setRequestHeader("X-DSFV-Token", D.token);
      x.upload.onprogress = (e) => onProgress(e.loaded);
      x.onload = () => {
        if (x.status < 300) return resolve();
        let m = x.statusText;
        try { m = JSON.parse(x.responseText).error || m; } catch (_) { /* keep */ }
        reject(new Error(m));
      };
      x.onerror = () => { serverGone(); reject(new Error("network")); };
      x.send(file);
    });
  }

  // ------------------------------------------------------------------ state
  let selection = null;            // {kind: zip|zips|folder, label, files: [{file, path}], size}
  const yearSel = {};              // jobId -> selected year group in the results ("all" or a year key)
  let selError = "";
  const pending = {};              // jobId -> {done, total, error}
  const sheetCache = {};           // job/exp/lang -> {sheets, summary}
  const fullSheet = {};            // job/exp/lang/sheet -> sheet
  let pollTimer = null;
  let current = { route: "new" };
  let jobsList = [];

  // ------------------------------------------------------------------ chrome: language, nav, checks menu
  function renderChrome() {
    document.documentElement.lang = lang;
    $("nav-new").textContent = "+ " + S().new_check;
    $("checks-btn").textContent = `${S().checks_session} (${jobsList.length}) ▾`;
    for (const b of $("lang-switch").querySelectorAll("button")) b.classList.toggle("on", b.dataset.lang === lang);
    if (gone) $("banner").textContent = S().server_gone;
    if (!$("checks-panel").hidden) renderChecksPanel();
  }
  $("lang-switch").addEventListener("click", (e) => {
    const l = e.target.dataset && e.target.dataset.lang;
    if (!l || l === lang) return;
    lang = l;
    const u = new URL(location.href);
    u.searchParams.set("lang", l);
    history.replaceState(null, "", u);
    renderChrome();
    route(true);
  });
  $("checks-btn").addEventListener("click", async (e) => {
    e.stopPropagation();
    const p = $("checks-panel");
    p.hidden = !p.hidden;
    $("checks-btn").setAttribute("aria-expanded", String(!p.hidden));
    if (!p.hidden) { await refreshJobs(); renderChecksPanel(); }
  });
  document.addEventListener("click", (e) => {
    if (!$("checks-menu").contains(e.target)) $("checks-panel").hidden = true;
  });
  async function refreshJobs() {
    try { jobsList = await api("GET", "/api/jobs"); } catch (_) { /* banner shown */ }
    renderChrome();
  }
  function lightPill(light, label) {
    return h("span", { class: "light l-" + light }, h("i", { text: ICON[light] }), label === undefined ? S()["light_" + light] : label);
  }
  function stateBadge(state) {
    const busy = ["uploading", "queued", "discovering", "running"].includes(state);
    return h("span", { class: "state " + (state === "done" ? "done" : state === "failed" ? "failed" : "") },
      busy ? h("span", { class: "spin" }) : null, S()["state_" + state] || state);
  }
  function renderChecksPanel() {
    const p = $("checks-panel");
    p.replaceChildren(h("h4", { text: S().checks_session }));
    if (!jobsList.length) { p.append(h("div", { class: "muted", style: "padding:8px", text: S().none_yet })); return; }
    for (const j of [...jobsList].reverse()) {
      const worst = ["red", "yellow", "green", "grey"].find((l) => (j.overall || []).includes(l));
      const t = new Date(j.created * 1000).toLocaleTimeString({ vi: "vi-VN", de: "de-DE" }[lang] || "en-GB", { hour: "2-digit", minute: "2-digit" });
      p.append(h("a", { class: "mitem" + (current.job === j.id ? " on" : ""), href: "#/job/" + j.id },
        kindTag(j.kind),
        h("span", { class: "t" }, h("b", { text: jobLabel(j) }),
          h("span", { text: `${t} · ${fmtSize(j.size)} · ${j.n_exports ? j.n_exports + " export(s)" : ""}` })),
        worst ? lightPill(worst, "") : stateBadge(j.state)));
    }
  }

  // ------------------------------------------------------------------ routing
  window.addEventListener("hashchange", () => route(false));
  function parseHash() {
    const p = location.hash.replace(/^#\/?/, "").split("/").map(decodeURIComponent);
    if (p[0] === "job" && p[1]) return { route: "job", job: p[1], exp: p[2] ? Number(p[2]) : null, tab: p[3] || "dashboard", sheet: p[4] || "summary" };
    return { route: "new" };
  }
  function go(r) {
    const parts = ["job", r.job, r.exp, r.tab];
    if (r.tab === "findings") parts.push(r.sheet || "summary");
    location.hash = "#/" + parts.map((x) => encodeURIComponent(String(x))).join("/");
  }
  function route(force) {
    const r = parseHash();
    const sameJob = r.route === "job" && current.route === "job" && current.job === r.job;
    const prev = current;
    current = r;
    if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
    if (r.route === "new") return renderUpload();
    if (sameJob && !force) {
      if (prev.exp !== r.exp || prev.tab !== r.tab) return renderJob(r.job, true);
      if (prev.sheet !== r.sheet) return renderSheetPane();
    }
    renderJob(r.job, true);
  }

  // ------------------------------------------------------------------ upload view
  const isArchive = (n) => /\.(zip|tar|tgz|tar\.gz)$/i.test(n);
  // one or more archives; added to the archives already selected (a folder selection is replaced)
  function addArchives(fs) {
    fs = [...fs];
    if (!fs.length) return;
    if (!fs.every((f) => isArchive(f.name))) return setSelection(selection, S().not_archive);
    const files = selection && selection.kind !== "folder" ? [...selection.files] : [];
    const taken = new Set(files.map((x) => x.path.toLowerCase()));
    for (const f of fs) {
      if (files.some((x) => x.file.name === f.name && x.file.size === f.size && x.file.lastModified === f.lastModified)) continue;
      let path = f.name;
      for (let i = 2; taken.has(path.toLowerCase()); i++) path = f.name.replace(/(\.(tar\.gz|[^.]+))$/i, ` (${i})$1`);
      taken.add(path.toLowerCase());
      files.push({ file: f, path });
    }
    setSelection(archiveSelection(files));
  }
  function archiveSelection(files) {
    if (!files.length) return null;
    const many = files.length > 1;
    return { kind: many ? "zips" : "zip", label: many ? fill(S().zips_label, { n: fmtInt(files.length) }) : files[0].path,
      files, size: files.reduce((a, x) => a + x.file.size, 0) };
  }
  function setSelection(sel, err) {
    selection = sel;
    selError = err || "";
    renderUpload();
  }
  function renderUpload() {
    renderChrome();
    const v = $("view");
    const zipIn = h("input", { type: "file", accept: ".zip,.tar,.tgz,.gz", hidden: true, multiple: true,
      onchange: (e) => addArchives(e.target.files) });
    const dirIn = h("input", { type: "file", hidden: true, multiple: true, onchange: (e) => {
      const fs = [...e.target.files];
      if (!fs.length) return;
      const top = (fs[0].webkitRelativePath || fs[0].name).split("/")[0];
      setSelection({ kind: "folder", label: top, files: fs.map((f) => ({ file: f, path: f.webkitRelativePath || f.name })),
        size: fs.reduce((a, f) => a + f.size, 0) });
    } });
    dirIn.webkitdirectory = true;
    const drop = h("div", { class: "drop" },
      h("div", { class: "icon", "aria-hidden": "true", text: ARROW }),
      h("div", { class: "big", text: S().drop_here }),
      h("div", { class: "row" },
        h("span", { class: "muted", text: S().or }),
        h("button", { class: "btn ghost", onclick: () => zipIn.click() }, S().choose_zip),
        h("button", { class: "btn ghost", onclick: () => dirIn.click() }, S().choose_folder)),
      zipIn, dirIn);
    drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("over"));
    drop.addEventListener("drop", onDrop);

    let sel = null;
    if (selection) {
      const zips = selection.kind !== "folder";
      sel = h("div", {},
        h("div", { class: "selected" },
          kindTag(selection.kind),
          h("div", { class: "t" }, h("div", { class: "small muted", text: S().selected + " · " + kindText(selection.kind) }),
            h("b", { text: jobLabel(selection, selection.files.length) }),
            h("span", { class: "small muted", text: `${filesText(selection.files.length)} · ${fmtSize(selection.size)}` })),
          zips ? h("button", { class: "btn ghost small", onclick: () => zipIn.click() }, S().add_more) : null,
          h("button", { class: "btn ghost small", onclick: () => setSelection(null) }, S().clear)),
        selection.kind === "zips" ? h("ul", { class: "ziplist" }, selection.files.map((x, i) => h("li", {},
          tag("ZIP"), h("span", { class: "nm", text: x.path }), h("span", { class: "small muted", text: fmtSize(x.file.size) }),
          h("button", { class: "x", title: S().clear, "aria-label": `${S().clear}: ${x.path}`,
            onclick: () => setSelection(archiveSelection(selection.files.filter((_, j) => j !== i))) }, "✕")))) : null);
    }
    const name = h("input", { id: "opt-name", placeholder: S().name_ph, maxlength: "120" });
    const prof = h("select", { id: "opt-profile" },
      ["full", "lenient", "quick"].map((p) => h("option", { value: p, text: S()["profile_" + p] })));
    const startBtn = h("button", { class: "btn", disabled: !selection, onclick: () => startUpload(name.value, prof.value) }, S().start);
    v.replaceChildren(h("section", { class: "card" },
      kicker("01", S().new_check),
      h("h1", { text: S().upload_title }), h("p", { class: "sub", text: S().upload_sub }),
      drop, sel,
      h("div", { class: "opts" },
        h("div", {}, h("label", { for: "opt-name", text: S().name_label }), name),
        h("div", {}, h("label", { for: "opt-profile", text: S().profile_label }), prof)),
      h("div", { class: "actions" }, startBtn, selError ? h("span", { class: "err", text: selError }) : null),
      h("div", { class: "privacy", text: S().privacy })));
  }
  function onDrop(e) {
    e.preventDefault();
    e.currentTarget.classList.remove("over");
    const dt = e.dataTransfer;
    const items = [...dt.items].filter((i) => i.kind === "file");
    const entries = items.map((i) => (i.webkitGetAsEntry ? i.webkitGetAsEntry() : null)).filter(Boolean);
    const files = [...dt.files];
    if (!files.length) return;
    const dirs = entries.filter((en) => en.isDirectory);
    if (!dirs.length) return addArchives(files);              // one or more zip files
    if (entries.length > 1) return setSelection(selection, S().one_at_a_time);
    const en = dirs[0];
    const out = [];
    walk(en, en.name, out).then(() => setSelection({ kind: "folder", label: en.name, files: out,
      size: out.reduce((a, x) => a + x.file.size, 0) }), (err) => setSelection(null, String(err)));
  }
  async function walk(dir, prefix, out) {
    const reader = dir.createReader();
    for (;;) {
      const batch = await new Promise((res, rej) => reader.readEntries(res, rej));
      if (!batch.length) break;
      for (const en of batch) {
        if (en.isFile) out.push({ file: await new Promise((res, rej) => en.file(res, rej)), path: prefix + "/" + en.name });
        else if (en.isDirectory) await walk(en, prefix + "/" + en.name, out);
      }
    }
  }
  async function startUpload(name, profile) {
    if (!selection) return setSelection(null, S().nothing_selected);
    const sel = selection;
    let job;
    try {
      job = await api("POST", "/api/jobs", { kind: sel.kind, label: sel.label, profile, name });
    } catch (e) { return setSelection(sel, `${S().error}: ${e.message}`); }
    pending[job.id] = { done: 0, total: sel.size, files: sel.files.length };
    yearSel[job.id] = "all";
    selection = null;
    location.hash = "#/job/" + job.id;
    try {
      if (T) {
        await T.addFiles(job.id, sel.files);
        pending[job.id].done = sel.size;
        updateUploadBar(job.id);
      } else {
        let base = 0;
        for (const { file, path } of sel.files) {
          await putFile(job.id, path, file, (n) => { pending[job.id].done = base + n; updateUploadBar(job.id); });
          base += file.size;
        }
      }
      await api("POST", `/api/jobs/${job.id}/start`);
      delete pending[job.id];
    } catch (e) {
      pending[job.id].error = e.message;
    }
    refreshJobs();
    if (current.job === job.id) renderJob(job.id, false);
  }
  function updateUploadBar(jid) {
    const p = pending[jid];
    const bar = $("upbar");
    if (!p || !bar || current.job !== jid) return;
    bar.style.width = (p.total ? Math.round((p.done / p.total) * 100) : 0) + "%";
    $("uptext").textContent = fill(S().uploading, { done: fmtSize(p.done), total: fmtSize(p.total) });
  }

  // ------------------------------------------------------------------ job view
  let jobCache = null;
  async function renderJob(jid, rebuildResults) {
    renderChrome();
    const v = $("view");
    if (!v.querySelector("#upcard") || !jobCache || jobCache.id !== jid) {
      v.replaceChildren(h("section", { class: "card", id: "upcard" }, h("div", { class: "muted", text: S().loading })), h("div", { id: "results" }));
      rebuildResults = true;
    }
    let job;
    try {
      job = await api("GET", "/api/jobs/" + jid);
    } catch (e) {
      if (!gone) { location.hash = "#/new"; }
      return;
    }
    if (current.job !== jid) return;
    const was = jobCache && jobCache.id === jid ? jobCache : null;
    jobCache = job;
    renderUpCard(job);
    const nowDone = job.exports.filter((e) => e.state === "done").length;
    const wasDone = was ? was.exports.filter((e) => e.state === "done").length : -1;
    if (rebuildResults || nowDone !== wasDone) renderResults(job);
    const busy = pending[jid] && !pending[jid].error || ["uploading", "queued", "discovering", "running"].includes(job.state);
    if (busy && !gone) pollTimer = setTimeout(() => renderJob(jid, false), pending[jid] ? 400 : 700);
    if (!busy && was && was.state !== job.state) refreshJobs();
  }
  function renderUpCard(job) {
    const c = $("upcard");
    const p = pending[job.id];
    const head = h("div", { class: "uphead" },
      kindTag(job.kind),
      h("div", { class: "t" },
        h("b", { text: jobLabel(job, p ? p.files : job.n_files) }),
        h("div", { class: "small muted", text: [filesText(p ? p.files : job.n_files), fmtSize(p ? p.total : job.size),
          job.name ? "“" + job.name + "”" : null, S()["profile_" + job.profile]].filter(Boolean).join(" · ") })),
      h("div", { style: "display:flex;gap:8px;align-items:center" },
        p && p.error ? h("span", { class: "state failed", text: S().state_failed }) : stateBadge(p ? "uploading" : job.state),
        h("button", { class: "btn danger small", onclick: async () => {
          try { await api("DELETE", "/api/jobs/" + job.id); } catch (_) { /* gone */ }
          await refreshJobs();
          location.hash = "#/new";
        } }, S().delete)));
    const parts = [kicker("02", S().uploaded_title + " · " + kindText(job.kind)), head];
    if (p && !p.error) {
      parts.push(h("div", { class: "bar" }, h("i", { id: "upbar", style: "width:0%" })), h("div", { class: "small muted", id: "uptext" }));
    }
    if (p && p.error) parts.push(h("p", { class: "err", text: `${S().error}: ${p.error}` }));
    if (job.error && job.state === "failed") parts.push(h("pre", { class: "err", style: "white-space:pre-wrap;margin:12px 0 0", text: job.error }));
    if (job.exports.length) {
      const list = h("div", { class: "exports" }, h("h2", { style: "margin:12px 0 4px", text: S().exports_found + ` (${job.exports.length})` }));
      const groups = yearGroups(job.exports);
      if (job.exports.length > 1) {
        for (const g of groups) list.append(h("section", { class: "yeargroup" }, yearHead(job, g), g.items.map((e) => exportRow(job, e))));
      } else for (const e of job.exports) list.append(exportRow(job, e));
      parts.push(list);
    }
    if (job.skipped.filter((s) => s.reason !== "no_dsfinvk").length) {
      parts.push(h("div", { class: "skipped" }, h("b", { text: S().skipped_title }),
        h("ul", {}, job.skipped.filter((s) => s.reason !== "no_dsfinvk").map((s) => h("li", {}, h("b", { text: s.path }), " — " + S()["reason_" + s.reason])))));
    }
    c.replaceChildren(...parts);
    if (p) updateUploadBar(job.id);
  }
  // ------------------------------------------------------------------ years: exports grouped by the year of their period
  // The period is known once an export is checked; until then the year is read from the export's name
  // (DSFinK_2022-01-01_2022-12-31, Export_20230101 …). An export over several years is its own group ("2022–2023").
  function yearOf(e) {
    const p = e.summary && e.summary.period;
    if (p && p.from) {
      const a = p.from.slice(0, 4), b = (p.to || p.from).slice(0, 4);
      return a === b ? a : `${a}–${b}`;
    }
    const m = String(e.name || "").match(/(?:^|\D)((?:19|20)\d\d)(?:[-_.]?[01]\d[-_.]?[0-3]\d)?(?=\D|$)/);
    return m ? m[1] : "?";
  }
  function yearGroups(exports) {
    const by = new Map();
    for (const e of exports) {
      const k = yearOf(e);
      if (!by.has(k)) by.set(k, []);
      by.get(k).push(e);
    }
    return [...by.entries()].map(([key, items]) => ({ key, items }))
      .sort((a, b) => (a.key === "?") - (b.key === "?") || a.key.localeCompare(b.key));
  }
  const yearLabel = (k) => (k === "?" ? S().year_unknown : k);
  const worstLight = (items) => ["red", "yellow", "green", "grey"].find((l) => items.some((e) => e.summary && e.summary.overall === l));
  function yearHead(job, g) {
    const done = g.items.filter((e) => e.state === "done");
    const sum = (k) => done.reduce((a, e) => a + (e.summary[k] || 0), 0);
    const worst = worstLight(done);
    const n = g.items.length === 1 ? S().exports_1 : fill(S().exports_n, { n: fmtInt(g.items.length) });
    const canPick = done.length > 0 && yearGroups(job.exports).length > 1;
    return h("div", { class: "yearhead" + (worst ? " l-" + worst : "") },
      h("div", { class: "yr", text: yearLabel(g.key) }),
      h("div", { class: "ys" },
        h("span", { text: n + (done.length && done.length < g.items.length ? " · " + fill(S().year_totals, { n: fmtInt(done.length) }) : "") }),
        done.length ? h("span", {}, S().closings + ": ", h("b", { text: fmtInt(sum("closings")) })) : null,
        done.length ? h("span", {}, S().receipts + ": ", h("b", { text: fmtInt(sum("receipts")) })) : null,
        done.length ? h("span", {}, S().errors + ": ", h("b", { text: fmtInt(sum("errors")) })) : null,
        done.length ? h("span", {}, S().warnings + ": ", h("b", { text: fmtInt(sum("warnings")) })) : null),
      worst ? lightPill(worst) : null,
      canPick ? h("button", { class: "btn ghost small", onclick: () => pickYear(job, g.key, true) }, S().results + " " + ARROW) : null);
  }
  function pickYear(job, key, scroll) {
    yearSel[job.id] = key;
    const first = key === "all" ? null : job.exports.find((e) => e.state === "done" && yearOf(e) === key);
    if (first && first.idx !== current.exp) go({ job: job.id, exp: first.idx, tab: current.tab });
    else renderResults(job);
    if (scroll) setTimeout(() => { const r = $("results"); if (r) r.scrollIntoView({ behavior: "smooth", block: "start" }); }, 50);
  }

  function exportRow(job, e) {
    const where = e.upload
      ? (e.origin === "inner" ? fill(S().inside, { name: e.upload }) : e.upload)
      : e.origin === "inner" ? fill(S().inside, { name: job.label }) : S().from_input;
    let right;
    if (e.state === "done") {
      const s = e.summary;
      right = h("div", { class: "figs" },
        lightPill(s.overall),
        h("span", {}, S().period + ": ", h("b", { text: s.period && s.period.from ? `${fmtDate(s.period.from)} – ${fmtDate(s.period.to)}` : "–" })),
        h("span", {}, S().closings + ": ", h("b", { text: fmtInt(s.closings) })),
        h("span", {}, S().receipts + ": ", h("b", { text: fmtInt(s.receipts) })),
        h("span", {}, S().errors + ": ", h("b", { text: fmtInt(s.errors) })),
        h("span", {}, S().warnings + ": ", h("b", { text: fmtInt(s.warnings) })));
    } else if (e.state === "running") {
      const pct = e.total ? Math.round((e.done / e.total) * 100) : null;
      right = h("div", {}, h("div", { class: "small", text: (S()["stage_" + e.stage] || e.stage || "") + (pct !== null ? ` · ${fmtInt(e.done)} / ${fmtInt(e.total)}` : "") }),
        h("div", { class: "bar" }, h("i", { style: `width:${pct !== null ? pct : stagePct(e.stage)}%` })));
    } else if (e.state === "failed") {
      right = h("div", { class: "err", text: e.error || S().state_failed });
    } else right = h("div", { class: "muted", text: S().state_queued });
    return h("div", { class: "exp" },
      h("div", { class: "n" }, h("b", { text: e.name }), h("span", { class: "small muted", text: `${where} · ${filesText(e.n_files)} · ${fmtSize(e.size)}` })),
      right,
      e.state === "done" ? h("span", { class: "small muted", text: fill(S().seconds, { s: COMMA(lang) ? String(e.seconds).replace(".", ",") : e.seconds }) }) : stateBadge(e.state));
  }
  function stagePct(stage) {
    const order = ["read+validate", "assemble", "arithmetic", "signatures", "certificates", "extended", "enrich", "reports"];
    const i = order.indexOf(stage);
    return i < 0 ? 3 : Math.round(((i + 0.5) / order.length) * 100);
  }

  // ------------------------------------------------------------------ results: export tabs + Dashboard / Findings / Downloads
  function renderResults(job) {
    const box = $("results");
    const done = job.exports.filter((e) => e.state === "done");
    if (!done.length) { box.replaceChildren(); return; }
    // no export in the URL yet: the first checked one of the earliest year
    const first = yearGroups(done)[0].items[0].idx;
    let exp = current.exp !== null && job.exports[current.exp] && job.exports[current.exp].state === "done" ? current.exp : first;
    if (exp !== current.exp) current.exp = exp;
    const e = job.exports[exp];
    const parts = [kicker("03", S().results)];
    if (job.exports.length > 1) {
      const groups = yearGroups(job.exports);
      let ysel = yearSel[job.id] || "all";
      if (ysel !== "all" && !groups.some((g) => g.key === ysel)) ysel = "all";
      if (ysel !== "all" && yearOf(e) !== ysel) ysel = "all";    // e.g. the user opened another export by URL
      yearSel[job.id] = ysel;
      if (groups.length > 1) {
        const chip = (key, label, items) => {
          const worst = worstLight(items.filter((x) => x.state === "done"));
          return h("button", { class: "ychip" + (ysel === key ? " on" : ""), "aria-pressed": String(ysel === key),
            onclick: () => pickYear(job, key, false) },
          worst ? h("span", { class: "dot l-" + worst, "aria-hidden": "true" }) : null,
          h("b", { text: label }), h("span", { class: "ct", text: fmtInt(items.length) }));
        };
        parts.push(h("div", { class: "years", role: "group", "aria-label": S().by_year },
          h("span", { class: "lbl", text: S().by_year }),
          chip("all", S().all_years, job.exports),
          groups.map((g) => chip(g.key, yearLabel(g.key), g.items))));
      }
      const tabBtn = (x) => h("button", {
        class: "etab" + (x.idx === exp ? " on" : ""), disabled: x.state !== "done",
        onclick: () => go({ job: job.id, exp: x.idx, tab: current.tab }),
      }, x.summary ? lightPill(x.summary.overall, "") : null, x.name);
      const shown = groups.filter((g) => ysel === "all" || g.key === ysel);
      parts.push(h("div", { class: "etabs" }, shown.map((g) => (groups.length > 1
        ? h("div", { class: "egroup" }, h("span", { class: "eyear", text: yearLabel(g.key) }), g.items.map(tabBtn))
        : g.items.map(tabBtn)))));
    }
    const tabs = ["dashboard", "findings", "downloads"];
    const reportPath = `/api/jobs/${job.id}/exports/${exp}/report?lang=${lang}`;
    const reportLink = T
      ? h("a", { class: "btn ghost small", href: "#", onclick: (ev) => { ev.preventDefault(); T.openTab(reportPath); } }, S().open_report + " ↗")
      : h("a", { class: "btn ghost small", href: `${reportPath}&${TQ}`, target: "_blank", rel: "noopener" }, S().open_report + " ↗");
    parts.push(h("div", { class: "tabs" }, tabs.map((t) => h("button", {
      class: "tab" + (current.tab === t ? " on" : ""), onclick: () => go({ job: job.id, exp, tab: t }),
    }, S()["tab_" + t])), h("div", { class: "tabbar-right" }, reportLink)));
    const pane = h("div", { id: "pane" });
    parts.push(pane);
    box.replaceChildren(...parts);
    if (current.tab === "findings") renderFindings(job, e, pane);
    else if (current.tab === "downloads") renderDownloads(job, e, pane);
    else renderDashboard(job, e, pane);
  }
  function renderDashboard(job, e, pane) {
    const dashPath = `/api/jobs/${job.id}/exports/${e.idx}/dashboard?lang=${lang}`;
    const f = h("iframe", { class: "dash", title: S().tab_dashboard, src: T ? null : `${dashPath}&${TQ}` });
    if (T) T.blobUrl(dashPath).then((u) => { f.src = u; }, () => serverGone());
    f.addEventListener("load", () => {
      try {
        if (T) {    // the dashboard's own "open the full report" link (report_href = #dsfv-report)
          const a = f.contentDocument.querySelector('a[href="#dsfv-report"]');
          if (a) a.addEventListener("click", (ev) => { ev.preventDefault(); T.openTab(`/api/jobs/${job.id}/exports/${e.idx}/report?lang=${lang}`); });
        }
        const fit = () => {
          const m = f.contentDocument.querySelector("main") || f.contentDocument.body;
          f.style.height = Math.ceil(m.getBoundingClientRect().bottom + f.contentWindow.scrollY + 24) + "px";
        };
        fit();
        f.contentDocument.addEventListener("toggle", fit, true);
        f.contentWindow.addEventListener("resize", fit);
      } catch (_) { f.style.height = "1600px"; }
    });
    pane.replaceChildren(f);
  }
  function renderDownloads(job, e, pane) {
    const base = `/api/jobs/${job.id}/exports/${e.idx}`;
    const kinds = [["findings_", ".xlsx", "dl_xlsx", "XLSX"], ["report_", ".html", "dl_report", "HTML"], ["dashboard_", ".html", "dl_dashboard", "HTML"],
      ["summary_", ".csv", "dl_summary_csv", "CSV"], ["findings_", ".csv", "dl_findings_csv", "CSV"]];
    // local server: plain links; Pages: the file is made into a blob when clicked
    const dlAttrs = (path, name) => (T
      ? { class: "dl", href: "#", onclick: (ev) => { ev.preventDefault(); T.download(path, name); } }
      : { class: "dl", href: `${path}?${TQ}`, download: name || null });
    const link = (name, label, ic) => h("a", dlAttrs(`${base}/files/${encodeURIComponent(name)}`, name),
      tag(ic), h("span", { class: "t" }, h("b", { text: label }), h("span", { text: name })), h("span", { class: "go", "aria-hidden": "true", text: ARROW }));
    const parts = [h("h2", { text: S().dl_title }), h("p", { class: "sub", text: S().dl_sub }),
      h("div", { class: "dls" }, h("a", dlAttrs(`${base}/zip`, null), tag("ZIP"),
        h("span", { class: "t" }, h("b", { text: S().dl_all }), h("span", { text: filesText(e.files.length) })), h("span", { class: "go", "aria-hidden": "true", text: ARROW })))];
    const langs = Object.keys(D.strings).sort((a, b) => (a === lang ? -1 : b === lang ? 1 : 0));
    for (const lg of langs) {
      const grid = h("div", { class: "dls" });
      for (const [pre, ext, key, ic] of kinds) {
        const name = e.files.find((n) => n.startsWith(pre) && n.endsWith(`_${lg}${ext}`));
        if (name) grid.append(link(name, S()[key], ic));
      }
      parts.push(h("div", { class: "langhead", text: lg.toUpperCase() }), grid);
    }
    const json = e.files.find((n) => n.startsWith("result_") && n.endsWith(".json"));
    if (json) parts.push(h("div", { class: "langhead", text: "JSON" }), h("div", { class: "dls" }, link(json, S().dl_json, "JSON")));
    pane.replaceChildren(h("section", { class: "card" }, ...parts));
  }

  // ------------------------------------------------------------------ findings
  async function loadSheets(job, e) {
    const key = `${job.id}/${e.idx}/${lang}`;
    if (!sheetCache[key]) sheetCache[key] = await api("GET", `/api/jobs/${job.id}/exports/${e.idx}/sheets?lang=${lang}`);
    return sheetCache[key];
  }
  async function loadSheet(job, e, sid) {
    const key = `${job.id}/${e.idx}/${lang}/${sid}`;
    if (!fullSheet[key]) fullSheet[key] = await api("GET", `/api/jobs/${job.id}/exports/${e.idx}/sheets/${encodeURIComponent(sid)}?lang=${lang}`);
    return fullSheet[key];
  }
  async function renderFindings(job, e, pane) {
    pane.replaceChildren(h("div", { class: "muted", text: S().loading }));
    const data = await loadSheets(job, e);
    if (current.job !== job.id || current.tab !== "findings") return;
    const list = h("nav", { class: "sheetlist", id: "sheetlist" }, h("h4", { text: S().sheets }));
    for (const s of data.sheets) {
      list.append(h("button", { class: "sh", "data-sheet": s.id, title: s.short_title || s.title || s.name,
        onclick: () => go({ job: job.id, exp: e.idx, tab: "findings", sheet: s.id }) },
      h("span", { class: "dot " + (s.sev || "") , style: s.kind === "summary" || !s.code ? "visibility:hidden" : null }),
      h("span", { class: "nm", text: s.code ? `${s.code} · ${s.short_title}` : s.name }),
      s.kind === "summary" ? null : h("span", { class: "ct", text: fmtInt(s.count) })));
    }
    pane.replaceChildren(h("div", { class: "fx" }, list, h("section", { class: "sheet", id: "sheetpane" })));
    renderSheetPane();
  }
  async function renderSheetPane() {
    const job = jobCache;
    const pane = $("sheetpane");
    if (!job || !pane) return renderJob(current.job, true);
    const e = job.exports[current.exp];
    const data = await loadSheets(job, e);
    let sid = current.sheet || "summary";
    if (!data.sheets.find((s) => s.id === sid)) sid = "summary";
    for (const b of $("sheetlist").querySelectorAll(".sh")) b.classList.toggle("on", b.dataset.sheet === sid);
    const toSheet = (id) => go({ job: job.id, exp: e.idx, tab: "findings", sheet: id });
    if (sid === "summary") return pane.replaceChildren(...summarySheet(data.summary, toSheet));
    pane.replaceChildren(h("div", { class: "muted", text: S().loading }));
    const s = await loadSheet(job, e, sid);
    if ($("sheetpane") !== pane) return;          // the user moved on while it loaded
    const kids = [h("h2", { text: s.title })];
    s.tables.forEach((t, i) => kids.push(h("div", { class: "tblock" }, grid(t, { toSheet, maxH: s.tables.length > 1 ? 420 : null, search: i === 0 || s.tables.length > 1 }))));
    pane.replaceChildren(...kids);
  }
  function summarySheet(s, toSheet) {
    const out = [h("h2", { text: s.title })];
    out.push(h("div", { class: "kv" }, s.info.flatMap(([k, v]) => [h("div", { text: k }), h("div", { text: v ?? "" })])));
    const lr = h("div", { class: "lightrow" });
    lr.append(h("div", { class: "bg-" + s.verdict.light, style: "font-weight:700", text: s.verdict.label }), h("div", { class: "bg-" + s.verdict.light, style: "font-weight:600", text: s.verdict.text }));
    for (const a of s.areas) lr.append(h("div", { class: "bg-" + a.light, style: "font-weight:600", text: a.label }), h("div", { class: "bg-" + a.light, text: a.text }));
    out.push(lr);
    out.push(h("h2", { style: "margin-top:18px", text: s.key_figures_title }),
      h("div", { class: "kv" }, s.key_figures.flatMap(([k, v]) => [h("div", { text: k }), h("div", { text: v ?? "" })])));
    out.push(h("h2", { style: "margin-top:18px", text: s.issues_title }));
    const t = s.tables[0];
    if (!t.rows.length) out.push(h("p", { class: "muted", text: s.no_issues }));
    else {
      const w = t.columns.map((c) => Math.max(70, Math.round((c.width || 12) * 7.4 + 18)));
      const tbl = h("table", { class: "issues", style: `width:${w.reduce((a, b) => a + b, 0)}px` },
        h("colgroup", {}, w.map((x) => h("col", { style: `width:${x}px` }))),
        h("thead", {}, h("tr", {}, t.columns.map((c) => h("th", { text: c.label })))));
      const tb = h("tbody");
      for (const row of t.rows) tb.append(h("tr", {}, row.map((v, j) => h("td", { class: ["int", "money"].includes(t.columns[j].type) ? "num" : null }, cell(t.columns[j], v, toSheet)))));
      tbl.append(tb);
      out.push(h("div", { class: "wide" }, tbl));
    }
    out.push(h("p", { class: "disclaimer", text: s.disclaimer }));
    return out;
  }
  function cellText(col, v) {
    if (v === null || v === undefined) return "";
    switch (col.type) {
      case "sev": case "status": case "code": return String(v.t ?? "");
      case "int": return typeof v === "number" ? (col.key === "line" ? String(v) : fmtInt(v)) : String(v);
      case "money": return fmtMoney(v);
      default: return typeof v === "object" ? JSON.stringify(v) : String(v);
    }
  }
  function sortValue(col, v) {
    if (v === null || v === undefined || v === "") return null;
    if (col.type === "int" || col.type === "money") { const x = Number(v); return Number.isNaN(x) ? String(v) : x; }
    if (col.type === "code") return Number(v.t);
    if (col.type === "sev") return { E: 0, W: 1, I: 2 }[v.sev] ?? 3;
    if (col.type === "status") return { E: 0, W: 1, ok: 2, none: 3 }[v.s] ?? 4;
    if (col.type === "auto" && typeof v === "number") return v;
    return fold(v);
  }
  function cell(col, v, toSheet) {
    if (v === null || v === undefined) return "";
    if (col.type === "sev") return h("span", { class: "pill" }, h("span", { class: "dot " + v.sev }), v.t);
    if (col.type === "status") return h("span", { class: "chip " + v.s, text: v.t });
    if (col.type === "code") {
      if (v.sheet && toSheet) return h("button", { class: "codelink", title: fill(S().go_to_sheet, { code: v.t }), onclick: (ev) => { ev.stopPropagation(); toSheet(v.sheet); } }, String(v.t));
      return String(v.t);
    }
    return cellText(col, v);
  }

  // virtual-scrolled table with sort, per-column filters, search and a row detail drawer
  function grid(table, opts) {
    const cols = table.columns;
    const rows = table.rows;
    const widths = cols.map((c) => Math.max(64, Math.round((c.width || 12) * 7.4 + 18)));
    const totalW = widths.reduce((a, b) => a + b, 0);
    const texts = rows.map((r) => r.map((v, j) => fold(cellText(cols[j], v))));
    let order = rows.map((_, i) => i);
    let sort = { col: -1, dir: 0 };
    const filters = cols.map(() => "");
    let query = "";
    let selected = -1;

    const head = h("div", { class: "ghead", style: `width:${totalW}px` });
    const hrow = h("div", { class: "grow" });
    const frow = h("div", { class: "grow gfilter" });
    cols.forEach((c, j) => {
      const arrow = h("span", { class: "arrow" });
      hrow.append(h("div", { class: "gc" + (["int", "money"].includes(c.type) ? " num" : ""), style: `width:${widths[j]}px`, title: c.label,
        onclick: () => { sort = sort.col === j ? { col: j, dir: sort.dir === 1 ? -1 : sort.dir === -1 ? 0 : 1 } : { col: j, dir: 1 }; apply(); } },
      h("span", { text: c.label }), arrow));
      frow.append(h("div", { class: "gc", style: `width:${widths[j]}px` },
        h("input", { type: "search", placeholder: S().filter_ph, "aria-label": c.label, oninput: (e) => { filters[j] = fold(e.target.value.trim()); apply(); } })));
    });
    head.append(hrow, frow);
    const body = h("div", { class: "gbody" });
    const inner = h("div", { class: "ginner", style: `width:${totalW}px` }, head, body);
    const box = h("div", { class: "grid" }, inner);
    const count = h("span", { class: "count" });
    const search = h("input", { type: "search", placeholder: S().search_ph, oninput: (e) => { query = fold(e.target.value.trim()); apply(); } });
    const clear = h("button", { class: "btn ghost small", onclick: () => {
      query = ""; search.value = ""; filters.fill(""); for (const i of frow.querySelectorAll("input")) i.value = ""; sort = { col: -1, dir: 0 }; apply();
    } }, S().clear_filters);
    const empty = h("div", { class: "empty", text: S().no_rows, hidden: true });

    function apply() {
      const active = filters.map((f, j) => [f, j]).filter(([f]) => f);
      order = [];
      for (let i = 0; i < rows.length; i++) {
        const t = texts[i];
        let ok = true;
        for (const [f, j] of active) if (!t[j].includes(f)) { ok = false; break; }
        if (ok && query) ok = t.some((x) => x.includes(query));
        if (ok) order.push(i);
      }
      if (sort.dir) {
        const c = cols[sort.col];
        const key = (i) => sortValue(c, rows[i][sort.col]);
        order.sort((a, b) => {
          const x = key(a), y = key(b);
          if (x === y) return a - b;
          if (x === null) return 1;
          if (y === null) return -1;
          return (x < y ? -1 : 1) * sort.dir;
        });
      }
      [...hrow.children].forEach((el, j) => { el.lastChild.textContent = sort.col === j && sort.dir ? (sort.dir === 1 ? "▲" : "▼") : ""; });
      count.textContent = fill(S().rows_shown, { shown: fmtInt(order.length), total: fmtInt(rows.length) });
      body.style.height = order.length * ROWH + "px";
      empty.hidden = order.length > 0;
      sizeBox();
      draw(true);
    }
    function sizeBox() {
      const headH = head.offsetHeight || 64;
      const want = headH + Math.max(order.length, 1) * ROWH + 18;
      const cap = opts.maxH || Math.max(320, window.innerHeight - 260);
      box.style.height = Math.min(want, cap) + "px";
    }
    let lastStart = -1;
    function draw(force) {
      const headH = head.offsetHeight;
      const top = Math.max(0, box.scrollTop - headH);
      const start = Math.max(0, Math.floor(top / ROWH) - 8);
      const end = Math.min(order.length, start + Math.ceil(box.clientHeight / ROWH) + 16);
      if (!force && start === lastStart) return;
      lastStart = start;
      const frag = document.createDocumentFragment();
      for (let k = start; k < end; k++) {
        const i = order[k];
        const r = rows[i];
        const row = h("div", { class: "grow" + (i === selected ? " sel" : ""), style: `top:${k * ROWH}px;width:${totalW}px`, onclick: () => { selected = i; detail(i); draw(true); } });
        r.forEach((v, j) => {
          const txt = cellText(cols[j], v);
          row.append(h("div", { class: "gc" + (["int", "money"].includes(cols[j].type) ? " num" : ""), style: `width:${widths[j]}px`, title: txt.length > 30 ? txt : null }, cell(cols[j], v, opts.toSheet)));
        });
        frag.append(row);
      }
      body.replaceChildren(frag);
    }
    function detail(i) {
      closeDrawer();
      const r = rows[i];
      const d = h("aside", { class: "drawer", id: "drawer", role: "dialog", "aria-label": S().row_detail },
        h("header", {}, h("b", { text: S().row_detail }), h("button", { class: "btn ghost small", onclick: closeDrawer }, S().close)),
        h("div", { class: "body" }, h("dl", {}, cols.flatMap((c, j) => [h("dt", { text: c.label }), h("dd", {}, cell(c, r[j], (id) => { closeDrawer(); opts.toSheet(id); }))]))));
      document.body.append(d);
    }
    box.addEventListener("scroll", () => draw(false), { passive: true });
    window.addEventListener("resize", () => { sizeBox(); draw(true); });
    const wrap = h("div", {}, opts.search !== false ? h("div", { class: "toolbar" }, search, count, clear) : h("div", { class: "toolbar" }, count), box, empty);
    requestAnimationFrame(apply);
    return wrap;
  }
  function closeDrawer() { const d = $("drawer"); if (d) d.remove(); }
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDrawer(); });

  // ------------------------------------------------------------------ start
  window.addEventListener("dragover", (e) => e.preventDefault());
  window.addEventListener("drop", (e) => { if (!e.target.closest || !e.target.closest(".drop")) e.preventDefault(); });
  refreshJobs().then(() => route(true));
})();
