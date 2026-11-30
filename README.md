# SuperVerify — DSFinV-K export checker (en / vi / de)

The Python package and the command line tool are called `dsfv` (`pip install`, `dsfv check`, `dsfv serve`);
everything a user sees is called **SuperVerify**.

Checks a restaurant's DSFinV-K cash register export the way a tax auditor's software would, before a
Kassennachschau or Außenprüfung, and writes a summary error report and a dashboard in **English (default), Vietnamese and German**.
Since 0.3.0 it also runs **in the browser** (`dsfv serve`): upload a zip or a folder, see what was uploaded, and
read the dashboard and the findings workbook on the page.

Error and warning codes 100–1699 follow the numbering commonly used by DSFinV-K checkers; codes from 9000
are additional audit checks (missing closings, duplicate signature counters, clock drift, …).

## Repository layout

| Path | Content |
|---|---|
| `src/dsfv/` | the checker (Python package) |
| `src/dsfv/data/` | `catalog.yaml` (codes, en / vi / de texts), `ui.yaml` (report and dashboard labels), `schema.yaml`, `enums.yaml` |
| `src/dsfv/report/` | renderers: HTML report, dashboard, XLSX, CSV; `sheets.py` = the findings workbook as data (XLSX and browser); Jinja templates in `templates/` |
| `src/dsfv/web/` | the local web app (`dsfv serve`): `server.py` (stdlib HTTP server, jobs, API), `static/` (page, JS, CSS) |
| `src/dsfv/web/browser.py`, `pages/` | the same app on **GitHub Pages**, with no server: the checker runs in the browser tab (Pyodide) |
| `src/dsfv/exports.py` | finds every export in the input, including zips inside a zip (Google Drive downloads) |
| `tests/` | tests (`pytest`) |
| `windows/` | what restaurants get: launcher `SuperVerify.bat`, `Install (run once).bat`, `tools/*.ps1`, README in vi / en |
| `scripts/build_pages.py`, `.github/workflows/pages.yml` | build the GitHub Pages site into `site/` and publish it on every push to `main` |
| `scripts/build_release.py` | builds the Windows release zip (dsfv wheel + all dependency wheels for Python 3.10–3.14) |
| `docs/` | design and algorithm docs, code reference, field dictionary (start at `docs/README.md`) |

The docs were copied from the claude.ai project **"DSFinvK verify"** on 25 Nov 2026; the copy in `docs/` is the main one now.

## Install (development)

Python 3.10 or newer.

```
pip install -e ".[test]"
pytest
```

## Use on GitHub Pages (nothing to install)

The same app as `dsfv serve`, hosted as a static site. The checker (this Python package) runs **inside the
browser tab** with [Pyodide](https://pyodide.org) in a Web Worker: files are read on the user's computer and are
never uploaded. The first visit downloads about 30 MB (Python + cryptography from the jsDelivr CDN), later visits
come from the browser cache. Closing or reloading the tab discards everything.

- Publish: repository **Settings → Pages → Source: GitHub Actions**, then push to `main`.
  `.github/workflows/pages.yml` runs the tests, builds `site/` and deploys it.
- Try locally: `python scripts/build_pages.py --serve` → http://127.0.0.1:8000/
- Details, limits and the security model: `docs/output/pages.md`.

## Use in the browser

```
dsfv serve                      # opens http://127.0.0.1:8765/ ; --port, --no-browser, --lang en
```

On Windows: double-click **SuperVerify** (see `windows/README - Đọc trước.txt`).

1. Drop a `.zip` or a folder on the page, or use *Choose zip file* / *Choose folder*. The page shows what was
   selected (name, ZIP or folder, number of files, size) before anything is uploaded.
2. *Upload and check*. The uploaded file or folder stays on screen, with every export found in it and its
   progress (reading, signatures n / total, reports).
3. Results per export, in three tabs: **Dashboard**, **Findings** (the same sheets as the Excel file: summary,
   one sheet per code, closings, TSE, run info; sort, filter per column, search, row details) and **Downloads**
   (the findings Excel file in English, Vietnamese and German, and result.json, or all four as one zip).
   EN / VI / DE switch in the header; English is the default.

Privacy and limits (team use on each person's own PC):

- Listens on 127.0.0.1 only and accepts only `Host: 127.0.0.1` / `localhost` (blocks DNS rebinding). Every change
  needs a random per-start token sent in a header, so other web pages cannot upload or delete.
- Nothing is kept: uploads are deleted after the check, results live in a temporary folder that is deleted when
  the server stops (left-overs from a crash are removed on the next start after 6 hours). Checks are listed only
  for the current session; to see one again, run it again.
- Limits: 20 000 files and 8 GB per upload; one check at a time (others wait in a queue).

## Use on the command line

```
dsfv check <export folder | export.zip | export.tar> --out report/
dsfv check export.zip --lang vi --format html,xlsx --out report/
dsfv check export.zip --profile quick          # no signature / certificate checks
dsfv render report/result_<name>_<period>.json --lang en --out report-en/   # no re-check
dsfv demo demo-export/ --days 5                # synthetic export signed by a software test TSE
```

(`python -m dsfv …` works the same without installing the script.)

| Option | Meaning |
|---|---|
| `--profile full` | default; every check |
| `--profile lenient` | length, decimal and TSE-time format problems are warnings (1114, 1115, 1119) instead of errors |
| `--profile quick` | skips TSE signatures and certificates |
| `--lang en,vi,de` | report languages (default all three; English first) |
| `--format html,xlsx,csv,json` | outputs (default all) |
| `--dsfinvk-version auto\|2.x` | default `auto` = from `TAXONOMIE_VERSION` in cashpointclosing.csv, else 2.4 |
| `--threads N` | processes for signature checks (default: all CPUs for exports with ≥ 3 000 signatures) |

Exit codes: **0** clean · **1** warnings only · **2** errors · **3** could not run (input unreadable, bad options).

**Several exports in one input** (since 0.3.0): a zip, tar or folder that holds export zips — for example a Google
Drive download with one zip per year — is opened one level deep. Each export is checked on its own (never merged)
and gets its own sub-folder in `--out`; the exit code is the worst of them. Archives that cannot be used (nested
deeper, password protected, too large, corrupt) are reported as 9511, exports found inside archives as 9908.
See `docs/algorithm/01-parse-index-csv.md` §1.

## Output (per language)

| File | Content |
|---|---|
| `dashboard_<name>_<period>_<lang>.html` | **one-page overview**: traffic lights, key figures, "could not be checked", top issues, calendar of closings, receipts without a valid TSE signature per month, revenue per day; links to the report (since 0.2.2) |
| `report_<name>_<period>_<lang>.html` | summary report: traffic light per area, key figures, grouped issues with meaning / what to do / who, closings table, TSEs and certificates; printable; links to the dashboard |
| `findings_<name>_<period>_<lang>.xlsx` | Summary (each code links to its sheet), **one sheet per error code below 1000** (warnings 1000+ and audit checks 9000+ are left out) (file, line, Z_NR, closing date, BON_ID, receipt date & time, field, value found, value expected, message, cause), Closings, TSE & certificates, Run info |
| `summary_<name>_<period>_<lang>.csv` | one row per issue group (`;`, UTF-8 with BOM) |
| `findings_<name>_<period>_<lang>.csv` | one row per finding of the codes in the Excel file |
| `result_<name>_<period>.json` | language-neutral result; `dsfv render` re-creates every report and dashboard from it |
| `dsfv-<timestamp>.log` | run log for support |

The dashboard is rendered from the same view model as the report (`report/model.py: build_view`), so lights,
risks and issue groups are always identical in both. Charts are inline SVG: the page works offline, can be
emailed and prints on A4.

## What is checked

1. **Reading** — index.xml (GDPdU), encodings, separators, headers, malformed rows (101, 111, 121, 124–128, 1101, 1130–1134).
2. **Fields** — types, lengths, decimals, enums, formats, mandatory and conditional fields (107, 113–123, 1100, 1113–1122).
3. **Linking** — closing key in all 20 files, duplicates, orphans (105, 108, 109, 112, 122, 129, 529, 9507).
4. **Sums** — line → receipt → closing, VAT, payments, cash per currency, rounding tolerances (500–509, 518–523, 1300–1306).
5. **processData** — rebuilt per DSFinV-K Annex I and compared with the exported one (512–515, 526, 527, 600, 601, 1600–1616, 9905).
6. **TSE signatures** — BSI TR-03151 log message rebuilt and ECDSA-verified with the TSE's public key; invalid signatures are diagnosed for a common cause (local time, ClientId case, payment order, …) (102, 511, 516, 517, 524, 525, 528, 1307, 9901, 9906).
7. **Certificates, offline** — format, key ↔ certificate, chain inside the export, validity at signing time (117, 207, 208, 1121, 9007, 9506, 9907).
8. **Completeness** — Z_NR gaps and reuse, duplicate signature counters, start after end, POS ↔ TSE clock drift (9001, 9002, 9004, 9503, 9505).

Not in this version: online certificate checks (revocation lists, TSE vendor registers), TSE TAR export
checks, QR codes, EC-Schnorr (`ecsdsa-plain-*`) signatures, archives nested more than one level.

## Learned from real exports (Nov 2026)

- **Unusable TSE_PUBLIC_KEY** (e.g. the serial as UTF-16 text): signatures are checked with the key from the TSE
  certificate, and the export defect is reported (9009).
- **Net amounts signed**: some POS versions sent amounts without VAT to the TSE; recognised as a cause of 517.
- **Invalid signatures** now show what the TSE actually signed next to what DSFinV-K requires.
- **Vouchers paid by card / PayPal counted as cash** in cash_per_currency.csv: recognised as the cause of 523,
  with the amount and the receipts.
- **lines.csv empty** (9010), trailing column delimiter (9510), rows without a parent and clock drift listed one
  by one with file and line (9507, 9505).
- **No TSE data at all** (CUKCUK exports 2022–2023): 528 on every receipt; the dashboard shows all receipts as
  "no checkable signature".
- Every receipt-level finding carries the receipt's date and time.

## Windows release

```
python scripts/build_release.py        # → dist/SuperVerify <version>.zip
```

The zip holds the folder `SuperVerify` with `wheels/` (dsfv + every dependency for Python 3.10–3.14 on
Windows), so `Install (run once).bat` works offline. To update a PC that already has the tool, unzip the new
version over the old folder (or just copy the new `dsfv-<version>-py3-none-any.whl` into `wheels/`) and run
`Install (run once).bat` again: it installs the newest dsfv wheel found there.

## Status

Verified with synthetic exports (own software TSE and test PKI, all curves and time formats in BSI TR-03151,
log message versions 2 and 3). **Still to confirm with a real export per TSE vendor** (roadmap M0): exact
log-message encoding details, TSE serial derivation, and parity of tolerances and line numbers with other checkers.

The 0.2.1 test suite (unit, mutation, catalog, report and benchmark tests) was not part of the released wheel
this repository was created from. Here so far: dashboard, export discovery, the findings workbook model
(`build_sheets` ↔ XLSX) and the web app (guards, uploads, job flow over HTTP). Add the rest from the original
working copy.

This report helps prepare for an inspection. It is not legal or tax advice and not an official certification.

## Privacy

Real exports and check results contain a business's tax data. Keep them out of this repository; `.gitignore`
excludes the usual file names (`Reports/`, `result_*.json`, `report_*.html`, `dashboard_*.html`, zips, …).
