# Open questions & decisions

Status: **open** unless marked. Each item says what it blocks.

## Decisions for the owner of the project
| Id | Decision | Recommendation | Blocks |
|---|---|---|---|
| D1 | Language / stack | Rust core + Tauri GUI; Python only for the M0 spike (02-tech-stack) — **decided 23 Nov 2026: Python** | M1 |
| D2 | Delivery: desktop app vs hosted web service | Desktop / local first — restaurant data never leaves the machine; a web service would need GDPR data-processing agreements and handling of tax-secrecy data | M5 |
| D3 | Product name & texts | Own name without "Amadeus"; keep AV code numbers for compatibility; write our own message texts rather than copying AV's KB | M4 |
| D4 | Report languages | vi + en by default, de optional (useful for tax advisors and inspectors) | M4 |
| D5 | MVP report formats | HTML + XLSX + JSON + CSV; PDF in v1.3 | M4 |

## Data we need
| Id | Question | Blocks |
|---|---|---|
| Q1 | Real DSFinV-K exports (anonymized as in testing.md), ideally with the TSE TAR and AV's result for the same data. Which POS systems and TSE vendors do the target restaurants use? | M0 |
| Q2 | Can we run AV ourselves, to get baseline findings and timings? | M2 parity |

## Spec gaps to close
| Id | Question | Where |
|---|---|---|
| Q3 | Exact log-message encoding: version 2 vs 3, context tags, signatureAlgorithm parameters, time encodings | A6 §3 |
| Q4 | Which bytes are hashed for the TSE serial (raw point vs SubjectPublicKeyInfo)? DSFinV-K 2.3 says "hash of the key contained in the certificate, TR-03153 §7.5, hex" — exact bytes still to confirm | A6 §1 |
| Q5 | What changed in DSFinV-K 3.0 (published 30 Oct 2026)? Get the spec from BZSt, diff against 2.4, plan schema 3.0 | 04, M8 |
| Q6 | TSE vendors on the BSI certified list: their roots, CRL / LDAP / REST endpoints | A7 |
| Q12 | Default index.xml values per version, from the official templates | A1 |
| Q13 | Historic VAT ids 11–17 and §24 rates for the container mapping | A5 |

## Ambiguities in AV's documentation (resolve with real AV output)
| Id | Question | Where |
|---|---|---|
| Q7 | Rounding tolerances behind 1300–1304 | A4 |
| Q8 | 505: AV text mentions transactions_vat for payments — surely datapayment? 502 / 503: compared against payment.csv or summed receipts? | A4 |
| Q9 | 1603 / 1604 say "," is the payment decimal separator, the spec example uses "."; "genau drei ^ / ;" (1600, 1611) and "drei / fünf _" (1621, 1623): separators or parts? | A5 |
| Q10 | Line numbers in messages: physical line or record index? Header counted? | A1 |
| Q11 | Exactly which codes AV downgrades in its lenient mode ("kleine Prüfung") | A2 |
| Q14 | Undocumented 103, 104, 106; any codes added after 28 Dec 2025? | codes |
| Q15 | Does AV check 501 on lines_vat and itemamounts, or only receipts and CashStatement? | A4 |

## From the team workbook DSFinV-K_V_2_3.xlsx (dictionary/)
| Id | Question | Where |
|---|---|---|
| Q16 | Workbook gaps to fill from the official 2.3 index.xml: BASISWAEH_BETRAG row (datapayment), UMS_BRUTTO type / decimals, decimals of Z_SE_* and UST_SATZ, full TSE_SIG_ALGO list, whether POS_TERMINAL_ID is still in 2.3 | dictionary/README |
| Q17 | Team decisions that contradict the spec (Z_KASSE_ID empty, TSE_TA_START/ENDE = closing dates, TSE_ID = closing number, …) — confirm with Anh Đức / the POS team before they ship; the verifier will flag them | dictionary/README "Read first" |
| Q18 | Add an extended check for items exported at 0 % because no VAT rate was set (team note on KEINE_UST_ZUORDNUNG)? | A10 |

## From real exports (25 Nov 2026)
| Id | Question | Where |
|---|---|---|
| Q19 | CUKCUK exports 2022–2023 (Bless Bite) contain no TSE data at all (528 on every receipt). Was there no TSE, or does the export leave tse.csv / transactions_tse.csv empty? Ask the POS team. | A6 |

## Resolved by the workbook
- processData column is **TSE_VORGANGSDATEN** in 2.3 (was ⚠ for 2.1–2.3; 2.1 / 2.2 still open).
- TSE_ZEITFORMAT values and their string formats; TSE_TA_START / ENDE format `YYYY-MM-DDThh:mm:ss.fffZ`.
- itemamounts TYP accepts English and German values (base_amount / Grundpreis, discount / Rabatt, extra_amount / Zuschlag).
- Certificate can continue in TSE_ZERTIFIKAT_III, IV, V … (declared in index.xml).
- References: REF_DATUM / REF_Z_KASSE_ID / REF_Z_NR only for REF_TYP = Transaktion; REF_BON_ID always.
