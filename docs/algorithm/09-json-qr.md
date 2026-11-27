# A9 — Taxonomie JSON and receipt QR code

## Part 1 — DFKA-Taxonomie JSON (codes 130–134)
Some POS systems deliver closings as DFKA-Taxonomie JSON instead of DSFinV-K CSV. The DSFinV-K document includes an official Taxonomie ↔ DSFinV-K mapping table.

```
read_json(file):
  parse; error → 132(detail)            (130 = generic variant, AV-compatible)
  validate against the DFKA JSON schema of the declared version → 133(detail per violation)   (131 obsolete)
  map to the internal model (03-data-model):
     cash_point_closing.head                  → Closing.head
     cash_statement.business_cases            → businesscases
     cash_statement.payment                   → payment / cash_per_currency
     transactions[].head                      → Transaction
     transactions[].data.amounts_per_vat_id   → transactions_vat
     transactions[].data.lines[]              → Line
         .amounts_per_vat_id                  → lines_vat
         .item.base_amounts_per_vat_id / discounts_per_vat_id / extra_amounts_per_vat_id → itemamounts
     transactions[].security.tse              → TseTx
  field needed by DSFinV-K checks but missing in JSON → 134(field, json path); use default
```
After mapping, stages A3–A7 run unchanged: one rule implementation for both formats. ⚠ VERIFY JSON paths against the Taxonomie version in use (AV's KB writes `amounts_par_vat_id`, probably a typo).

## Part 2 — Receipt QR code (codes 203, 1500–1505, ours 9006)
12 fields separated by ";" (DSFinV-K annex on processType / processData / QR code):
```
V0;<kassen-seriennummer>;<processType>;<processData>;<transaktions-nummer>;<signatur-zaehler>;
<start-zeit>;<log-time>;<sig-alg>;<log-time-format>;<signatur>;<public-key>
```
Example from a vendor's documentation:
`V0;<serial>;Kassenbeleg-V1;Beleg^7.50_0.00_0.00_0.00_0.00^7.50:Bar;11;21;2020-05-22T11:33:01.000Z;2020-05-22T11:33:02.000Z;ecdsa-plain-SHA256;utcTime;<signature>;<public-key>`

```
check_qr(text):
  f = split(text, ";")
  len(f) > 12 → 1504(12); use first 12          len(f) < 12 → 9006 (ours); stop
  processType unknown → 1505
  start-zeit: unreadable, had to be reformatted → 1500; readable but wrong format → 1501
  log-time:   same → 1502 / 1503 (a wrong log-time breaks the signature)
  processData → grammar checks from A5 (16xx)
  serial = SHA-256(public-key)
  ask every PKI provider for the serial: none knows it → 203;
      per provider: unreachable → 1202(provider), cannot assign → 1203(provider)
  verify the signature exactly as in A6 (client_id = field 2, pd = field 4,
      tanr = field 5, sigz = field 6, time = field 8 encoded per field 10)
```
Inputs: pasted text, or a photo of the receipt (QR decoded locally). Use case: the owner scans a few receipts to simulate what an inspector does during a Kassennachschau.

## Sources
- QR / processData example: https://docs.fiskaltrust.eu/docs/poscreators/middleware-doc/germany/single-receipt-creation
