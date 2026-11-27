# tse.csv — Stamm_TSE

**Module:** Master data  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + TSE_ID  
**Used by checks:** serial, algorithm, time format, encoding, key, certificate → A6, A7  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `tse.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `TSE_ID` | number | — | Unique ID for a certified technical security system (TSE). The ID allows the unambiguous … | Số này là số nội bộ tăng dần. chỉ được sử dụng để tham chiếu khi khóa sổ ở máy tính tiền. |
| `TSE_SERIAL` | string | max 68 | Serial number of the TSE (corresponds to the hash value of the key contained in the | Số Seri của thiết bị TSE |
| `TSE_SIG_ALGO` ⚠ | string | max 21 | Signature algorithm used by the TSE | Thuật toán chữ ký được sử dụng bởi TSE |
| `TSE_ZEITFORMAT` | string | max 31 | The format used by the TSE for the log time of the securing of the data | cách thứ ghi nhận thời gian đang sai, cần sửa lại |
| `TSE_PD_ENCODING` | string | max 5 | The text encoding of the processData | process data encoding |
| `TSE_PUBLIC_KEY` | string | max 512 | Public key – extracted from the TSE’s certificate – in Base64 encoding | public key của TSE tối đa 512 ký tự sẽ đắp vào đây |
| `TSE_ZERTIFIKAT_I` | string | max 1000 | The TSE’s certificate in Base64 encoding (if there are more than 1,000 characters, then | chứng nhận TSE I  - 1000 kí tự đầu tiên |
| `TSE_ZERTIFIKAT_II` | string | max 1000 | The rest of the certificate, in Base64 encoding (cf. TSE_ZERTIFIKAT_I) | chứng nhận TSE II - 1000 kí tự tiếp theo |
| `TSE_ZERTIFIKAT_III` ⚠ | — | — |  | bắt đầu từ 2001 ký tự |
| `TSE_ZERTIFIKAT_IV` ⚠ | — | — |  | bắt đầu từ 3001 ký tự |
| `TSE_ZERTIFIKAT_V` ⚠ | — | — |  | bắt đầu từ 4001 ký tự |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### TSE_ID

`number` · —

**Spec (EN):**

> Unique ID for a certified technical security system (TSE). The ID allows the unambiguous identification of a TSE and makes it possible to allocate transactions to it. The ID of
> the TSE is only used for referencing purposes within a cash register closing

**Special features:**

> Cụ thể:
> - tạo Table Stamm_TSE
> - Trong đó có chưa các thông tin phần cứng thiết bị TSE
> - Trong bảng đó có các ID nội bộ của database, ( Databasekey, số, và tăng dần)
> - sau đó khi sử dụng ở các TABLE khác thì chỉ cần lấy ID của bảng STAMM_TE này cho vào.
>
> Nó như là số thứ tự của TSE được sử dụng trong hệ thống.
> Nếu nhà hàng chưa bao giờ dùng TSE thì cái đầu tiên có thể là số 1, sau này nếu thiết bị TSE phát sinh có thể số 2, vv. TSE mới sẽ không trùng lập TSE ID với TSE cũ.

**Note ( A Đức Góp ý ):**

> Số này là số nội bộ tăng dần. chỉ được sử dụng để tham chiếu khi khóa sổ ở máy tính tiền.
>
> ( Sở tài chính qua đó sẽ biết được việc NH đã phát sinh khóa sổ ở thiết bị nào, thiết bị cần được xác thực qua các thông tin như TSE này )

**Chú Ý:**

> ID của TSE chỉ sử dụng để phân biệt trong phạm vi của một tổng kết trong báo cáo khóa sổ.

### TSE_SERIAL

`string` · max 68

**Spec (EN):**

> Serial number of the TSE (corresponds to the hash value of the key contained in the
> certificate, in accordance with TR-03153 part 7.5; octet string displayed in hexadecimal
> format)

**Note ( A Đức Góp ý ):**

> Số Seri của thiết bị TSE

**Chú Ý:**

> Seriennummer der TSE (Entspricht laut TR03153 Abschnitt 7.5. dem Hashwert des im Zertifikat enthaltenen Schlüssels; Octet-String in Hexadezimal-Darstellung)

### TSE_SIG_ALGO

`string` · max 21

⚠ **Check:** Workbook lists only SHA224 and SHA256; the spec enumeration continues (SHA384, SHA512, …) — complete it from the official text.

**Spec (EN):**

> Signature algorithm used by the TSE
> Forms/enumeration:
> • ecdsa-plain-SHA224
> • ecdsa-plain-SHA256

**Note ( A Đức Góp ý ):**

> Thuật toán chữ ký được sử dụng bởi TSE

**Chú Ý:**

> Der von der TSE verwendete Signaturalgorithmus

### TSE_ZEITFORMAT

`string` · max 31

**Spec (EN):**

> The format used by the TSE for the log time of the securing of the data

**Special features:**

> Forms/enumeration:
> • “unixTime”
> • “utcTime” = YYMMDDhhmmZ,
> • “utcTimeWithSeconds” = YYMMDDhhmmssZ,
> • “generalizedTime” = YYYYMMDDhhmmssZ,
> • “generalizedTimeWithMilliseconds” = YYYYMMDDhhmmss.fffZ

**Note ( A Đức Góp ý ):**

> cách thứ ghi nhận thời gian đang sai, cần sửa lại

**Chú Ý:**

> Das von der TSE verwendete Format für die Log-Time - ‚unixTime‘, 'utcTime' = YYMMDDhhmmZ, 'utcTimeWithSeconds' = YYMMDDhhmmssZ, 'generalizedTime' = YYYYMMDDhhmmssZ, 'generalizedTimeWithMilliseconds' = YYYYMMDDhhmmss

### TSE_PD_ENCODING

`string` · max 5

**Spec (EN):**

> The text encoding of the processData
> Forms/enumeration:
> • UTF-8
> • ASCII

**Note ( A Đức Góp ý ):**

> process data encoding

**Chú Ý:**

> Text-Encoding der ProcessData (UTF-8 oder ASCII)

### TSE_PUBLIC_KEY

`string` · max 512

**Spec (EN):**

> Public key – extracted from the TSE’s certificate – in Base64 encoding

**Note ( A Đức Góp ý ):**

> public key của TSE tối đa 512 ký tự sẽ đắp vào đây

**Chú Ý:**

> Öffentlicher Schlüssel – ggf. extrahiert aus dem Zertifikat der TSE – in base64-Codierung

### TSE_ZERTIFIKAT_I

`string` · max 1000

**Spec (EN):**

> The TSE’s certificate in Base64 encoding (if there are more than 1,000 characters, then
> only the first 1,000). The certificate can also be proofed for authenticity offline in IDEA
> using trustworthy root certificates

**Special features:**

> Mã chứng nhận sẽ được đáp vào đây. Tính chuẩn chu của mã này có thể được kiểm tra offline bởi phần mềm AUDIT tên IDEA. Phần mềm được Sở tài chính dùng để kiểm tra dữ liệu tính đúng đắn của dữ liệu và thiết bị xác thực TSE.

**Note ( A Đức Góp ý ):**

> chứng nhận TSE I  - 1000 kí tự đầu tiên

**Chú Ý:**

> Erste 1.000 Zeichen des Zertifikats der TSE (in base64-Codierung)

**Hiển thị cụ thể / CHỐT / Kết quả::**

> mã hóa dạng base64

### TSE_ZERTIFIKAT_II

`string` · max 1000

**Spec (EN):**

> The rest of the certificate, in Base64 encoding (cf. TSE_ZERTIFIKAT_I)
> Please note: If additional certificate fields are required (i.e. if the certificate has more
> than 2,000 characters), these can be created as the fields TSE_ZERTIFIKAT_III,
> TSE_ZERTIFIKAT_IV, TSE_ZERTIFIKAT_V, and so on. The description file index.xml
> must also be amended in these cases

**Special features:**

> Nếu các trường chứng chỉ bổ sung được yêu cầu (chứng chỉ > 2.000 ký tự), các trường này có thể được tạo dưới dạng các trường TSE_ZERTIFIKAT_III, TSE_ZERTIFIKAT_IV, TSE_ZERTIFIKAT_V, v.v. Khi đó, một phần bổ sung cho tệp mô tả index.xml cũng phải được thực hiện.

**Note ( A Đức Góp ý ):**

> chứng nhận TSE II - 1000 kí tự tiếp theo

**Chú Ý:**

> Ggf. weitere 1.000 Zeichen des Zertifikats (in base64-Codierung)

### TSE_ZERTIFIKAT_III

`—` · —

⚠ **Check:** No type in the workbook: same as TSE_ZERTIFIKAT_II. Extra parts exist only when the certificate is longer than 2,000 characters; index.xml must declare them.

**Note ( A Đức Góp ý ):**

> bắt đầu từ 2001 ký tự

### TSE_ZERTIFIKAT_IV

`—` · —

⚠ **Check:** See TSE_ZERTIFIKAT_III.

**Note ( A Đức Góp ý ):**

> bắt đầu từ 3001 ký tự

### TSE_ZERTIFIKAT_V

`—` · —

⚠ **Check:** See TSE_ZERTIFIKAT_III.

**Note ( A Đức Góp ý ):**

> bắt đầu từ 4001 ký tự
