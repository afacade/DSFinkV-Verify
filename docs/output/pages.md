# SuperVerify on GitHub Pages — added 30 Nov 2026

The browser app of `dsfv serve` (output/web.md) as a **static site**: no server, nothing to install. The `dsfv`
package runs **inside the browser tab** with Pyodide (CPython compiled to WebAssembly). This is option 3 of the
browser plan: easier than each person installing Python (option 1), and no customer data on a shared server
(option 2).

## Decisions
| Question | Decision |
|---|---|
| Engine | the same `dsfv` package, unchanged, in Pyodide **314.0.8** (CPython 3.14; ships `cryptography` 47, PyYAML, Jinja2, MarkupSafe, tzdata). No JavaScript port of the checks |
| Where Python runs | a dedicated **module** Web Worker (`worker.js`, `new Worker(…, {type: "module"})`), so the page stays responsive during a check. Pyodide 314 refuses classic workers ("Classic web workers are not supported"); the first deploy used one and failed with "Failed to execute 'importScripts'" |
| Front end | the same `index` markup, `app.js` and `app.css` as `dsfv serve`. `app.js` uses `DSFV.transport` when it is set (Pages) and the HTTP API otherwise |
| Files | never uploaded. The worker mounts the picked `File` objects read-only (Emscripten WORKERFS) at the job's upload folder; Python reads slices only when it needs them. If WORKERFS is missing, the files are copied into memory |
| Downloads, report, dashboard | made in the worker, handed to the page as bytes, shown as `blob:` URLs |
| Dependencies | everything from the site itself: Pyodide in `pyodide/` (runtime from the npm package, the 9 package wheels it needs from the Pyodide CDN at build time, each checked against the sha256 in `pyodide-lock.json`), `dsfv`, XlsxWriter and defusedxml in `wheels/`. Changed on 30 Nov 2026: loading Pyodide from jsDelivr at run time failed for a user ("Failed to execute 'importScripts'"), and blockers, antivirus and company networks can block CDNs |
| History | none, as in `dsfv serve`: closing or reloading the tab discards everything |
| Languages | en (default), vi and de. `ui.yaml` `web.pages_<key>` replaces `web.<key>` on this build (privacy note, "Reading files" instead of "Uploading", engine messages) |
| Downloads | the findings workbook in en, vi and de plus result.json (`server.WEB_FORMATS`); dashboard and report are shown in the app only |

## How it fits together
```
index.html ─ config.js (strings, version, build id)
           ─ pages.js  DSFV.transport: api(), addFiles(), blobUrl(), download(), openTab()
           ─ app.js    unchanged UI; calls the transport instead of fetch()
                │ postMessage
worker.js ── Pyodide ── dsfv.web.browser.BrowserApp (subclass of server.App, no thread, no HTTP)
```
- `BrowserApp.api(method, path, body)` answers the same paths as `server.py` and returns
  `(status, content type, str | bytes, file name)`. `add_files` registers the picked paths (cleaned with
  `safe_rel`, same as uploads); `run(job)` checks; `drop_upload` removes the upload folder after unmount.
- Python is busy for the whole check, so the worker cannot answer polls. `App._notify` (a no-op on the server)
  pushes the job as JSON at most every 0.15 s and on every state change; `pages.js` answers `GET /api/jobs` and
  `GET /api/jobs/<id>` from that snapshot while a run is in progress. Other calls wait until the run ends (with
  several exports in one zip, the first export's results open once all are checked).
- The dashboard's "open the full report" link is rendered as `#dsfv-report`; the page catches the click and
  opens the report blob in a new tab.

## Build and deploy
- `python scripts/build_pages.py` → `site/` (git-ignored): `index.html`, `config.js`, `app.js`, `app.css`,
  the font and logo files (`ASSETS`, output/design.md), `pages.js`, `worker.js` (with the wheel list filled in), `wheels/*.whl`, `pyodide/` (runtime + packages, about
  25 MB), `.nojekyll`. Downloads are cached in `.cache/pyodide/<version>/` (git-ignored).
  A build id (hash of everything served) is added as `?v=` to every file so browsers never mix two builds.
- `--serve` serves `site/` on http://127.0.0.1:8000 to try it.
- `.github/workflows/pages.yml`: on push to `main` → `pytest` → build → deploy with `actions/deploy-pages`.
  One-time: Settings → Pages → Source: **GitHub Actions**. GitHub Pages on a private repository needs a paid plan.
- To update Pyodide: change `PYODIDE` in `build_pages.py`. The build stops if that version's `pyodide-lock.json`
  lacks one of `PY_PACKAGES` or a wheel's sha256 does not match.

## Security
| Risk | Guard |
|---|---|
| Customer data leaving the computer | no upload, no server; the only network requests are the site's own files |
| Script in the export data | as in `dsfv serve`: DOM built with `textContent`, reports Jinja-autoescaped |
| Third-party script | none: CSP (meta) allows scripts and connections only to the site itself (`'self'`), `object-src 'none'`, `base-uri 'none'`, `form-action 'none'`. `font-src 'self' data:`: the dashboard and report embed the typeface. `'unsafe-inline'` stays for scripts because the dashboard and report are blob documents with inline script and inherit the page's policy. `frame-ancestors` cannot be set with a meta tag on GitHub Pages |
| Upload paths | the same `safe_rel()` as the server; duplicate cleaned paths are skipped |

## Limits
- First visit downloads about 25 MB (Pyodide + cryptography) from the site. Later visits load from the browser
  cache.
- Single core: signatures are verified one after the other (no process pool in the browser), and WebAssembly is
  slower than native Python. Expect a one-year export to take several times longer than `dsfv check` on the same PC.
- Memory: a 32-bit WebAssembly process, at most about 2–4 GB depending on the browser. Picked files are not
  copied (WORKERFS), but zips inside the zip are extracted into memory, and results stay in memory until the job
  is deleted or the tab is closed.
- Certificate checks that need the network (CRL / OCSP) stay off, as in the default CLI profile (code 9907).

## Tests
- `tests/test_browser.py` — `BrowserApp` in CPython: folder and zip flows, pushed progress, sheets, dashboard
  (with the `#dsfv-report` link), report, every file and the zip as bytes, delete, path cleaning, guards,
  "nothing found".
- Browser, 30 Nov 2026 (Playwright + Chrome, with a stand-in worker that runs `BrowserApp` in CPython; the
  Pyodide CDN was not reachable from the build machine): engine status line, zip and folder pick, progress
  card, export row, dashboard iframe (blob, sized to content) and its report link, findings sheets and grid,
  all 12 downloads incl. xlsx and zip with the right names, report in a new tab, VI / EN switch, delete, engine
  that fails to load (message, Start shows the error, banner). No console errors.
- 30 Nov 2026, self-hosted Pyodide in headless Chrome (package wheels replaced by empty files, the CDN was not
  reachable from the build machine): the module worker imports `pyodide/pyodide.mjs`, Python starts, every
  package wheel is requested from `site/pyodide/`. The stand-in worker run above was repeated as a module worker.
- Still to do on the live site: the full Pyodide worker with real wheels (cryptography, WORKERFS, a large export,
  timing).
