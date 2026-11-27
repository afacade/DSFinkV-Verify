# allocation_groups.csv — Bonkopf_AbrKreis

**Module:** Single records  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + BON_ID, ABRECHNUNGSKREIS  
**Used by checks:** info only  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `allocation_groups.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `ABRECHNUNGSKREIS` | string | max 50 | The settlement or allocation group (Abrechnungskreis) is a variable unit which can be | Mục này cho phép ghi nhận vị trí, nơi mà slip được tạo. |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### ABRECHNUNGSKREIS

`string` · max 50

**Spec (EN):**

> The settlement or allocation group (Abrechnungskreis) is a variable unit which can be
> used to allocate a slip to a particular criterion (table, department, etc.).

**Note:**

> Mục này cho phép ghi nhận vị trí, nơi mà slip được tạo.
> Ví dụ:
> Bàn 1,2,3
> hoặc bộ phần, khu vực

**Anh Đức góp ý:**

> Họ cần thông tin này để có thể thấu hiểu việc ghi nhận này được thao tác thực hiện như thế nào. Ví dụ khi 1 bàn được tính tiền riêng. phát sinh các hóa đơn với các giờ khác nhau, nhưng vẫn có thể biết là họ đi chung với nhau, ngồi cùng bàn với nhau và sau đó mới phát sinh các sự khác biệt  như thanh toán, chuyển bàn, tách phiếu. vv. Thông tin này cần để tham chiếu khi kiểm tra.
