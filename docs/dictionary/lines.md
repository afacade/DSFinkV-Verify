# lines.csv — Bonpos

**Module:** Single records  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + BON_ID, POS_ZEILE  
**Used by checks:** MENGE, FAKTOR, STK_BR → 507, 1306; INHAUS → 9509  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `lines.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `GUTSCHEIN_NR` | string | max 50 | This field allows a voucher number to be recorded when a voucher is redeemed. | Số voucher |
| `ARTIKELTEXT` | string | max 255 | This refers to the designation that can be entered for each position. It can be the name | Artikel là mặt hàng. Text tức là chữ. Tức miêu tả nội dung mặt hàng hoặc miêu tả hình thức khuyến mại. ví dụ … |
| `POS_TERMINAL_ID` ⚠ | string | max 50 | ID of the slave cash register (terminal) on which the position (line) is recorded. | ID thiết bị đầu cuối POS |
| `GV_TYP` | string | max 30 | Allocation of the position to a predefined business transaction type. You can find additi… | Loại giao dịch kinh doanh |
| `GV_NAME` | string | max 40 | Additional descriptions can be defined here for the purpose of differentiating and further | Tên giao dịch: Mục đích để phân biệt và chia nhỏ các giao dịch (có thể mô tả thêm trong mục GV_NAME này |
| `INHAUS` | string | max 1 | Activating this field (value=”1”) shows that it is an in-house sale; deactivating the fie… | Hình thức phục vụ tại nhà hàng |
| `P_STORNO` | string | max 1 | Item cancellation indicator. Activating this field (value=”1”) shows that the position has | Hủy order |
| `AGENTUR_ID` | number | 0 decimals | Allocates a position to an agency | Mã đối tác |
| `ART_NR` | string | max 50 | Article number of the individual item |  |
| `GTIN` | string | max 50 | Global Trade Item Number (GTIN) of the article | Mã số thương phẩm toàn cầu (GTIN) của mặt hàng |
| `WARENGR_ID` | string | max 40 | Number of the product group | Mã nhóm thực đơn |
| `WARENGR` | string | max 50 | Name of the product group | Tên của nhóm thực đơn |
| `MENGE` | number | 3 decimals | Quantity of the individual position | Số lượng mua trong hóa đơn |
| `FAKTOR` ⚠ | number | 3 decimals | Reference amount of the price | Giá bán của món trên hóa dơn |
| `EINHEIT` | string | max 50 | Unit of measurement for the article | Đơn vị tính của món ăn |
| `STK_BR` | number | 5 decimals | (Basic) price per unit in the base currency of the cash register | Giá bán được thiết lập trên BE |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### GUTSCHEIN_NR

`string` · max 50

**Spec (EN):**

> This field allows a voucher number to be recorded when a voucher is redeemed.

**Dự Án:**

> Số voucher

### ARTIKELTEXT

`string` · max 255

**Spec (EN):**

> This refers to the designation that can be entered for each position. It can be the name
> of an article or a description of discounts (e.g. “happy hour”).

**Dự Án:**

> Artikel là mặt hàng. Text tức là chữ. Tức miêu tả nội dung mặt hàng hoặc miêu tả hình thức khuyến mại. ví dụ happy hour

### POS_TERMINAL_ID

`string` · max 50

⚠ **Check:** Listed in this 2.3 workbook; one vendor doc says it was removed with 2.3 — check the official 2.3 index.xml.

**Spec (EN):**

> ID of the slave cash register (terminal) on which the position (line) is recorded.
> The following fields define the business transaction type which must be allocated to this
> position. Further details are contained in Annex C

**Dự Án:**

> ID thiết bị đầu cuối POS

**Anh Đức góp ý:**

> chú ý xem tệp phụ đính kèm là Annex C.

**Chú Ý:**

> xem ảnh bên businesscases.csv

### GV_TYP

`string` · max 30

**Spec (EN):**

> Allocation of the position to a predefined business transaction type. You can find additional information in Annex C

**Dự Án:**

> Loại giao dịch kinh doanh

**Anh Đức góp ý:**

> Xem trên Annex C để lấy các loại giao dịch cụ thể (ví dụ có thể là doanh thu, vỏ chai, khuyến mại, hoàn tiền vỏ chai, tiền Tipp,...)

### GV_NAME

`string` · max 40

**Spec (EN):**

> Additional descriptions can be defined here for the purpose of differentiating and further
> subclassifying business transactions. You can find additional information in Annex C

**Anh Đức góp ý:**

> Tên giao dịch: Mục đích để phân biệt và chia nhỏ các giao dịch (có thể mô tả thêm trong mục GV_NAME này

### INHAUS

`string` · max 1

**Spec (EN):**

> Activating this field (value=”1”) shows that it is an in-house sale; deactivating the field
> (“0”) shows it is a takeaway sale

**Dự Án:**

> Hình thức phục vụ tại nhà hàng

### P_STORNO

`string` · max 1

**Spec (EN):**

> Item cancellation indicator. Activating this field (value=”1”) shows that the position has
> been cancelled (immediately, while it was being recorded)

**Dự Án:**

> Hủy order

**Anh Đức góp ý:**

> P= từc là position, Storno tức là HỦY.  Ý muốn nói đến việc hủy ngay trong lúc vừa ghi nhận.

**Chú Ý:**

> Chỗ này cực quan trọng. Đừng có lầm nhẫn với hủy order với hủy món gì đấy nhé. Mong muốn của họ là khi thao tác ghi nhận, nếu phát sinh việc hủy ngay tức thì, ( theo nhu anh nhớ thì nó là nút X trên phần mềm cukcuk, cho phép người dùng xóa cái vừa ghi nhận. Chỗ này họ muốn chúng ta ghi nhận lại nếu người khách ấn thao tác hủy, sẽ được ghi nhận ở đây. Như vậy sau một thời gian dài, nếu khách hàng cứ liên tục ghi nhận rồi ấn hủy để trốn thuê, mặc dù có giao dịch phát sinh và có thanh toán nhưng không ghi nhận thanh toán.

**Hiển thị cụ thể / CHỐT / Kết quả::**

> Chỗ này Anh ĐỨC cần trao đối trực tiếp với CHIẾN

### AGENTUR_ID

`number` · 0 decimals

**Spec (EN):**

> Allocates a position to an agency

**Special features:**

> If the business transaction is not to be allocated to an agency, the field is to be filled
> with a “0”

**Dự Án:**

> Mã đối tác

**Anh Đức góp ý:**

> <--- ai viết ID của giao dịch đấy. Đây là ID mà được nói đến bên nhà CUNG CẤP DỊCH VỤ bên thứ 3. Đối tác giao hàng chẳng hạn. Nếu có ID của doanh nghiệp đó thì ghi vào. ( XEM LẠI BẢNG----> pa.csv và businesscases.csv)

### ART_NR

`string` · max 50

**Spec (EN):**

> Article number of the individual item

### GTIN

`string` · max 50

**Spec (EN):**

> Global Trade Item Number (GTIN) of the article

**Special features:**

> The Global Trade Item Number (GTIN) is a unique international code for the identification of products. The European Article Number (EAN), which was previously in common
> use, was replaced by the GTIN in 2009

**Dự Án:**

> Mã số thương phẩm toàn cầu (GTIN) của mặt hàng

**Anh Đức góp ý:**

> EAN CODE. Nếu mặt hàng đó từ mỹ thì là UPC

### WARENGR_ID

`string` · max 40

**Spec (EN):**

> Number of the product group

**Dự Án:**

> Mã nhóm thực đơn

**Anh Đức góp ý:**

> Số của nhóm mặt hàng, chứ không phải số lượng!!!!

### WARENGR

`string` · max 50

**Spec (EN):**

> Name of the product group

**Dự Án:**

> Tên của nhóm thực đơn

**Anh Đức góp ý:**

> Tên của NHÓM mặt hàng

### MENGE

`number` · 3 decimals

**Spec (EN):**

> Quantity of the individual position

**Special features:**

> For example: Meat costs €5 for 1.5kg. Amount sold: 2kg. Quantity to be given for the individual position: 2.000

**Dự Án:**

> Số lượng mua trong hóa đơn

**Anh Đức góp ý:**

> Số lượng của từng đơn vị!! Cần chú ý cách trình bày theo dạng 3 số thập phân. Ví dụ 2 kg thì ghi là 2.000

### FAKTOR

`number` · 3 decimals

⚠ **Check:** Note vs spec: 'Dự Án' note says 'selling price'; it is the reference quantity of the price (Anh Đức's note is right). Wrong value breaks 507.

**Spec (EN):**

> Reference amount of the price

**Special features:**

> For example: Meat costs €5 for 1.5kg. Amount sold: 2kg. Reference amount: 1.500

**Dự Án:**

> Giá bán của món trên hóa dơn

**Anh Đức góp ý:**

> Giá nhân tố. Hoặc còn gọi là số tiền để tham chiếu. Ví dụ  giá 5€ cho 1,5 kg. Tổng bán 2kg.  thì số nhân đây là 1,5kg và ghi là 1.500. Đừng nhầm lẫn với giá vốn là giá nhập vào nhé!!!

### EINHEIT

`string` · max 50

**Spec (EN):**

> Unit of measurement for the article

**Special features:**

> If the measurement unit field is empty, then “piece” automatically applies as the unit of
> measurement.
> For example: Meat costs €5 for 1.5kg. Amount sold: 2kg. Unit: kg

**Dự Án:**

> Đơn vị tính của món ăn

**Anh Đức góp ý:**

> Nếu đơn vị là kg, thì ghì là kg.
> Nếu đơn vị là Suất, thì ghi là Portion
> Nếu đơn vị là một cái, thì ghi là Stück ( peace)
>
> chỗ này sẽ sai bét vì trên backend của chúng ta ghi nhận mà chẳng khách nào để ý. Họ bán 1 cốc COLA có khi vẫn để là 1 chai. Giá thì vẫn để 1 cốc. Xuất báo cáo ra ghi 1 CHAI là phát sinh hàng tỷ vấn đề đó.

### STK_BR

`number` · 5 decimals

**Spec (EN):**

> (Basic) price per unit in the base currency of the cash register

**Special features:**

> For example: Meat costs €5 for 1.5kg. Amount sold: 2kg.  Price per unit: 5.00

**Dự Án:**

> Giá bán được thiết lập trên BE

**Anh Đức góp ý:**

> Đơn Giá căn bản của mặt hàng theo tiền tệ mặc định của hệ thống
