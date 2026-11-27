# subitems.csv — Bonpos_Zusatzinfo

**Module:** Single records  
**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR + BON_ID, POS_ZEILE  
**Used by checks:** 500 (ZI_UST_SCHLUESSEL); info  
**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `subitems.csv` (DSFinV-K 2.3).

The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).

## Fields

| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |
|---|---|---|---|---|
| `ZI_ART_NR` | string | max 50 | See remarks on the “Bonpos” file’s field ART_NR. | Mã món của món phụ trong combo |
| `ZI_GTIN` | string | max 50 | See remarks on the “Bonpos” file’s field GTIN | GTIN = Global Trade Item Number |
| `ZI_NAME` | string | max 60 | Article text, see remarks on the “Bonpos” file’s field ARTIKELTEXT. |  |
| `ZI_WARENGR_ID` | string | max 40 | See remarks on the “Bonpos” file’s field WARENGR_ID. |  |
| `ZI_WARENGR` | string | max 50 | See remarks on the “Bonpos” file’s field WARENGR. |  |
| `ZI_MENGE` | number | 3 decimals | See remarks on the “Bonpos” file’s field MENGE. |  |
| `ZI_FAKTOR` | number | 3 decimals | See remarks on the “Bonpos” file’s field FAKTOR. |  |
| `ZI_EINHEIT` | string | max 50 | Unit of measurement for the article at the sub-item level (see also the EINHEIT field in |  |
| `ZI_UST_SCHLUESSEL` | number | 0 decimals | ID of the VAT rate (cf. the remarks in section 3.2.6 File: Stamm_USt) |  |
| `ZI_BASISPREIS_BRUTTO` | number | 5 decimals | Gross base price |  |
| `ZI_BASISPREIS_NETTO` ⚠ | number | 5 decimals | Net base price |  |
| `ZI_BASISPREIS_UST` ⚠ | number | 5 decimals | Amount of VAT on the base price |  |

⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.

## Details

### ZI_ART_NR

`string` · max 50

**Spec (EN):**

> See remarks on the “Bonpos” file’s field ART_NR.

**Note:**

> Mã món của món phụ trong combo
> VD: Nhà hàng tạo combo trong đó gồm 2 món A và B
> => Lấy mã món

**Cột 7:**

> ZI= Zusatzinfo (thông tin phụ)

### ZI_GTIN

`string` · max 50

**Spec (EN):**

> See remarks on the “Bonpos” file’s field GTIN

**Cột 7:**

> GTIN = Global Trade Item Number

### ZI_NAME

`string` · max 60

**Spec (EN):**

> Article text, see remarks on the “Bonpos” file’s field ARTIKELTEXT.

### ZI_WARENGR_ID

`string` · max 40

**Spec (EN):**

> See remarks on the “Bonpos” file’s field WARENGR_ID.

### ZI_WARENGR

`string` · max 50

**Spec (EN):**

> See remarks on the “Bonpos” file’s field WARENGR.

### ZI_MENGE

`number` · 3 decimals

**Spec (EN):**

> See remarks on the “Bonpos” file’s field MENGE.

### ZI_FAKTOR

`number` · 3 decimals

**Spec (EN):**

> See remarks on the “Bonpos” file’s field FAKTOR.

### ZI_EINHEIT

`string` · max 50

**Spec (EN):**

> Unit of measurement for the article at the sub-item level (see also the EINHEIT field in
> the “Bonpos” file)

### ZI_UST_SCHLUESSEL

`number` · 0 decimals

**Spec (EN):**

> ID of the VAT rate (cf. the remarks in section 3.2.6 File: Stamm_USt)

### ZI_BASISPREIS_BRUTTO

`number` · 5 decimals

**Spec (EN):**

> Gross base price

### ZI_BASISPREIS_NETTO

`number` · 5 decimals

⚠ **Check:** Workbook spells it 'ZI_ BASISPREIS_NETTO' (stray space).

**Spec (EN):**

> Net base price

### ZI_BASISPREIS_UST

`number` · 5 decimals

⚠ **Check:** Workbook spells it 'ZI_ BASISPREIS_UST' (stray space).

**Spec (EN):**

> Amount of VAT on the base price
