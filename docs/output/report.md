# Report & summary error file

## As built (23 Nov 2026) — differences from the plan below
- **File names** carry the business and period: `report_<name>_<from>-<to>_<lang>.html`, `findings_<…>_<lang>.xlsx`,
  `summary_<…>_<lang>.csv`, `findings_<…>_<lang>.csv`, `result_<…>.json`, plus `dsfv-<timestamp>.log`. `<name>` is the
  business name folded to ASCII ("Nhà hàng Hoa Sen GmbH" → `Nha-hang-Hoa-Sen-GmbH`).
- **CSV**: `;` as separator (opens in Vietnamese and German Excel), UTF-8 with BOM, values starting with `= + @`
  prefixed with `'` so Excel never runs them as formulas. XLSX writes every text as text for the same reason.
- **TSE errors are Medium risk** (since 30 Nov 2026): every code in the areas *TSE signatures* and *Certificates*
  has risk M at most in catalog.yaml (511, 512, 514–517, 524, 525, 528, 600, 601, 9004, 9007, 9009 were High).
  They are usually a defect of the POS export — the team sees them with CUKCUK — not of the TSE data, so the TSE
  light and the overall result turn yellow, not red, when TSE errors are the only problems. (Until then 517 stayed
  High even with a known cause.)
- **9901** is folded into the 517 group (cause line) and the TSE table, not listed as an issue of its own; it stays in
  the findings sheet and CSV.
- **Traffic lights**: red = any risk-H issue in the area; yellow = any risk-M issue, any error, or the area checked
  only partly (e.g. certificates offline → always yellow until M5); green = only low-risk warnings / notes;
  grey = not checked (`quick` profile).
- **Groups** are exact even when detail rows are capped: the engine counts per (code, cause, field, file).
- **Systematic** = the group hits ≥ 80 % of the receipts of the closings it touches (or ≥ 80 % of all closings for
  closing-level codes, with ≥ 5 occurrences).
- **Exit codes**: 0 clean (notes allowed), 1 warnings only, 2 errors, 3 could not run (also for bad options).
- Not yet: the German (AV-style) message column, PDF, the `de` language.

## Workbook as data (since 0.3.0)
The XLSX content is defined once in `report/sheets.py: build_sheets(view)`: sheets → tables → columns + typed
cells. `report/xlsx.py` lays it out; the browser app (output/web.md) shows the same sheets in its Findings tab.
Built sheets: Summary (header, verdict, area lights, key figures, issue table with a link per code), **one sheet per
code** (file, line, Z_NR, closing date, BON_ID, POS_ZEILE, receipt date & time, field, found, expected, message,
cause), Closings, TSE & certificates, Run info. The single "Findings" sheet of the plan below became one sheet
per code.

**What the findings file lists (since 30 Nov 2026):** only **errors with codes below 1000**, however often they
occur (`sheets.in_findings_file`, `FINDINGS_MAX_CODE = 1000`). Warnings 1000+ and audit checks 9000+ are left out
of the code sheets, the summary's issue table and `findings_<…>.csv`. The summary sheet keeps the full verdict and
area lights and adds a line "In this file" / "Trong tệp này" / "In dieser Datei" with the number of findings and
codes left out. The HTML report, dashboard, `summary_<…>.csv` and result.json still list everything. History: a
first version (30 Nov) also dropped errors found fewer than 5 times; that was taken back the same day, rare
errors are listed again.

## Files per run
| File | For | Content |
|---|---|---|
| `result.json` | machines, re-rendering, parity tests | every finding, language-neutral (schema below) |
| `dashboard_<name>_<from>-<to>_<lang>.html` | owner, at a glance | **dashboard** (section below); button to the report (since 0.2.2) |
| `report_<name>_<from>-<to>_<lang>.html` | owner, tax advisor | **summary error report**: verdict, top issues, per-closing table; printable (PDF in v1.3); link to the dashboard at the top |
| `findings_<name>_<from>-<to>_<lang>.xlsx` | tax advisor, POS vendor | sheet 1 = the same summary; then one sheet per error code (codes < 1000, see above) |
| `summary_<lang>.csv` | quick import | one row per grouped issue |
| `findings_<lang>.csv` | POS vendor | one row per finding of the codes in the XLSX (UTF-8 with BOM so Excel shows "ệ, ü" correctly) |
| `dsfv-<timestamp>.log` | support | run log |

Default languages: `en`, `vi` and `de` (one file set each; English first since 30 Nov 2026). `dsfv render result.json --lang de` re-renders without re-checking.
The dashboard is written whenever `html` is among the formats (`check` and `render`), so `run_check.ps1` packs it into the ZIP to send without changes.

## Dashboard (built in dsfv 0.2.2, 25 Nov 2026)
Code: `dsfv/report/dashboard.py` + `dsfv/report/templates/dashboard.html.j2`; labels in `ui.yaml` → `dash:` (en and vi,
same keys, tested). Tests: `tests/test_dashboard.py` (10 tests: both languages, clean export, missing TSE data,
invalid signatures, quick profile, empty result, links both ways, JSON round trip).

**Rule: no second set of rules.** The dashboard renders from `build_view()` — the same view model as the report —
so lights, risks, owners, groups and "could not be checked" are identical by construction. It only adds charts.
One change to `model.py`: each group also carries `cause_key` (so groups can be merged by cause).

One self-contained HTML page per language: inline SVG, no scripts or fonts from the network, works offline,
can be emailed, prints on A4, follows light / dark mode. Sections, top to bottom:
1. **Header**: business, period, registers, TSEs, check date, profile, tool; button "Open the full report".
2. **Verdict**: overall light with its sentence + one light per area (icon + label + number of different issues, "checked only partly").
3. **Key figures**: closings, receipts, % of receipts with a valid TSE signature, closings with consistent sums, errors, warnings.
4. **Could not be checked**: environment / tool groups (`env: true` in the catalog, e.g. 9907) and areas skipped by `quick`. Above the charts on purpose, so a mostly green page isn't read as "everything was checked".
5. **Top issues**: report groups merged per (code, cause) — one line per problem, not per file / field; 12 lines, sorted by risk, severity, count; systematic / isolated tag; cause, or the affected fields; "+N more in the full report".
6. **Closings by day**: calendar from the first to the last closing; each day colored by the most serious finding of its closings (errors / warnings only / no findings / could not be checked); tooltip with date, Z_NR, revenue, number of issues.
7. **Receipts without a valid TSE signature, per month**: stacked columns, *signature invalid* (critical red) + *no checkable signature* (TSE data missing or incomplete, orange); a ✓ line when every receipt is valid. Hidden in `quick`.
8. **Revenue per closing day**: sum of the receipts (UMS_BRUTTO, Beleg only) — the same number as the report's revenue column; the line breaks across gaps of more than 3 days.
9. ~~Who needs to act~~ — removed 30 Nov 2026 (the owner is still a column of the top-issues table).
10. **All closings**: collapsible table (the table view behind the charts; also for screen readers and print).

Colors: status palette for state (good / warning / serious / critical, grey = not checked), always paired with an icon,
label, tooltip or the table; one blue for plain magnitudes (revenue, owners).

First real use: Bless Bite 2022 and 2023 (CUKCUK). Both exports have **no TSE data at all** (528 on every receipt:
3 968 and 975 receipts), so the signature chart shows every receipt as "no checkable signature" and the overall light is red.

### Data the dashboard reads from result.json
Per closing (already written by the engine since 0.2.1): `date`, `receipts`, `revenue`, `cash_total`,
`signatures_valid`, `signatures_invalid`, `checkable`, `codes`. Groups: `code`, `cause`, `count`, `closings`, `from`, `to`.
Stats: `transactions`, `signatures_checked`, `signatures_valid`, `findings_by_code`. No schema change was needed.

### Open
- Overview page across exports (algorithm/01 §1e): one line per export, links to each dashboard.
- vi texts of the dashboard to review together with the report texts.
- `run_check.ps1` still opens the report; switch to the dashboard if owners prefer it (one line).

## Summary (HTML page / XLSX sheet 1)
1. **Header** — business name, address, Steuernummer / USt-IdNr., registers (KASSE_SERIENNR), TSEs (serial, vendor), period (first–last Z_BUCHUNGSTAG), counts (closings, receipts, lines), DSFinV-K version assumed, profile, online/offline, tool + rule-set version, run date and duration, SHA-256 of the input (proves which data was checked).
2. **Verdict** — one traffic light per area, plus an overall light:
   | Area | Stages |
   |---|---|
   | Data structure | A1–A3 |
   | Sums & taxes | A4 |
   | TSE signatures | A5–A6 |
   | Certificates | A7 |
   | Completeness & plausibility | A8, A10 |
   Red = at least one finding with risk H in the area (TSE errors are at most M since 30 Nov 2026). Yellow = risk M findings, or the area could only be checked partly (environment). Green = only L warnings or info.
3. **Key figures** — % receipts with a valid signature; closings with consistent sums; number of issues per severity.
4. **Top issues** (grouped, sorted by risk, then count):
   | Column | Example (en) |
   |---|---|
   | Severity | Error |
   | Code | 517 |
   | Title | TSE signature invalid |
   | Cause | Times exported as local time instead of UTC |
   | Count | 4 211 receipts |
   | Affected closings | 312 (01.01.2025 – 30.09.2025) |
   | Audit risk | Medium (cause found) |
   | What it means | plain-language explanation from catalog |
   | What to do | concrete action from catalog |
   | Who | POS vendor |
   | Example | transactions_tse.csv line 1 234, BON_ID 88123 |
5. **Per-closing table** — date, Z_NR, revenue, cash, status per area (icons), number of issues.
6. **Could not be checked** — environment findings (PKI unreachable, offline without cache).
7. **Appendix** — method in short, glossary (German terms kept, see i18n), disclaimer: "This report helps prepare for an inspection. It is not legal or tax advice and not an official verification."

## Grouping algorithm
```
group_key(f) = (f.code, f.cause, stable_params(f))
stable_params = params minus row-specific ones (line, BON_ID, POS_ZEILE, amounts)
                e.g. 114 keeps (field, max, file); 504 keeps nothing
for each group: count, distinct closings, min/max date, first 3 examples, max risk
```
Systematic vs. isolated: if a group covers ≥ 80 % of the transactions of a TSE / closing, label it "systematic (probably one export defect)"; otherwise "isolated (check individual receipts)". This label drives the "What to do" text.

## XLSX sheets
1. Summary (as above)
2. Findings — one row per finding: severity, code, title, message (localized), message (German, AV-style), file, line, Z_KASSE_ID, Z_NR, Z_ERSTELLUNG, BON_ID, POS_ZEILE, field, expected, actual, cause. Capped per (code, closing), see A0.
3. Closings — per-closing status.
4. TSE & certificates — per TSE: serial, vendor, algorithm, trust level, valid / invalid signatures, causes.
5. Run info — settings, versions, input hashes, timings per stage.

## result.json (schema sketch)
```json
{
  "schema": "dsfv-result/1",
  "tool":   { "name": "dsfv", "version": "0.2.2", "ruleset": "dsfinvk-2.x@1" },
  "run":    { "started": "2026-11-23T12:00:00Z", "profile": "full", "online_checks": false, "timings": {} },
  "input":  { "path": "…", "sha256": "…", "dsfinvk_version": "2.4", "version_source": "taxonomy", "files": [] },
  "entity": { "name": "…", "street": "…", "zip": "…", "city": "…", "stnr": "…", "ustid": "…" },
  "registers": [ { "serial": "…", "brand": "…", "software": "…" } ],
  "tses":   [ { "serial": "…", "algo": "…", "time_format": "…" } ],
  "period": { "from": "2022-05-30", "to": "2022-12-30" },
  "stats":  { "closings": 0, "transactions": 0, "lines": 0, "signatures_checked": 0, "signatures_valid": 0,
              "signatures_invalid": 0, "findings_total": 0, "findings_by_code": {}, "findings_not_listed": {} },
  "closings": [ { "key": ["kasse", "erstellung", "z_nr"], "date": "…", "checkable": true, "receipts": 0,
                  "revenue": "0.00", "cash_total": "0.00", "signatures_valid": 0, "signatures_invalid": 0, "codes": [] } ],
  "findings": [ { "code": 517, "sev": "E", "params": ["88123"], "file": "transactions_tse.csv", "line": 1234,
                  "closing": ["…", "…", "17"], "bon_id": "88123", "cause": "local_time" } ],
  "groups":   [ { "code": 517, "cause": "local_time", "field": null, "file": null, "count": 4211,
                  "closings": [["…", "…", "17"]], "from": "…", "to": "…" } ]
}
```

## Naming
Don't use "Amadeus" or "AmadeusVerify" in the product name or report title (third-party product). Mentioning "codes compatible with AmadeusVerify" in the docs is fine ⚠ check with a lawyer if the product is sold (D3).
