# cashregister.csv — Stamm_Kassen

**Module:** Master data  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR  
**Used by checks:** KASSE_SERIENNR = ClientId (A6), 1122; KASSE_BASISWAEH_CODE (A4); 108, 129  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `cashregister.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `KASSE_BRAND` | string | max 50 | The “KASSE_BRAND” field describes the brand name of the cash register used. | hãy điền CUKCUK POS SYSTEM vào đây nhé. |
| `KASSE_MODELL` | string | max 50 | The “KASSE_MODELL” field describes the model name of the cash register used | Hiển thị Modell của hệ thống máy tính tiền. |
| `KASSE_SERIENNR` | string | max 70 | KASSE_SERIENNR is the identifier (serial number) that the respective manufacturer | Serial Number của thiết bị phần cứng. |
| `KASSE_SW_BRAND` | string | max 50 |  | Hiển thị tên phần mềm |
| `KASSE_SW_VERSION` | string | max 50 | This field features the version number of the software being used. | Phiên bản phần mềm của máy tính tiền đang sử dụng |
| `KASSE_BASISWAEH_CODE` | string | max 3 | Base currency for the cash register closing, represented in accordance with ISO 4217 | Đồng tiền mặt mặc định trong hệ thống POS. CHúng ta cần có một thiết lập cho USER chọn đồng tiền mặt mặc định… |
| `KEINE_UST_ZUORDNUNG` | string | max 1 | Activating this field shows that this cash register closing includes transactions for whi… | cột này chứa thông tin : Thuế bán hàng không được xác định ( Ví dụ tạo ra một món ăn, nhưng người dùng chưa t… |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### KASSE_BRAND

`string` · max 50

**Spec (EN):**

> The “KASSE_BRAND” field describes the brand name of the cash register used.

**Note ( A Đức giải thích nội dung ):**

> hãy điền CUKCUK POS SYSTEM vào đây nhé.
>
> - Trường thông tin này thiếu trên phần mềm. cần thiết lập đã.
>
> ví dụ:
> Hersteller: CUKCUK POS System ( thông tin này người dùng cần nhập lúc đầu thiết lập )

**Chú Ý:**

> Tạo một mục về thiết lập thông tin của nhà hàng trên POS (Ví dụ hình bên dưới)

### KASSE_MODELL

`string` · max 50

**Spec (EN):**

> The “KASSE_MODELL” field describes the model name of the cash register used

**Note ( A Đức giải thích nội dung ):**

> Hiển thị Modell của hệ thống máy tính tiền.
>
> - Trường thông tin này thiếu trên phần mềm. cần thiết lập đã.
>
> ví dụ:
> Modell: Varipos250 I5 ( thông tin này người dùng cần nhập lúc đầu thiết lập )

**Chú Ý:**

> Tạo một mục về thiết lập thông tin của nhà hàng trên POS (Ví dụ hình bên dưới)

### KASSE_SERIENNR

`string` · max 70

**Spec (EN):**

> KASSE_SERIENNR is the identifier (serial number) that the respective manufacturer
> gives to the cash register in order to unambiguously identify it. If available, the identification number that is to be reported to the revenue administration as of 1 January 2020
> pursuant to section 146a (4) of the Fiscal Code should be provided here

**Special features:**

> For technical reasons, neither slashes (“/”) nor underscores (“_”) may be used in the serial number of the cash register

**Note ( A Đức giải thích nội dung ):**

> Serial Number của thiết bị phần cứng.
>
> - Trường thông tin này thiếu trên phần mềm. cần thiết lập đã.
>
> ví dụ:
> Serien Nr.: ABCDE1234567 ( thông tin này người dùng cần nhập lúc đầu thiết lập )

### KASSE_SW_BRAND

`string` · max 50

**Note ( A Đức giải thích nội dung ):**

> Hiển thị tên phần mềm

**Chú Ý:**

> Viết đúng như đã ghi bên cạnh -->

**Hiển thị cụ thể / CHỐT / Kết quả::**

> CUKCUK

### KASSE_SW_VERSION

`string` · max 50

**Spec (EN):**

> This field features the version number of the software being used.

**Note ( A Đức giải thích nội dung ):**

> Phiên bản phần mềm của máy tính tiền đang sử dụng

**Chú Ý:**

> Viết đúng như đã ghi bên cạnh -->

**Hiển thị cụ thể / CHỐT / Kết quả::**

> Version: Tablet Service CUKCUK SALE R100
>
> Version: Quick Service CUKCUK Lite R170

### KASSE_BASISWAEH_CODE

`string` · max 3

**Spec (EN):**

> Base currency for the cash register closing, represented in accordance with ISO 4217
> (column: ISO country code)
> Forms/enumeration: e.g. “EUR”, “CHF”

**Special features:**

> All payments in foreign currency are converted into the base currency.
> You can find further information here: https://www.iso.org/iso-4217-currency-codes.html

**Note ( A Đức giải thích nội dung ):**

> Đồng tiền mặt mặc định trong hệ thống POS. CHúng ta cần có một thiết lập cho USER chọn đồng tiền mặt mặc định ma hệ thống sẽ sử dụng là gi. Nếu bây giờ đang để trên BACKEND, thì cũng cần hiển thị hoạc load xuống chỗ thiết lập thông tin ban đầu như đã nói bên trên. ( CHỖ NÀY CUKCUK đang chưa có )

**Chú Ý:**

> Chú ý đây là tiền mặc định, tức là tiền mà không chọn là tiền mặt thì sẽ vẫn là tiền đó. .Nếu bên thụy sỹ có 2 dạng tiền mặt là EU và Swisss Franken thì một trong 2 cần là tiền mặc định

**Hiển thị cụ thể / CHỐT / Kết quả::**

> EUR

### KEINE_UST_ZUORDNUNG

`string` · max 1

**Spec (EN):**

> Activating this field shows that this cash register closing includes transactions for which
> the cash register is unable to perform the relevant allocation for VAT purposes

**Special features:**

> See the comments in section 3.2.6 File: Stamm_USt for further information.

**Note ( A Đức giải thích nội dung ):**

> cột này chứa thông tin : Thuế bán hàng không được xác định ( Ví dụ tạo ra một món ăn, nhưng người dùng chưa thiết lập thuế suất. trong trường hợp này cần hiển thị ở đây ) Có nghĩa là nếu ko thiết lập thuế suất, thì nó ko được là 0% mà phải ghi nhận là chưa thiết lập!!!!!!

**Chú Ý:**

> nếu thiết lập 1 mặt hàng, mà mặt hàng đó chưa được chọn thuế. Thì nó là một dạng ghi nhận bán hàng chưa xác định thuế. Còn phần mềm đang mặc định là những gì không chọn, sẽ là 0% thuế. Điều này cấn sửa lại.
