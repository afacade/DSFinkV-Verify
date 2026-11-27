# Roadmap

Sizes: S ≈ days, M ≈ 1–2 weeks, L ≈ 3+ weeks (one developer with Claude). No calendar dates until Q1 is settled.

| # | Milestone | Size | Deliverable | Exit criteria |
|---|---|---|---|---|
| M0 | **Signature spike** | S | Python script: verify signatures of a real export (+ TAR) | ≥ 1 real receipt per available TSE vendor verifies; log-message bytes documented; ⚠ items in A6 resolved |
| M1 | Reader | M | discovery, index.xml, CSV parser, field validation, schema 2.0–2.4 generated from official templates | all A1 / A2 codes covered by mutation tests; 1-year export parsed in < 1 s |
| M2 | Assembly + arithmetic | M | A3, A4 | A3 / A4 mutation tests; parity with AV on ≥ 3 real exports for these codes |
| M3 | processData + signatures + offline certificates | L | A5, A6, offline part of A7, diagnosis causes | parity on signature codes; diagnosis finds the cause for the mutation set |
| M4 | Report vi / en + CLI | M | HTML, XLSX, CSV, JSON; catalogs en + vi | 2–3 Vietnamese owners understand the vi summary unaided; tax advisor reviews en |
| **MVP** | = M0–M4 | | | |
| M5 | Online PKI / CRL + GUI + installers | L | A7 online part, cache, desktop app, Windows / macOS installers | works on a clean Windows PC with no admin rights ⚠ VERIFY need |
| M6 | TAR + diff + extended checks | M | A8, A10 | 9003 / 9008 / 9502 / 9508 validated on real TAR |
| M7 | JSON Taxonomie, QR, PDF | M | A9, PDF export | QR photo test with 20 real receipts |
| M8 | DSFinV-K 3.0 | M–L | schema 3.0, version-specific rules | parity on 3.0 sample exports; before 1 Jan 2029, when 3.0 becomes mandatory (BMF letter of 26 Oct 2026; 3.0 published by the BZSt on 30 Oct 2026, may be used earlier) |

## Build status (23 Nov 2026)
Stack decided: Python (02-tech-stack). Code: package `dsfv`, 237 automated tests.

| Milestone | Status | Done | Open |
|---|---|---|---|
| M0 | ⏳ waiting for real data (Q1) | log message built per TR-03151 and verified against an own software TSE for all curves (brainpool P256/P384/P512, NIST P-256/P-384/P-521), hash and time formats, log versions 2 and 3, raw-point and SPKI keys | one real receipt per TSE vendor: tags, AlgorithmIdentifier parameters, time encoding, serial derivation |
| M1 | ✅ built | index.xml (defusedxml), folder / ZIP / TAR input, encodings, separators, header recovery, all A1 / A2 codes with mutation tests | schema generated from the official templates; 1-year read is 4.9 s, not < 1 s (performance.md) |
| M2 | ✅ built, parity open | A3 linking with cascade suppression, A4 sums with rounding tolerances | AV parity on real exports (Q2) |
| M3 | ✅ built, parity open | processData rebuild per Anhang I, ECDSA verification in parallel, failure diagnosis (9 causes, learned cause first), offline certificate checks | EC-Schnorr (`ecsdsa-*`, reported as 9906), parity |
| M4 | ✅ built, review open | message catalog vi + en for every emitted code, HTML / XLSX / CSV / JSON, `check` / `render` / `demo` commands, exit codes 0–3 | owner and tax-advisor review of the texts; German texts (de) |
| A10 | partly | 9001, 9002, 9004 (duplicate signature counter), 9503, 9505, 9506, 9507 | 9005, 9501, 9502, 9504, 9509, 99xx statistics |

**0.2.2 (25 Nov 2026):** dashboard page per run (output/report.md), Git repository with `src/`, `tests/`, `windows/`,
`scripts/build_release.py`, `docs/`. The 237-test suite of 0.2.1 is not in the repository yet (only
`tests/test_dashboard.py`). Next: zips inside zips (algorithm/01 §1).

**0.3.0 (27 Nov 2026):** browser app `dsfv serve` for each person's own PC (output/web.md): upload a zip or folder,
see what was uploaded and the exports found, dashboard, findings workbook on the page, downloads, vi / en; nothing
kept after it stops. Zips inside a zip (algorithm/01 §1, codes 9908 / 9511) in the CLI and the browser. The findings
workbook is defined once (`report/sheets.py`) for XLSX and browser. Tests added for discovery, the workbook and the
web app. Next: the 0.2.1 test suite back into the repository; M0 / M2 parity with real exports.

## Dependencies
- D1 (stack) — decided: Python.
- Q1 (real exports, ideally with TAR) blocks M0 — the single most important input.
- Q2 (access to AV) needed for parity in M2–M3.
- Q5 (3.0 spec analysis) blocks M8.
