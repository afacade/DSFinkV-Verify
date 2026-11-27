# slaves.csv — Stamm_Terminals

**Module:** Master data  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + TERMINAL_ID  
**Used by checks:** TERMINAL_SERIENNR = ClientId for terminal receipts → 511  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `slaves.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `TERMINAL_ID` | string | max 50 | Unique ID for a cash register The ID allows unambiguous identification of the cash regist… | ID của máy tính tiền kết nối trên phần mềm |
| `TERMINAL_BRAND` | string | max 50 | The “TERMINAL_BRAND” field shows the brand/manufacturer name of the slave cash | Tên thiết bị Phụ |
| `TERMINAL_MODELL` | string | max 50 | This field shows the model of the slave cash register being used. | Modell thiết bị phụ |
| `TERMINAL_SERIENNR` | string | max 70 | This field is for the slave cash register’s identification number (ID) assigned by the ma… | Số seri của thiết bị phụ |
| `TERMINAL_SW_BRAND` | string | max 50 | This field features the name of the software used within the slave cash register. | Tên phần mềm --> Chỉ ghi đúng CUKCUK to thôi nhé |
| `TERMINAL_SW_VERSION` | string | max 50 | This field features the version number of the software used in the slave cash register. | Phiên bản phần mềm của máy tính tiền đang sử dụng (R105.10.1) |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### TERMINAL_ID

`string` · max 50

**Spec (EN):**

> Unique ID for a cash register The ID allows unambiguous identification of the cash register and enables processes to be allocated to a cash register. It is only used for referencing purposes within a cash register closing.

**Note ( A Đức Góp ý ):**

> ID của máy tính tiền kết nối trên phần mềm

**Chú Ý:**

> CHU Ý:
> Trong file này là ghi nhận các thông tin của máy thiết bị phụ. Chứ không phải thiết bị chính.  Thiết bị phụ cũng có các thông sô kỹ thuật và cần được ghi nhận. Thiết bị chính là thiết bị có server và client chạy. Thiết bị phụ là thiết bị chỉ có client chạy, để có thể truy cập vào thiết bị chính.
>
> Phần mềm chúng ta không quy định đâu là chính, đâu là phụ, nhưng việc này lại cần thiết để xác minh ghi nhận từ máy nào.  Cột này mục đích của họ muốn biết là nếu có giao dịch phát sinh, ( ví dụ khóa sổ), thì họ muốn biết được ông khóa sổ trên thiết bị nào. Chính vì thế cần mã TERMINAL ID.
>
> Nến mỗi máy đều có một TERMINAL ID.

### TERMINAL_BRAND

`string` · max 50

**Spec (EN):**

> The “TERMINAL_BRAND” field shows the brand/manufacturer name of the slave cash
> register used

**Note ( A Đức Góp ý ):**

> Tên thiết bị Phụ

**Chú Ý:**

> Trường thông tin này chưa thiết lập, cần giống như thiết bị chính cần thiết lập đã.

### TERMINAL_MODELL

`string` · max 50

**Spec (EN):**

> This field shows the model of the slave cash register being used.

**Note ( A Đức Góp ý ):**

> Modell thiết bị phụ

**Chú Ý:**

> Trường thông tin này chưa thiết lập, cần giống như thiết bị chính cần thiết lập đã.

### TERMINAL_SERIENNR

`string` · max 70

**Spec (EN):**

> This field is for the slave cash register’s identification number (ID) assigned by the manufacturer to the cash register in order to unambiguously identify it.

**Note ( A Đức Góp ý ):**

> Số seri của thiết bị phụ

**Chú Ý:**

> Trường thông tin này chưa thiết lập, cần giống như thiết bị chính cần thiết lập đã.

**Hiển thị cụ thể / CHỐT / Kết quả::**

> SN: 12345678

### TERMINAL_SW_BRAND

`string` · max 50

**Spec (EN):**

> This field features the name of the software used within the slave cash register.

**Note ( A Đức Góp ý ):**

> Tên phần mềm --> Chỉ ghi đúng CUKCUK to thôi nhé

**Chú Ý:**

> chú ý là ghi CUKCUK thôi chứ đừng có server với sale gì ở đây cả.

**Hiển thị cụ thể / CHỐT / Kết quả::**

> CUKCUK

### TERMINAL_SW_VERSION

`string` · max 50

**Spec (EN):**

> This field features the version number of the software used in the slave cash register.

**Note ( A Đức Góp ý ):**

> Phiên bản phần mềm của máy tính tiền đang sử dụng (R105.10.1)

**Chú Ý:**

> ghi đúng như ghi bên cạnh.
>
> Có việc cần chú ý là: Trên hệ thống của chúng ta đang không đồng nhất về mặt phiên bản cũng như về mặt tiến độ và tên từng bản. Thế nên chỗ này không thể ghi lúc là Server rồi lúc thì ghi là sale.vv. Chạy bản nào là bản đó luôn. Còn QS và TS nữa chứ.

**Hiển thị cụ thể / CHỐT / Kết quả::**

> CUKCUK SALE TS - R.106.1.1.2
