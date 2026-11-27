"""Read an export from a folder, a .zip or a .tar(.gz) without extracting it to disk."""
from __future__ import annotations

import os
import posixpath
import tarfile
import zipfile
import zlib


MAX_FILE = 4 * 1024 ** 3      # larger members are refused (protects memory against archive bombs)
MAX_DEPTH = 4                 # folder levels searched below the export folder


class InputError(Exception):
    """The input cannot be used at all (exit code 3)."""


def _check_size(name: str, size: int) -> None:
    if size > MAX_FILE:
        raise InputError(f"{name} is {size / 1024 ** 3:.1f} GB; files over {MAX_FILE // 1024 ** 3} GB are not read.")


class Source:
    label: str

    def names(self) -> list[str]:
        raise NotImplementedError

    def read(self, name: str) -> bytes:
        raise NotImplementedError

    def exists(self, name: str) -> bool:
        return name in self._names_set

    def _index(self):
        self._names_set = set(self.names())
        self._lower = {n.lower(): n for n in self._names_set}

    def find_ci(self, name: str) -> str | None:
        """Case-insensitive lookup of a relative path."""
        if name in self._names_set:
            return name
        return self._lower.get(name.lower())


class FolderSource(Source):
    def __init__(self, root: str):
        self.root = os.path.abspath(root)
        self.label = self.root
        self._names = []
        for dirpath, dirnames, filenames in os.walk(self.root):
            depth = 0 if dirpath == self.root else os.path.relpath(dirpath, self.root).count(os.sep) + 1
            if depth >= MAX_DEPTH:
                dirnames[:] = []          # an export is never nested deeper; don't walk a whole disk
            dirnames.sort()
            for fn in sorted(filenames):
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, self.root).replace(os.sep, "/")
                self._names.append(rel)
        self._index()

    def names(self):
        return self._names

    def read(self, name):
        full = os.path.join(self.root, *name.split("/"))
        _check_size(name, os.path.getsize(full))
        with open(full, "rb") as fh:
            return fh.read()


class ZipSource(Source):
    def __init__(self, path: str):
        self.label = os.path.abspath(path)
        try:
            self.zf = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError) as e:
            raise InputError(f"The ZIP file cannot be opened: {e}") from None
        # names use "/" (archives made on Windows may contain "\\")
        self._infos = {i.filename.replace("\\", "/"): i for i in self.zf.infolist() if not i.is_dir()}
        self._names = list(self._infos)
        self._index()

    def names(self):
        return self._names

    def read(self, name):
        info = self._infos[name]
        _check_size(name, info.file_size)
        try:
            return self.zf.read(info)
        except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError, RuntimeError) as e:
            raise InputError(f"{name} cannot be read from the ZIP file: {e}") from None


class TarSource(Source):
    def __init__(self, path: str):
        self.label = os.path.abspath(path)
        try:
            self.tf = tarfile.open(path)
        except (tarfile.TarError, OSError, EOFError) as e:
            raise InputError(f"The TAR file cannot be opened: {e}") from None
        self._members = {m.name.lstrip("./"): m for m in self.tf.getmembers() if m.isfile()}
        self._names = sorted(self._members)
        self._index()

    def names(self):
        return self._names

    def read(self, name):
        m = self._members[name]
        _check_size(name, m.size)
        try:
            fh = self.tf.extractfile(m)
            return fh.read() if fh else b""
        except (tarfile.TarError, zlib.error, EOFError, OSError) as e:
            raise InputError(f"{name} cannot be read from the TAR file: {e}") from None


def open_source(path: str) -> Source:
    if not os.path.exists(path):
        raise InputError(f"Path not found: {path}")
    if os.path.isdir(path):
        return FolderSource(path)
    # Look at the file's own header first: zipfile.is_zipfile() searches the *end* of the file and also
    # says yes for a tar whose last member is a zip, which would silently skip the tar's other members.
    with open(path, "rb") as fh:
        head = fh.read(512)
    if head[257:262] == b"ustar" or head[:2] == b"\x1f\x8b" or head[:3] == b"BZh" or head[:6] == b"\xfd7zXZ\x00":
        try:
            if tarfile.is_tarfile(path):
                return TarSource(path)
        except OSError:
            pass
    if zipfile.is_zipfile(path):
        return ZipSource(path)
    try:
        if tarfile.is_tarfile(path):
            return TarSource(path)
    except OSError:
        pass
    # a single file inside an export folder: use its folder
    return FolderSource(os.path.dirname(os.path.abspath(path)))


def dirname(p: str) -> str:
    d = posixpath.dirname(p)
    return d + "/" if d else ""
