# cash_per_currency.csv — Z_Waehrungen

**Module:** Cash register closing  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + ZAHLART_WAEH  
**Used by checks:** 521, 522, 523  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `cash_per_currency.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `ZAHLART_WAEH` | string | max 3 | Currency code, represented in accordance with ISO 4217 (column: ISO country code). | Mã tiền tệ quy định theo chuẩn trong phần thiết lập trên BE. Cụ thể Đức dùng € thì sẽ viết la EUR. |
| `ZAHLART_BETRAG_WAEH` | number | 2 decimals | Total amount of the cash holding in the cash register closing, broken down by currency. | Tổng số tiền tiền mặt khi đóng ca, thống kê theo từng loại tiền tệ |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### ZAHLART_WAEH

`string` · max 3

**Spec (EN):**

> Currency code, represented in accordance with ISO 4217 (column: ISO country code).
> Forms/enumeration: e.g. “EUR”, “CHF”

**Special features:**

> Special features:
> You can find further information here: www.iso.org/iso-4217-currency-codes.html

**Note:**

> Mã tiền tệ quy định theo chuẩn trong phần thiết lập trên BE. Cụ thể Đức dùng € thì sẽ viết la EUR.

**Chú Ý:**

> Chú ý phần thiêst lập Domain theo tưng quốc gia

### ZAHLART_BETRAG_WAEH

`number` · 2 decimals

**Spec (EN):**

> Total amount of the cash holding in the cash register closing, broken down by currency.

**Note:**

> Tổng số tiền tiền mặt khi đóng ca, thống kê theo từng loại tiền tệ

**Chú Ý:**

> nhớ thống kê qua theo từng loại tiền tệ
