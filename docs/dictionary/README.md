# Field dictionary — DSFinV-K 2.3 (từ điển trường dữ liệu)

One file per DSFinV-K CSV, generated from the team workbook **DSFinV-K_V_2_3.xlsx**. Each file lists every field with:
- **Type and length / decimals** — from the workbook (DSFinV-K 2.3).
- **Spec (EN)** and **Special features** — the official English spec text.
- **Vietnamese explanations and decisions** — the team's columns, kept verbatim with their original headings (Note – A Đức, Chú Ý, Hiển thị cụ thể / CHỐT / Kết quả, CukCuk, Dự Án, Ngọc ghi nhận …).
- **⚠ Check** — a gap in the workbook, or a team note that contradicts the spec, with the verifier code it would trigger.

Read only the file for the CSV you're working on.

## Files
| CSV | Spec table | Module | Fields | Dictionary file |
|---|---|---|---|---|
| cashpointclosing.csv | Stamm_Abschluss | Master data | 16 (incl. the 3 key fields) | [cashpointclosing.md](cashpointclosing.md) |
| location.csv | Stamm_Orte | Master data | 6 | [location.md](location.md) |
| cashregister.csv | Stamm_Kassen | Master data | 7 | [cashregister.md](cashregister.md) |
| slaves.csv | Stamm_Terminals | Master data | 6 | [slaves.md](slaves.md) |
| pa.csv | Stamm_Agenturen | Master data | 8 | [pa.md](pa.md) |
| vat.csv | Stamm_USt | Master data | 3 | [vat.md](vat.md) |
| tse.csv | Stamm_TSE | Master data | 11 | [tse.md](tse.md) |
| businesscases.csv | Z_GV_Typ | Closing (Z) | 7 | [businesscases.md](businesscases.md) |
| payment.csv | Z_Zahlart | Closing (Z) | 3 | [payment.md](payment.md) |
| cash_per_currency.csv | Z_Waehrungen | Closing (Z) | 2 | [cash_per_currency.md](cash_per_currency.md) |
| transactions.csv | Bonkopf | Single records | 19 | [transactions.md](transactions.md) |
| transactions_vat.csv | Bonkopf_USt | Single records | 4 | [transactions_vat.md](transactions_vat.md) |
| allocation_groups.csv | Bonkopf_AbrKreis | Single records | 1 | [allocation_groups.md](allocation_groups.md) |
| datapayment.csv | Bonkopf_Zahlarten | Single records | 4 | [datapayment.md](datapayment.md) |
| references.csv | Bon_Referenzen | Single records | 6 | [references.md](references.md) |
| transactions_tse.csv | TSE_Transaktionen | Single records | 9 | [transactions_tse.md](transactions_tse.md) |
| lines.csv | Bonpos | Single records | 16 | [lines.md](lines.md) |
| lines_vat.csv | Bonpos_USt | Single records | 4 | [lines_vat.md](lines_vat.md) |
| itemamounts.csv | Bonpos_Preisfindung | Single records | 5 | [itemamounts.md](itemamounts.md) |
| subitems.csv | Bonpos_Zusatzinfo | Single records | 12 | [subitems.md](subitems.md) |

Machine-readable: `dsfinvk-2.3-fields.csv` (file, field, type, max_length, decimals, description_en, special_features, meaning_vi, workbook_issue; UTF-8 with BOM for Excel). Not in the repository yet: it was not among the project docs. Regenerate it with the script below.

## How the verifier uses it
| Use | Where |
|---|---|
| Seed for `schema/dsfinvk-2.3.yaml` (type, max length, decimals → codes 114, 115, 123, 1113–1115) | algorithm/02-field-validation |
| Conditional rules taken from the spec text (e.g. REF_* only when REF_TYP = Transaktion) | algorithm/02-field-validation |
| `catalog/fields/vi.yaml` / `en.yaml`: when a finding names a field, the report explains the field in the reader's language ("BON_STORNO = đánh dấu hủy hóa đơn") | output/i18n |
| Mutation tests for the conflicts below | project/testing |

The key columns Z_KASSE_ID, Z_ERSTELLUNG, Z_NR (all files), BON_ID and POS_ZEILE are in every relevant CSV but are only described once (cashpointclosing.md) or not at all in the workbook.

## Read first: team notes that conflict with the spec
If the export is built the way these notes describe, the verifier will report errors.
| File · field | What the note / decision says | What the spec requires | Verifier result |
|---|---|---|---|
| cashpointclosing · Z_KASSE_ID | leave empty for now | key field of all 20 files | 112 on every row → 105, nothing checked |
| transactions_tse · TSE_TA_START / TSE_TA_ENDE | closing's FromDate / ToDate | TSE's own log time, `YYYY-MM-DDThh:mm:ss.fffZ` | TSE_TA_ENDE is signed → 517 on every receipt |
| transactions_tse · TSE_ID | closing number (Z000023 → 23) | reference to a tse.csv row | 524 on every receipt |
| transactions · UMS_BRUTTO | one note: revenue before tax | gross, including VAT | 504 / 505 |
| transactions · BON_STORNO | not set in CukCuk yet | "0" or "1" in every row | 113 |
| lines · FAKTOR | one note: selling price | reference quantity of the price | 507 |
| cashpointclosing · Z_START_ID / Z_ENDE_ID | CukCuk: first / last closing number | BON_ID of first / last process in this closing | (ours) plausibility |
| datapayment · ZAHLWAEH_CODE | example "VNĐ" | ISO 4217 "VND" | 120 / 1607 |

Already decided correctly in the workbook (good test cases): Z_ERSTELLUNG without "SA / CH" (Vietnamese AM / PM) → otherwise 118 / 122; LAND / LOC_LAND = "DEU" not "Germany" → otherwise 114; KEINE_UST_ZUORDNUNG / "not determinable" instead of defaulting unknown VAT to 0 %.

## Gaps in the workbook (fill from the official spec / index.xml)
- datapayment: BASISWAEH_BETRAG row missing; the ZAHLWAEH_BETRAG description is the base-currency one.
- transactions · UMS_BRUTTO typed as string without decimals.
- cashpointclosing · Z_SE_ZAHLUNGEN / Z_SE_BARZAHLUNGEN, vat · UST_SCHLUESSEL / UST_SATZ: no decimals given.
- tse · TSE_SIG_ALGO: enumeration cut after SHA256; TSE_ZERTIFIKAT_III–V: no type.
- lines · POS_TERMINAL_ID: present here; one vendor doc says removed in 2.3.
- subitems: two names contain a stray space ("ZI_ BASISPREIS_NETTO").
- Screenshots in the sheets cashpointclosing, cashregister, location, businesscases, slaves and vat are not carried over; the sheet "Copy of location.csv" (types only) is skipped.

## Regenerating
The .md files and the CSV are generated; edit the workbook, then run:
```
python3 docs/dictionary/tools/build_dictionary.py DSFinV-K_V_2_3.xlsx docs/dictionary/
```
Known gaps and conflicts are listed in the script (`FLAGS`, `CONFLICT`); update them there when the team fixes a note.
