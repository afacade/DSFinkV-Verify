# location.csv — Stamm_Orte

**Module:** Master data  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR  
**Used by checks:** exactly one row per closing → 108, 129  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `location.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `LOC_NAME` | string | max 60 | Name of the business premises/branch | Tên cơ sở/chi nhánh kinh doanh  (Tên nhà hàng..) |
| `LOC_STRASSE` | string | max 60 | Street name and number of the business premises/branch | Tên đường và số nhà của cơ sở/chi nhánh kinh doanh |
| `LOC_PLZ` | string | max 10 | Postcode of the business premises/branch | Mã bưu điện của cơ sở/chi nhánh kinh doanh |
| `LOC_ORT` | string | max 62 | Location of the business premises/branch (town/city) | Đây không phải địa chỉ, mà là ĐỊA DANH. ví dụ: |
| `LOC_LAND` | string | max 3 | Country code of the business premises/branch in accordance with the ISO 3166 alpha-3 | Mã quốc gia của cơ sở/chi nhánh kinh doanh theo ISO 3166 alpha-3 |
| `LOC_USTID` | string | max 15 | The business premises/branch’s VAT identification number (section 27a of the VAT Act) | Mã số thuế quốc tế - ví dụ : ( xem ảnh bên cạnh ) |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### LOC_NAME

`string` · max 60

**Spec (EN):**

> Name of the business premises/branch

**Note ( A Đức giải thích nội dung ):**

> Tên cơ sở/chi nhánh kinh doanh  (Tên nhà hàng..)
> ví dụ:  The Bless Restaurant ( hãy lấy tên mà họ ghi trên phiếu và ghi trên backend )

**Chú Ý:**

> Tên nhà hàng khác với tên tên Doanh nghiệp. ví dụ:
>
> Tên Nhà hàng : The Bless Restaurant
> Tên Doanh Nghiệp Đăng ký trên giấy Kinh Doanh:
>
> The Bless Gastro TNHH
> Hausvogteipl. 10
> 10117 Berlin

**Hiển thị cụ thể / CHỐT / Kết quả::**

> Hiển thị tên nhà hàng

### LOC_STRASSE

`string` · max 60

**Spec (EN):**

> Street name and number of the business premises/branch

**Special features:**

> hiện tại đường phố số nhà đang tách riêng, xem thực hiện thế nào, nếu chưa thực hiện được, Cho mỗi tên đường vào trước.

**Note ( A Đức giải thích nội dung ):**

> Tên đường và số nhà của cơ sở/chi nhánh kinh doanh

**Hiển thị cụ thể / CHỐT / Kết quả::**

> Điền tên đường của quán vào đây, sau đó cho số nhà đứng sau. Không có dấu phẩy.

**Cột 11:**

> Tên đường và số nhà sẽ điền vào một cột Loc_Strasse

### LOC_PLZ

`string` · max 10

**Spec (EN):**

> Postcode of the business premises/branch

**Note ( A Đức giải thích nội dung ):**

> Mã bưu điện của cơ sở/chi nhánh kinh doanh

### LOC_ORT

`string` · max 62

**Spec (EN):**

> Location of the business premises/branch (town/city)

**Note ( A Đức giải thích nội dung ):**

> Đây không phải địa chỉ, mà là ĐỊA DANH. ví dụ:
> - hanoi
> - Hưng yên
> ( Nó có thể là thành phố, tỉnh thành, huyện, vv)
>
> - hiện tại trường thông tin này chưa ghi nhận --> phải ghi la ORT

**Chú Ý:**

> Từ đứng phía sau mã bưu điện luôn được gọi là ORT ( Tức là địa danh).  Thế nên nếu chúng ta cứ làm "Quận, Huyện, Tỉnh, Thành phố" thì coi như là sai rồi. Mà chỉ cần ghi là địa danh, còn họ điền gì vào là họ tự biết. Lấy thông tin này làm ORT.

### LOC_LAND

`string` · max 3

**Spec (EN):**

> Country code of the business premises/branch in accordance with the ISO 3166 alpha-3
> codes

**Special features:**

> - hiện tại đang ghi Germany. nhưng thực ra phải ghi theo chuẩn  ISO 3166 alpha 3. --> DEU

**Note ( A Đức giải thích nội dung ):**

> Mã quốc gia của cơ sở/chi nhánh kinh doanh theo ISO 3166 alpha-3

**Chú Ý:**

> Các nhà hàng ở Đức thì để DEU

**Hiển thị cụ thể / CHỐT / Kết quả::**

> DEU

**Cột 11:**

> Theo thiết lập trên BE là tên quốc gia Germany.

### LOC_USTID

`string` · max 15

**Spec (EN):**

> The business premises/branch’s VAT identification number (section 27a of the VAT Act)

**Special features:**

> he VAT identification number is divided into the country code (2 characters) and a serial number (13 characters)

**Note ( A Đức giải thích nội dung ):**

> Mã số thuế quốc tế - ví dụ : ( xem ảnh bên cạnh )
>
> DE12354678

**Chú Ý:**

> Mã số thuế quốc tế luôn bắt đầu bằng DE nếu nó là mã số quốc tế của Đức. DE là chữ viết tắt của chứ "DEUTSCHLAND" tức là nước Đức.  Chú ý mã số thuế quốc gia này chỉ có thể điền 1 lần duy nhất từ BACKEND. Nếu mã số thuế quốc gia này đã được điền 1 lần, thì chỉ có thể thay đổi qua hệ thông DMS. Vì các số thuế đó cần kiểm tra và xác nhận trước khi ghi vào hệ thống.
> Khác với mã số thuế doanh nghiệp, mã số thuế quốc gia cần phải xin, các cơ quan mới gửi số thuế này về.  Thường sẽ cần nếu khách hàng cần hóa đơn cho quốc gia khối châu âu. Trong trường hợp này, họ cần xuất hóa đơn không có giá trị gia tăng. ( Tính năng này chúng ta chưa đáp ứng trên phần mềm) - Tính năng bán hàng cho người trong khối EU
