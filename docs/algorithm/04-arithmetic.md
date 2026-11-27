# A4 — Tax & payment arithmetic

Codes: 500–509, 518–523, 1300–1306

All amounts are `Dec` (fixed-point). `Beleg(T)` ⇔ `T.BON_TYP == "Beleg"`. `base` = KASSE_BASISWAEH_CODE (usually EUR).

## Tolerances (config; calibrate against AV — Q7)
| Name | Default | Used by |
|---|---|---|
| `tol_line` | 0.01 | 506 → 1302, 507 → 1303 |
| `tol_tx` | 0.01 | 509 → 1304 |
| `tol_closing` | 0.05 | 503 → 1301, 518 → 1300 |

Rule: `diff == 0` → OK; `0 < |diff| ≤ tol` → warning; otherwise error. Every warning carries the difference ("Der Unterschied beträgt nur {x}").

## Per transaction (one pass over the transaction and its children)
| Code | Applies to | Check |
|---|---|---|
| 500 | all tx + Z module | every UST_SCHLUESSEL used in transactions_vat, lines_vat, itemamounts, subitems, businesscases exists in the closing's vat.csv |
| 501 | all rows with a brutto / netto / ust triple | `BRUTTO == NETTO + UST` exactly (transactions_vat; businesscases = "CashStatement"); lines_vat and itemamounts too ⚠ VERIFY whether AV checks them (Q15) |
| 504 | Beleg | `Σ transactions_vat.BON_BRUTTO == UMS_BRUTTO` |
| 505 | Beleg | `Σ datapayment.BASISWAEH_BETRAG == UMS_BRUTTO` (AV text names transactions_vat; we assume datapayment — Q8) |
| 506 / 1302 | Beleg, lines with itemamounts rows | `Σ itemamounts.PF_BRUTTO (TYP ∈ base_amount/Grundpreis, discount/Rabatt, extra_amount/Zuschlag) == STK_BR`; discounts carry a minus sign |
| 507 / 1303 | Beleg | `Σ lines_vat.POS_BRUTTO == round2(STK_BR × MENGE / FAKTOR)`; FAKTOR = 0 → 1306 and use 1 |
| 508 | Beleg | `ids(lines_vat) ⊆ ids(transactions_vat)`, else list the missing ids |
| 509 / 1304 | Beleg | per id: `Σ lines_vat.POS_BRUTTO == transactions_vat.BON_BRUTTO` |
| 1305 | all | datapayment row in a foreign currency with ZAHLART_TYP ≠ Bar |

## Per closing (accumulated during the transaction pass)
```
for each Beleg tx, each datapayment row p:
    if p.ZAHLART_TYP == "Bar":
        acc.pay_bar += p.BASISWAEH_BETRAG
        if p.cur is foreign: acc.cash_cur[p.cur] += p.ZAHLWAEH_BETRAG
        else:                acc.cash_base       += p.BASISWAEH_BETRAG
    else:
        acc.pay_nonbar += p.BASISWAEH_BETRAG
for each Beleg tx, each transactions_vat row v:
    acc.vat_by_id[v.ust_id] += v.BON_BRUTTO
```
| Code | Check |
|---|---|
| 502 | `Σ payment.Z_ZAHLART_BETRAG (ZAHLART_TYP = Bar) == Z_SE_BARZAHLUNGEN` |
| 503 / 1301 | `Σ businesscases.Z_UMS_BRUTTO == Z_SE_ZAHLUNGEN` |
| 518 / 1300 | per id: `Σ businesscases.Z_UMS_BRUTTO == acc.vat_by_id[id]` |
| 519 | `Σ payment (Bar) == acc.pay_bar` |
| 520 | `Σ payment (not Bar) == acc.pay_nonbar` |
| 521 | every currency in `acc.cash_cur` exists in cash_per_currency |
| 522 | per foreign currency: `cash_per_currency.ZAHLART_BETRAG_WAEH == acc.cash_cur[cur]` |
| 523 | `cash_per_currency[base] == acc.cash_base` |

⚠ VERIFY on real data what AV's 502/503 compare against (payment.csv vs. summed transactions); the KB wording is ambiguous (Q8).

## Rounding (507)
`exact = STK_BR × MENGE / FAKTOR` as a rational number; `expected = round_half_away_from_zero(exact, 2)`. Compare `Σ POS_BRUTTO` with `expected` and keep `exact` in the finding so the report can show "12.345 → 12.35".

## Complexity
One pass per closing, no re-scans per check. Closings run in parallel.
