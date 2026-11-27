# A5 — processData ("Daten des Vorgangs")

Codes: 512, 513, 514, 515, 526, 527, 600, 601, 1600–1607, 1610–1616, (1620–1626 DSFinV-TW, reserved)

The TSE signs the processData string. To verify a signature we need the **exact bytes** that were signed: either given in the export (TSE_VORGANGSDATEN, optional) or rebuilt from the transaction.

## 1. processType (601)
`TSE_TA_VORGANGSART ∈ {Kassenbeleg-V1, Bestellung-V1, SonstigerVorgang}` (+ DSFinV-TW types later), else 601(value).

## 2. Kassenbeleg-V1
### Grammar
```
pd        = typ "^" steuer "^" zahlungen
typ       = Beleg | AVTransfer | AVBestellung | AVTraining | AVBelegstorno
          | AVBelegabbruch | AVSachbezug | AVSonstige | AVRechnung
steuer    = betrag 4*( "_" betrag )                 ; exactly 5 containers
zahlungen = [ zahlung *( "_" zahlung ) ]
zahlung   = betrag ":" ( "Bar" | "Unbar" ) [ ":" iso4217 ]
betrag    = [ "-" ] 1*DIGIT "." 2DIGIT
```
Example from a vendor's documentation: `Beleg^7.50_0.00_0.00_0.00_0.00^7.50:Bar`.

### Parsing a given processData → warnings
| Problem | Code |
|---|---|
| not 3 parts separated by "^" | 1600 |
| unknown typ | 1601 |
| tax part not 5 amounts with 2 decimals and "." | 1602 |
| payment list malformed | 1603 |
| one payment entry malformed | 1604 |
| payment type not Bar / Unbar | 1605 |
| payment entry not 2 or 3 parts | 1606 |
| currency not ISO 4217 | 1607 |
| processData unusable for its processType | 600 (error) |

AV's texts for 1603/1604 say "," is the payment decimal separator; the spec example uses "." — we follow the spec (Q9).

### Rebuild from the export
```
rebuild_kassenbeleg(T, closing):
  c = [0; 5]
  for v in T.vat:                                   # transactions_vat.csv
      i = container(v.ust_id, closing.vat)          # may emit 526 / 527
      c[i] += v.BON_BRUTTO
  steuer = join("_", map(fmt2, c))

  groups = map                                      # key = (Bar | Unbar, currency or none)
  for p in T.payments:                              # datapayment.csv
      kind = (p.ZAHLART_TYP == "Bar") ? "Bar" : "Unbar"
      cur  = (p.ZAHLWAEH_CODE not in ["", base]) ? p.ZAHLWAEH_CODE : none
      amt  = cur ? p.ZAHLWAEH_BETRAG : p.BASISWAEH_BETRAG
      if cur and amt is null → 513("foreign currency without amount"); return failure
      groups[(kind, cur)] += amt
  drop groups whose sum is 0.00
  order: Bar base currency, Bar foreign A–Z, Unbar base currency, Unbar foreign A–Z
  zahl = join("_", [fmt2(a) + ":" + kind + (cur ? ":" + cur : "") for ((kind, cur), a) in ordered groups])
  return T.BON_TYP + "^" + steuer + "^" + zahl
```
**Canonical order (decided during the build, from DSFinV-K Anhang I):** payments are summed per
(Bar / Unbar, currency), zero sums are left out, the base currency carries no currency code, and the order is
Bar (base), Bar foreign by currency code, Unbar (base), Unbar foreign by currency code — not the file order
of datapayment.csv. A POS that signs another order is reported as 9905 (same content, other format) when the
exported processData shows it, and the signature diagnosis finds it as cause `pd_variant`.

### Container mapping (526, 527)
```
container(id, vat):
  if id < 1000:
      match id % 10 { 1→0, 2→1, 3→2, 4→3, 5|6|7→4, _ → emit 526(id) }
  else:
      rate = vat[id].UST_SATZ
      RATE_TABLE[rate] → container, else emit 527(rate)
```
`RATE_TABLE` (schema/vat-ids.yaml) lists current and historic rates per container (19 / 16 → 0, 7 / 5 → 1, §24 rates → 2 / 3, 0 → 4) ⚠ VERIFY historic list (Q13).

### Rebuild variants (tried only after a signature failure, see A6)
| Id | Variant | Built |
|---|---|---|
| PV1 | payments in datapayment.csv file order (`file_order`) | ✅ |
| PV2 | payments not aggregated, one entry per datapayment row (`no_aggregation`) | ✅ |
| PV3 | zero-amount payments kept (`keep_zero`) | ✅ |
| PV4 | empty payment part for AVBelegabbruch and zero receipts | planned |
| PV5 | sign conventions for Storno receipts | planned |
The variant that verifies is remembered per TSE and tried first for later transactions ("learned variant").

## 3. Bestellung-V1
### Grammar
```
pd    = line *( CR line )                        ; CR = "\r"
line  = menge ";" name ";" preis
menge = [ "-" ] 1*DIGIT [ "." 1*DIGIT ]           ; minimal decimals, "." separator
name  = DQUOTE *( non-quote-char / DQUOTE DQUOTE ) DQUOTE
preis = [ "-" ] 1*DIGIT "." 2DIGIT               ; price per unit
```
| Problem | Code |
|---|---|
| no data | 1610 |
| line not 3 fields (AV: "nicht genau drei ;" — probably three parts, Q9) | 1611 |
| quantity syntax | 1612 |
| name not in quotes | 1613 |
| odd number of quotes | 1614 |
| inner quote not doubled | 1615 |
| price syntax | 1616 |

Rebuild (best effort): one line per Bonpos of the AVBestellung transaction: `fmtQty(MENGE) ";" quote(ARTIKELTEXT) ";" fmt2(STK_BR)`. Orders and DSFinV-K receipts are often not 1:1, so a given processData or the TAR is preferred.

## 4. SonstigerVorgang (512)
Cannot be rebuilt. No processData given → 512, no signature check.

## 5. Decision table
| Given PD | Rebuild | Result |
|---|---|---|
| yes | ok | compare: semantically different → 515(given, rebuilt). Verify with given first, then rebuilt |
| yes | failed | verify with given; keep 513(reason) as context |
| no | ok | verify with rebuilt (+ variants on failure) |
| no | failed | 514; no signature check |

"Semantically equal" = same typ, same 5 amounts, same multiset of payments. Byte-different but semantically equal → ours 9905 (info: formatting differs).

## 6. DSFinV-TW "Ein/Ausschalten" (1620–1626) — reserved
Per AV: 3 parts by "^"; system data split by "_"; general data split by "_" (part 1 a number, parts 2 and 4 dates); meter data by regex. Implement only if taxi exports ever come into scope.
