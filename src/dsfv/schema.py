"""Loads the field rules (data/schema.yaml, data/enums.yaml)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import resources

import yaml

CERT_PART_RE = re.compile(r"^TSE_ZERTIFIKAT_([IVXLC]+)$")


@dataclass
class FieldSpec:
    name: str
    type: str
    max: int | None = None
    dec: int | None = None
    req: bool = False
    enum: frozenset | None = None
    enum_name: str | None = None
    pattern: re.Pattern | None = None
    pattern_text: str | None = None
    enc: str | None = None
    printable: bool = False
    no_outer_spaces: bool = False


@dataclass
class FileSpec:
    name: str
    table: str
    fields: dict = field(default_factory=dict)     # name -> FieldSpec, in default column order
    one_of_required: list = field(default_factory=list)
    conditional: list = field(default_factory=list)

    def get(self, column: str) -> FieldSpec | None:
        spec = self.fields.get(column)
        if spec is None and self.name == "tse.csv" and CERT_PART_RE.match(column):
            spec = FieldSpec(column, "str", max=1000)
        return spec


@dataclass
class Schema:
    files: dict
    enums: dict
    aliases: dict
    key_fields: list

    def file(self, name: str) -> FileSpec | None:
        return self.files.get(name.lower())


def _load_yaml(name: str):
    with resources.files("dsfv.data").joinpath(name).open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


@lru_cache(maxsize=1)
def load_schema() -> Schema:
    raw = _load_yaml("schema.yaml")
    enums = {k: frozenset(v) for k, v in _load_yaml("enums.yaml").items()}
    patterns = {k: re.compile(v) for k, v in raw["patterns"].items()}
    files = {}
    for fname, fdef in raw["files"].items():
        fs = FileSpec(fname, fdef["table"])
        for col, opts in fdef["fields"].items():
            opts = opts or {}
            fs.fields[col] = FieldSpec(
                name=col,
                type=opts.get("type", "str"),
                max=opts.get("max"),
                dec=opts.get("dec"),
                req=bool(opts.get("req", False)),
                enum=enums[opts["enum"]] if "enum" in opts else None,
                enum_name=opts.get("enum"),
                pattern=patterns[opts["re"]] if "re" in opts else None,
                pattern_text=raw["patterns"][opts["re"]] if "re" in opts else None,
                enc=opts.get("enc"),
                printable=bool(opts.get("printable", False)),
                no_outer_spaces=bool(opts.get("no_outer_spaces", False)),
            )
        fs.one_of_required = [list(g) for g in fdef.get("one_of_required", [])]
        fs.conditional = list(fdef.get("conditional", []))
        files[fname] = fs
    return Schema(files=files, enums=enums, aliases=dict(raw.get("aliases", {})),
                  key_fields=list(raw["key_fields"]))


# Files every closing must have exactly one row in.
ONE_PER_CLOSING = ("cashpointclosing.csv", "location.csv", "cashregister.csv")

# Reading order: master data first (feeds certificate work early), big files last.
FILE_ORDER = [
    "cashpointclosing.csv", "location.csv", "cashregister.csv", "slaves.csv", "pa.csv", "vat.csv", "tse.csv",
    "businesscases.csv", "payment.csv", "cash_per_currency.csv",
    "transactions.csv", "transactions_vat.csv", "allocation_groups.csv", "datapayment.csv", "references.csv",
    "transactions_tse.csv", "lines.csv", "lines_vat.csv", "itemamounts.csv", "subitems.csv",
]
