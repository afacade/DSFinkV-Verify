# Browser app (`dsfv serve`) — built in dsfv 0.3.0, 27 Nov 2026

The checker with a page in the browser: upload a zip or a folder, see what was uploaded, and read the
dashboard and the findings workbook on the page. Option 1 of the browser plan: **each person runs it on their
own PC**, for the owner and the team. A shared server (option 2) is not built.

## Decisions
| Question | Decision |
|---|---|
| Where it runs | on the user's own PC, started by double-clicking *SuperVerify* (Windows) or `dsfv serve` |
| Who can open it | only that PC: binds 127.0.0.1 |
| History | none. Checks are listed only while the server runs; closing the window deletes uploads and results. To see a check again, run it again |
| Languages | en (default), vi and de, switch in the header (EN / VI / DE); the dashboard, report and Findings tab render in the chosen language. Changed 30 Nov 2026: English became the default and German was added |
| Dependencies | none new: stdlib `http.server` (ThreadingHTTPServer), Jinja2 for the page, vanilla JS (no build step) |

## Screens
1. **Upload** — drop zone for one or more `.zip` / `.tar` files or a folder, plus *Choose zip files* (multiple) /
   *Choose folder* (`webkitdirectory`; drag and drop of folders reads entries with `webkitGetAsEntry`). With zips
   selected, *+ Add zip files* adds more (same file twice is ignored, a second file with the same name gets
   " (2)"); several zips are listed one per line with ✕ to remove. Zips and a folder cannot be mixed. Before
   anything is sent the page shows what was selected: ZIP(s) or folder, name, number of files, size. Options: business name for the
   reports (optional), check profile (full / lenient / quick). Privacy note.
2. **Check** — the uploaded zip or folder stays on top (name, kind, files, size, name, profile, state). Below it
   *Exports found (n)*: each export with where it came from ("the upload itself" or "inside <zip>"), files, size,
   and live progress (reading, checks, signatures n / total, reports), then its verdict, period, closings,
   receipts, errors, warnings and time. Archives that were not used are listed with the reason (9511). With more
   than one export the list is **grouped by year**: a year header (large year, number of exports, summed
   closings / receipts / errors / warnings, worst light, *Results ↓* to jump to that year).
3. **Results**, per export (tabs when there are several). With exports from more than one year a *By year* row
   (All years · 2022 · 2023 …, each with count and worst-light dot) filters the export tabs; under *All years* the
   tabs are grouped by year. A job opens on the first export of the earliest year.
   - **Dashboard** — the same page as `dashboard_*.html`, in an iframe sized to its content (served with its own CSP: no network). *Open the
     full report* opens the HTML report in a new tab.
   - **Findings** — the Excel workbook on the page. Sheet list on the left (Summary, one sheet per code with
     severity dot and row count, Closings, TSE & certificates, Run info). Table sheets use a virtual-scroll grid:
     sort by column, filter per column, search across the sheet (accent-insensitive: "loi" finds "lỗi"), row
     count, *Clear filters*, click a row for all its fields. In the summary, a code opens its sheet.
   - **Downloads** — since 30 Nov 2026 only the findings workbook `findings_<…>_<lang>.xlsx` in en, vi and de plus
     `result.json`, or *All files (zip)* with those four files (`server.WEB_FORMATS = ("xlsx", "json")`). The
     dashboard and the full report are still shown in the app (tab, *Open the full report*), rendered on request;
     the command line still writes every format.
4. **Checks in this session** — header menu with every check since the server started; delete removes its files.

Routing is in the URL hash (`#/job/<id>/<export>/<tab>/<sheet>`), so back / forward and reload work while the
server runs.

## Several zips and years (added 2 Dec 2026)
- Job kind `zips`: every uploaded file is passed to `exports.discover_many()`, which runs `discover()` on each on
  its own (so each zip behaves as if uploaded alone, zips inside it included) and merges the exports. A file with
  no export becomes `Skipped(name, "no_export")`; only if none has an export does the job fail, naming each file.
  Each export has `upload` = the uploaded file name; the page shows "DSFinK_2022.zip" or "inside drive.zip".
- Year of an export (page only, `yearOf` in app.js): the years of `summary.period` (`2022`, or `2022–2023` when it
  spans years); before the check, the first year in the export's name (`2022`, `2022-01-01`, `20220101`); else
  "Year not known yet", listed last. The chosen year is kept in memory, not in the URL.

## One workbook definition
`report/sheets.py: build_sheets(view)` returns the workbook as data (sheets → tables → columns + typed cells:
text, int, money, sev, status, code, auto). The XLSX writer lays it out with xlsxwriter; the browser grid gets the
same JSON. The XLSX output was compared cell by cell, format by format and width by width with the 0.2.2 writer
(Bless Bite 2022, vi and en: no difference). `tests/test_sheets.py` checks every code sheet of the XLSX against
`build_sheets`.

## Server (`src/dsfv/web/server.py`)
- One job per upload. Upload = `POST /api/jobs` (kind, label, profile, name) → one `PUT /api/jobs/<id>/files?path=`
  per file (streamed to disk, folder paths kept) → `POST /api/jobs/<id>/start`.
- A single worker thread runs jobs one after the other: `discover()` (algorithm/01 §1, zips inside the zip) →
  `run_check()` per export with a progress callback → `render_all()` for en, vi and de, XLSX and JSON. The upload
  folder is deleted as soon as the check is done.
- Read API: `GET /api/jobs`, `/api/jobs/<id>`, `…/exports/<n>/sheets` (list + summary), `…/sheets/<sheet id>`,
  `…/dashboard`, `…/report`, `…/files/<name>`, `…/zip`; `DELETE /api/jobs/<id>`.
- View model and sheets are built once per export and language and cached in memory.

### Security
| Risk | Guard |
|---|---|
| Other computers | listens on 127.0.0.1 only |
| DNS rebinding (a web page pointing its own host name at 127.0.0.1) | `Host` must be `127.0.0.1:<port>` or `localhost:<port>`, else 403 |
| Other web pages sending requests (CSRF) | random token per start (`secrets.token_urlsafe`). POST / PUT / DELETE need it in the `X-DSFV-Token` header, which a foreign page cannot send without a CORS preflight that is never allowed. Read-only GETs (downloads, iframe) may carry it as `?t=` |
| Upload paths (`../`, drive letters, control characters) | `safe_rel()` drops `.`, `..`, empty parts, replaces `<>:"|?*` and control characters, max 12 levels; the final path must lie inside the job's folder |
| Size | 20 000 files and 8 GB per upload (413); inner archives: algorithm/01 limits (2 GB, ratio 200) |
| Script in the export data | the page builds DOM with `textContent` only (no `innerHTML`); CSP `default-src 'self'`, `frame-ancestors 'none'`, `form-action 'none'`; reports and dashboard served with their own CSP (no network, `frame-ancestors 'self'`, `font-src data:` for the embedded typeface) |
| Data left behind | everything lives under one temp folder `dsfv-web-*`, deleted when the server stops: Ctrl+C, Ctrl+Break, SIGTERM, and on Windows closing the console window, logging off or shutting down (a console control handler deletes the folder before Windows ends the process; not yet tried on a Windows PC). Left-overs older than 6 h (process killed) are removed at the next start |
| Caching | `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` |
| Static files | only the names in `STATIC_FILES` (front end, Inter Tight woff2 + licence, logo and icons; see output/design.md); anything else under `/static/` is 404 |

## Windows
`SuperVerify.bat`: double-click → `tools/start_web.ps1` → `python -m dsfv serve` in a console window
("close this window to stop") and the default browser opens. Dragging an export onto the shortcut still runs
the quick check without the browser (`tools/run_check.ps1`, reports in `Reports/`). If port 8765 is busy, a
free port is used and printed.

## Tests
- `tests/test_web.py` — over real HTTP: several zips in one job (a plain export, a Drive zip of zips and a zip
  without an export; exports from 2022, 2023, 2024 with their upload name; the empty zip listed as `no_export`),
  several zips none usable (job fails naming each), host check, token rules (header vs. `?t=`), bad requests return 4xx,
  upload paths stay inside the job folder, zip-of-zips flow (2 exports, sheets, dashboard, report, file and zip
  download, delete), folder upload flow (one PUT per file), nothing found → job failed with the bilingual message.
- Browser (Playwright, not in the suite): upload, progress, dashboard, findings summary, code sheet, search,
  row details, Excel download, language switch, second export, checks menu, folder upload; no JS errors.

## Open
- Option 2 (one shared server for the team, with login and history) — not planned until asked.
- Uploading a very large folder file by file is slower than uploading the same folder as one zip.
