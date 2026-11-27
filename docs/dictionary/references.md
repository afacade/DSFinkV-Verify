# references.csv — Bon_Referenzen

**Module:** Single records  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + BON_ID, POS_ZEILE (optional)  
**Used by checks:** Storno reference → 529; conditional fields → 113 / 107  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `references.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `REF_TYP` | string | max 20 | Type of reference | Chú ý anh bôi đỏ |
| `REF_NAME` | string | max 40 | Used to provide further details about the type of reference when “ExterneSonstige” is | "Được sử dụng để cung cấp thêm chi tiết về loại tham chiếu khi “ExterneSonstige” được |
| `REF_DATUM` | string | max 30 | Time stamp of the cash register closing which is referred to |  |
| `REF_Z_KASSE_ID` | string | max 50 | ID of the closing cash register which is referred to. |  |
| `REF_Z_NR` | number | 0 decimals | ID of the cash register closing which is referred to |  |
| `REF_BON_ID` | string | max 40 | This field must be completed with the identifier of the process which is referred to |  |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### REF_TYP

`string` · max 20

**Spec (EN):**

> Type of reference
> Forms/enumeration:
> • “ExterneRechnung” (external invoice)
> • “ExternerLieferschein” (external delivery note)
> • “Transaktion” (transaction)
> • “ExterneSonstige” (other external)

**Special features:**

> "Transaktion" is a reference within the DSFinV-K, the other types refer to processes outside the cash register

**Anh Đức ghi chú:**

> Chú ý anh bôi đỏ

### REF_NAME

`string` · max 40

**Spec (EN):**

> Used to provide further details about the type of reference when “ExterneSonstige” is
> selected

**Anh Đức ghi chú:**

> "Được sử dụng để cung cấp thêm chi tiết về loại tham chiếu khi “ExterneSonstige” được
> đã chọn"

### REF_DATUM

`string` · max 30

**Spec (EN):**

> Time stamp of the cash register closing which is referred to

**Special features:**

> This field must only be completed when “Transaktion” is selected as REF_TYP.
> The content must correspond to the following format: ISO 8601 and RFC3339 (e.g.
> 2016-09-27T17:00:01)

### REF_Z_KASSE_ID

`string` · max 50

**Spec (EN):**

> ID of the closing cash register which is referred to.

**Special features:**

> This field must only be completed when “Transaktion” is selected as REF_TYP

### REF_Z_NR

`number` · 0 decimals

**Spec (EN):**

> ID of the cash register closing which is referred to

**Special features:**

> This field must only be completed when “Transaktion” is selected as REF_TYP

### REF_BON_ID

`string` · max 40

**Spec (EN):**

> This field must be completed with the identifier of the process which is referred to

**Special features:**

> If “Transaktion” is selected as REF_TYP, the field must be completed with the original
> BON_ID value. In all other cases, the field must be completed with a criterion which unambiguously identifies the process from the external system (e.g. invoice number)
