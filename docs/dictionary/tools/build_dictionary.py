"""Build docs/dictionary/*.md and dsfinvk-2.3-fields.csv from the team workbook.

Usage: python3 build_dictionary.py <DSFinV-K_V_2_3.xlsx> <output-dir>
Needs: openpyxl
"""
import json, re, csv, sys

def load_xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True)
    out = {}
    for ws in wb.worksheets:
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        if not rows: continue
        fields = []
        for r in rows[1:]:
            if r and r[0] not in (None, "", " "):
                fields.append({"cells": [(str(v).strip() if v is not None else None) for v in r[:12]]})
        out[ws.title] = {"sheet": ws.title, "header": list(rows[0][:12]), "fields": fields,
                         "images": len(getattr(ws, "_images", []))}
    return out
src, outdir = sys.argv[1], sys.argv[2]
sheets = load_xlsx(src) if src.endswith('.xlsx') else {s['sheet']: s for s in json.load(open(src))}

FILES = [  # (csv, spec table, module, extra key, used by checks)
 ("cashpointclosing.csv","Stamm_Abschluss","Master data (Stammdatenmodul)","—","Z_SE_ZAHLUNGEN / Z_SE_BARZAHLUNGEN → 502, 503; company data in report header"),
 ("location.csv","Stamm_Orte","Master data","—","exactly one row per closing → 108, 129"),
 ("cashregister.csv","Stamm_Kassen","Master data","—","KASSE_SERIENNR = ClientId (A6), 1122; KASSE_BASISWAEH_CODE (A4); 108, 129"),
 ("slaves.csv","Stamm_Terminals","Master data","TERMINAL_ID","TERMINAL_SERIENNR = ClientId for terminal receipts → 511"),
 ("pa.csv","Stamm_Agenturen","Master data","AGENTUR_ID","agency business; 109"),
 ("vat.csv","Stamm_USt","Master data","UST_SCHLUESSEL","rate per VAT id → 500, 526, 527, 9509"),
 ("tse.csv","Stamm_TSE","Master data","TSE_ID","serial, algorithm, time format, encoding, key, certificate → A6, A7"),
 ("businesscases.csv","Z_GV_Typ","Cash register closing (Kassenabschlussmodul)","GV_TYP, GV_NAME, AGENTUR_ID, UST_SCHLUESSEL","501, 503, 518"),
 ("payment.csv","Z_Zahlart","Cash register closing","ZAHLART_TYP, ZAHLART_NAME","502, 519, 520"),
 ("cash_per_currency.csv","Z_Waehrungen","Cash register closing","ZAHLART_WAEH","521, 522, 523"),
 ("transactions.csv","Bonkopf","Single records (Einzelaufzeichnungsmodul)","BON_ID","BON_TYP (Beleg → 504–509), BON_STORNO → 529, TERMINAL_ID → 511, UMS_BRUTTO → 504, 505"),
 ("transactions_vat.csv","Bonkopf_USt","Single records","BON_ID, UST_SCHLUESSEL","501, 504, 508, 509, 518; processData tax part (A5)"),
 ("allocation_groups.csv","Bonkopf_AbrKreis","Single records","BON_ID, ABRECHNUNGSKREIS","info only"),
 ("datapayment.csv","Bonkopf_Zahlarten","Single records","BON_ID, ZAHLART_TYP, ZAHLART_NAME, ZAHLWAEH_CODE","505, 519–523, 1305; processData payment part (A5)"),
 ("references.csv","Bon_Referenzen","Single records","BON_ID, POS_ZEILE (optional)","Storno reference → 529; conditional fields → 113 / 107"),
 ("transactions_tse.csv","TSE_Transaktionen","Single records","BON_ID, TSE_ID, TSE_TANR","all signature inputs → A5, A6 (512–517, 524, 528, 1307)"),
 ("lines.csv","Bonpos","Single records","BON_ID, POS_ZEILE","MENGE, FAKTOR, STK_BR → 507, 1306; INHAUS → 9509"),
 ("lines_vat.csv","Bonpos_USt","Single records","BON_ID, POS_ZEILE, UST_SCHLUESSEL","507, 508, 509"),
 ("itemamounts.csv","Bonpos_Preisfindung","Single records","BON_ID, POS_ZEILE, TYP, UST_SCHLUESSEL","506, 1302"),
 ("subitems.csv","Bonpos_Zusatzinfo","Single records","BON_ID, POS_ZEILE","500 (ZI_UST_SCHLUESSEL); info"),
]
FLAGS = {  # (file, field) -> note about the workbook itself
 ("cashpointclosing.csv","Z_KASSE_ID"): "Key field present in every file. The workbook's 'Short description' cell holds a team note, not the spec text.",
 ("cashpointclosing.csv","Z_ERSTELLUNG"): "Key field present in every file. Must be identical in all 20 files, otherwise rows can't be linked (122).",
 ("cashpointclosing.csv","Z_NR"): "Key field present in every file.",
 ("cashpointclosing.csv","Z_SE_ZAHLUNGEN"): "No decimals given in the workbook (team note says 2) — take Accuracy from the official index.xml.",
 ("cashpointclosing.csv","Z_SE_BARZAHLUNGEN"): "No decimals given in the workbook — take Accuracy from the official index.xml.",
 ("transactions.csv","UMS_BRUTTO"): "Workbook says type 'string' with no length; it is an amount and is checked as a number (504, 505) — confirm type and decimals in the official index.xml.",
 ("transactions.csv","BON_START"): "Spec: 'generally given in local time' → a zone-less value here is expected; 1100 is informative for this field.",
 ("datapayment.csv","ZAHLWAEH_BETRAG"): "The description in the workbook ('Amount in the base currency…') belongs to BASISWAEH_BETRAG, and the BASISWAEH_BETRAG row is missing. In the spec ZAHLWAEH_BETRAG = amount in the foreign currency, BASISWAEH_BETRAG = amount in base currency. Both are needed (A4, A5).",
 ("lines.csv","POS_TERMINAL_ID"): "Listed in this 2.3 workbook; one vendor doc says it was removed with 2.3 — check the official 2.3 index.xml.",
 ("vat.csv","UST_SCHLUESSEL"): "Team note '11 = 19 %, 12 = 7 %' fits the historic ids: in H2 2020 ids 1/2 carried 16 %/5 % and 11/12 the earlier 19 %/7 %. processData container = last digit (A5).",
 ("tse.csv","TSE_SIG_ALGO"): "Workbook lists only SHA224 and SHA256; the spec enumeration continues (SHA384, SHA512, …) — complete it from the official text.",
 ("tse.csv","TSE_ZERTIFIKAT_III"): "No type in the workbook: same as TSE_ZERTIFIKAT_II. Extra parts exist only when the certificate is longer than 2,000 characters; index.xml must declare them.",
 ("tse.csv","TSE_ZERTIFIKAT_IV"): "See TSE_ZERTIFIKAT_III.",
 ("tse.csv","TSE_ZERTIFIKAT_V"): "See TSE_ZERTIFIKAT_III.",
 ("subitems.csv","ZI_BASISPREIS_NETTO"): "Workbook spells it 'ZI_ BASISPREIS_NETTO' (stray space).",
 ("subitems.csv","ZI_BASISPREIS_UST"): "Workbook spells it 'ZI_ BASISPREIS_UST' (stray space).",
}

CONFLICT = {  # team note / decision that contradicts the spec -> what the verifier will report
 ("cashpointclosing.csv","Z_KASSE_ID"): "Decision 'leave empty for now' (CHỐT column): Z_KASSE_ID is part of the key of all 20 files. Empty → every row is 'incomplete key' (112) and no closing can be built (105) — nothing else gets checked.",
 ("cashpointclosing.csv","Z_START_ID"): "CukCuk column says 'ID of the first closing number'; the spec means the BON_ID of the first process inside this closing.",
 ("cashpointclosing.csv","Z_ENDE_ID"): "CukCuk column says 'ID of the last closing number'; the spec means the BON_ID of the last process inside this closing.",
 ("transactions.csv","UMS_BRUTTO"): "One note says 'revenue before tax'; Brutto means including VAT (Anh Đức's note is right). Exporting net here breaks 504/505 on every receipt.",
 ("transactions.csv","BON_STORNO"): "Note says CukCuk doesn't set this yet; the spec requires '0' or '1' in every row → 113 if empty.",
 ("transactions_tse.csv","TSE_ID"): "Note maps it to the closing number (Z000023 → 23). The spec: TSE_ID must reference a row in tse.csv → otherwise 524 on every receipt.",
 ("transactions_tse.csv","TSE_TA_START"): "Note says 'FromDate of the closing'. The spec: the TSE's own log time of StartTransaction, format YYYY-MM-DDThh:mm:ss.fffZ.",
 ("transactions_tse.csv","TSE_TA_ENDE"): "Note says 'ToDate of the closing'. The spec: the TSE's own log time of FinishTransaction (YYYY-MM-DDThh:mm:ss.fffZ). It is part of the signed data → a closing date here makes every signature fail (517).",
 ("lines.csv","FAKTOR"): "'Dự Án' note says 'selling price'; it is the reference quantity of the price (Anh Đức's note is right). Wrong value breaks 507.",
 ("datapayment.csv","ZAHLWAEH_CODE"): "Example 'VNĐ' is not an ISO 4217 code; the code is 'VND' (else 120 / 1607).",
}
for k, v in CONFLICT.items():
    FLAGS[k] = ("Note vs spec: " + v) if k not in FLAGS else (FLAGS[k] + " — Note vs spec: " + v)

VI_CHARS = re.compile(r"[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I)
def clean(v):
    if v is None: return None
    v = v.replace("_x0002_", "").replace("\r", "")
    v = re.sub(r"[ \t]+\n", "\n", v)
    v = re.sub(r"\n{3,}", "\n\n", v).strip()
    return v or None
def norm_name(n): return re.sub(r"\s+", "", n)
def parse_len(typ, ln):
    if ln is None: return (None, None, "—")
    s = str(ln).strip()
    m = re.match(r"^(\d+)\s*decimal places$", s)
    if m: return (None, int(m.group(1)), f"{m.group(1)} decimals")
    m = re.match(r"^(?:max\s*)?(\d+)(?:\.0)?$", s)
    if m: return (int(m.group(1)), None, f"max {m.group(1)}")
    return (None, None, s)
def first_line(v, n=110):
    if not v: return ""
    l = v.split("\n")[0].strip()
    return (l[:n-1] + "…") if len(l) > n else l
def md_cell(v): return (v or "").replace("|", "\\|")
def quote(v): return "\n".join("> " + l if l else ">" for l in v.split("\n"))

rows_csv = []
index_rows = []
for fname, table, module, extra_key, checks in FILES:
    s = sheets[fname]
    hdr = [clean(h) if h and h.strip() else None for h in s['header']]
    fields = []
    for f in s['fields']:
        c = [clean(x) for x in f['cells']]
        name = norm_name(c[0])
        typ = c[1]
        mx, dec, ltxt = parse_len(typ, c[2])
        desc = c[3]; spec = c[4]
        desc_en = desc if desc and not VI_CHARS.search(desc) else None
        notes = []
        if desc and not desc_en: notes.append(("Ghi chú (trong cột Short description)", desc))
        for i in range(5, len(c)):
            if c[i]:
                label = hdr[i] if i < len(hdr) and hdr[i] else f"Cột {i+1}"
                notes.append((label, c[i]))
        vi_short = first_line(notes[0][1]) if notes else ""
        fields.append(dict(name=name, typ=typ or "—", ltxt=ltxt, mx=mx, dec=dec, desc_en=desc_en, spec=spec, notes=notes, vi_short=vi_short, flag=FLAGS.get((fname, name))))
        rows_csv.append({"file": fname, "field": name, "type": typ or "", "max_length": mx or "", "decimals": "" if dec is None else dec,
                         "description_en": desc_en or "", "special_features": spec or "", "meaning_vi": notes[0][1] if notes else "",
                         "workbook_issue": FLAGS.get((fname, name), "")})
    base = fname.replace(".csv", "")
    out = []
    out.append(f"# {fname} — {table}\n")
    out.append(f"**Module:** {module}  \n**Key:** Z_KASSE_ID, Z_ERSTELLUNG, Z_NR" + ("" if extra_key == "—" else f" + {extra_key}") + "  \n"
               f"**Used by checks:** {checks}  \n**Source:** team workbook *DSFinV-K_V_2_3.xlsx*, sheet `{fname}` (DSFinV-K 2.3).\n")
    if fname != "cashpointclosing.csv":
        out.append("The key columns are in every row of the CSV but are not repeated in this sheet (see cashpointclosing.md).\n")
    out.append("## Fields\n")
    out.append("| Field | Type | Length | Spec (EN, short) | Ý nghĩa (VI, short) |\n|---|---|---|---|---|")
    for f in fields:
        flag = " ⚠" if f['flag'] else ""
        out.append(f"| `{f['name']}`{flag} | {f['typ']} | {f['ltxt']} | {md_cell(first_line(f['desc_en'], 90))} | {md_cell(f['vi_short'])} |")
    out.append("\n⚠ = a gap in the workbook, or a team note that conflicts with the spec — see 'Check' under the field.\n")
    out.append("## Details\n")
    for f in fields:
        out.append(f"### {f['name']}\n")
        out.append(f"`{f['typ']}` · {f['ltxt']}\n")
        if f['flag']: out.append(f"⚠ **Check:** {f['flag']}\n")
        if f['desc_en']: out.append("**Spec (EN):**\n\n" + quote(f['desc_en']) + "\n")
        if f['spec']: out.append("**Special features:**\n\n" + quote(f['spec']) + "\n")
        for label, v in f['notes']:
            out.append(f"**{label}:**\n\n" + quote(v) + "\n")
    open(f"{outdir}/{base}.md", "w").write("\n".join(out).rstrip() + "\n")
    index_rows.append((fname, table, module.split(" (")[0], len(fields), s['images']))

with open(f"{outdir}/dsfinvk-2.3-fields.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows_csv[0].keys()))
    w.writeheader(); w.writerows(rows_csv)
print(len(rows_csv), "fields;", len(index_rows), "files")
