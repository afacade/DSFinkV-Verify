# A2 — Field validation

Codes: 107, 113–120, 123, 1100, 1113, 1114, 1115, 1119, 1120, 1121, 1122

Runs inline while rows are read (same pass as A1).

## Rule source
`schema/dsfinvk-<ver>.yaml`, generated from the official index.xml template (type, MaxLength, Accuracy, date format) and enriched by hand from the spec (mandatory flag, enum, regex, encoding). For **2.3**, `dictionary/dsfinvk-2.3-fields.csv` (from the team workbook) is the seed; cross-check it against the official template because the workbook has a few gaps (dictionary/README.md):
```yaml
file: transactions.csv
columns:
  - { name: BON_ID,     type: alnum,   max_len: <tpl>, required: true }
  - { name: BON_TYP,    type: alnum,   max_len: <tpl>, required: true, enum: BON_TYP }
  - { name: UMS_BRUTTO, type: numeric, scale: <tpl>,   required: true }
  - { name: BON_START,  type: timestamp, required: true }
file: transactions_tse.csv
columns:
  - { name: TSE_TA_SIG,  type: alnum, encoding: base64 }
  - { name: TSE_TA_ENDE, type: tse_timestamp, format: "YYYY-MM-DDThh:mm:ss.fffZ", max_len: 30 }
  - { name: TSE_VORGANGSDATEN, type: alnum, no_outer_spaces: true }
file: cashregister.csv
columns:
  - { name: KASSE_SERIENNR, type: alnum, printable: true, since: "2.3" }
file: tse.csv
columns:
  - { name: TSE_SERIAL,       type: alnum, encoding: hex }
  - { name: TSE_ZERTIFIKAT_I, type: alnum, encoding: base64_cert }
```
`<tpl>` = value copied by a generator from the official template, never typed by hand. "Mandatory" comes from the spec's mandatory-field list (AV's KB calls it Anhang G).

## Order of checks for one value
Stop at the first failing step for that value.

| # | Check | `full` | `lenient` | Recovery |
|---|---|---|---|---|
| 1 | Empty but mandatory (incl. conditional rules below) | 113 | 113 | value = null |
| 2 | Not convertible to type | 123 (dates: 118) | same | null → dependent checks "not evaluable" |
| 3a | More decimals than Accuracy, excess digits all zero | 1113 | 1113 | drop zeros |
| 3b | More decimals than Accuracy, non-zero | 115 | 1115 | truncate |
| 4 | Longer than MaxLength (count **characters**, not bytes) | 114 | 1114 | keep |
| 5 | Not an enum value | 116 | 116 | keep raw |
| 6 | Regex (USTID, LAND, currency …) | 120 | 120 | keep |
| 7a | Base64 expected, value is PEM | 1121 (strip armor, retry) | 1121 | stripped |
| 7b | Base64 expected, invalid | 117 | 117 | null |
| 8 | Hex expected (TSE_SERIAL), value is base64 | 1120 (convert) | 1120 | converted |
| 9a | Timestamp invalid | 118 | 118 | null |
| 9b | TSE timestamp not exactly in the prescribed format | 119 | 1119 | parse leniently |
| 9c | Timestamp without zone/offset (local vs UTC unclear) | 1100 | 1100 | assume configured zone |
| 10 | Not a printable string, or contains "/" or "_" (KASSE_SERIENNR, ≥ 2.3) | 1122 | 1122 | keep |

⚠ VERIFY exactly which codes AV downgrades in its lenient mode (Q11). The table follows the AV KB wording "Bei der kleinen Prüfung …".

## Conditional rules (107, 113)
Declared in the schema as `required_if` / `forbidden_if`:
```yaml
- { file: datapayment.csv,      field: ZAHLWAEH_BETRAG, required_if: "ZAHLWAEH_CODE not in ['', base_currency]" }
- { file: references.csv,       field: REF_BON_ID,      required: true }   # original BON_ID if Transaktion, else another identifier
- { file: references.csv,       field: [REF_DATUM, REF_Z_KASSE_ID, REF_Z_NR], required_if: "REF_TYP == 'Transaktion'",
                                                        forbidden_if: "REF_TYP != 'Transaktion'" }
- { file: references.csv,       field: REF_NAME,        required_if: "REF_TYP == 'ExterneSonstige'" }
- { file: transactions.csv,     field: BON_STORNO,      required: true, enum: ["0", "1"] }
- { file: cashpointclosing.csv, one_of_required: [STNR, USTID] }                  # §14(4) Nr. 2 UStG
- { file: pa.csv,               one_of_required: [AGENTUR_STNR, AGENTUR_USTID] }
```
Rules come from the spec text in dictionary/ ("must only be completed when …", "It is necessary to have an entry …"). A `forbidden_if` violation → 107 (AV's own example is from DSFinV-TW; the mechanism is generic); a missing `required` / `required_if` / `one_of_required` → 113. TSE_VORGANGSDATEN with leading or trailing spaces → 120.

## Timestamps
Accept the ISO 8601 / RFC 3339 forms the spec allows. Normalize to a UTC instant and keep the original text (needed for signature diagnosis in A6). Default zone for zone-less values is Europe/Berlin (configurable). Raise 1100 once per (file, field) with a count, not once per row. BON_START / BON_ENDE are "generally given in local time" per spec, so 1100 there is informative only; the report says so instead of asking for a fix.

## Lengths
Count Unicode characters. "Phở bò" is 6 characters, though more bytes in UTF-8 — matters for Vietnamese item names.

## Performance
Rules compile once into a per-column list of closures; enum lookups use static hash sets; regexes are precompiled. Validation adds little to parse time.
