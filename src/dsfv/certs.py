"""Stage A7 (offline part) — TSE certificate checks. Codes 117, 1121, 207, 208, 9007, 9506, 9907.

Online checks (CRL, vendor PKIs: 199–226, 1200–1203) are not part of this version; the report says so (9907).
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import re

from cryptography import x509
from cryptography.hazmat.primitives import serialization

from .der import read_tlv
from .tsesig import load_public_keys

ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
PEM_RE = re.compile(r"-----BEGIN [A-Z ]+-----(.*?)-----END [A-Z ]+-----", re.S)


def roman(s: str) -> int:
    total, prev = 0, 0
    for ch in reversed(s):
        v = ROMAN.get(ch, 0)
        total = total - v if v < prev else total + v
        prev = max(prev, v)
    return total


def cert_columns(row) -> list:
    cols = [c for c in row._fields if c.startswith("TSE_ZERTIFIKAT_")]
    return sorted(cols, key=lambda c: roman(c.rsplit("_", 1)[1]))


def split_der(blob: bytes) -> list:
    out, pos = [], 0
    while pos < len(blob):
        tag, start, end = read_tlv(blob, pos)
        if tag != 0x30 or end > len(blob):
            raise ValueError("not a DER certificate sequence")
        out.append(blob[pos:end])
        pos = end
    return out


def point_of(cert) -> bytes | None:
    try:
        return cert.public_key().public_bytes(serialization.Encoding.X962,
                                              serialization.PublicFormat.UncompressedPoint)
    except Exception:
        return None


def check_certificates(closings, ctx):
    f = ctx.findings
    done = {}
    info = []
    tse_ctx = getattr(ctx, "tse_contexts", {}) or {}
    for c in closings:
        for tid, row in c.tses.items():
            cols = cert_columns(row)
            parts = [getattr(row, col) for col in cols if getattr(row, col)]
            if not parts:
                continue
            data = "".join(parts)
            dkey = (data, getattr(row, "TSE_PUBLIC_KEY", None))
            loc = dict(file="tse.csv", line=row.lineno, closing=c.key, tse=str(tid))
            t = tse_ctx.get((c.key, tid))
            if dkey in done:
                entry = done[dkey]
                _validity(entry, t, f, loc)
                continue
            entry = {"tse_id": str(tid), "closing": list(c.key), "certs": [], "status": "ok"}
            done[dkey] = entry
            info.append(entry)
            ders = []
            if "-----BEGIN" in data:
                f.add(1121, "TSE_ZERTIFIKAT_I", "PEM", "tse.csv", row.lineno, field="TSE_ZERTIFIKAT_I", **loc)
                bodies = PEM_RE.findall(data)
                try:
                    ders = [d for b in bodies for d in split_der(base64.b64decode("".join(b.split()), validate=True))]
                except (binascii.Error, ValueError, IndexError):
                    ders = []
                if not ders:
                    f.add(207, data[:80], **loc)
                    entry["status"] = "unparsable"
                    continue
            else:
                compact = "".join(data.split())
                try:
                    blob = base64.b64decode(compact, validate=True)
                except (binascii.Error, ValueError):
                    f.add(117, "TSE_ZERTIFIKAT_I", data[:80], "tse.csv", row.lineno, field="TSE_ZERTIFIKAT_I", **loc)
                    entry["status"] = "unparsable"
                    continue
                try:
                    ders = split_der(blob)
                except (ValueError, IndexError):
                    f.add(207, data[:80], **loc)
                    entry["status"] = "unparsable"
                    continue
            certs = []
            try:
                for d in ders:
                    certs.append(x509.load_der_x509_certificate(d))
            except ValueError:
                f.add(207, data[:80], **loc)
                entry["status"] = "unparsable"
                continue
            for cert in certs:
                entry["certs"].append({
                    "subject": cert.subject.rfc4514_string(),
                    "issuer": cert.issuer.rfc4514_string(),
                    "not_before": cert.not_valid_before_utc.isoformat(),
                    "not_after": cert.not_valid_after_utc.isoformat(),
                    "sha256": hashlib.sha256(cert.public_bytes(serialization.Encoding.DER)).hexdigest(),
                })
            # leaf = the certificate holding TSE_PUBLIC_KEY
            leaf = certs[0]
            pk = getattr(row, "TSE_PUBLIC_KEY", None)
            if pk:
                try:
                    keys, point, _ = load_public_keys(pk)
                except (binascii.Error, ValueError):
                    keys, point = [], None
                match = [ct for ct in certs if point is not None and point_of(ct) == point]
                if match:
                    leaf = match[0]
                elif keys:          # an unusable key is already reported as 516
                    f.add(9007, str(tid), **loc)
                    entry["status"] = "key_mismatch"
            entry["leaf"] = {"not_before": leaf.not_valid_before_utc, "not_after": leaf.not_valid_after_utc}
            # chain signatures inside the given certificates
            for cert in certs:
                issuer = next((o for o in certs if o is not cert and o.subject == cert.issuer), None)
                if issuer is None and cert.subject == cert.issuer:
                    issuer = cert
                if issuer is None:
                    continue
                try:
                    cert.verify_directly_issued_by(issuer)
                except Exception:
                    f.add(208, **loc)
                    entry["status"] = "chain_invalid"
                    break
            _validity(entry, t, f, loc)
    for e in info:
        e.pop("leaf", None)
    f.add(9907)
    ctx.cert_info = info


def _validity(entry, t, f, loc):
    leaf = entry.get("leaf")
    if leaf is None or t is None or t.first_end is None:
        return
    if t.first_end < leaf["not_before"] or t.last_end > leaf["not_after"]:
        f.add(9506, loc["tse"], leaf["not_before"].date().isoformat(), leaf["not_after"].date().isoformat(),
              t.first_end.date().isoformat(), t.last_end.date().isoformat(), **loc)
