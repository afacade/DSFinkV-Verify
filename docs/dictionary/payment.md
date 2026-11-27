# payment.csv — Z_Zahlart

**Module:** Cash register closing  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + ZAHLART_TYP, ZAHLART_NAME  
**Used by checks:** 502, 519, 520  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `payment.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `ZAHLART_TYP` | string | max 25 | Designation of the respective payment type. As a minimum, there must be a differentiation… | Hiển thị miêu tả của hinh thức thanh toán ghi nhận. Ít nhất cần phần biệt giữa BAR ( tiền mặt ) và UNBAR ( Kh… |
| `ZAHLART_NAME` | string | max 60 | Designation of the payment type according to the cash register software used. You can | Tên hình thức thanh toán |
| `Z_ZAHLART_BETRAG` | number | 2 decimals | Total of all individual movements, broken down by payment type | Tổng số tiền thanh toán mọi giao dịch, được phân biệt theo các hình thức |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### ZAHLART_TYP

`string` · max 25

**Spec (EN):**

> Designation of the respective payment type. As a minimum, there must be a differentiation between “Bar” (cash) and “Unbar” (non-cash). Further details are contained in Annex D

**Anh Đức góp ý:**

> Hiển thị miêu tả của hinh thức thanh toán ghi nhận. Ít nhất cần phần biệt giữa BAR ( tiền mặt ) và UNBAR ( Không tiền mặt).  Chi tiết xem trong phần đính kèm D.
>
> Đính kèm D ghi:
> Trong DsfinV-K được hiểu những hình thức thanh toán sau đây:
>
> - Bar  ( tiền mặt)
> - Unbar ( Không tiền mặt ) - Ở một số đệ thống tính tiền không chi tiết hóa việc ghi nhận HTTT, nên ít nhất cần phần biệt 2 dạng đầu này.
>
> - Keine ( Không thanh toán)* Chỗ này sẽ ghi chú chi tiết thêm bên cạnh
> - EC Karte ( Thẻ EC - tương đương với ATM ở vn)
> - Kreditkarte ( Thẻ tín dụng - tương đương với AMEX, VISA, MASTERCARD)
> - ElZahlungsdienstleister ( Tất cả khoản thu qua nhà cung cấp dịch vụ chạy qua máy trả thẻ, nếu không được ghi nhậ nlaf EC Karte, Kreditkarte hoặc Guthabenkarte (TopUP Card) )
> - Guthabenkarte ( Guthaben = số dương - Karte = Thẻ --> ý nói thẻ nạp tiền TOPUP.  Thẻ thành viên có giá trị bên trong có thể thanh toán được cũng sẽ được ghi nhận là thẻ này.

**Cột 7:**

> Dưới đây xin giải thích xem chi tiết từng HTTT:
>
> BAR:  miêu tả toàn bộ các giao dịch bằng tiền mặt trong hệ thống máy tính tiền. Toàn bộ tức là không chỉ tiền bán hàng, mà tất cả các loại giao dịch có ghi nhận bằng tiền mặt.
>
> UNBAR: Ghi nhận toàn bộ các hình thức thanh toán mà không phải là tiền mặt. Đây là một giải pháp cho các hệ thống máy tính tiền không phân biệt rõ và chi tiết cụ thể.
>
> KEINE: Phương thức thanh toán "KEINE" là viết tắt của các quy trình không được hoàn thành với bất kỳ khoản thanh toán nào sau đây.
> (ví dụ: phiếu giao hàng, đơn đặt hàng, đầy đủ chi tiết với dạng VOUCHER một hoặc nhiều mục đích cho các dịch vụ. )
> - Một mục đích là Voucher sử dụng cho một mặt hàng hoặc dịch vụ đã định sẵn. Ví dụ như Voucher cho nước uống.
>
> - Nhiều mục đích là Voucher sử dụng cho các mặt hàng hoặc dịch vụ chưa định sẵn. Ví dụ như Voucher có thể áp dụng để mua các loại mặt hàng mà dịch vụ và mặt hàng khách không biết trước.
>
> ECKarte: Phương thức thanh toán "Thẻ EC" đại diện cho tất cả các khoản thanh toán đã nhận hoặc đã hoàn trả thông qua việc sử dụng thẻ EC. Thuật ngữ "thẻ EC" trong DSFinV-K là viết tắt của các loại thẻ "DEBIT"" (nghĩa là cụ thể là girocard, Maestro v.v)  -  DEBIT miêu tả loại thẻ trừ ngay lập tức từ số dư của tài khoản. Còn KREDIT ngược lại cho phép khách nợ, trong thời điểm thanh toán tài khoản không cần có số dư đó.
>
> Kreditkarte: Mọi giao dịch qua thẻ tín dụng, trong đó có việc thu và việc chi qua hình thức thanh toán này.
>
> Guthabenkarte: Ghi nhận các khoản thu và chi qua hình thức này. Guthabenkarte chỉ đơn giản là một hình thức thanh toán, để có thể sử dụng làm công cụ thanh toán cho các dịch vụ. Vì công cụ thanh toán này có thể hoàn đổi giá trị ban đầu mọi lúc và vô điều kiện hoặc có thể hoàn tiền cho số dư chưa sử dụng.
>
> Còn nếu không thể đổi trả vô điều kiện, thì đó là một dạng GUTSCHEIN.

### ZAHLART_NAME

`string` · max 60

**Spec (EN):**

> Designation of the payment type according to the cash register software used. You can
> find additional information in Annex D

**Anh Đức góp ý:**

> Tên hình thức thanh toán

### Z_ZAHLART_BETRAG

`number` · 2 decimals

**Spec (EN):**

> Total of all individual movements, broken down by payment type

**Anh Đức góp ý:**

> Tổng số tiền thanh toán mọi giao dịch, được phân biệt theo các hình thức
