"""index.xml (GDPdU format): per-table CSV settings and column lists. Codes 125–128, 1130–1134."""
from __future__ import annotations

from dataclasses import dataclass, field

import defusedxml.ElementTree as DET

# Values of the DSFinV-K standard index.xml (used when a setting is missing or unusable).
# ⚠ Confirm against the official template (open question Q12).
DEFAULTS = {"dec": ".", "grp": ",", "col": ",", "rec": "\r\n", "quote": '"'}

# code per setting when it is empty / missing in index.xml
EMPTY_CODES = {"quote": 1130, "dec": 1131, "grp": 1132, "col": 1133, "rec": 1134}


def show(ch: str | None) -> str:
    """Printable form of a delimiter for messages."""
    if ch is None:
        return "∅"
    return ch.replace("\r", "\\r").replace("\n", "\\n").replace("\t", "\\t")


@dataclass
class TableDef:
    url: str
    name: str | None = None
    dec: str = "."
    grp: str | None = ","
    col: str = ","
    rec: str = "\r\n"
    quote: str = '"'
    encoding: str = "utf-8"
    columns: list = field(default_factory=list)
    declared: dict = field(default_factory=dict)   # column -> ("AlphaNumeric", maxlen) / ("Numeric", accuracy)


def _norm_delim(text: str | None) -> str | None:
    if text is None:
        return None
    t = text
    for a, b in (("{CR}", "\r"), ("{LF}", "\n"), ("{TAB}", "\t"), ("\\r", "\r"), ("\\n", "\n"), ("\\t", "\t")):
        t = t.replace(a, b)
    return t


def default_table(url: str) -> TableDef:
    td = TableDef(url=url, **DEFAULTS)
    if td.grp in (td.col, td.dec, td.quote):
        td.grp = None
    return td


def parse_index(data: bytes, index_name: str, findings) -> list[TableDef] | None:
    """Return table definitions, or None if the XML is unusable (128 emitted)."""
    try:
        root = DET.fromstring(data, forbid_dtd=False, forbid_entities=True, forbid_external=True)
    except Exception as e:  # defusedxml / expat errors
        findings.add(128, str(e)[:300], file=index_name)
        return None
    tables = []
    for t in root.iter("Table"):
        url = (t.findtext("URL") or "").strip()
        if not url:
            continue
        td = TableDef(url=url, name=(t.findtext("Name") or "").strip() or None)
        raw = {
            "dec": t.findtext("DecimalSymbol"),
            "grp": t.findtext("DigitGroupingSymbol"),
            "col": t.findtext("VariableLength/ColumnDelimiter"),
            "rec": _norm_delim(t.findtext("VariableLength/RecordDelimiter")),
            "quote": t.findtext("VariableLength/TextEncapsulator"),
        }
        settings = {}
        for k, v in raw.items():
            if v is None or v == "":
                # AV: "<setting> in index.xml für {0} ist leer! Verwende folgendes Zeichen: {1}"
                findings.add(EMPTY_CODES[k], url, show(DEFAULTS[k]), file=index_name)
                settings[k] = DEFAULTS[k]
            else:
                settings[k] = v
        # settings must be usable and distinct (127)
        col, dec, quote = settings["col"], settings["dec"], settings["quote"]
        bad = (len(col) != 1 or len(quote) != 1 or len(dec) != 1
               or len({col, dec, quote}) < 3 or settings["rec"] in (col, quote, dec))
        if bad:
            findings.add(127, url, file=index_name)
            settings = dict(DEFAULTS)
        grp = settings["grp"]
        # A grouping symbol equal to another delimiter cannot be used for grouping: ignore it.
        if grp in (settings["col"], settings["dec"], settings["quote"]):
            grp = None
        td.dec, td.grp, td.col, td.rec, td.quote = (settings["dec"], grp, settings["col"],
                                                      settings["rec"], settings["quote"])
        if t.find("ANSI") is not None or t.find("ISO-8859-1") is not None or t.find("ISO-8859-15") is not None:
            td.encoding = "cp1252"
        vl = t.find("VariableLength")
        if vl is not None:
            for el in vl:
                if el.tag not in ("VariablePrimaryKey", "VariableColumn"):
                    continue
                name = (el.findtext("Name") or "").strip()
                if not name:
                    continue
                td.columns.append(name)
                if el.find("Numeric") is not None:
                    acc = el.findtext("Numeric/Accuracy")
                    td.declared[name] = ("Numeric", int(acc) if acc and acc.strip().isdigit() else 0)
                elif el.find("AlphaNumeric") is not None:
                    ml = el.findtext("AlphaNumeric/MaxLength") or el.findtext("MaxLength")
                    td.declared[name] = ("AlphaNumeric", int(ml) if ml and ml.strip().isdigit() else None)
                elif el.find("Date") is not None:
                    td.declared[name] = ("Date", el.findtext("Date/Format"))
        tables.append(td)
    return tables
