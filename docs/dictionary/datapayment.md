# datapayment.csv — Bonkopf_Zahlarten

**Module:** Single records  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + BON_ID, ZAHLART_TYP, ZAHLART_NAME, ZAHLWAEH_CODE  
**Used by checks:** 505, 519–523, 1305; processData payment part (A5)  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `datapayment.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `ZAHLART_TYP` | string | max 25 | See remarks in Annex D | Hình thức thanh toán trên hóa đơn |
| `ZAHLART_NAME` | string | max 60 | See remarks in Annex D | Tên của hình thức thức thanh toán trên hóa đơn |
| `ZAHLWAEH_CODE` ⚠ | string | max 3 | Currency of the payment type used, if the currency used is not the same as the base | Loại tiền thanh toán trên hóa đơn |
| `ZAHLWAEH_BETRAG` ⚠ | number | 2 decimals | Amount in the base currency. | Số tiền quy đổi của tiền ngoại tệ được thanh toán trên hóa đơn |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### ZAHLART_TYP

`string` · max 25

**Spec (EN):**

> See remarks in Annex D

**Note:**

> Hình thức thanh toán trên hóa đơn
> Gồm có:
> - Bar (tiền mặt )
> - Unbar (Khác tiền mặt)

**ANh Đức:**

> chỗ này theo anh nên chi tiết  hơn chỉ CASH với Non CASH anh thấy chưa ổn.

### ZAHLART_NAME

`string` · max 60

**Spec (EN):**

> See remarks in Annex D

**Note:**

> Tên của hình thức thức thanh toán trên hóa đơn

### ZAHLWAEH_CODE

`string` · max 3

⚠ **Check:** Note vs spec: Example 'VNĐ' is not an ISO 4217 code; the code is 'VND' (else 120 / 1607).

**Spec (EN):**

> Currency of the payment type used, if the currency used is not the same as the base
> currency

**Special features:**

> You can find further information here: www.iso.org/iso-4217-currency-codes.html

**Note:**

> Loại tiền thanh toán trên hóa đơn
> Ví dụ: EUR (đồng tiền chính).
>            VNĐ (Đồng tiền ngoại tệ)

### ZAHLWAEH_BETRAG

`number` · 2 decimals

⚠ **Check:** The description in the workbook ('Amount in the base currency…') belongs to BASISWAEH_BETRAG, and the BASISWAEH_BETRAG row is missing. In the spec ZAHLWAEH_BETRAG = amount in the foreign currency, BASISWAEH_BETRAG = amount in base currency. Both are needed (A4, A5).

**Spec (EN):**

> Amount in the base currency.

**Special features:**

> If a foreign currency is used, it is converted into the base currency here.

**Note:**

> Số tiền quy đổi của tiền ngoại tệ được thanh toán trên hóa đơn
