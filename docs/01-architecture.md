# 01 — Architecture

## Data flow

```mermaid
flowchart LR
  A1[DSFinV-K folder / zip] --> R1[DSFinV-K reader]
  A2[Taxonomie JSON] --> R2[JSON reader]
  A3[TSE TAR] --> R3[TAR reader]
  A4[QR text / photo] --> R4[QR reader]
  R1 --> M[(Internal model<br/>Closing → Transaction → Line)]
  R2 --> M
  R3 --> L[(TSE log index)]
  M --> E[Rule engine<br/>stages 2–10]
  L --> E
  R4 --> E
  P[PKI service<br/>chain + CRL + cache] --> E
  S[(Schema registry<br/>per DSFinV-K version)] --> R1
  S --> E
  E --> F[(Findings<br/>code + params + location)]
  F --> J[result.json]
  J --> H[HTML / PDF]
  J --> X[XLSX]
  J --> C[CSV]
  I[(Message catalog<br/>en / vi / de)] --> H
  I --> X
  I --> C
```

## Components
| Component | Responsibility | Codes it owns |
|---|---|---|
| Input detector | Find index.xml, CSVs, archives; pick reader; detect DSFinV-K version | 125 |
| index.xml loader | Per-table CSV settings and column definitions | 126–128, 1130–1134 |
| CSV reader | Streaming state-machine parser, header check | 101, 110/1101, 111, 121, 124 |
| Field validator | Type, length, decimals, enum, regex, base64, timestamps | 107, 113–120, 123, 1100, 1113–1122 |
| Assembler | Build closings ("VerifyObject") from rows by key | 105, 108, 109, 112, 122, 129, 529 |
| Arithmetic rules | VAT, payment and Z-report sums | 500–509, 518–523, 1300–1306 |
| processData | Rebuild and parse "Daten des Vorgangs" | 512–515, 526, 527, 600, 601, 16xx |
| Signature verifier | Rebuild TR-03151 log message, ECDSA verify, diagnose failures | 102, 510, 511, 516, 517, 524, 525, 528, 1307 |
| PKI service | Chain building, CRL, vendor PKIs, disk cache | 199–226, 1200–1203 |
| TAR reader | TSE export parsing, log verification, diff | 150, 160–162 |
| JSON / QR readers | Taxonomie mapping, QR parsing | 130–134, 203, 1500–1505 |
| Extended rules | Audit checks beyond AV | 9000+ |
| Report renderer | result.json → HTML / XLSX / CSV / PDF in a chosen language | — |

## Design rules
1. **The engine never produces text.** It emits `Finding{code, params, location}`. Text comes from the catalog at render time, so a report can be re-rendered in another language from result.json without re-checking.
2. **Rules are data.** Column types, lengths, mandatory flags, enums, regexes, VAT-id mapping, PKI providers and messages live in versioned YAML under `schema/`, `catalog/`, `trust/`.
3. **Report and recover.** Never stop at the first error. If a problem can be worked around (e.g. wrong record delimiter), report it *and* continue with the corrected reading so later checks still run.
4. **Suppress cascades.** If a closing can't be built, don't also report hundreds of arithmetic errors for it (algorithm/00-pipeline).
5. **Do expensive work once.** One certificate/CRL check per TSE, one key parse per TSE, CRLs cached on disk.
6. **Deterministic output.** Findings sorted by (closing, file, line, code) so two runs, or our tool and AV, can be diffed.

## Repository layout (proposal)
```
dsfv/
  crates/            Rust workspace (see 02-tech-stack)
    core/            model, Dec fixed-point, Finding, Location
    schema/          loads schema/*.yaml, version detection
    read-dsfinvk/    index.xml + CSV
    read-json/       DFKA Taxonomie
    read-tar/        TSE TAR
    read-qr/         QR string + image decode
    rules/           one module per stage (02 … 10)
    tse/             log-message builder, ECDSA
    pki/             chain, CRL, providers, cache
    report/          html, xlsx, csv, json renderers
    cli/             `dsfv` binary
    app/             desktop GUI (Tauri)
  schema/            dsfinvk-2.0.yaml … dsfinvk-2.4.yaml, enums.yaml, vat-ids.yaml, vat-timeline.yaml
  catalog/           codes.yaml, messages/{en,vi,de}.yaml
  trust/             providers.yaml, roots/*.cer
  testdata/          synthetic/, real-anon/, golden/
  docs/              these files
```
As built (Python, see 02-tech-stack): `src/dsfv/` (package; data files in `src/dsfv/data/`, renderers and
templates in `src/dsfv/report/`), `tests/`, `windows/` (launcher and installer), `scripts/build_release.py`, `docs/`.

## CLI sketch
```
dsfv check <export-path> [--profile full|lenient|quick] [--offline]
           [--lang vi,en] [--format html,xlsx,json,csv] [--out <dir>]
           [--tar <tse-export.tar>] [--threads N] [--dsfinvk-version auto|2.4|…]
dsfv render <result.json> --lang en [--format html,xlsx]   # no re-check
dsfv tar <export.tar>                                      # TAR only
dsfv qr "<qr-text>" | --image <receipt.jpg>
dsfv diff <a.json> <b.json>                                # regression / AV parity
```
Exit codes: 0 = clean, 1 = warnings only, 2 = errors, 3 = could not run.

The GUI is a thin shell over the same engine: drop a folder → progress per stage → summary screen → "Export report (Tiếng Việt / English)".
