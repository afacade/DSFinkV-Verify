# Testing & parity with AmadeusVerify

## 1. Synthetic export generator (core of the test strategy)
A generator that writes a **valid** DSFinV-K export, including real signatures:
- creates a software "TSE": its own test PKI (root → sub-CA → TSE cert) on brainpoolP384r1 and P-256;
- generates closings, receipts, lines, VAT and payments with consistent sums;
- builds processData and log messages exactly as in A5/A6 and signs them;
- optionally writes a matching TSE TAR.

Parameters: number of registers, days, receipts/day, terminals, foreign currencies, Storno share, DSFinV-K version, index.xml settings.

## 2. Mutation tests: one per code
Each mutator breaks a valid export in exactly one way and asserts **exactly** the expected code(s) (and no others, apart from documented cascades):
| Mutator | Expected |
|---|---|
| swap record delimiter to "\r" | 101 (+ data still checked) |
| duplicate a BON_ID | 109 |
| change Z_ERSTELLUNG in lines.csv only | 122 with "did you mean" |
| delete cashregister row | 129, nothing from A4–A6 for that closing |
| +0.01 on one BON_BRUTTO | 504 (and 509 / 518 as documented) |
| shift TSE_TA_ENDE by +1 h | 517 with cause local_time |
| lowercase KASSE_SERIENNR | 517 with cause client_id_case |
| truncate TAR by 512 bytes | 162 |
| … one row per code in codes/*.md | |

Coverage rule: every code in codes/*.md has ≥ 1 mutation test that triggers it and is absent from the clean baseline.

### Mutations taken from the team workbook (dictionary/)
These reproduce real export mistakes the team has already discussed; they must be caught with a clear vi explanation.
| Mutation | Expected |
|---|---|
| Z_KASSE_ID empty in all files | 112 per row, 105, nothing else; summary explains "Z_KASSE_ID is required" |
| Z_ERSTELLUNG with "SA" / "CH" (Vietnamese AM / PM) | 118 (and 122 if files differ) |
| LAND / LOC_LAND = "Germany" | 114 (max 3) + 120 (ISO 3166) |
| Amounts with "," thousands separator vs index.xml DecimalSymbol "." | 123 |
| TSE_TA_START / TSE_TA_ENDE = closing's from / to date | 517 on every receipt; diagnosis finds no time variant → TAR diff recommended |
| TSE_ID = closing number not in tse.csv | 524 |
| UMS_BRUTTO exported as net | 504, 505 |
| BON_STORNO empty | 113 |
| FAKTOR = price instead of reference quantity | 507 |
| ZAHLWAEH_CODE = "VNĐ" | 120 / 1607 |
| Item without VAT set exported as 0 % (id 5/6) instead of "not determinable" | no AV code — candidate extended check (open question Q18) |

## 3. Unit & property tests
- CSV state machine: round-trip random fields (quotes, delimiters, newlines, Vietnamese text) through writer → parser.
- `Dec`: parse / format / round against a reference big-decimal library.
- processData grammar: generated valid / invalid strings.
- DER encoder: compare with a reference ASN.1 library.

## 4. Real exports (anonymized)
- Collect exports from the POS systems the target restaurants use (Q1), ideally with TAR and AV output.
- Anonymize names, addresses, tax ids, item texts; **keep** all keys, amounts, TSE data (anonymizing would break signatures).
- Store expected result.json as golden files; review diffs on every rule change.
- Never commit un-anonymized exports or their reports to the repository (`.gitignore` excludes the usual names).

## 5. Parity with AV
```
for each real export:
    run AV → export / transcribe its findings → normalize to (code, closing, bon_id)
    run dsfv → result.json
    dsfv diff av.json dsfv.json → per code: both / only AV / only dsfv
```
Every difference gets a label: our bug, AV bug, or intended difference (documented in the stage doc). Target for MVP: no unexplained differences on the parity set.

## 6. Translation tests
- Every code has en + vi title / message / explain / action.
- Same placeholders in every language.
- Render all codes in all languages to HTML and PDF; visually check Vietnamese diacritics.
- Dashboard labels (`ui.yaml` → `dash:`) have the same keys in en and vi (`tests/test_dashboard.py`).

## 7. Performance tests
See project/performance.md (regression gate on the 10× dataset).
