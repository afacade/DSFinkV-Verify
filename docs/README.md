# SuperVerify — design & algorithm docs

> **Name (30 Nov 2026):** the product is called **SuperVerify** everywhere users see it (app, reports, Windows launcher, GitHub Pages). The Python package and command stay `dsfv`.

> **Main copy.** Copied from the claude.ai project "DSFinvK verify" (`dsfinvk-verify-docs/`) on 25 Nov 2026.
> From now on edit the docs here, next to the code; upload changed files to the project if chats there should see them.

A faster, offline-first re-implementation of the checks AmadeusVerify runs on German POS exports (DSFinV-K + TSE), with a summary error report in **English** (default), **Vietnamese** and **German**.
Main use: a restaurant checks its own cash-register data *before* a Kassennachschau or tax audit does.

**Read only the file you need.** Each file is self-contained and short.

**Status (27 Nov 2026):** the MVP (M1–M4) is built in Python as the `dsfv` package (`../src/dsfv`, version 0.3.0: dashboard, zips inside zips, browser app); M0 waits for a real export. What is done and what is open: [project/roadmap.md](project/roadmap.md#build-status-23-nov-2026). Measured speed: [project/performance.md](project/performance.md).

## Map

| Topic | File |
|---|---|
| Goal, users, scope, MVP, regulatory dates | [00-overview.md](00-overview.md) |
| Components, data flow, repo layout, CLI | [01-architecture.md](01-architecture.md) |
| Language & libraries (decision D1) | [02-tech-stack.md](02-tech-stack.md) |
| Internal model, money arithmetic, findings | [03-data-model.md](03-data-model.md) |
| DSFinV-K files, keys, index.xml, versions, VAT ids | [04-dsfinvk-format.md](04-dsfinvk-format.md) |
| **Field dictionary** (every field: type, length, spec text, Vietnamese explanation, team decisions) | [dictionary/README.md](dictionary/README.md) → one file per CSV, e.g. [dictionary/transactions_tse.md](dictionary/transactions_tse.md) |
| Stage order, profiles, cascade suppression | [algorithm/00-pipeline.md](algorithm/00-pipeline.md) |
| Stage 1 – index.xml & CSV reading | [algorithm/01-parse-index-csv.md](algorithm/01-parse-index-csv.md) |
| Stage 2 – field validation | [algorithm/02-field-validation.md](algorithm/02-field-validation.md) |
| Stage 3 – linking rows into closings | [algorithm/03-assembly.md](algorithm/03-assembly.md) |
| Stage 4 – tax & payment arithmetic | [algorithm/04-arithmetic.md](algorithm/04-arithmetic.md) |
| Stage 5 – processData rebuild & parsing | [algorithm/05-processdata.md](algorithm/05-processdata.md) |
| Stage 6 – TSE signature verification | [algorithm/06-tse-signature.md](algorithm/06-tse-signature.md) |
| Stage 7 – certificates, PKI, CRL | [algorithm/07-certificates-pki.md](algorithm/07-certificates-pki.md) |
| Stage 8 – TSE TAR export | [algorithm/08-tar.md](algorithm/08-tar.md) |
| Stage 9 – Taxonomie JSON & receipt QR code | [algorithm/09-json-qr.md](algorithm/09-json-qr.md) |
| Stage 10 – extra audit checks (beyond AV) | [algorithm/10-extended-checks.md](algorithm/10-extended-checks.md) |
| Code reference 100–299 | [codes/errors-100-299.md](codes/errors-100-299.md) |
| Code reference 500–699 | [codes/errors-500-699.md](codes/errors-500-699.md) |
| Code reference 1100–1699 | [codes/warnings-1100-1699.md](codes/warnings-1100-1699.md) |
| Report files & layout (the summary error file), dashboard | [output/report.md](output/report.md) |
| Browser app (`dsfv serve`) | [output/web.md](output/web.md) |
| Browser app on GitHub Pages (no server) | [output/pages.md](output/pages.md) |
| Design system: logo, colours, type, components | [output/design.md](output/design.md) |
| Translations, glossary DE / EN / VI | [output/i18n.md](output/i18n.md) |
| Speed plan & targets | [project/performance.md](project/performance.md) |
| Tests & parity with AV | [project/testing.md](project/testing.md) |
| Milestones | [project/roadmap.md](project/roadmap.md) |
| Open questions & decisions | [project/open-questions.md](project/open-questions.md) |

## Which stage raises a code?

| Codes | Stage file |
|---|---|
| 100 | algorithm/00-pipeline |
| 101, 110, 111, 121, 124–128, 1101, 1130–1134 | algorithm/01-parse-index-csv |
| 107, 113–120, 123, 1100, 1113–1115, 1119–1122 | algorithm/02-field-validation |
| 105, 108, 109, 112, 122, 129, 529 | algorithm/03-assembly |
| 500–509, 518–523, 1300–1306 | algorithm/04-arithmetic |
| 512–515, 526, 527, 600, 601, 1600–1626 | algorithm/05-processdata |
| 102, 510, 511, 516, 517, 524, 525, 528, 1307 | algorithm/06-tse-signature |
| 199–202, 204–226, 1200–1203 | algorithm/07-certificates-pki |
| 150, 160–162 | algorithm/08-tar |
| 130–134, 203, 1500–1505 | algorithm/09-json-qr |
| 9000–9999 (ours) | algorithm/10-extended-checks |

## Conventions
- **AV** = AmadeusVerify (Gastro-MIS). Codes 100–1699 keep AV's numbers and meaning so results can be compared 1:1.
- **9000–9999** = our own checks (9000–9499 errors, 9500–9899 warnings, 9900–9999 info). Never reuse AV numbers. Before giving a new code a number, check `src/dsfv/data/catalog.yaml`.
- **⚠ VERIFY** marks a detail taken from memory or a secondary source. Confirm it against the official spec (BZSt DSFinV-K, BSI TR-03151 / TR-03153) or a real export before coding it.
- **Owner** codes used in the code tables: POS = POS vendor (Kassenanbieter), OWN = restaurant owner, TSE = TSE vendor, ENV = network/computer, DEV = this tool.
- Source of AV codes: Gastro-MIS knowledge-base articles "Fehlermeldungen" and "Warnungen" (state 28 Dec 2025).
- Source of field definitions: team workbook *DSFinV-K_V_2_3.xlsx* → `dictionary/` (generated; regenerate with `dictionary/tools/build_dictionary.py`).
