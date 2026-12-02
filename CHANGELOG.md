# Changelog

## Unreleased
- **Several zip files in one check, results by year** (`dsfv serve` and Pages). *Choose zip files* takes several
  at once, *+ Add zip files* adds more, and several zips can be dropped together; each is listed and can be removed
  before the check. Each zip is checked as if uploaded alone (`exports.discover_many`), so a Google Drive zip of
  zips works among them; a zip with no export is listed under "Archives not used" (`no_export`) instead of failing
  the others. The job kind is `zips`; every export carries `upload` (the zip it came from). The page groups exports
  by the year of their period (before the check: the year in the export's name; an export over two years is its own
  group "2022–2023"): a year header with totals (closings, receipts, errors, warnings) and the worst light, and in
  the results a *By year* row (All years / 2022 / 2023 …) that filters the export tabs, which are grouped by year
  too. A job opens on the earliest year. `ui.yaml`: `web.kind_zips`, `zips_label`, `add_more`, `reason_no_export`,
  `by_year`, `all_years`, `year_unknown`, `exports_n`, `exports_1`, `year_totals`; changed `upload_sub`,
  `drop_here`, `choose_zip`, `one_at_a_time`.
- **TSE errors are Medium risk**: every code in the areas TSE signatures and Certificates is risk M at most (was
  High for 511, 512, 514–517, 524, 525, 528, 600, 601, 9004, 9007, 9009). They usually come from the POS export
  (e.g. CUKCUK), so TSE problems alone now give a yellow light, not red.
- **Dashboard:** the section "Who needs to act" is removed (labels `dash.who_title`, `dash.who_sub` too); the
  owner stays a column of the top-issues table.
- **New look: SuperVerify logo and design system** (docs/output/design.md). The logo (black square, check mark that
  breaks out of the frame with a red tip, lowercase wordmark *super verify*) is in the app header, the dashboard and
  the HTML report, as browser-tab icon (`favicon.svg` / `.ico`) and as the Windows desktop-shortcut icon
  (`windows/tools/SuperVerify.ico`). The app, dashboard and report are restyled in a modernist system: black /
  white / signal red, Inter Tight (self-hosted, OFL; embedded in the single-file dashboard and report), square
  corners, 2 px section rules with numbered labels, file-type tags instead of emoji, square chart bars and calendar
  cells, light theme only (the device's dark mode is ignored). Nothing is loaded from other servers; CSP gains `font-src data:` for the
  dashboard and report. New `src/dsfv/brand.py`; `dsfv serve` serves the font and icon files; the Pages build copies
  them. `ui.yaml`: `web.results`.
- **New name: SuperVerify** (was "DSFinV-K Check") in the app, the browser tab, reports (`tool` in result.json),
  the Windows launcher `SuperVerify.bat`, the desktop shortcut (the old one is removed on install), the release
  folder and zip, the all-files download `SuperVerify_<name>_<period>.zip`, README and docs. The Python package and
  the command stay `dsfv`.
- **German** (`de`) for every code, cause, term and label; **English is now the default language** (page,
  `serve --lang`, report order). Languages: en, vi, de (`i18n.LANGS`); German numbers 1.234,56 and dates 05.01.2026.
- **Browser downloads** (Pages and `dsfv serve`): only the findings workbook in en, vi and de plus result.json;
  the all-files zip holds those four. Dashboard and full report stay in the app. The CLI still writes everything.
- **Findings file** (XLSX, the browser's Findings tab, findings CSV) lists errors with codes below 1000 only;
  warnings 1000+ and audit checks 9000+ are left out (rule: `report/sheets.py`, `FINDINGS_MAX_CODE`). A line "In
  this file" on the summary says how many findings were left out. The verdict, area lights, HTML report,
  dashboard, summary CSV and result.json still use every finding.
- **GitHub Pages:** Pyodide is now hosted with the site (`site/pyodide/`, downloaded at build time and checked
  against pyodide-lock.json), so the page loads nothing from other servers. Fixes "Failed to execute
  'importScripts'" when the jsDelivr CDN is blocked.
- **GitHub Pages build**: the browser app with no server and nothing to install. Pyodide runs the `dsfv` package
  in a Web Worker (`src/dsfv/web/browser.py`, `pages/`); files are read in place (WORKERFS) and never uploaded;
  downloads and report pages are blob URLs. Same page and `app.js` as `dsfv serve` (a transport hook), same JSON.
  `scripts/build_pages.py` builds `site/`; `.github/workflows/pages.yml` tests, builds and deploys on push to main.
- `ui.yaml`: `pages_*` texts (en / vi / de) that replace upload wording on the Pages build, plus engine-loading texts.
- `server.py`: `App._notify` hook on progress and state changes (no-op for `dsfv serve`).
- Tests: `test_browser.py`, `test_i18n.py`.

## 0.3.0 — 27 Nov 2026
- **Browser app** `dsfv serve` (Windows: double-click *DSFinV-K Check*): upload a zip or a folder (button or drag
  and drop), see what was uploaded and every export found in it with live progress, then per export a
  **Dashboard**, **Findings** (the Excel workbook on the page: summary, one sheet per code, closings, TSE, run
  info; sort, per-column filters, accent-insensitive search, row details) and **Downloads** (all files in vi and
  en, or one zip). VI / EN switch. Runs on 127.0.0.1 only, per-start token, nothing kept after it stops.
- **Zips inside a zip** (e.g. Google Drive downloads): every export in the input is found one level deep and
  checked separately, in the CLI and the browser. New codes **9908** (info: exports found inside archives) and
  **9511** (warning: archive not used — nested too deep, password protected, too large, corrupt). When nothing is
  found, the message lists the folders looked in and the archives not used.
- CLI `check` with several exports: one sub-folder per export in `--out`, `[i/n]` lines, exit code = worst.
- `report/sheets.py`: the findings workbook as data; the XLSX writer and the browser both use it (XLSX output
  unchanged cell for cell).
- A `.tar` whose last member is a zip is now read as a tar (it was taken for a zip, hiding its other members).
- Windows: *DSFinV-K Check* opens the browser app; dragging an export onto it still runs the quick check
  without the browser. New `tools/start_web.ps1`; README in vi / en updated.
- Progress callbacks from the engine (stages, signatures done / total).
- `dsfv serve` deletes its temp folder on Ctrl+C, SIGTERM and, on Windows, when the console window is closed.
- Tests: `test_exports.py`, `test_sheets.py`, `test_web.py`.

## 0.2.2 — 25 Nov 2026
- **Dashboard**: every run with HTML output now also writes `dashboard_<name>_<period>_<lang>.html` (vi and en):
  traffic lights, key figures, "could not be checked", top issues merged per code and cause, calendar of
  closings, receipts without a valid TSE signature per month (invalid vs. no TSE data), revenue per closing day,
  who needs to act, collapsible table of all closings. Self-contained (inline SVG), light and dark mode, printable.
- The report links to the dashboard and the dashboard to the report.
- `report/model.py`: groups carry `cause_key` (the language-neutral cause) next to the translated cause text.
- `ui.yaml`: new `dash:` section in en and vi.
- Tests: `tests/test_dashboard.py`.
- No change to the checks, the engine or `result.json`.

## 0.2.1
- Baseline imported from the released wheel `dsfv-0.2.1-py3-none-any.whl` (`DSFinV-K Check 0.2.1`).
