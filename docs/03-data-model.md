# 03 — Internal data model

Every reader (CSV, JSON) produces this model; every rule runs on it.

## Numbers: fixed-point, never float
```
Dec { units: i128, scale: u8 }        // "12.34" → {1234, 2}
```
- Parse text with the table's DecimalSymbol / DigitGroupingSymbol from index.xml.
- Keep the scale the file had (needed for 115 / 1113 / 1115); normalize only when comparing.
- Sums are exact. Only `STK_BR × MENGE / FAKTOR` needs rounding: compute as an exact fraction, round **half away from zero** to 2 decimals ⚠ VERIFY against AV results.
- `fmt2` (for processData) = exactly 2 decimals, "." separator, "-" for negatives, never "-0.00", no thousands separator.

## Keys
```
ClosingKey = (Z_KASSE_ID, Z_ERSTELLUNG, Z_NR)   // present in all 20 files
TxKey      = ClosingKey + BON_ID
LineKey    = TxKey + POS_ZEILE
```
Key strings are interned (`Sym = u32`) so keys hash and compare cheaply.

## Entities (pseudocode)
```
Closing {
  key, src: RowRef
  head:      { Z_BUCHUNGSTAG, NAME, STRASSE, PLZ, ORT, LAND, STNR, USTID,
               Z_SE_ZAHLUNGEN: Dec, Z_SE_BARZAHLUNGEN: Dec, … }
  location:  Location?                     // exactly one (108 / 129)
  register:  CashRegister?                 // exactly one; KASSE_SERIENNR, KASSE_BASISWAEH_CODE
  terminals: Map<TERMINAL_ID, Terminal>    // slaves.csv → TERMINAL_SERIENNR
  agencies:  Map<AGENTUR_ID, Agency>
  vat:       Map<UST_SCHLUESSEL, VatDef { rate: Dec, desc }>
  tses:      Map<TSE_ID, TseDef>           // serial, algo, time format, PD encoding, pubkey, cert I+II
  z:         { businesscases: [ZBusinessCase], payments: [ZPayment], cash_per_currency: [ZCash] }
  txs:       Vec<Transaction>
  status:    Ok | NotCheckable(reason)
}

Transaction {
  bon_id, bon_nr, bon_typ, bon_name, terminal_id?, storno: bool,
  start, end: Timestamp, ums_brutto: Dec,
  vat:      [VatAmount { ust_id, brutto, netto, ust }]                     // transactions_vat.csv
  payments: [Payment { typ, name, cur?, amount_cur?, amount_base }]        // datapayment.csv
  refs:     [Reference]                                                    // references.csv
  groups:   [String]                                                       // allocation_groups.csv
  tse:      [TseTx { tse_id, tanr, start, end, process_type, sigz, sig_b64, error?, process_data? }]
  lines:    Vec<Line>
  src: RowRef
}

Line {
  pos_zeile, gv_typ, gv_name, inhaus?, p_storno?, agentur_id?, art_nr?, artikeltext,
  warengr_id?, warengr?, menge: Dec, faktor: Dec, einheit?, stk_br: Dec,
  vat:    [VatAmount]                                                      // lines_vat.csv
  prices: [PriceComponent { typ, ust_id, brutto, netto, ust }]             // itemamounts.csv
  sub:    [SubItem]                                                        // subitems.csv
  src: RowRef
}

RowRef { file: FileId(u8), line: u32 }   // for "In File X, Zeile Y"
```

## Findings
```
Finding {
  code:     u16                          // AV code or 9xxx
  severity: Error | Warning | Info       // default from catalog; may be re-graded (e.g. by TSE trust)
  params:   SmallVec<Param>              // positional, same order as AV's {0}, {1}, …
  loc:      { file?, line?, closing?: ClosingKey, bon_id?, pos_zeile?, field?, tse_id? }
  cause:    CauseId?                     // root cause from diagnosis, e.g. "local_time"
  stage:    StageId
}
Param = Str | Dec | Int | Time | Bytes(hex) | List
```
The catalog maps positional params to named placeholders per code, e.g. 114: `{0}=field {1}=max {2}=actual {3}=file {4}=line`.

## Memory budget
≈200 bytes per line item, ≈300 bytes per transaction including children. One year of a busy restaurant (≈50 k receipts, ≈300 k lines) ≈ 100 MB. CSV bytes are memory-mapped, not copied.

## result.json
Language-neutral run output; schema in output/report.md.
