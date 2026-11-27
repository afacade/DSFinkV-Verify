# cashpointclosing.csv — Stamm_Abschluss

**Module:** Master data (Stammdatenmodul)  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR  
**Used by checks:** Z_SE_ZAHLUNGEN / Z_SE_BARZAHLUNGEN → 502, 503; company data in report header  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `cashpointclosing.csv` (DSFinV-K 2.3).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `Z_KASSE_ID` ⚠ | string | — |  | nhiều nơi đang để trống. Còn bên chúng ta thì điền mã thiết bị phần mềm. Cần làm rõ lại chỗ này |
| `Z_ERSTELLUNG` ⚠ | string | — |  | Phần này đang ghi nhận không theo chuẩn. Có cả chiều CH và sang SA |
| `Z_NR` ⚠ | number | — |  | Hiện tại đang làm đúng. |
| `Z_BUCHUNGSTAG` | string | max 25 | The booking date can be given here if it is different from the creation date for the cash | "Das Buchungsdatum kann angegeben werden, wenn dieses vom Erstellungstag des |
| `TAXONOMIE_VERSION` | string | max 10 | The DSFinV-K version used for the cash register closing that is created (cf. proof of | Ghi Phiên bản DsfinV-K đang sử dụng |
| `Z_START_ID` ⚠ | string | max 40 | ID of the start process and hence the process ID of the first process that is included in | ID thao tác phát sinh đầu tiên trong khóa sổ đó |
| `Z_ENDE_ID` ⚠ | string | max 40 | ID of the end process and hence the process ID of the last process that is included in | ID thao tác phát sinh cuối cùng trong khóa sổ đó |
| `NAME` | string | max 60 | The current official name of the company must be given here | Tên công ty |
| `STRASSE` | string | max 60 | The street name and number of the company’s address | Tên đường và số nhà của công ty |
| `PLZ` | string | max 10 | The company’s post code | Mã bưu điện |
| `ORT` | string | max 62 | Location of the company (town/city) | Địa chỉ của công ty (Địa Danh/Thành Phố) |
| `LAND` | string | max 3 | The company’s country code in accordance with ISO 3166 alpha-3 codes Forms/enumeration: e… | Mã quốc gia với 3 ký tự Đức là "DEU" |
| `STNR` | string | max 20 | The company’s tax number | Mã số thuế công ty |
| `USTID` | string | max 15 | The company’s VAT identification number (section 27a of the VAT Act) | Mã số thuế quốc tế |
| `Z_SE_ZAHLUNGEN` ⚠ | number | — | Total amounts of all payment types | -Số,  2 ký tự thập phân, |
| `Z_SE_BARZAHLUNGEN` ⚠ | number | — | Total amount from the “Bar” (cash) payment type, converted into the cash register’s | -Số,  2 ký tự thập phân, |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### Z_KASSE_ID

`string` · —

⚠ **Check:** Key field present in every file. The workbook's 'Short description' cell holds a team note, not the spec text. — Note vs spec: Decision 'leave empty for now' (CHỐT column): Z_KASSE_ID is part of the key of all 20 files. Empty → every row is 'incomplete key' (112) and no closing can be built (105) — nothing else gets checked.

**Ghi chú (trong cột Short description):**

> nhiều nơi đang để trống. Còn bên chúng ta thì điền mã thiết bị phần mềm. Cần làm rõ lại chỗ này

**Note ( A Đức giải thích nội dung ):**

> chỗ này hiển thị ID của thiết bị tạo khóa sổ trên POS

**Chú Ý:**

> 3 hàng này sẽ lặp lại ở nhiều FILE KHÁC trong bản EXPORT DsfinV-K. Do thế các SHEET khác sẽ không lập lại 3 hàng này, mặc dù file export vẫn có.

**Hiển thị cụ thể / CHỐT / Kết quả::**

> Anh Đức muốn trước mắt để trống. Khi nào có các trường thông tin dưới máy ban đầu, lúc đó sẽ hiển thị cái đó trong cột này. ví dụ:
> máy 1
> máy 2

**CukCuk:**

> ID của máy POS tạo khóa sổ

### Z_ERSTELLUNG

`string` · —

⚠ **Check:** Key field present in every file. Must be identical in all 20 files, otherwise rows can't be linked (122).

**Ghi chú (trong cột Short description):**

> Phần này đang ghi nhận không theo chuẩn. Có cả chiều CH và sang SA
> => Bỏ phần CH và SA

**Note ( A Đức giải thích nội dung ):**

> Thời điểm tạo khóa sổ

**Chú Ý:**

> 3 hàng này sẽ lặp lại ở nhiều FILE KHÁC trong bản EXPORT DsfinV-K. Do thế các SHEET khác sẽ không lập lại 3 hàng này, mặc dù file export vẫn có.

**Hiển thị cụ thể / CHỐT / Kết quả::**

> 2016-09-27T19:00:01+02:00
> => BE/Thiết lập chung/ thiết lập giờ

**CukCuk:**

> Thời gian chọn khóa sổ (Ghi nhận ngày và giờ)
> - Bỏ trạng thái thời gian SA, CH

### Z_NR

`number` · —

⚠ **Check:** Key field present in every file.

**Ghi chú (trong cột Short description):**

> Hiện tại đang làm đúng.

**Note ( A Đức giải thích nội dung ):**

> Số khóa sổ trên máy POS

**Chú Ý:**

> 3 hàng này sẽ lặp lại ở nhiều FILE KHÁC trong bản EXPORT DsfinV-K. Do thế các SHEET khác sẽ không lập lại 3 hàng này, mặc dù file export vẫn có.

**CukCuk:**

> Số khóa sổ trên máy POS

### Z_BUCHUNGSTAG

`string` · max 25

**Spec (EN):**

> The booking date can be given here if it is different from the creation date for the cash
> register closing.

**Special features:**

> The content must correspond to the following format: ISO 8601 and RFC3339 (e.g.
> 2016-09-27)
>
> chú ý ghi theo chuẩn ISO này

**Note ( A Đức giải thích nội dung ):**

> "Das Buchungsdatum kann angegeben werden, wenn dieses vom Erstellungstag des
> Kassenabschlusses abweicht." ---> dịch ra là:
> Ngày kiểm toán có thể ghi nhận ở đây, trong trường hợp khác với ngày tạo khóa sổ. ví dụ:
>
> Ngày 01.01.23 bắt đầu phát sinh hóa đơn, khách ngồi đến hết 2h sáng sang ngày 02.01.23. Sau đó 10h sáng kế toán ghi nhận và nhập số liệu vào sổ kiểm toán cùng ngày (thì ngày 02.01.23 gọi là ngày BUCHUNGSTAG). Nhưng quán tận sang ngày 03.01.23 mới khóa sổ.  Ngày khóa sổ là ngày "Z-ERSTELLUNGSTAG"

**CukCuk:**

> Ngày tạo khóa sổ

### TAXONOMIE_VERSION

`string` · max 10

**Spec (EN):**

> The DSFinV-K version used for the cash register closing that is created (cf. proof of
> changes)

**Special features:**

> The basic information for the cash register closing is defined in the following fields

**Note ( A Đức giải thích nội dung ):**

> Ghi Phiên bản DsfinV-K đang sử dụng
> ( ví dụ: DsfinV-K. 5.1)  Chứ đừng ghi mỗi bản 2.3 ở đó. Mà phải tính đến tương lai phát sinh bản mới, thì bản hiện tại của dữ liệu đó cần hiển thị ở đây.

**Hiển thị cụ thể / CHỐT / Kết quả::**

> DsfinV-K 2.3

**CukCuk:**

> Bổ sung phiên bản của Dsfinvk

### Z_START_ID

`string` · max 40

⚠ **Check:** Note vs spec: CukCuk column says 'ID of the first closing number'; the spec means the BON_ID of the first process inside this closing.

**Spec (EN):**

> ID of the start process and hence the process ID of the first process that is included in
> the cash register closing

**Note ( A Đức giải thích nội dung ):**

> ID thao tác phát sinh đầu tiên trong khóa sổ đó

**CukCuk:**

> ID của số khóa sổ đầu tiên

### Z_ENDE_ID

`string` · max 40

⚠ **Check:** Note vs spec: CukCuk column says 'ID of the last closing number'; the spec means the BON_ID of the last process inside this closing.

**Spec (EN):**

> ID of the end process and hence the process ID of the last process that is included in
> the cash register closing.

**Note ( A Đức giải thích nội dung ):**

> ID thao tác phát sinh cuối cùng trong khóa sổ đó

**CukCuk:**

> ID của sô khóa sổ cuối cùng trước khi khóa sổ

### NAME

`string` · max 60

**Spec (EN):**

> The current official name of the company must be given here

**Note ( A Đức giải thích nội dung ):**

> Tên công ty

**Chú Ý:**

> Tại thiết lập thông tin chung trên BE

**CukCuk:**

> Tên công ty

### STRASSE

`string` · max 60

**Spec (EN):**

> The street name and number of the company’s address

**Note ( A Đức giải thích nội dung ):**

> Tên đường và số nhà của công ty

**Chú Ý:**

> Tại thiết lập thông tin chung trên BE

**CukCuk:**

> Tên đường và số nhà của công ty

### PLZ

`string` · max 10

**Spec (EN):**

> The company’s post code

**Note ( A Đức giải thích nội dung ):**

> Mã bưu điện

**Chú Ý:**

> Tại thiết lập thông tin chung trên BE

**CukCuk:**

> Mã bưu điện

### ORT

`string` · max 62

**Spec (EN):**

> Location of the company (town/city)

**Note ( A Đức giải thích nội dung ):**

> Địa chỉ của công ty (Địa Danh/Thành Phố)

**Chú Ý:**

> Tại thiết lập thông tin chung trên BE

**CukCuk:**

> Địa chỉ của công ty (Địa Danh/Thành Phố)

### LAND

`string` · max 3

**Spec (EN):**

> The company’s country code in accordance with ISO 3166 alpha-3 codes Forms/enumeration: e.g. “DEU”, “DNK”, “FRA”, “AUT”, “SWE

**Note ( A Đức giải thích nội dung ):**

> Mã quốc gia với 3 ký tự Đức là "DEU"

**Chú Ý:**

> Trên Backend đang ghi Germany, vẫn có thể để thế, hoặc tốt hơn nữa thì ghi DEUTSCHLAND tức là nước Đức. Đừng có thay đổi gì trên đó cả. Còn việc hiển thị trong báo cáo thì phải ghi là DEU như bên cạnh. -->

**Hiển thị cụ thể / CHỐT / Kết quả::**

> DEU

**CukCuk:**

> Cần bổ sung thông tin mã quốc gia "DEU"

### STNR

`string` · max 20

**Spec (EN):**

> The company’s tax number

**Special features:**

> Either the company’s tax number or its VAT identification number (section 27a of the
> VAT Act) must be given (section 14 (4) no 2 of the VAT Act). The VAT identification
> number is divided into the country code (2 characters) and a serial number (13 characters)

**Note ( A Đức giải thích nội dung ):**

> Mã số thuế công ty

**Chú Ý:**

> Tại thiết lập thông tin chung trên BE

**CukCuk:**

> Mã số thuế công ty

### USTID

`string` · max 15

**Spec (EN):**

> The company’s VAT identification number (section 27a of the VAT Act)

**Special features:**

> Either the company’s tax number or its VAT identification number (section 27a of the
> VAT Act) must be given (section 14 (4) no 2 of the VAT Act). The VAT identification
> number is divided into the country code (2 characters) and a serial number (13 characters)

**Note ( A Đức giải thích nội dung ):**

> Mã số thuế quốc tế

**Chú Ý:**

> Tại thiết lập thông tin chung trên BE

**CukCuk:**

> Mã số thuế quốc tế

### Z_SE_ZAHLUNGEN

`number` · —

⚠ **Check:** No decimals given in the workbook (team note says 2) — take Accuracy from the official index.xml.

**Spec (EN):**

> Total amounts of all payment types

**Note ( A Đức giải thích nội dung ):**

> -Số,  2 ký tự thập phân,
> - Tổng tiền của tất cả các HÌNH THỨC THANH TOÁN

**Hiển thị cụ thể / CHỐT / Kết quả::**

> Hiện tại trên hệ thống thiết lập ví dụ  2,720.00 (của CUKCUK)
> -> theo đối thủ cạnh tranh 2.720,00
> => Trên BE/thiết lập chung/ thiết lập lại dấu (,) (.)

**CukCuk:**

> Tổng tiền của tất cả hình thức thanh toán trên khóa sổ

### Z_SE_BARZAHLUNGEN

`number` · —

⚠ **Check:** No decimals given in the workbook — take Accuracy from the official index.xml.

**Spec (EN):**

> Total amount from the “Bar” (cash) payment type, converted into the cash register’s
> base currency.

**Special features:**

> chú ý việc các nước có 2 loại tiền mặt. Trường hợp này cần xem lại cách hoán đổi hoặc ghi nhận độc lập. vv.

**Note ( A Đức giải thích nội dung ):**

> -Số,  2 ký tự thập phân,
>
> Tổng tiền thanh toán bằng tiền mặt (quy đổi cả tiền ngoại tệ)
>
> - Số tiền được ghi nhận là "BAR" ( tiền mặt) trong máy tính tiền theo loại tiền mặc định.

**CukCuk:**

> Tổng tiền mặt (bao gồm tiền ngoại tệ quy đổi ra đồng tiền chính)
