"""Find the DSFinV-K tables in an export and read them in a fixed order. Codes 125, 126, 1101."""
from __future__ import annotations

import posixpath
import re
from collections import Counter

from .csvread import read_table
from .indexxml import default_table, parse_index
from .schema import FILE_ORDER
from .source import InputError, dirname

KEYS = ("Z_KASSE_ID", "Z_ERSTELLUNG", "Z_NR")
# Columns kept in memory for the big files (all others are validated, then dropped).
KEEP = {
    "transactions.csv": KEYS + ("BON_ID", "BON_NR", "BON_TYP", "BON_NAME", "TERMINAL_ID", "BON_STORNO",
                                "BON_START", "BON_ENDE", "UMS_BRUTTO"),
    "lines.csv": KEYS + ("BON_ID", "POS_ZEILE", "ARTIKELTEXT", "GV_TYP", "INHAUS", "P_STORNO", "AGENTUR_ID",
                         "WARENGR_ID", "WARENGR", "MENGE", "FAKTOR", "STK_BR"),
    "subitems.csv": KEYS + ("BON_ID", "POS_ZEILE", "ZI_UST_SCHLUESSEL"),
    "allocation_groups.csv": KEYS + ("BON_ID",),
}

VERSION_RE = re.compile(r"(\d+)\.(\d+)")


def _norm_path(p: str) -> str:
    p = p.replace("\\", "/")
    p = posixpath.normpath(p)
    return p.lstrip("./") if p.startswith("./") else p


def plan_tables(source, ctx):
    """Decide which physical file is read as which DSFinV-K table, with which settings."""
    add = ctx.findings.add
    known = ctx.schema.files
    names = source.names()
    if not names:
        raise InputError("The export is empty.")
    lower_base = lambda n: posixpath.basename(n).lower()
    if not any(lower_base(n) in known or lower_base(n) == "index.xml" for n in names):
        if any(n.lower().endswith(".log") for n in names):
            raise InputError("This looks like a TSE TAR export, not a DSFinV-K export. "
                             "TAR checks come in a later version.")
        raise InputError("No DSFinV-K files (index.xml or the 20 CSV files) found.")

    plan = []          # (spec_name, path, tabledef, from_index)
    covered = set()
    index_files = [n for n in names if lower_base(n) == "index.xml"]
    index_dirs = set()
    for idx in index_files:
        base = dirname(idx)
        index_dirs.add(base)
        tds = parse_index(source.read(idx), idx, ctx.findings)
        in_dir = [n for n in names if dirname(n) == base and lower_base(n) in known]
        if tds is None:          # 128 already emitted: read the folder with default settings
            for n in in_dir:
                plan.append((lower_base(n), n, default_table(n), False))
                covered.add(n)
            continue
        referenced = set()
        for td in tds:
            path = _norm_path(base + td.url)
            spec_name = lower_base(path)
            if spec_name not in known:
                continue
            referenced.add(spec_name)
            real = source.find_ci(path)
            if real is None:
                add(1101, path, file=path)
                continue
            if real in covered:
                continue
            covered.add(real)
            plan.append((spec_name, real, td, True))
        for n in in_dir:
            if n not in covered:
                add(126, posixpath.basename(n), file=idx)
                plan.append((lower_base(n), n, default_table(n), False))
                covered.add(n)
                referenced.add(lower_base(n))
        for spec_name in known:
            if spec_name not in referenced:
                add(1101, base + spec_name, file=base + spec_name)

    # CSV files outside any index.xml folder
    loose = {}
    for n in names:
        if n in covered or lower_base(n) not in known:
            continue
        if dirname(n) in index_dirs:
            continue
        loose.setdefault(dirname(n), []).append(n)
    for base, files in sorted(loose.items()):
        add(125, base or "./", file=base or "./")
        present = set()
        for n in files:
            plan.append((lower_base(n), n, default_table(n), False))
            present.add(lower_base(n))
        for spec_name in known:
            if spec_name not in present:
                add(1101, base + spec_name, file=base + spec_name)

    order = {name: i for i, name in enumerate(FILE_ORDER)}
    plan.sort(key=lambda t: (order.get(t[0], 99), t[1]))
    return plan


def detect_version(records) -> tuple | None:
    votes = Counter()
    for r in records:
        v = getattr(r, "TAXONOMIE_VERSION", None)
        if v:
            m = VERSION_RE.search(v)
            if m:
                ver = (int(m.group(1)), int(m.group(2)))
                if (2, 0) <= ver < (4, 0):
                    votes[ver] += 1
    return votes.most_common(1)[0][0] if votes else None


def load_tables(source, ctx):
    """Read all tables. Returns dict spec_name -> list of records (all datasets merged)."""
    plan = plan_tables(source, ctx)
    tables = {name: [] for name in ctx.schema.files}
    ctx.files_read = []
    version_fixed = ctx.version_source == "override"
    for spec_name, path, td, from_index in plan:
        if spec_name != "cashpointclosing.csv" and not version_fixed:
            ver = detect_version(tables["cashpointclosing.csv"])
            if ver:
                ctx.version, ctx.version_source = ver, "TAXONOMIE_VERSION"
            version_fixed = True
        data = source.read(path)
        recs, present = read_table(data, path, ctx.schema.files[spec_name], td, from_index, ctx,
                                   keep=KEEP.get(spec_name))
        start = len(tables[spec_name])
        tables[spec_name].extend(recs)
        ctx.files_read.append({"name": path, "table": spec_name, "rows": len(recs), "bytes": len(data)})
        ctx.file_rows[path] = (spec_name, start, len(tables[spec_name]))   # findings' file label -> its records
    # aggregated "no time zone" warnings (1100): once per (file, field) with the count
    for (file_label, field), (count, value, line) in ctx.tz_missing.items():
        ctx.findings.add(1100, field, value, file_label, line, file=file_label, line=line, field=field, count=count)
    return tables
