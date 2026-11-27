# transactions.csv — Bonkopf

**Module:** Single records (Einzelaufzeichnungsmodul)  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + BON_ID  
**Used by checks:** BON_TYP (Beleg → 504–509), BON_STORNO → 529, TERMINAL_ID → 511, UMS_BRUTTO → 504, 505  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `transactions.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `BON_NR` | number | 0 decimals | The receipt number (or the slip number) is the unique number allocated by the cash regist… | cần trao đổi với NGỌC. Anh Đức đã dặn Ngọc và có các mẫu DEMO cho bên DEV xem |
| `BON_TYP` | string | max 30 | The process type (BON_TYP) orders and divides all processes into two categories | Hiện tại CUKCUK chỉ hiện Bontyp là Beleg. |
| `BON_NAME` | string | max 60 | BON_NAME is used to further subdivide the items contained in the process type | BON NAME dùng để miêu tả chi tiết hơn |
| `TERMINAL_ID` | string | max 50 | ID of the terminal with which the process was recorded. | ID thiết bị phụ chỉ được cho vào mục Bonkopf.csv nếu số Terminal_Seri được gửi tới TSE dưới dạng ClientID tro… |
| `BON_STORNO` ⚠ | string | max 1 | Activating this field (value: “1”) indicates that an individual slip is cancelled. It is … | Thiết lập: |
| `BON_START` ⚠ | string | max 30 | The start time stamp (generally given in local time) shows the time of the first recording | Thời gian bắt đầu phát sinh phiếu |
| `BON_ENDE` | string | max 30 | The end time stamp shows the time of the ending of a process by the electronic recordkeep… | Thời gian kết thúc |
| `BEDIENER_ID` | string | max 50 | Internal company ID of the person who records the process | Mã nhân viên phục vụ |
| `BEDIENER_NAME` | string | max 50 | Internal company name of the person who records the process. | Tên nhân viên phục vụ |
| `UMS_BRUTTO` ⚠ | string | — | Total amount across all business transaction types, VAT rates and other distinguishing | Tổng doanh thu trước thuế |
| `KUNDE_NAME` | string | max 50 | Customer name | Tên khách hàng trên POS |
| `KUNDE_ID` | string | max 50 | Customer number of the customer | Mã khách hàng được thiết lâp trên BE |
| `KUNDE_TYP` | string | max 50 | This field makes it possible to attribute a purchaser to a particular group (e.g. employe… | Nhóm khách hàng được thiết lâp trên BE |
| `KUNDE_STRASSE` | string | max 60 | Customer's street name and number | Tên đường và số của khách hàng được thiết lâp trên BE |
| `KUNDE_PLZ` | string | max 10 | Customer’s postcode | Mã bưu điện của khách hàng được thiết lâp trên BE |
| `KUNDE_ORT` | string | max 62 | Location of the customer (town/city) | Địa chỉ cụ thể của khách hàng được thiết lâp trên BE |
| `KUNDE_LAND` | string | max 3 | Customer’s country code in accordance with ISO 3166 alpha-3 codes | Mã quốc gia được thiết lâp trên BE |
| `KUNDE_USTID` | string | max 15 | Customer’s VAT identification number | Mã số thuế quốc tế của khách hàng thiết lập trên BE |
| `BON_NOTIZ` | string | max 255 | This field can be used for additional notes. | Ghi chú trên hóa đơn |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### BON_NR

`number` · 0 decimals

**Spec (EN):**

> The receipt number (or the slip number) is the unique number allocated by the cash register as part of a cash register closing and corresponds to the number printed on the receipt

**Special features:**

> The receipt number can repeat itself within the life cycle of a cash register

**Ngọc ghi nhận:**

> cần trao đổi với NGỌC. Anh Đức đã dặn Ngọc và có các mẫu DEMO cho bên DEV xem

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> BON là phiếu
> NR là số.
>
> Đây không phải là số hóa đơn, mà là số phiếu. Trong trường hợp phần mềm cukcuk thì hiện tại đang chỉ có số hóa đơn, còn số phiếu là không có.  Do các tính năng cukcuk luôn dành một quyển số riêng cho nó. Ví dụ: Sổ hóa đơn, sổ chỉ, sổ ghi nợ, sổ voucher. vv.  Còn hệ thống bên này họ ghi nhận tất cả vào một JOURNAL. đó là danh sách giao dịch, có thể để bên thứ 3 xem và tra cứu lại một cách dễ dàng vì mọi giao dịch đều được ghi nhận theo từng bước. NÓ có cả thu và cả chi. Nên nếu phát sinh một hóa đơn, sau đó lại phát sinh một phiếu hủy, Thì số phiếu hủy, sẽ là số liền kề của số hóa đơn.

### BON_TYP

`string` · max 30

**Spec (EN):**

> The process type (BON_TYP) orders and divides all processes into two categories
> - “Beleg” (slip) => to book
> - “Andere Vorgänge” (other processes) => not to be booked
> This classification manages the further processing during the cash register closing.
> Further details are contained in Annex B

**Dự án Note:**

> Hiện tại CUKCUK chỉ hiện Bontyp là Beleg.
> Các quá trình khác vẫn chưa được ghi nhận
> -> cần nghiên cứu lại (Annex B)
>  Beleg
>  AVRechnung
>  AVTransfer
>  AVBestellung
>  AVTraining
>  AVBelegstorno
>  AVBelegabbruch
>  AVSachbezug
>  AVSonstige
> AV là từ viết tắt của Andere Vorgänge (Các quá trình khác)

**Ngọc ghi nhận:**

> CHỗ này cần trực tiếp trao đổi với anh Đức. Vì dạng phiếu ghi nhận là BELEG, cần ghi nhận vào doanh thu.
>
> Xem chi tiết của File trích xuất của đối thủ cạnh tranh trên Drive.

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> BON_TYP tức là DẠNG PHIẾU BIÊN NHẬN.
>
> CHính xác là cần nghiên cứu là annex B. Cần hiểu từng cái 1.
>
> BELEG :
>
> Loại quy trình "BELEG" bao gồm tất cả các quy trình được hoàn thành thông qua máy tính tiền. Ngoài hóa đơn (§ 14 UStG), loại giao dịch cũng bao gồm cả ghi chú tín dụng và hóa đơn điều chỉnh.
> Tất cả các phương thức thanh toán đều có thể áp dụng cho loại giao dịch “BELEG”.
> Loại giao dịch "BELEG" phải luôn được chọn nếu giao dịch dẫn đến thay đổi thành phần tài sản của công ty (ngoại lệ: GV_TYP
> "Anfangsbestand" - Tiền ghi nhận ban đầu.).
>
> AV_RECHUNG
> Loại quy trình "AV_RECHNUNG" không ảnh hưởng đến quá trình xử lý tiếp theo bên trong  hện thống máy tính tiền. "AV_RECHNUNG" có thể được sử dụng để lập bản đồ các hệ thống quản lý hàng hóa được tích hợp trong máy tính tiền một cách dễ hiểu.
> Lưu ý: Trong trường hợp này, thời gian giao hàng, ghi hóa đơn và thanh toán là khác nhau.

### BON_NAME

`string` · max 60

**Spec (EN):**

> BON_NAME is used to further subdivide the items contained in the process type
> (BON_TYP). With the “AVSonstige” (other processes) process type, it is essential that
> BON_NAME is filled.

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> BON NAME dùng để miêu tả chi tiết hơn

### TERMINAL_ID

`string` · max 50

**Spec (EN):**

> ID of the terminal with which the process was recorded.

**Special features:**

> The terminal ID may only be given in the Bonkopf.csv file if the associated
> TERMINAL_SERIENNR was sent to the TSE as ClientID in the process that is to be secured (this is important to ensure that it can be evaluated correctly).

**Dự án Note:**

> ID thiết bị phụ chỉ được cho vào mục Bonkopf.csv nếu số Terminal_Seri được gửi tới TSE dưới dạng ClientID trong quá trình được bảo mật.

### BON_STORNO

`string` · max 1

⚠ **Check:** Note vs spec: Note says CukCuk doesn't set this yet; the spec requires '0' or '1' in every row → 113 if empty.

**Spec (EN):**

> Activating this field (value: “1”) indicates that an individual slip is cancelled. It is necessary to have an entry in this field (“0” or “1”).

**Special features:**

> Systems that are not protected with a TSE:
> The BON_STORNO field was developed primarily for systems that do not need to be
> protected with a TSE (cf. the transitional arrangement pursuant to Article 97 paragraph 30 of the Introductory Act to the Fiscal Code (Einführungsgesetz zur Abgabenordnung)). With these systems, BON_STORNO may only be set to “1” if a complete
> process is “cancelled” immediately and without any counter booking. It may not be
>  Page 88
>
> used, however, if a negative reverse booking of the process takes place. See also
> the remarks in section 4.2.1

**Dự án Note:**

> Thiết lập:
> Hủy hóa đơn là 1
> -> Trên CukCuk chưa có thiết lập phần này

### BON_START

`string` · max 30

⚠ **Check:** Spec: 'generally given in local time' → a zone-less value here is expected; 1100 is informative for this field.

**Spec (EN):**

> The start time stamp (generally given in local time) shows the time of the first recording
> within a process by the electronic record-keeping system (note that this is not the same
> as TSE_TA_START)

**Special features:**

> The content must correspond to the following format: ISO 8601 and RFC3339 (e.g.
> 2016-09-27T17: 00:01)

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> Thời gian bắt đầu phát sinh phiếu

### BON_ENDE

`string` · max 30

**Spec (EN):**

> The end time stamp shows the time of the ending of a process by the electronic recordkeeping system (note that this is not the same as TSE_TA_ENDE). Pursuant to section 14 (4) of the VAT Act, the issue date is mandatory information on the invoice. For
> this reason, the end time stamp (which is generally given in local time) must be available for each individual movement

**Special features:**

> The content must correspond to the following format: ISO 8601 and RFC3339 (e.g.
> 2016-09-27T17: 00:01)

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> Thời gian kết thúc

### BEDIENER_ID

`string` · max 50

**Spec (EN):**

> Internal company ID of the person who records the process

**Dự án Note:**

> Mã nhân viên phục vụ

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> ghi ID của nhân viên phục vụ vào đây

### BEDIENER_NAME

`string` · max 50

**Spec (EN):**

> Internal company name of the person who records the process.

**Dự án Note:**

> Tên nhân viên phục vụ

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> ghi tên của nhân viên phục vụ vào đây

### UMS_BRUTTO

`string` · —

⚠ **Check:** Workbook says type 'string' with no length; it is an amount and is checked as a number (504, 505) — confirm type and decimals in the official index.xml. — Note vs spec: One note says 'revenue before tax'; Brutto means including VAT (Anh Đức's note is right). Exporting net here breaks 504/505 on every receipt.

**Spec (EN):**

> Total amount across all business transaction types, VAT rates and other distinguishing
> criteria of a process
> The following fields contain information on the respective supply recipient (customer)

**Special features:**

> Please refer to section 33 of the VAT Implementing Ordinance (Umsatzsteuer-Durchführungsverordnung) (invoices for small amounts)

**Ngọc ghi nhận:**

> Tổng doanh thu trước thuế

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> Tổng số loại giao dịch kinh doanh được chỉ định ("GV_TYP"), được phân biệt theo thuế suất bán hàng - bao gồm thuế bán hàng

### KUNDE_NAME

`string` · max 50

**Spec (EN):**

> Customer name

**Dự án Note:**

> Tên khách hàng trên POS

### KUNDE_ID

`string` · max 50

**Spec (EN):**

> Customer number of the customer

**Special features:**

> This field is also to be used to identify an employee, if an employee is the customer.
> The employee’s personnel number or another unique identifier must be entered in this
> case

**Dự án Note:**

> Mã khách hàng được thiết lâp trên BE

**Ngọc ghi nhận:**

> Mã khách hàng

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> đúng, đây là mã khách hàng

### KUNDE_TYP

`string` · max 50

**Spec (EN):**

> This field makes it possible to attribute a purchaser to a particular group (e.g. employees).

**Dự án Note:**

> Nhóm khách hàng được thiết lâp trên BE

**Ngọc ghi nhận:**

> chỉ định khách hàng theo 1 nhóm cụ thể (ví dụ như nhân viên,...)

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> Dạng khách hàng

### KUNDE_STRASSE

`string` · max 60

**Spec (EN):**

> Customer's street name and number

**Dự án Note:**

> Tên đường và số của khách hàng được thiết lâp trên BE

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> Tên đường phố của khách hàng. CÒN kể cả ở máy POS ghi nhận không đưa lên backend cũng phải xuất ra được chứ. SAO Lại chỉ backend?

**Chú Ý:**

> Sao lại mỗi backend?

### KUNDE_PLZ

`string` · max 10

**Spec (EN):**

> Customer’s postcode

**Dự án Note:**

> Mã bưu điện của khách hàng được thiết lâp trên BE

### KUNDE_ORT

`string` · max 62

**Spec (EN):**

> Location of the customer (town/city)

**Dự án Note:**

> Địa chỉ cụ thể của khách hàng được thiết lâp trên BE

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> Địa Danh, chứ không phải địa chỉ cụ thể.

**Chú Ý:**

> Mỗi địa chỉ luôn có
> Tên Đường, SỐ NHÀ
> Mã Bưu Điện , Địa Danh --> Ở đây cần ghi nhận Địa Danh của địa chỉ của khách hàng

### KUNDE_LAND

`string` · max 3

**Spec (EN):**

> Customer’s country code in accordance with ISO 3166 alpha-3 codes

**Special features:**

> You can find further information here: www.iso.org/iso-3166-country-codes.html

**Dự án Note:**

> Mã quốc gia được thiết lâp trên BE

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> DEU

**Hiển thị cụ thể / CHỐT / Kết quả::**

> DEU

### KUNDE_USTID

`string` · max 15

**Spec (EN):**

> Customer’s VAT identification number

**Special features:**

> The VAT identification number is divided into the country code (2 characters) and a serial number (13 characters)

**Dự án Note:**

> Mã số thuế quốc tế của khách hàng thiết lập trên BE

**Ngọc ghi nhận:**

> Mã số thuế quốc tế của khách hàng

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> Có 2 chữ cái bắt đầu và 13 ký tự số phía sau

**Hiển thị cụ thể / CHỐT / Kết quả::**

> Ví dụ: DE123456789123

### BON_NOTIZ

`string` · max 255

**Spec (EN):**

> This field can be used for additional notes.
> Especially when representing processes where it is not possible to represent them as
> slips, the BON_NOTIZ field represents the only field where these processes can be
> specified in more detail, e.g. operators logging on and off

**Dự án Note:**

> Ghi chú trên hóa đơn

**Anh Đức góp ý ( Đừng viết vào cột này ):**

> BON= PHIẾU
> NOTIZ = Ghi chú
>
> Đây là trường thông tin duy nhất có thể sử dụng để ghi chú nhằm mục đích phân biệt chi tiết các hoạt động không được ghi nhận trong các giao dịch, ví dụ như ĐĂNG NHẬP và ĐĂNG XUẤT.
