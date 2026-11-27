# 04 — DSFinV-K export format (what we read)

## The 20 CSV files + index.xml
Every file carries the closing key **Z_KASSE_ID, Z_ERSTELLUNG, Z_NR**.

| Module | File | Spec table | Extra key | Main use in checks |
|---|---|---|---|---|
| Stamm (master) | cashpointclosing.csv | Stamm_Abschluss | — | Z_SE_ZAHLUNGEN, Z_SE_BARZAHLUNGEN (502/503), company data |
| | location.csv | Stamm_Orte | — | exactly one per closing (108/129) |
| | cashregister.csv | Stamm_Kassen | — | KASSE_SERIENNR = ClientId; KASSE_BASISWAEH_CODE |
| | slaves.csv | Stamm_Terminals | TERMINAL_ID | TERMINAL_SERIENNR = ClientId for terminal receipts (511) |
| | pa.csv | Stamm_Agenturen | AGENTUR_ID | agency business |
| | vat.csv | Stamm_USt | UST_SCHLUESSEL | rate per id (500, 527) |
| | tse.csv | Stamm_TSE | TSE_ID | serial, algorithm, time format, PD encoding, public key, certificate I+II |
| Kassenabschluss (Z) | businesscases.csv | Z_GV_Typ | GV_TYP, GV_NAME, AGENTUR_ID, UST_SCHLUESSEL | Z_UMS_BRUTTO / NETTO / UST (501, 503, 518) |
| | payment.csv | Z_Zahlart | ZAHLART_TYP, ZAHLART_NAME | Z_ZAHLART_BETRAG (502, 519, 520) |
| | cash_per_currency.csv | Z_Waehrungen | ZAHLART_WAEH | ZAHLART_BETRAG_WAEH (521–523) |
| Einzelaufzeichnung (single records) | transactions.csv | Bonkopf | BON_ID | BON_TYP, BON_STORNO, TERMINAL_ID, UMS_BRUTTO, BON_START / BON_ENDE |
| | transactions_vat.csv | Bonkopf_USt | BON_ID, UST_SCHLUESSEL | BON_BRUTTO / NETTO / UST (501, 504, 509, processData) |
| | allocation_groups.csv | Bonkopf_AbrKreis | BON_ID, ABRECHNUNGSKREIS | info only |
| | datapayment.csv | Bonkopf_Zahlarten | BON_ID, ZAHLART_TYP, ZAHLART_NAME, ZAHLWAEH_CODE | ZAHLWAEH_BETRAG, BASISWAEH_BETRAG (505, 519–523, processData) |
| | references.csv | Bon_Referenzen | BON_ID, POS_ZEILE?, REF_* | Storno reference (529) |
| | transactions_tse.csv | TSE_Transaktionen | BON_ID, TSE_ID, TSE_TANR | signature inputs (algorithm/06) |
| | lines.csv | Bonpos | BON_ID, POS_ZEILE | MENGE, FAKTOR, STK_BR, INHAUS, GV_TYP (507) |
| | lines_vat.csv | Bonpos_USt | BON_ID, POS_ZEILE, UST_SCHLUESSEL | POS_BRUTTO / NETTO / UST (507–509) |
| | itemamounts.csv | Bonpos_Preisfindung | BON_ID, POS_ZEILE, TYP, UST_SCHLUESSEL | PF_BRUTTO (506) |
| | subitems.csv | Bonpos_Zusatzinfo | BON_ID, POS_ZEILE, ZI_* | info, VAT ids (500) |

Plus `index.xml` and `gdpdu-01-09-2004.dtd`. Exports may be flat, split into one sub-folder per closing, or packed as .zip / .tar; the detector handles all.

**Every field of DSFinV-K 2.3** (type, length, decimals, spec text, Vietnamese explanation) is in [dictionary/](dictionary/README.md); its CSV seeds `schema/dsfinvk-2.3.yaml`. For other versions, generate the schema from the official `index.xml` templates rather than typing it.

### transactions_tse.csv (signature inputs)
TSE_ID, TSE_TANR (transaction number), TSE_TA_START, TSE_TA_ENDE (TSE log times, format `YYYY-MM-DDThh:mm:ss.fffZ`), TSE_TA_VORGANGSART (processType), TSE_TA_SIGZ (signature counter), TSE_TA_SIG (signature, base64, max 512), TSE_TA_FEHLER (TSE error text, max 200), and the optional processData field — named **TSE_TA_VORGANGSDATEN** in 2.0 and **TSE_VORGANGSDATEN** from 2.3 on (2.1 / 2.2 ⚠ VERIFY); no leading or trailing spaces allowed. Accept both names.

### tse.csv
TSE_ID, TSE_SERIAL (max 68; hash of the key in the certificate per TR-03153 §7.5, octet string in hex), TSE_SIG_ALGO (`ecdsa-plain-SHA224`, `ecdsa-plain-SHA256`, …), TSE_ZEITFORMAT (`unixTime`; `utcTime` = YYMMDDhhmmZ; `utcTimeWithSeconds` = YYMMDDhhmmssZ; `generalizedTime` = YYYYMMDDhhmmssZ; `generalizedTimeWithMilliseconds` = YYYYMMDDhhmmss.fffZ), TSE_PD_ENCODING (`UTF-8` | `ASCII`), TSE_PUBLIC_KEY (base64, max 512), TSE_ZERTIFIKAT_I, TSE_ZERTIFIKAT_II (base64, max 1 000 each) and — if the certificate is longer than 2 000 characters — **TSE_ZERTIFIKAT_III, _IV, _V, …**, which index.xml must then declare.

## index.xml (GDPdU format)
Per `<Table>`: `<URL>` (file), `<Name>`, `<DecimalSymbol>`, `<DigitGroupingSymbol>`, `<Range><From>` (first data row; 2 = header present), `<VariableLength>` with `<ColumnDelimiter>`, `<RecordDelimiter>`, `<TextEncapsulator>`, then `<VariablePrimaryKey>` / `<VariableColumn>` entries with `<Name>` and a type: `<AlphaNumeric/>` (optional `<MaxLength>`), `<Numeric><Accuracy>n</Accuracy></Numeric>`, `<Date><Format>…</Format></Date>`.

Defaults (used for 125 / 127 / 1130–1134) = values of the official DSFinV-K index.xml template. Commonly: `,` column delimiter, `.` decimal symbol, `"` text encapsulator, CRLF record delimiter, UTF-8 ⚠ VERIFY from the template.

## Enumerations (schema/enums.yaml)
| Enum | Values |
|---|---|
| BON_TYP | Beleg, AVTransfer, AVBestellung, AVTraining, AVBelegstorno, AVBelegabbruch, AVSachbezug, AVSonstige, AVRechnung |
| ZAHLART_TYP | Bar, Unbar, ECKarte, Kreditkarte, ElZahlungsdienstleister, Guthabenkarte, Keine (spelling checked against the DSFinV-K 2.4 text: "Guthabenkarte", lower-case k) |
| processType | Kassenbeleg-V1, Bestellung-V1, SonstigerVorgang |
| Vorgangstyp inside Kassenbeleg-V1 processData | as BON_TYP but without AVBelegstorno (Anhang I) |
| TSE_SIG_ALGO | ecdsa-plain-SHA224/256/384/512, ecdsa-plain-SHA3-224/256/384/512, and the same for ecsdsa-plain-* (EC-Schnorr). The MVP verifies ecdsa-plain-*; ecsdsa-plain-* is accepted as a value but its signatures are not checked yet (9906) |
| itemamounts TYP | base_amount **or** Grundpreis, discount **or** Rabatt, extra_amount **or** Zuschlag (both spellings allowed) |
| REF_TYP | ExterneRechnung, ExternerLieferschein, Transaktion, ExterneSonstige |
| BON_STORNO, INHAUS, P_STORNO | "0" or "1" |
| LAND, LOC_LAND, AGENTUR_LAND, KUNDE_LAND | ISO 3166 alpha-3 (e.g. DEU) |
| GV_TYP | full list from the spec (Umsatz, Pfand, PfandRueckzahlung, Rabatt, Aufschlag, TrinkgeldAG, TrinkgeldAN, EinzweckgutscheinKauf, MehrzweckgutscheinKauf, Anfangsbestand, Privateinlage, Privatentnahme, Geldtransit, DifferenzSollIst, …) |
| Currency | ISO 4217 alpha-3 |

## VAT ids (UST_SCHLUESSEL) → processData containers
processData always has **5 tax containers**, in this order: general rate, reduced rate, average rate §24(1) Nr. 3 UStG, average rate §24(1) Nr. 1 UStG, 0 %.

| UST_SCHLUESSEL | Meaning | Container |
|---|---|---|
| 1 | general rate (19 %) | 1 |
| 2 | reduced rate (7 %) | 2 |
| 3 | average rate §24(1) Nr. 3 | 3 |
| 4 | average rate §24(1) Nr. 1 | 4 |
| 5 | 0 %, not taxable | 5 |
| 6 | 0 %, tax-exempt | 5 |
| 7 | VAT not determinable | 5 ⚠ VERIFY |
| 11–17 | historic rates: the rate that applied before a change (e.g. in H2 2020 ids 1 / 2 carried 16 % / 5 % and ids 11 / 12 the earlier 19 % / 7 %; team workbook: "11 = 19 %, 12 = 7 %") | same as last digit ⚠ VERIFY ids 13–17 |
| ≥ 1000 | user-defined | by rate from vat.csv; 527 if no match |
| any other < 1000 | — | 526 |

AV's 526/527 texts confirm the rule: ids < 1000 map by last digit ("Einserstelle"), ids ≥ 1000 by rate.

## Version differences (one schema file per version)
| Version | Differences that matter for checks |
|---|---|
| 2.0–2.2 | processData field TSE_TA_VORGANGSDATEN ⚠ VERIFY 2.1/2.2; POS_TERMINAL_ID in lines.csv |
| 2.3 | POS_TERMINAL_ID removed per one vendor doc, but still listed in the team's 2.3 workbook ⚠ VERIFY; a Storno must reference the original receipt in Bon_Referenzen (529); KASSE_SERIENNR must be a printable string without "/" or "_" (1122); processData field TSE_VORGANGSDATEN |
| 2.4 | BMF letter 12 Jan 2024; processData field TSE_VORGANGSDATEN |
| 3.0 | published 30 Oct 2026, applies to records after 31 Dec 2028; **changes not analysed yet** (open question Q5) |

**Version detection:** fingerprint the header rows (which optional or renamed columns exist) plus index.xml metadata; allow `--dsfinvk-version` override. The report states which version was assumed.

## Sources
- Field TSE_VORGANGSDATEN in 2.4 / TSE_TA_VORGANGSDATEN in 2.0: https://kassensichv.com/downloads/DSFinV-K-Vers-2-4.pdf , https://kassensichv.com/downloads/DSFinV-K-Vers-2-0.pdf
- POS_TERMINAL_ID removed in 2.3: https://docs.fiskaltrust.cloud/docs/poscreators/middleware-doc/germany/dsfinv-k
