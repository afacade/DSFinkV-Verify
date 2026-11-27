# businesscases.csv — Z_GV_Typ

**Module:** Cash register closing (Kassenabschlussmodul)  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + GV_TYP, GV_NAME, AGENTUR_ID, UST_SCHLUESSEL  
**Used by checks:** 501, 503, 518  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `businesscases.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `GV_TYP` | string | max 30 | The distinguishing criterion “GV_TYP” can be used to represent different business | Loại hình giao dịch kinh doanh. |
| `GV_NAME` | string | max 40 | Additional descriptions can be defined here for the purpose of differentiating and subdiv… | Tên loại hình giao dịch |
| `AGENTUR_ID` | number | 0 decimals | Attribution of business transaction types (GV_TYP) to agency revenues, broken down | chú ý phần này đã miêu tả ở sheet "pa.csv". |
| `UST_SCHLUESSEL` | number | 0 decimals | ID of the VAT rate, as described in the remarks in section 3.2.6 File: Stamm_USt. | chú ý phần này đã miêu tả ở sheet "vat.csv". |
| `Z_UMS_BRUTTO` | number | 5 decimals | Total of the attributed business transaction types (“GV_TYP”), broken down by VAT | Tiền doanh thu SAU THUẾ trong khóa sổ |
| `Z_UMS_NETTO` | number | 5 decimals | Total of the attributed business transaction types (“GV_TYP”), broken down by VAT | Tiền doanh thu TRƯỚC THUẾ trong khóa sổ |
| `Z_UST` | number | 5 decimals | Amount of VAT that relates to the respective VAT rate | Tiền THUẾ trong doanh thu khóa sổ |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### GV_TYP

`string` · max 30

**Spec (EN):**

> The distinguishing criterion “GV_TYP” can be used to represent different business
> transaction types with different forms at the position level; this allows them to be added
> up for the later booking.
> Further details are contained in Annex C

**Special features:**

> Chú ý:
>
> Danh sách và tên đặt các loại giao dịch được ghi mẫu ở trang 47 trong tài liệu DSFINV-K2.3 PDF. ( bản tiếng đức )
> ở bản tiếng anh ở trang 48

**Note ( A Đức giải thích nội dung ):**

> Loại hình giao dịch kinh doanh.
>
> GV= Geschäftvorfall = Việc Kinh doanh
> Typ= Dạng, Kiểu, Trường Hợp
>
> Tất cả các phần này buộc B.A xem kỹ lại, vì rất nhiều tính năng đang chưa có như chai lọ, hoặc các phần liên quan đến phiếu VOUCHER, rồi phiếu đặt cọc. vv
>
> Sở tài chính sẽ dựa trên thông tin này để biết đây là dạng phiếu biên lai gì (  Biên lai Phiếu hủy, biên lai phiếu bán hàng, biên lai đặt cọc, biên lai hoàn tiền, thu nợ, biên lai chứng nhận thu tiền mặt hay là phiếu biên lai chi tiền mặt trong két.... vv)
>
> Cần thiết phải dịch các TYPE này ra để hiểu mục đích ghi nhận

**Chú Ý:**

> các biên lai cần phải dịch anh đã để sẵn trong ảnh này:
>
> Umsatz --> ghi typ là UMSATZ nếu đó là Doanh Thu
> Pfand --> ghi PFAND nếu nó là tiền đặt cọc cho chai lọ lúc mua hàng
>
> PfandRueckzahlung --> Trả lại tiền cọc khi khách mang chai lọ quay lại quán trả chai và nhận lại tiền. Đó là tiền hồi khi thu chai lọ về.
>
> Rabatt .--> khuyến mại
>
> vv.... xem ảnh chi tiết bằng tiếng anh bên cạnh

### GV_NAME

`string` · max 40

**Spec (EN):**

> Additional descriptions can be defined here for the purpose of differentiating and subdividing business transaction types (GV_TYP). You can find additional information in Annex C (Individualisation or further subcategorisation of the business transaction types).

**Note ( A Đức giải thích nội dung ):**

> Tên loại hình giao dịch

**Chú Ý:**

> Tìm hiểu thêm về tên loại hình giao dịch. Có trong file PDF DSFinV-K 2.3   ( Anh Đức copy bên trên - Ảnh -)

### AGENTUR_ID

`number` · 0 decimals

**Spec (EN):**

> Attribution of business transaction types (GV_TYP) to agency revenues, broken down
> by agency (AGENTUR_ID)

**Special features:**

> If the field is filled with 0, the respective business transaction types are attributed to the
> company itself (= no agency reference)

**Note ( A Đức giải thích nội dung ):**

> chú ý phần này đã miêu tả ở sheet "pa.csv".

**Chú Ý:**

> Nếu trường được điền bằng 0, các loại giao dịch kinh doanh tương ứng được quy cho doanh nghiệp đang thực hiện

### UST_SCHLUESSEL

`number` · 0 decimals

**Spec (EN):**

> ID of the VAT rate, as described in the remarks in section 3.2.6 File: Stamm_USt.

**Note ( A Đức giải thích nội dung ):**

> chú ý phần này đã miêu tả ở sheet "vat.csv".

### Z_UMS_BRUTTO

`number` · 5 decimals

**Spec (EN):**

> Total of the attributed business transaction types (“GV_TYP”), broken down by VAT
> rate, including VAT

**Note ( A Đức giải thích nội dung ):**

> Tiền doanh thu SAU THUẾ trong khóa sổ

### Z_UMS_NETTO

`number` · 5 decimals

**Spec (EN):**

> Total of the attributed business transaction types (“GV_TYP”), broken down by VAT
> rate, excluding VAT

**Note ( A Đức giải thích nội dung ):**

> Tiền doanh thu TRƯỚC THUẾ trong khóa sổ

### Z_UST

`number` · 5 decimals

**Spec (EN):**

> Amount of VAT that relates to the respective VAT rate

**Note ( A Đức giải thích nội dung ):**

> Tiền THUẾ trong doanh thu khóa sổ
