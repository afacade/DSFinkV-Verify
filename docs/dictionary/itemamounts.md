# itemamounts.csv — Bonpos_Preisfindung

**Module:** Single records  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + BON_ID, POS_ZEILE, TYP, UST_SCHLUESSEL  
**Used by checks:** 506, 1302  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `itemamounts.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `TYP` | string | max 20 | Permissible values: | Mặc định giá trị mang đi: |
| `UST_SCHLUESSEL` | number | 0 decimals | ID of the VAT rate (cf. the remarks in section 3.2.6 File: Stamm_USt) | ID của thuế (Chưa có phần thiết lập) |
| `PF_BRUTTO` | number | 5 decimals | Gross amount for basic price, discount (with minus sign) or surcharge. | Tổng tiền thanh toán của món sau thuế bao gồm discount or phụ phí trên hoá đơn |
| `PF_NETTO` | number | 5 decimals | Net amount for basic price, discount (with minus sign) or surcharge | Tổng tiền  thanh toán trước thu bao gồm discount or phụ phí trên hoá đơn |
| `PF_UST` | number | 5 decimals | VAT amount for basic price, discount (with minus sign) or surcharge | Tiền thuế trên hoá đơn |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### TYP

`string` · max 20

**Spec (EN):**

> Permissible values:
> • “base_amount” or “Grundpreis”,
> • “discount” or “Rabatt” or
> • “extra_amount” or “Zuschlag”

**Note:**

> Mặc định giá trị mang đi:
> -

**Anh Đức note:**

> Chỗ này làm như bên tiếng anh ghi nhận

### UST_SCHLUESSEL

`number` · 0 decimals

**Spec (EN):**

> ID of the VAT rate (cf. the remarks in section 3.2.6 File: Stamm_USt)

**Note:**

> ID của thuế (Chưa có phần thiết lập)

**Anh Đức note:**

> Anh đã viết bên VAT.CSV

### PF_BRUTTO

`number` · 5 decimals

**Spec (EN):**

> Gross amount for basic price, discount (with minus sign) or surcharge.

**Note:**

> Tổng tiền thanh toán của món sau thuế bao gồm discount or phụ phí trên hoá đơn

### PF_NETTO

`number` · 5 decimals

**Spec (EN):**

> Net amount for basic price, discount (with minus sign) or surcharge

**Note:**

> Tổng tiền  thanh toán trước thu bao gồm discount or phụ phí trên hoá đơn

### PF_UST

`number` · 5 decimals

**Spec (EN):**

> VAT amount for basic price, discount (with minus sign) or surcharge

**Note:**

> Tiền thuế trên hoá đơn

**Anh Đức note:**

> Ko chỉ tiền thuế mà phải như bên trên ghi rõ áp dụng cả phụ phí và discount
