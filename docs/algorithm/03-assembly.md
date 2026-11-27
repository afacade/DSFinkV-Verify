# A3 — Assembling closings ("VerifyObject")

Codes: 105, 108, 109, 112, 122, 129, 529 (+ ours 9507)

AV builds one VerifyObject per Kassenabschluss; we build one `Closing` (03-data-model).

## Algorithm (hash joins, O(rows))
```
closings = HashMap<ClosingKey, ClosingBuilder>

# 1. Heads
for r in cashpointclosing:
    if key incomplete → 112(entry, file); skip
    if key already present → 108(file, line); skip (keep first)
    closings[key] = new(r)

# 2. One-per-closing master data
for f in [location, cashregister]:
    for r in f:
        if key incomplete → 112; skip
        c = closings.get(key) or orphan(f, r)
        if c.f already set → 108(file, first line); skip
        c.f = r

# 3. Keyed master data and Z module (duplicate sub-key → 109(field, value, file, line))
slaves            by TERMINAL_ID
pa                by AGENTUR_ID
vat               by UST_SCHLUESSEL
tse               by TSE_ID
businesscases     by (GV_TYP, GV_NAME, AGENTUR_ID, UST_SCHLUESSEL)
payment           by (ZAHLART_TYP, ZAHLART_NAME)
cash_per_currency by ZAHLART_WAEH

# 4. Transactions
for r in transactions: TxKey = key + BON_ID; duplicate → 109(BON_ID …)

# 5. Transaction children (attach to tx, else orphan; duplicate sub-key → 109)
transactions_vat   by UST_SCHLUESSEL
datapayment        by (ZAHLART_TYP, ZAHLART_NAME, ZAHLWAEH_CODE)
allocation_groups  by ABRECHNUNGSKREIS
references         by (POS_ZEILE, REF_TYP, REF_*)
transactions_tse   by (TSE_ID, TSE_TANR)

# 6. Lines and line children
lines        LineKey = TxKey + POS_ZEILE; duplicate → 109(POS_ZEILE …)
lines_vat    by UST_SCHLUESSEL
itemamounts  by (TYP, UST_SCHLUESSEL)
subitems     (no unique sub-key)

# 7. Finalize
if closings is empty → 105
for c in closings:
    if c.location or c.register missing → 129; c.status = NotCheckable
for each distinct orphan closing key → 122(key)            # once per key, with row count
orphan child rows of a known closing → 9507 (counts per file)
```

## Diagnosing 122 (our addition)
AV's KB names the usual cause: Z_ERSTELLUNG differs between files, so rows can't be linked.
```
cands = closings with the same (Z_KASSE_ID, Z_NR)
if exactly one: add parameter "did you mean":
    Z_ERSTELLUNG "2025-03-01T23:59:59" (cashpointclosing.csv)
    vs "2025-03-01T23:59:59+01:00" (lines.csv)
```
With `--relaxed-linking`, rows are linked to that unique candidate so the remaining checks still run (122 is still reported).

## Storno reference (529, DSFinV-K ≥ 2.3)
```
for tx in closing.txs where tx.storno:
    if no ref in tx.refs with POS_ZEILE empty:      # reference to the whole transaction
        emit 529(tx.bon_id)
```
Per AV's note, POS_ZEILE must be empty for this reference. In Taxonomie JSON the reference sits in the transaction head.

## Output
`Vec<Closing>` ordered by (Z_KASSE_ID, Z_NR), each with status Ok or NotCheckable(reason). Later stages run per closing in parallel.
