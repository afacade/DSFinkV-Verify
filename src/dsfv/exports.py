"""Find the DSFinV-K exports in an input: the input itself and archives one level inside it.

docs/algorithm/01-parse-index-csv.md §1. A Google Drive folder download is a zip that holds the POS export zips;
a folder can hold several export zips. Each container with DSFinV-K files is one export, checked on its own
(never merged: two inner zips are almost always two different periods or registers).

Inner archives are copied to a temporary folder (a compressed zip member cannot be read randomly), which
`Discovery.cleanup()` deletes. Codes: 9511 (inner archive skipped), 9908 (exports found inside archives).
"""
from __future__ import annotations

import os
import posixpath
import shutil
import tempfile
import zipfile
from dataclasses import dataclass, field

from .schema import load_schema
from .source import FolderSource, InputError, Source, TarSource, ZipSource, open_source

ARCHIVE_EXT = (".zip", ".tar", ".tgz", ".tar.gz")
MAX_INNER = 2 * 1024 ** 3      # per inner archive, uncompressed
MAX_TOTAL = 2 * 1024 ** 3      # all inner archives of one input together
MAX_RATIO = 200                # zip-bomb guard for big members
IGNORED_FILES = {"thumbs.db", "desktop.ini", ".ds_store"}


@dataclass
class Export:
    name: str                  # shown to the user, e.g. "DSFinK_2022-01-01_2022-12-31"
    source: Source
    origin: str                # "input" | "inner"
    inner_path: str | None = None
    n_files: int = 0
    size: int = 0
    upload: str | None = None  # several zips uploaded together: the uploaded file this export came from


@dataclass
class Skipped:
    path: str
    reason: str                # nested | encrypted | too_large | corrupt | no_dsfinvk | no_export


@dataclass
class Discovery:
    label: str
    exports: list = field(default_factory=list)
    skipped: list = field(default_factory=list)
    tmpdir: str | None = None

    def notes(self, export: Export) -> list:
        """Findings to add to every export's result: (code, params)."""
        out = []
        inner = [e for e in self.exports if e.origin == "inner"]
        if inner:
            out.append((9908, (str(len(inner)), ", ".join(e.name for e in inner))))
        for s in self.skipped:
            if s.reason not in ("no_dsfinvk", "no_export"):
                out.append((9511, (s.path, f"@arch_{s.reason}")))
        return out

    def cleanup(self):
        if self.tmpdir and os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)
        self.tmpdir = None


def ignorable(name: str) -> bool:
    parts = name.replace("\\", "/").split("/")
    base = parts[-1]
    return ("__MACOSX" in parts or base.startswith("._") or base.lower() in IGNORED_FILES)


def is_archive(name: str) -> bool:
    return name.lower().endswith(ARCHIVE_EXT)


def has_dsfinvk(source: Source) -> bool:
    known = load_schema().files
    for n in source.names():
        if ignorable(n):
            continue
        b = posixpath.basename(n).lower()
        if b == "index.xml" or b in known:
            return True
    return False


def _export_name(path: str) -> str:
    base = posixpath.basename(path.replace("\\", "/").rstrip("/")) or path
    for ext in (".tar.gz",) + ARCHIVE_EXT:
        if base.lower().endswith(ext):
            return base[: -len(ext)]
    return base


def _stats(source: Source) -> tuple:
    names = [n for n in source.names() if not ignorable(n)]
    size = 0
    if isinstance(source, ZipSource):
        size = sum(source._infos[n].file_size for n in names if n in source._infos)
    elif isinstance(source, TarSource):
        size = sum(source._members[n].size for n in names if n in source._members)
    elif isinstance(source, FolderSource):
        for n in names:
            try:
                size += os.path.getsize(os.path.join(source.root, *n.split("/")))
            except OSError:
                pass
    return len(names), size


def _materialize(root: Source, name: str, tmpdir: str, budget: list) -> tuple:
    """Return (path on disk, None) for an inner archive, or (None, reason) if it is skipped."""
    if isinstance(root, FolderSource):
        return os.path.join(root.root, *name.split("/")), None
    if isinstance(root, ZipSource):
        info = root._infos[name]
        if info.flag_bits & 0x1:
            return None, "encrypted"
        size, packed = info.file_size, info.compress_size
        if size > MAX_INNER or size > budget[0] or (size > 50 * 1024 ** 2 and packed and size / packed > MAX_RATIO):
            return None, "too_large"
        opener = lambda: root.zf.open(info)
    elif isinstance(root, TarSource):
        m = root._members[name]
        size = m.size
        if size > MAX_INNER or size > budget[0]:
            return None, "too_large"
        opener = lambda: root.tf.extractfile(m)
    else:
        return None, "corrupt"
    target = os.path.join(tmpdir, f"{len(os.listdir(tmpdir)):03d}_" + posixpath.basename(name))
    try:
        with opener() as src, open(target, "wb") as dst:
            shutil.copyfileobj(src, dst, 1024 * 1024)
    except Exception:                       # corrupt member, CRC error, unsupported compression
        return None, "corrupt"
    budget[0] -= size
    return target, None


def discover(path: str) -> Discovery:
    """Open `path` and find every export in it. Raises InputError when there is none."""
    root = open_source(path)
    label = root.label
    d = Discovery(label=label)
    if has_dsfinvk(root):
        e = Export(name=_export_name(label), source=root, origin="input")
        e.n_files, e.size = _stats(root)
        d.exports.append(e)
    inner_names = [n for n in root.names() if is_archive(n) and not ignorable(n)]
    budget = [MAX_TOTAL]
    for n in inner_names:
        if d.tmpdir is None and not isinstance(root, FolderSource):
            d.tmpdir = tempfile.mkdtemp(prefix="dsfv-inner-")
        p, reason = _materialize(root, n, d.tmpdir or "", budget)
        if reason:
            d.skipped.append(Skipped(n, reason))
            continue
        try:
            inner = open_source(p)
        except InputError:
            d.skipped.append(Skipped(n, "corrupt"))
            continue
        if isinstance(inner, FolderSource):           # not an archive after all (e.g. a renamed file)
            d.skipped.append(Skipped(n, "corrupt"))
            continue
        inner.label = f"{label} › {n}"
        if has_dsfinvk(inner):
            e = Export(name=_export_name(n), source=inner, origin="inner", inner_path=n)
            e.n_files, e.size = _stats(inner)
            d.exports.append(e)
        else:
            deeper = [m for m in inner.names() if is_archive(m) and not ignorable(m)]
            if deeper:
                for m in deeper:
                    d.skipped.append(Skipped(f"{n}/{m}", "nested"))
            else:
                d.skipped.append(Skipped(n, "no_dsfinvk"))
    d.exports.sort(key=lambda e: (e.origin != "input", e.name.lower()))
    if not d.exports:
        d.cleanup()
        raise InputError(_nothing_found(label, root, d.skipped))
    return d


@dataclass
class MultiDiscovery:
    """Several archives uploaded together (the browser app's "choose zip files"). Each one is discovered on its
    own, exactly as if it had been uploaded alone, so a Google Drive zip of zips still works among them; an
    archive without any export is listed as skipped (no_export) instead of failing the others."""
    label: str
    parts: list = field(default_factory=list)       # Discovery per archive that held exports
    exports: list = field(default_factory=list)
    skipped: list = field(default_factory=list)

    def notes(self, export: Export) -> list:
        for d in self.parts:
            if any(e is export for e in d.exports):
                return d.notes(export)
        return []

    def cleanup(self):
        for d in self.parts:
            d.cleanup()


def discover_many(paths: list, label: str = "") -> MultiDiscovery:
    """discover() for each path. Raises InputError when none of them holds an export."""
    md = MultiDiscovery(label=label)
    errors = []
    for path in sorted(paths, key=lambda p: os.path.basename(p).lower()):
        name = os.path.basename(path)
        try:
            d = discover(path)
        except InputError as e:
            md.skipped.append(Skipped(name, "no_export"))
            errors.append(f"{name}: {str(e).splitlines()[0]}")
            continue
        for e in d.exports:
            e.upload = name
        for s in d.skipped:
            md.skipped.append(Skipped(f"{name} › {s.path}", s.reason))
        md.parts.append(d)
        md.exports.extend(d.exports)
    if not md.exports:
        raise InputError("No DSFinV-K export found in any of the uploaded files / "
                         "Không tìm thấy bản xuất DSFinV-K trong tệp nào đã tải lên:\n" + "\n".join(errors))
    return md


REASON_TEXT = {"nested": "nested too deep / lồng quá sâu", "encrypted": "password protected / có mật khẩu",
               "too_large": "too large / quá lớn", "corrupt": "corrupt / bị hỏng",
               "no_dsfinvk": "no DSFinV-K files / không có tệp DSFinV-K",
               "no_export": "no DSFinV-K export / không có bản xuất DSFinV-K"}


def _nothing_found(label: str, root: Source, skipped: list) -> str:
    """algorithm/01 §1d: say where we looked, so the user can fix the input without the log."""
    msg = "No DSFinV-K files (index.xml or the 20 CSV files) found."
    folders = sorted({posixpath.dirname(n) or "." for n in root.names() if not ignorable(n)})
    shown = ", ".join(folders[:10]) + (f" +{len(folders) - 10} more" if len(folders) > 10 else "")
    msg += f"\nLooked in / Đã tìm trong: {os.path.basename(label) or label}: {shown or '(empty)'}"
    if skipped:
        msg += "\nArchives not used / Tệp nén chưa dùng: " + "; ".join(
            f"{s.path} — {REASON_TEXT[s.reason]}" for s in skipped[:10])
    return msg
