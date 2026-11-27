# transactions_vat.csv — Bonkopf_USt

**Module:** Single records  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + BON_ID, UST_SCHLUESSEL  
**Used by checks:** 501, 504, 508, 509, 518; processData tax part (A5)  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `transactions_vat.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `UST_SCHLUESSEL` | number | 0 decimals | ID of the VAT rate (cf. section 3.2.6 File: Stamm_USt) | ID của thuế suất GTGT |
| `BON_BRUTTO` | number | 5 decimals | Gross amounts shown on the printed slip, broken down by UST_SCHLUESSEL (ID of | Tổng tiền sau thuế trên hóa đơn |
| `BON_NETTO` | number | 5 decimals | Net amounts shown on the printed slip, broken down by UST_SCHLUESSEL (ID of the | Tổng tiền thanh toán trước thuế trên hóa đơn |
| `BON_UST` | number | 5 decimals | VAT shown on the printed slip, broken down by UST_SCHLUESSEL (ID of the VAT | Thuế hiển thị trên hóa đơn thông qua UST_SCHLUESEL |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### UST_SCHLUESSEL

`number` · 0 decimals

**Spec (EN):**

> ID of the VAT rate (cf. section 3.2.6 File: Stamm_USt)

**Note:**

> ID của thuế suất GTGT

### BON_BRUTTO

`number` · 5 decimals

**Spec (EN):**

> Gross amounts shown on the printed slip, broken down by UST_SCHLUESSEL (ID of
> the VAT rate).

**Special features:**

> Here, it is not sufficient to simply represent the total from the relevant positions. Rather,
> the printed amount must be represented (duplicate invoice). The amounts must be represented to two decimal places, although the data field is actually set up for five decimal
> places.

**Note:**

> Tổng tiền sau thuế trên hóa đơn

### BON_NETTO

`number` · 5 decimals

**Spec (EN):**

> Net amounts shown on the printed slip, broken down by UST_SCHLUESSEL (ID of the
> VAT rate)

**Special features:**

> Here, it is not sufficient to simply represent the total from the relevant positions. Rather,
> the printed amount must be represented (duplicate invoice). The amounts must be represented to two decimal places, although the data field is actually set up for five decimal
> places

**Note:**

> Tổng tiền thanh toán trước thuế trên hóa đơn

### BON_UST

`number` · 5 decimals

**Spec (EN):**

> VAT shown on the printed slip, broken down by UST_SCHLUESSEL (ID of the VAT
> rate).

**Special features:**

> VAT shown on the printed slip, broken down by UST_SCHLUESSEL (ID of the VAT
> rate).

**Note:**

> Thuế hiển thị trên hóa đơn thông qua UST_SCHLUESEL
