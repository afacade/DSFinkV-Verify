"""Finding exports in what the user gives us (algorithm/01 §1): folders, zips, zips inside zips."""
import io
import os
import tarfile
import zipfile

import pytest

from dsfv.engine import run_check
from dsfv.exports import discover
from dsfv.source import InputError
from dsfv.synth import generate


@pytest.fixture(scope="module")
def export_dir(tmp_path_factory):
    folder = tmp_path_factory.mktemp("export")
    generate(str(folder), days=5, receipts_per_day=3, seed=11)
    return str(folder)


def _zip_bytes(folder, prefix=""):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(os.listdir(folder)):
            z.write(os.path.join(folder, n), prefix + n)
    return buf.getvalue()


def _write_zip(path, members):
    """members: {name: bytes}"""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in members.items():
            z.writestr(name, data)
    return str(path)


def _encrypt_flag(data: bytes) -> bytes:
    """Set the 'encrypted' bit on every member (local header + central directory) without real encryption."""
    b = bytearray(data)
    for sig, off in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
        i = b.find(sig)
        while i != -1:
            b[i + off] |= 0x1
            i = b.find(sig, i + 4)
    return bytes(b)


def _reasons(d):
    return sorted((s.path, s.reason) for s in d.skipped)


# ------------------------------------------------------------------------------------------------ plain input
def test_plain_folder(export_dir):
    d = discover(export_dir)
    try:
        assert [e.origin for e in d.exports] == ["input"]
        assert d.exports[0].n_files >= 21 and d.skipped == []
        assert d.notes(d.exports[0]) == []
    finally:
        d.cleanup()


def test_plain_zip_with_subfolder(export_dir, tmp_path):
    p = tmp_path / "export.zip"
    p.write_bytes(_zip_bytes(export_dir, prefix="DSFinV-K/"))
    d = discover(str(p))
    try:
        assert len(d.exports) == 1 and d.exports[0].origin == "input"
        assert d.tmpdir is None                     # nothing copied out
    finally:
        d.cleanup()


# ----------------------------------------------------------------------------------- Google Drive layout
def test_google_drive_zip_of_zips(export_dir, tmp_path):
    """The Bless Bite case: a Drive download zip holding one zip per year, plus macOS junk."""
    inner = _zip_bytes(export_dir)
    outer = _write_zip(tmp_path / "drive-download-20261101T000000Z-001.zip", {
        "DSFinK_2023-01-01_2023-12-31.zip": inner,
        "DSFinK_2022-01-01_2022-12-31.zip": inner,
        "__MACOSX/._DSFinK_2022-01-01_2022-12-31.zip": b"\x00\x05\x16\x07junk",
        "readme.txt": b"hello",
    })
    d = discover(outer)
    try:
        assert [e.name for e in d.exports] == ["DSFinK_2022-01-01_2022-12-31", "DSFinK_2023-01-01_2023-12-31"]
        assert all(e.origin == "inner" for e in d.exports)
        assert d.exports[0].inner_path == "DSFinK_2022-01-01_2022-12-31.zip"
        assert d.skipped == []                      # __MACOSX is ignored, not reported
        assert "›" in d.exports[0].source.label
        notes = d.notes(d.exports[0])
        assert notes[0][0] == 9908 and notes[0][1][0] == "2"
        tmp = d.tmpdir
        assert tmp and os.path.isdir(tmp)
    finally:
        d.cleanup()
    assert not os.path.exists(tmp)


def test_inner_exports_are_checked_separately(export_dir, tmp_path):
    inner = _zip_bytes(export_dir)
    outer = _write_zip(tmp_path / "two.zip", {"a.zip": inner, "b.zip": inner})
    d = discover(outer)
    try:
        r = run_check(d.exports[0].source, profile="quick", log=lambda *_: None, notes=d.notes(d.exports[0]))
        codes = {f["code"] for f in r["findings"]}
        assert 9908 in codes
    finally:
        d.cleanup()


def test_export_plus_zip_next_to_it(export_dir, tmp_path):
    """A folder that is an export itself and also holds a zipped export: both found, input first."""
    root = tmp_path / "mixed"
    root.mkdir()
    for n in os.listdir(export_dir):
        (root / n).write_bytes(open(os.path.join(export_dir, n), "rb").read())
    (root / "older.zip").write_bytes(_zip_bytes(export_dir))
    d = discover(str(root))
    try:
        assert [e.origin for e in d.exports] == ["input", "inner"]
        assert d.tmpdir is None                     # inner zips in a folder are read in place
    finally:
        d.cleanup()


def test_folder_with_zips(export_dir, tmp_path):
    root = tmp_path / "uploads"
    root.mkdir()
    (root / "x.zip").write_bytes(_zip_bytes(export_dir))
    (root / "y.zip").write_bytes(_zip_bytes(export_dir, prefix="sub/"))
    d = discover(str(root))
    try:
        assert [e.name for e in d.exports] == ["x", "y"]
    finally:
        d.cleanup()


def test_tar_of_zips(export_dir, tmp_path):
    inner = _zip_bytes(export_dir)
    p = tmp_path / "exports.tar"
    with tarfile.open(p, "w") as t:
        info = tarfile.TarInfo("2022.zip")
        info.size = len(inner)
        t.addfile(info, io.BytesIO(inner))
    d = discover(str(p))
    try:
        assert len(d.exports) == 1 and d.exports[0].origin == "inner"
    finally:
        d.cleanup()


# ------------------------------------------------------------------------------------------- skipped archives
def test_nested_too_deep(export_dir, tmp_path):
    level2 = _write_zip(tmp_path / "l2.zip", {"export.zip": _zip_bytes(export_dir)})
    outer = _write_zip(tmp_path / "l1.zip", {"wrap.zip": open(level2, "rb").read()})
    with pytest.raises(InputError) as e:
        discover(outer)
    assert "wrap.zip/export.zip" in str(e.value) and "nested too deep" in str(e.value)


def test_nested_skipped_but_other_export_found(export_dir, tmp_path):
    level2 = _write_zip(tmp_path / "l2.zip", {"export.zip": _zip_bytes(export_dir)})
    outer = _write_zip(tmp_path / "l1.zip", {"wrap.zip": open(level2, "rb").read(),
                                             "good.zip": _zip_bytes(export_dir)})
    d = discover(outer)
    try:
        assert [e.name for e in d.exports] == ["good"]
        assert _reasons(d) == [("wrap.zip/export.zip", "nested")]
        assert (9511, ("wrap.zip/export.zip", "@arch_nested")) in d.notes(d.exports[0])
    finally:
        d.cleanup()


def test_corrupt_inner_zip(export_dir, tmp_path):
    outer = _write_zip(tmp_path / "o.zip", {"broken.zip": b"PK\x03\x04 this is not a zip",
                                            "good.zip": _zip_bytes(export_dir)})
    d = discover(outer)
    try:
        assert _reasons(d) == [("broken.zip", "corrupt")]
    finally:
        d.cleanup()


def test_encrypted_inner_zip(export_dir, tmp_path):
    raw = open(_write_zip(tmp_path / "plain.zip", {"secret.zip": _zip_bytes(export_dir),
                                                   "good.zip": _zip_bytes(export_dir)}), "rb").read()
    # mark only the first member (secret.zip) as encrypted: patch the first local header and first central entry
    b = bytearray(raw)
    b[raw.find(b"PK\x03\x04") + 6] |= 1
    b[raw.find(b"PK\x01\x02") + 8] |= 1
    p = tmp_path / "enc.zip"
    p.write_bytes(bytes(b))
    d = discover(str(p))
    try:
        assert [e.name for e in d.exports] == ["good"]
        assert _reasons(d) == [("secret.zip", "encrypted")]
    finally:
        d.cleanup()


def test_only_encrypted(export_dir, tmp_path):
    p = tmp_path / "enc.zip"
    p.write_bytes(_encrypt_flag(open(_write_zip(tmp_path / "x.zip", {"secret.zip": _zip_bytes(export_dir)}), "rb").read()))
    with pytest.raises(InputError) as e:
        discover(str(p))
    assert "password protected" in str(e.value)


def test_nothing_found_lists_folders(tmp_path):
    outer = _write_zip(tmp_path / "o.zip", {"photos/a.jpg": b"x", "docs/b.pdf": b"y", "empty.zip": _zip_bytes_empty()})
    with pytest.raises(InputError) as e:
        discover(outer)
    msg = str(e.value)
    assert "Looked in / Đã tìm trong" in msg and "photos" in msg and "docs" in msg
    assert "empty.zip" in msg and "no DSFinV-K files" in msg


def _zip_bytes_empty():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("note.txt", "nothing here")
    return buf.getvalue()
