# lines_vat.csv — Bonpos_USt

**Module:** Single records  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + BON_ID, POS_ZEILE, UST_SCHLUESSEL  
**Used by checks:** 507, 508, 509  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `lines_vat.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `UST_SCHLUESSEL` | number | 0 decimals | ID of the VAT rate (cf. the remarks in section 3.2.6 File: Stamm_USt) | ID của thuế suất (Chưa có thiết lập) |
| `POS_BRUTTO` | number | 5 decimals | Total of the attributed parts of the basic amount, broken down by VAT rate, including | Tổng tiền thanh toán trên hóa đơn sau thuế |
| `POS_NETTO` | number | 5 decimals | Total of the attributed parts of the basic amount, broken down by VAT rate, excluding | Tổng tiền thanh toán trên hóa đơn trước thuế |
| `POS_UST` | number | 5 decimals | Amount of VAT that relates to the respective VAT rate | Tổng tiền thuế trên hóa đơn |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### UST_SCHLUESSEL

`number` · 0 decimals

**Spec (EN):**

> ID of the VAT rate (cf. the remarks in section 3.2.6 File: Stamm_USt)

**Note:**

> ID của thuế suất (Chưa có thiết lập)

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> anh đã nói cái này ở sheet khác VAT.CSV

### POS_BRUTTO

`number` · 5 decimals

**Spec (EN):**

> Total of the attributed parts of the basic amount, broken down by VAT rate, including
> VAT

**Special features:**

> Either BRUTTO (when using the gross method) or NETTO and UST (when using the
> net method) can be used

**Note:**

> Tổng tiền thanh toán trên hóa đơn sau thuế

### POS_NETTO

`number` · 5 decimals

**Spec (EN):**

> Total of the attributed parts of the basic amount, broken down by VAT rate, excluding
> VAT

**Special features:**

> Either BRUTTO (when using the gross method) or NETTO and UST (when using the
> net method) can be used.

**Note:**

> Tổng tiền thanh toán trên hóa đơn trước thuế

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> Chú ý cái này thường gặp bên RETAIL. Nếu ghi hóa đơn theo dạng lấy đơn giá là giá chưa có thuế, hoặc có thể tính lấy đơn giá là giá đã có thuế đều được. Bên CUKCUK thường mặc định là giá đã có thuế. Nên BRUTTO cứ để đã có thuế. Còn NETTO thì cứ để trước thuế.

### POS_UST

`number` · 5 decimals

**Spec (EN):**

> Amount of VAT that relates to the respective VAT rate

**Special features:**

> Either BRUTTO (when using the gross method) or NETTO and UST (when using the
> net method) can be used.

**Note:**

> Tổng tiền thuế trên hóa đơn

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> ghi giá trị của tiền thuế vào đây.
