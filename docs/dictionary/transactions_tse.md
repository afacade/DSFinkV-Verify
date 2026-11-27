# transactions_tse.csv — TSE_Transaktionen

**Module:** Single records  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + BON_ID, TSE_ID, TSE_TANR  
**Used by checks:** all signature inputs → A5, A6 (512–517, 524, 528, 1307)  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `transactions_tse.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `TSE_ID` ⚠ | number | 0 decimals | The ID of the TSE used for a transaction (cf. Stamm_TSE.csv). | ID duy nhất của khóa sổ, mà là số tự nhiên |
| `TSE_TANR` | number | 0 decimals | The transaction number of the transaction. | Lấy từ TSE trả ra |
| `TSE_TA_START` ⚠ | string | max 30 | The TSE log time of the StartTransaction operation in accordance with BSI TR-03153 / | FromDate của KHóa sổ |
| `TSE_TA_ENDE` ⚠ | string | max 30 | The TSE log time of the FinishTransaction operation in accordance with BSI TR-03153 / | ToDate của Khóa sổ |
| `TSE_TA_VORGANGSART` | string | max 30 | The process type of the FinishTransaction operation (see Annex I) |  |
| `TSE_TA_SIGZ` | number | 0 decimals | The signature counter of the FinishTransaction operation |  |
| `TSE_TA_SIG` | string | max 512 | The signature of the FinishTransaction operation in Base64 encoding |  |
| `TSE_TA_FEHLER` | string | max 200 | Freeform text field for describing problems in the communication between the recordkeepin… | Trường thông tin duy nhất để ghi nhận sự cố khi TSE và thiết bị ghi nhận bị trực trặc |
| `TSE_VORGANGSDATEN` | string | — | The data of the process (processData) which has been sent to the TSE can be represented h… |  |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### TSE_ID

`number` · 0 decimals

⚠ **Check:** Note vs spec: Note maps it to the closing number (Z000023 → 23). The spec: TSE_ID must reference a row in tse.csv → otherwise 524 on every receipt.

**Spec (EN):**

> The ID of the TSE used for a transaction (cf. Stamm_TSE.csv).

**Note:**

> ID duy nhất của khóa sổ, mà là số tự nhiên
> Dùng số khóa sổ => Map sang
> Vd: Z000023 => 23

### TSE_TANR

`number` · 0 decimals

**Spec (EN):**

> The transaction number of the transaction.

**Note:**

> Lấy từ TSE trả ra

### TSE_TA_START

`string` · max 30

⚠ **Check:** Note vs spec: Note says 'FromDate of the closing'. The spec: the TSE's own log time of StartTransaction, format YYYY-MM-DDThh:mm:ss.fffZ.

**Spec (EN):**

> The TSE log time of the StartTransaction operation in accordance with BSI TR-03153 /
> BSI TR-03151. The time of the securing of the start of the transaction (log time) is returned by the TSE when it is signed. It must be represented in the format YYYY-MMDDThh:mm:ss.fffZ, in accordance with the specifications of ISO 8601

**Note:**

> FromDate của KHóa sổ

### TSE_TA_ENDE

`string` · max 30

⚠ **Check:** Note vs spec: Note says 'ToDate of the closing'. The spec: the TSE's own log time of FinishTransaction (YYYY-MM-DDThh:mm:ss.fffZ). It is part of the signed data → a closing date here makes every signature fail (517).

**Spec (EN):**

> The TSE log time of the FinishTransaction operation in accordance with BSI TR-03153 /
> BSI TR-03151. The time of the securing of the end of the transaction (log time) is returned by the TSE when it is signed. It must be represented in the format YYYY-MMDDThh:mm:ss.fffZ in accordance with the specifications of ISO 8601

**Note:**

> ToDate của Khóa sổ

### TSE_TA_VORGANGSART

`string` · max 30

**Spec (EN):**

> The process type of the FinishTransaction operation (see Annex I)

### TSE_TA_SIGZ

`number` · 0 decimals

**Spec (EN):**

> The signature counter of the FinishTransaction operation

### TSE_TA_SIG

`string` · max 512

**Spec (EN):**

> The signature of the FinishTransaction operation in Base64 encoding

### TSE_TA_FEHLER

`string` · max 200

**Spec (EN):**

> Freeform text field for describing problems in the communication between the recordkeeping system and the TSE

**Anh Đức góp ý:**

> Trường thông tin duy nhất để ghi nhận sự cố khi TSE và thiết bị ghi nhận bị trực trặc

### TSE_VORGANGSDATEN

`string` · —

**Spec (EN):**

> The data of the process (processData) which has been sent to the TSE can be represented here (optional). This makes it easier for the manufacturer and the revenue administration to trace errors.
> Leading and trailing space characters are not permissible
