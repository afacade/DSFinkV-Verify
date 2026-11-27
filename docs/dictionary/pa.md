# pa.csv — Stamm_Agenturen

**Module:** Master data  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + AGENTUR_ID  
**Used by checks:** agency business; 109  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `pa.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `AGENTUR_ID` | number | — | Unique identification number (ID) for agencies. The ID makes it possible to unambiguously… | Trước tiên cần hiểu FILE này lữu trữ những thông tin gì, và phuc vụ mục đích gì. |
| `AGENTUR_NAME` | string | max 60 | Name of the client | Tên của Agentur |
| `AGENTUR_STRASSE` | string | max 60 | Agency’s street name and number | Tên đường và số nhà của AGENTUR |
| `AGENTUR_PLZ` | string | max 10 | Agency’s postcode | Mã Bưu Điện của AGENTUR |
| `AGENTUR_ORT` | string | max 62 | Location of the agency (town/city) | Thành phố / Địa Danh của AGENTUR |
| `AGENTUR_LAND` | string | max 3 | Agency’s country code in accordance with ISO 3166 alpha-3 codes | Mã quốc gia theo ISO 3166 alpha-3 codes |
| `AGENTUR_STNR` | string | max 20 | Tax number of the agency | Mã số thuế của đại lý |
| `AGENTUR_USTID` | string | max 15 | The agency’s VAT identification number (section 27a of the VAT Act) | Mã số thuế GTGT của đại lý |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### AGENTUR_ID

`number` · —

**Spec (EN):**

> Unique identification number (ID) for agencies. The ID makes it possible to unambiguously identify and attribute transactions to an agency. It is used at the item level and
> constitutes a distinguishing criterion for the booking when the summation is carried out
> for the cash register closing

**Special features:**

> If the field is filled with 0, the respective transactions are attributed to the company itself
> (= no agency reference)

**Note ( A Đức giải thích nội dung ):**

> Trước tiên cần hiểu FILE này lữu trữ những thông tin gì, và phuc vụ mục đích gì.
>
> Miêu tả trong tài liệu gốc DsfinV-K2.3 =
> "Nếu số tiền được ghi nhận "cho Hóa Đơn bên thứ 3" ( còn được gọi là tiền luân hồi ), thì bên thứ 3 cần chịu trách nhiệm trong việc ghi nhận đúng thuế giá trị gia tăng ( ví dụ:  Shop trong Shop như AMAZON, trong trường hợp này các doanh nghiệp có thể là các bên khác nhau ).
>
> Tiền luân hồi này cần được ghi nhận riêng với các doanh thu trong máy tính tiền. Chính vì lý do đó, trong DSFINV-K được ghi nhận riêng qua AGENTUR ID.  Agentur tức là Tổ Chức hoặc Đại lý.
>
> Vì thế, Trong việc tính thuế Doanh Thu ( Tức thuế giá trị gia tăng ) có khả năng tách rời khỏi với bên thứ 3. Cũng nhờ vậy có thể truy xuất nguồn gốc chịu thuế doanh thu, và xác định khoản thu hàng ngày một cách chính xác.  Và ngược lại cũng được đảm bảo doanh thu ghi nhận của Đại lý ( Tức bên thứ 3 )
>
> Xem phần này nếu:
>  - Liên quan đến phí ghi nhận giao hàng ( Take Away , Uber vv )

**Chú Ý:**

> Dự án viết: Đợi đến khi có tính năng kết nối với Delivery.
> Hiện tại trên phần mềm đang lấy thông tin nhà hàng là bên đại lý thứ 3 (sai)
>
> Anh Đức phản hồi:
> "Đừng đợi đến tính năng đó ra, mà hãy tạo sẵn một số chỗ trên backend fix hẳn nó. ví dụ:
>
> Mã 1 - Tên : Takeaway.com / Lieferando
>
> Mã 2 - Tên:  Wolt
>
> Mã 3 - Tên: Uber Eat
>
> Mã 4 - Tên:  Gorrilas.io
>
> Trên Backend, vào phần danh mục, cập nhập thêm danh sách của các đối tác giao hàng / kênh bán hàng và mặc định các ID đó là.

**Hiển thị cụ thể / CHỐT / Kết quả::**

> Nếu trường được điền bằng 0, các loại giao dịch kinh doanh tương ứng được quy cho doanh nghiệp đang hoạt động.

### AGENTUR_NAME

`string` · max 60

**Spec (EN):**

> Name of the client

**Note ( A Đức giải thích nội dung ):**

> Tên của Agentur

**Chú Ý:**

> Dự án viết: "Giống thiết lập bên location"
>
> ( Anh Đức: sai rồi!! không giống !!! Bên location là thông tin về cái nhà hàng đó. Liên quan gì đến cái tên của đối tác. ĐỌC TÀI LIỆU!!!)

**Hiển thị cụ thể / CHỐT / Kết quả::**

> chốt là làm như trong cột chú ý.
>
> Cụ thể tên của các đối tác giao hàng

### AGENTUR_STRASSE

`string` · max 60

**Spec (EN):**

> Agency’s street name and number

**Note ( A Đức giải thích nội dung ):**

> Tên đường và số nhà của AGENTUR

### AGENTUR_PLZ

`string` · max 10

**Spec (EN):**

> Agency’s postcode

**Note ( A Đức giải thích nội dung ):**

> Mã Bưu Điện của AGENTUR

### AGENTUR_ORT

`string` · max 62

**Spec (EN):**

> Location of the agency (town/city)

**Note ( A Đức giải thích nội dung ):**

> Thành phố / Địa Danh của AGENTUR

### AGENTUR_LAND

`string` · max 3

**Spec (EN):**

> Agency’s country code in accordance with ISO 3166 alpha-3 codes

**Special features:**

> You can find further information on the country codes here: www.iso.org/iso-3166-country-codes.html

**Note ( A Đức giải thích nội dung ):**

> Mã quốc gia theo ISO 3166 alpha-3 codes

**Hiển thị cụ thể / CHỐT / Kết quả::**

> DEU

### AGENTUR_STNR

`string` · max 20

**Spec (EN):**

> Tax number of the agency

**Special features:**

> Either the agency’s tax number or its VAT identification number (section 27a of the VAT
> Act) must be given

**Note ( A Đức giải thích nội dung ):**

> Mã số thuế của đại lý

### AGENTUR_USTID

`string` · max 15

**Spec (EN):**

> The agency’s VAT identification number (section 27a of the VAT Act)

**Special features:**

> The VAT identification number is divided into the country code (2 characters) and a serial number (13 characters).
> Either the agency’s tax number or its VAT identification number (section 27a of the VAT
> Act) must be given.

**Note ( A Đức giải thích nội dung ):**

> Mã số thuế GTGT của đại lý

**Chú Ý:**

> Chú Ý đọc Comment
