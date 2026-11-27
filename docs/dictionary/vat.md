# vat.csv — Stamm_USt

**Module:** Master data  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + UST_SCHLUESSEL  
**Used by checks:** rate per VAT id → 500, 526, 527, 9509  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `vat.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `UST_SCHLUESSEL` ⚠ | number | — | See the comments on File: Stamm_USt (section 3.2.6) | UST_SCHLUESSEL |
| `UST_SATZ` | number | — | This field documents the percentage rate of the respective VAT rate. | Phần trăm thuế (0%, 7%. 19%) . |
| `UST_BESCHR` | string | max 55 | The different tax rates can be described here, e.g. “general tax rate”, “reduced tax rate… | Phần mô tả về các loại thuế |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### UST_SCHLUESSEL

`number` · —

⚠ **Check:** Team note '11 = 19 %, 12 = 7 %' fits the historic ids: in H2 2020 ids 1/2 carried 16 %/5 % and 11/12 the earlier 19 %/7 %. processData container = last digit (A5).

**Spec (EN):**

> See the comments on File: Stamm_USt (section 3.2.6)

**Special features:**

> XEM HÌNH bên phải.
>
> ID và các miêu tả cho các thuế suất:
>
> 11 =  19%
> 12 = 07%
>
> chính vì lý do này, nên các bạn cần xem lại phần thiết lập thuế sất trên phần mềm của chúng ta. DsfinV-K là chuẩn chung cho Export dữ liệu ở máy tinh tiền, còn DFKA là = "Hiệp hội thương mại Đức về máy tính tiền và công nghệ hệ thống thanh toán".  Việc chuẩn hóa các ID và cách thứ ghi nhận dữ liệu sẽ giúp việc kết nối và vượt rào cản về mặt thiệt bị cũng như công nghệ các hãng riêng.

**Note ( A Đức Góp ý ):**

> UST_SCHLUESSEL
>
> UST là chữ viết tắt của chữ UMSATZ STEUER tức THUẾ CỦA DOANH THU. ( Thuế GTGT)
> Còn SCHLUESSEL dịch ra là chữ "CHÌA KHÓA" như KEY bên tiếng anh.
>
> Cột này họ mong muốn chúng ta điền ID của các thuế suất theo quy định chung.
> Bên này có thuế "thường" và có thuế "giảm". "Thường" đang hiện hành là 19%. Còn thuế "giảm" là 7%.
>
> ID của thuế GTGT
>
> ID cụ thể cần xem file ANLAGE 2 trong thư mục

**Chú Ý:**

> 1. CHú ý ảnh bên phải
> 2. ID của thuế này không phải ID mà đang nằm trên backend đâu các anh các chị nhé.
> 3. Thêm phần thuế không xác định

### UST_SATZ

`number` · —

**Spec (EN):**

> This field documents the percentage rate of the respective VAT rate.

**Note ( A Đức Góp ý ):**

> Phần trăm thuế (0%, 7%. 19%) .

**Chú Ý:**

> điền thuế áp dụng GTGT cho mặt hàng vào đây.

### UST_BESCHR

`string` · max 55

**Spec (EN):**

> The different tax rates can be described here, e.g. “general tax rate”, “reduced tax rate”.
> In addition, individual adjustments can be made. See the remarks on section 3.2.6 for
> further information

**Note ( A Đức Góp ý ):**

> Phần mô tả về các loại thuế

**Chú Ý:**

> Hiện tại phần mô tả thuế chưa có trên phần mềm bên mình.
