# A10 — Extended audit checks (beyond AmadeusVerify)

AV checks format, sums and signatures. Tax auditors also look at **completeness and plausibility**. These checks use codes 9000–9999 so they never collide with AV codes. Switching them off (`--no-ext` or per code) is planned, not built.

**Built (dsfv 0.2.2, checked against `dsfv/data/catalog.yaml` on 25 Nov 2026):** 9001, 9002, 9004, 9007, 9009, 9010, 9503, 9505, 9506, 9507, 9510 and the notes 9901, 9905, 9906, 9907. Everything else in these tables is still planned. Before giving a new code a number, check `catalog.yaml`, not only this page.

## Errors (9000–9499)
| Code | Check | Data | Phase |
|---|---|---|---|
| 9001 | Gap in the Z_NR sequence of a register (missing closing) | cashpointclosing | MVP ✅ |
| 9002 | Same Z_NR with a different Z_ERSTELLUNG | cashpointclosing | MVP ✅ |
| 9003 | Receipt signed by the TSE (in TAR) but missing in DSFinV-K | TAR | v1.2 |
| 9004 | The same signature counter (TSE_TA_SIGZ) appears on two receipts of one TSE (identified by TSE_SERIAL). *Changed during the build:* "not increasing with TSE_TANR" gives false alarms because transactions can finish in a different order than they started (open table orders); the order check in signing order needs the TAR and is 9008. | transactions_tse | MVP ✅ |
| 9007 | TSE_PUBLIC_KEY is not the key of the exported certificate (key and certificate of different TSEs) | tse | MVP ✅ |
| 9009 | TSE_PUBLIC_KEY in the export is not a public key; signatures were checked with the key from the certificate (area signatures, owner POS, risk H) | tse | ✅ |
| 9010 | No line items: lines.csv is empty although there are receipts (area completeness, owner POS, risk H) | lines | ✅ |
| 9008 | signatureCounter not strictly increasing in signing order (TAR) | TAR | v1.2 |
| 9005 | Theoretical cash balance goes negative (opening balance + cash in − cash out) | GV_TYP, payments | v1.2 |
| 9006 | QR code has fewer than 12 fields | QR | v1.3 |

## Warnings (9500–9899)
| Code | Check | Phase |
|---|---|---|
| 9501 | BON_NR gaps or duplicates per register | MVP |
| 9502 | TSE transaction-number gaps (counts and ranges) | MVP |
| 9503 | Start after end (TSE_TA_START > TSE_TA_ENDE, BON_START > BON_ENDE) | MVP ✅ |
| 9504 | Receipt time outside its closing's window (after Z_ERSTELLUNG or before the previous closing) | MVP |
| 9505 | BON_ENDE and TSE_TA_ENDE differ by more than 5 min (clock drift); one finding per closing with the count | MVP ✅ |
| 9506 | TSE certificate not valid at signing time (offline: validity of the leaf certificate vs. first / last TSE_TA_ENDE) | MVP ✅ |
| 9507 | Orphan child rows (no parent transaction or line); not reported where a 122 for the same register and Z_NR already explains them | MVP ✅ |
| 9508 | Open TSE transactions in TAR (Start without Finish) | v1.2 |
| 9509 | VAT rate implausible for date and item category (restaurant timeline below) | v1.2 |
| 9510 | Every line of a CSV ends with the column delimiter (extra empty column, ignored); A1, area structure, risk L | ✅ |
| 9511 | Inner archive in the input could not be opened (nested too deep, corrupt, password, too large) and was skipped — A1 discovery, see 01-parse-index-csv.md §1 | built 0.3.0 |

## Info (9900–9999)
| Code | Content |
|---|---|
| 9901 | Per TSE: signature failures explained by one systematic cause (A6 §4) |
| 9902 | Business days without a closing (restaurants have rest days → info only) |
| 9903 | Share of AVBelegstorno / AVBelegabbruch / AVTraining / line voids per closing above a threshold |
| 9904 | Statistical digit-distribution indicator on revenue (v2; wording: "indicator, not proof") |
| 9905 | processData in the export differs from the rebuilt one only in formatting |
| 9906 | Signature algorithm not supported in this version (EC-Schnorr `ecsdsa-plain-*`); signatures of that TSE not checked, with the count |
| 9907 | Online certificate checks (CRL, TSE vendor PKIs) not run in this version — always present until M5 |
| 9908 | DSFinV-K exports found inside archives within the input (e.g. Google Drive download); each checked separately — A1 discovery, see 01-parse-index-csv.md §1 (built 0.3.0) |

## Restaurant VAT timeline (9509)
Needs a user mapping WARENGR / WARENGR_ID → {food, drink, other}; without that mapping the check is off.

| Period (date of service) | Food eaten in (INHAUS = 1) | Food take-away | Drinks |
|---|---|---|---|
| until 30 Jun 2020 | 19 % | 7 % | 19 % |
| 1 Jul – 31 Dec 2020 | 5 % | 5 % | 16 % |
| 2021 – 2023 | 7 % | 7 % | 19 % |
| 2024 – 2025 | 19 % | 7 % | 19 % |
| since 1 Jan 2026 | 7 % | 7 % | 19 % |

Flag lines whose rate (UST_SCHLUESSEL → vat.csv) doesn't fit. Edge cases (New Year's Eve packages, vouchers, set-price menus with drinks) belong to the tax advisor, and the report says so. Keep the table in `schema/vat-timeline.yaml`.

Source for 2026: https://www.ihk.de/kassel-marburg/brancheninformationen/tourismus/reduzierter-mehrwertsteuersatz-6846678
