"""Stage A6 — TSE signature verification. Codes 102, 510, 511, 516, 517, 524, 525, 528, 1307, 9901, 9906.

Signed bytes (BSI TR-03151): the DER-encoded log-message elements before the signature, concatenated,
not wrapped in a SEQUENCE:
  version || certifiedDataType || operationType [0] || clientId [1] || processData [2] || processType [3]
  || transactionNumber [5] || serialNumber || signatureAlgorithm || signatureCounter || signatureCreationTime
⚠ Confirmed by our own generator only; confirm with a real TSE TAR export (roadmap M0, open question Q3).
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils

from . import der
from .processdata import candidates as pd_candidates, variant_candidates
from .timeutil import LOCAL_TZ, UTC

TX_LOG_OID = "0.4.0.127.0.7.3.7.1.1"        # id-SE-API-transaction-log
ECDSA_PLAIN = "0.4.0.127.0.7.1.1.4.1"       # BSI TR-03111 ecdsa-plain-signatures ⚠ VERIFY arcs
ALGOS = {
    "ecdsa-plain-SHA224": (ECDSA_PLAIN + ".2", hashes.SHA224),
    "ecdsa-plain-SHA256": (ECDSA_PLAIN + ".3", hashes.SHA256),
    "ecdsa-plain-SHA384": (ECDSA_PLAIN + ".4", hashes.SHA384),
    "ecdsa-plain-SHA512": (ECDSA_PLAIN + ".5", hashes.SHA512),
    "ecdsa-plain-SHA3-224": (ECDSA_PLAIN + ".8", hashes.SHA3_224),
    "ecdsa-plain-SHA3-256": (ECDSA_PLAIN + ".9", hashes.SHA3_256),
    "ecdsa-plain-SHA3-384": (ECDSA_PLAIN + ".10", hashes.SHA3_384),
    "ecdsa-plain-SHA3-512": (ECDSA_PLAIN + ".11", hashes.SHA3_512),
}
HASH_BY_NAME = {"SHA224": hashes.SHA224, "SHA256": hashes.SHA256, "SHA384": hashes.SHA384,
                "SHA512": hashes.SHA512, "SHA3_224": hashes.SHA3_224, "SHA3_256": hashes.SHA3_256,
                "SHA3_384": hashes.SHA3_384, "SHA3_512": hashes.SHA3_512}
CURVES_BY_POINT_LEN = {
    65: (ec.SECP256R1, ec.BrainpoolP256R1),
    97: (ec.SECP384R1, ec.BrainpoolP384R1),
    129: (ec.BrainpoolP512R1,),
    133: (ec.SECP521R1,),
}
VERSIONS = (2, 3)
DIAG_LIMIT = 500         # failures fully diagnosed per TSE device (later ones: learned cause only)
PARALLEL_MIN = 3000      # use worker processes from this many signatures on


# ------------------------------------------------------------------ keys

def load_public_keys(b64: str):
    """TSE_PUBLIC_KEY (SubjectPublicKeyInfo or raw EC point) -> (list of keys, point bytes, spki bytes)."""
    raw = base64.b64decode(b64, validate=True)
    try:
        key = serialization.load_der_public_key(raw)
        if not isinstance(key, ec.EllipticCurvePublicKey):
            return [], None, None
        point = key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        return [key], point, raw
    except (ValueError, TypeError):
        pass
    if not raw or raw[0] != 4:
        return [], None, None
    keys = []
    for curve in CURVES_BY_POINT_LEN.get(len(raw), ()):
        try:
            keys.append(ec.EllipticCurvePublicKey.from_encoded_point(curve(), raw))
        except ValueError:
            continue
    spki = keys[0].public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo) if keys else None
    return keys, raw, spki


def certificate_keys(row) -> list:
    """[(keys, point, spki)] for every EC certificate in TSE_ZERTIFIKAT_I, II, … (Base64 DER or PEM)."""
    from cryptography import x509
    from .certs import PEM_RE, cert_columns, split_der
    parts = [getattr(row, c) for c in cert_columns(row) if getattr(row, c)]
    if not parts:
        return []
    data = "".join(parts)
    try:
        if "-----BEGIN" in data:
            ders = [d for b in PEM_RE.findall(data) for d in split_der(base64.b64decode("".join(b.split()), validate=True))]
        else:
            ders = split_der(base64.b64decode("".join(data.split()), validate=True))
    except (binascii.Error, ValueError, IndexError):
        return []
    out = []
    for d in ders:
        try:
            pub = x509.load_der_x509_certificate(d).public_key()
        except ValueError:
            continue
        if not isinstance(pub, ec.EllipticCurvePublicKey):
            continue
        point = pub.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        spki = pub.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
        out.append(([pub], point, spki))
    return out


def key_to_der(key) -> bytes:
    return key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)


# ------------------------------------------------------------------ time

def time_der(fmt_name: str, utc_dt, variant: str = "") -> bytes:
    if fmt_name == "unixTime":
        ts = utc_dt.timestamp()
        secs = int(round(ts)) if variant == "round" else int(ts // 1)
        return der.integer(secs)
    if fmt_name == "utcTime":
        return der.tlv(0x17, utc_dt.strftime("%y%m%d%H%MZ").encode())
    if fmt_name == "utcTimeWithSeconds":
        return der.tlv(0x17, utc_dt.strftime("%y%m%d%H%M%SZ").encode())
    if fmt_name == "generalizedTime":
        return der.tlv(0x18, utc_dt.strftime("%Y%m%d%H%M%SZ").encode())
    if fmt_name == "generalizedTimeWithMilliseconds":
        ms = utc_dt.microsecond // 1000
        frac = f".{ms:03d}"
        if variant == "der_fraction":      # X.690 DER: no trailing zeros in the fraction
            frac = frac.rstrip("0")
            if frac == ".":
                frac = ""
        return der.tlv(0x18, (utc_dt.strftime("%Y%m%d%H%M%S") + frac + "Z").encode())
    raise ValueError(fmt_name)


# ------------------------------------------------------------------ message

def build_message(version, client_id: bytes, pd: bytes, ptype: str, tanr: int, serial: bytes,
                  alg_oid: str, sigz: int, tder: bytes, alg_params: bytes = b"") -> bytes:
    return b"".join((
        der.integer(version),
        der.oid(TX_LOG_OID),
        der.tlv(0x80, b"FinishTransaction"),
        der.tlv(0x81, client_id),
        der.tlv(0x82, pd),
        der.tlv(0x83, ptype.encode("ascii", "replace")),
        der.tlv(0x85, der.int_content(tanr)),
        der.octet_string(serial),
        der.sequence(der.oid(alg_oid), alg_params),
        der.integer(sigz),
        tder,
    ))


def plain_to_der(sig: bytes) -> bytes | None:
    if not sig or len(sig) % 2:
        return None
    h = len(sig) // 2
    return utils.encode_dss_signature(int.from_bytes(sig[:h], "big"), int.from_bytes(sig[h:], "big"))


def verify_any(keys, hash_cls, sig_der, messages):
    """Index of the first message that verifies, or -1."""
    for i, m in enumerate(messages):
        for k in keys:
            try:
                k.verify(sig_der, m, ec.ECDSA(hash_cls()))
                return i
            except InvalidSignature:
                continue
    return -1


# worker-process side
_W_KEYS = {}


def _worker_init(key_table):
    global _W_KEYS
    _W_KEYS = {}
    for tid, (ders, hash_name) in key_table.items():
        _W_KEYS[tid] = ([serialization.load_der_public_key(d) for d in ders], HASH_BY_NAME[hash_name])


def _worker_verify(chunk):
    out = []
    for idx, tid, sig_der, messages in chunk:
        keys, hcls = _W_KEYS[tid]
        out.append((idx, verify_any(keys, hcls, sig_der, messages)))
    return out


# ------------------------------------------------------------------ per TSE context

@dataclass
class TseCtx:
    tid: tuple                    # (closing key, TSE_ID)
    row: object
    keys: list = field(default_factory=list)
    hash_cls: object = None
    hash_name: str = ""
    alg_oid: str = ""
    serial: bytes = b""
    serial_alt: list = field(default_factory=list)
    time_fmt: str = ""
    encoding: str = "utf-8"
    usable: bool = False
    problem: str = ""             # "", "key", "algo_unsupported", "algo"
    versions: list = field(default_factory=lambda: list(VERSIONS))
    stats: dict = field(default_factory=lambda: {"ok": 0, "fail": 0, "skipped": 0, "explained": 0})
    causes: dict = field(default_factory=dict)
    first_end: object = None
    last_end: object = None


def prepare_tse(row, closing, ctx) -> TseCtx:
    t = TseCtx(tid=(closing.key, row.TSE_ID), row=row)
    algo = getattr(row, "TSE_SIG_ALGO", None)
    t.time_fmt = getattr(row, "TSE_ZEITFORMAT", None) or ""
    enc = (getattr(row, "TSE_PD_ENCODING", None) or "UTF-8").upper()
    t.encoding = "ascii" if enc == "ASCII" else "utf-8"
    if algo and algo.startswith("ecsdsa"):
        t.problem = "algo_unsupported"
        return t
    if algo not in ALGOS or t.time_fmt not in ("unixTime", "utcTime", "utcTimeWithSeconds", "generalizedTime",
                                               "generalizedTimeWithMilliseconds"):
        t.problem = "algo"
        return t
    t.alg_oid, t.hash_cls = ALGOS[algo]
    t.hash_name = t.hash_cls.name.upper().replace("-", "_")
    given = getattr(row, "TSE_SERIAL", None)
    given_b = None
    if given:
        try:
            given_b = bytes.fromhex(given)
        except ValueError:
            given_b = None
    pk = getattr(row, "TSE_PUBLIC_KEY", None)
    keys, point, spki = [], None, None
    if pk:
        try:
            keys, point, spki = load_public_keys(pk)
        except (binascii.Error, ValueError):
            keys, point, spki = [], None, None
    if not keys:
        # TSE_PUBLIC_KEY unusable: use the certificate's key, but only if its hash is TSE_SERIAL, so it is
        # provably this TSE's key. The export defect itself is reported (9009) once per TSE.
        for k2, p2, s2 in certificate_keys(row):
            if given_b is not None and given_b in (hashlib.sha256(p2).digest(), hashlib.sha256(s2).digest()):
                keys, point, spki = k2, p2, s2
                seen = ctx.__dict__.setdefault("_key_from_cert", set())
                if (given, pk) not in seen:
                    seen.add((given, pk))
                    ctx.findings.add(9009, str(row.TSE_ID), (pk or "")[:40], file="tse.csv", line=row.lineno,
                                     closing=closing.key, tse=str(row.TSE_ID), field="TSE_PUBLIC_KEY")
                break
    if not keys:
        t.problem = "key"
        return t
    t.keys = keys
    by_point = hashlib.sha256(point).digest()
    by_spki = hashlib.sha256(spki).digest() if spki else None
    if given_b is not None and given_b in (by_point, by_spki):
        t.serial = given_b
    else:
        t.serial = by_point
        if given is not None:
            ctx.findings.add(102, file="tse.csv", line=row.lineno, closing=closing.key, tse=str(row.TSE_ID))
    t.serial_alt = [s for s in (by_point, by_spki, given_b) if s and s != t.serial]
    t.usable = True
    return t


# ------------------------------------------------------------------ main entry

class Item:
    __slots__ = ("idx", "tx", "row", "closing", "tse", "client_id", "cands", "sig_der", "utc", "result", "label")


def check_signatures(closings, ctx, jobs: int | None = None):
    f = ctx.findings
    tse_ctx = {}
    items = []
    for c in closings:
        if not c.checkable:
            continue
        for tid, row in c.tses.items():
            tse_ctx[(c.key, tid)] = prepare_tse(row, c, ctx)
        for tx in c.txs.values():
            loc = dict(closing=c.key, bon_id=tx.bon_id)
            if not tx.tse:
                f.add(528, tx.bon_id, file="transactions.csv", line=tx.rec.lineno, **loc)
                continue
            for r in tx.tse:
                if getattr(r, "TSE_TA_FEHLER", None):
                    f.add(1307, tx.bon_id, r.TSE_TA_FEHLER, file="transactions_tse.csv", line=r.lineno, **loc)
                if not getattr(r, "TSE_TA_SIG", None):
                    continue
                t = tse_ctx.get((c.key, r.TSE_ID))
                if t is None:
                    f.add(524, tx.bon_id, r.TSE_ID, file="transactions_tse.csv", line=r.lineno, **loc)
                    continue
                cands = pd_candidates(tx, r, c, ctx, loc)
                if not cands:
                    t.stats["skipped"] += 1
                    continue
                # ClientId
                term = tx.rec.TERMINAL_ID
                if term:
                    trow = c.terminals.get(term)
                    cid = getattr(trow, "TERMINAL_SERIENNR", None) if trow is not None else None
                    if not cid:
                        f.add(511, tx.bon_id, term, file="transactions.csv", line=tx.rec.lineno, **loc)
                        t.stats["skipped"] += 1
                        continue
                else:
                    cid = getattr(c.register, "KASSE_SERIENNR", None)
                    if not cid:
                        f.add(525, tx.bon_id, file="cashregister.csv", **loc)
                        t.stats["skipped"] += 1
                        continue
                if not t.usable:
                    # the TSE itself cannot be used (key / algorithm): counted once per TSE below
                    t.stats["skipped"] += 1
                    t.stats.setdefault("blocked", []).append(tx.bon_id)
                    continue
                if r.TSE_TA_ENDE is None or r.TSE_TANR is None or r.TSE_TA_SIGZ is None:
                    t.stats["skipped"] += 1      # missing / malformed value already reported (113/118/123)
                    continue
                try:
                    sig_der = plain_to_der(base64.b64decode(r.TSE_TA_SIG, validate=True))
                except (binascii.Error, ValueError):
                    sig_der = None      # 117 already reported
                if sig_der is None:
                    t.stats["skipped"] += 1
                    continue
                it = Item()
                it.idx, it.tx, it.row, it.closing, it.tse = len(items), tx, r, c, t
                it.client_id, it.cands, it.sig_der = cid, cands, sig_der
                it.utc = r.TSE_TA_ENDE.as_if_utc()
                it.result = None
                it.label = None
                items.append(it)
                if t.first_end is None or it.utc < t.first_end:
                    t.first_end = it.utc
                if t.last_end is None or it.utc > t.last_end:
                    t.last_end = it.utc

    # TSE-level problems: one finding per TSE, with the number of receipts affected
    for t in tse_ctx.values():
        blocked = t.stats.get("blocked", [])
        n = len(blocked)
        if not n:
            continue
        loc = dict(closing=t.tid[0], tse=str(t.tid[1]), file="tse.csv", line=t.row.lineno)
        if t.problem == "algo_unsupported":
            f.add(9906, t.row.TSE_SIG_ALGO, n, count=n, **loc)
        else:
            f.add(516, blocked[0], n, count=n, **loc)

    _learn(items)
    _verify_all(items, jobs, getattr(ctx, "progress", None))
    _diagnose(items, ctx)
    ctx.tse_stats = {f"{t.tid[0][0]}|{t.tid[0][2]}|{t.tid[1]}": dict(t.stats, blocked=len(t.stats.get("blocked", [])),
                                                                     causes=t.causes, serial=t.serial.hex() if t.serial else None,
                                                                     algo=getattr(t.row, "TSE_SIG_ALGO", None))
                     for t in tse_ctx.values()}
    ctx.tse_contexts = tse_ctx
    return items


def _messages(it, version, pd_list, client_id=None, utc=None, tvariant="", serial=None, enc=None, params=b""):
    t = it.tse
    cid = (client_id if client_id is not None else it.client_id).encode("latin-1", "replace")
    tder = time_der(t.time_fmt, utc or it.utc, tvariant)
    out = []
    for _, pd in pd_list:
        out.append(build_message(version, cid, pd.encode(enc or t.encoding, "replace"), it.row.TSE_TA_VORGANGSART,
                                 it.row.TSE_TANR, serial or t.serial, t.alg_oid, it.row.TSE_TA_SIGZ, tder, params))
    return out


def _by_device(items):
    """Group items by physical TSE (serial); one TSE appears in many closings (one context each)."""
    groups = {}
    for it in items:
        groups.setdefault(it.tse.serial or id(it.tse), []).append(it)
    return groups


def _learn(items):
    """Find the log-message version per TSE on a small sample spread over its whole period
    (keeps later work to one verification per receipt)."""
    for lst in _by_device(items).values():
        sample = lst[::max(1, len(lst) // 20)][:20]
        learned = None
        for it in sample:
            for v in VERSIONS:
                if verify_any(it.tse.keys, it.tse.hash_cls, it.sig_der, _messages(it, v, it.cands)) >= 0:
                    learned = v
                    break
            if learned is not None:
                break
        if learned is not None:
            order = [learned] + [x for x in VERSIONS if x != learned]
            for t in {id(it.tse): it.tse for it in lst}.values():
                t.versions = list(order)


def _verify_all(items, jobs, progress=None):
    if not items:
        return
    total = len(items)
    done = 0
    jobs = jobs or max(1, (os.cpu_count() or 1))
    work = []
    for it in items:
        msgs = []
        for v in it.tse.versions:
            msgs.extend(_messages(it, v, it.cands))
        work.append((it, msgs))
    if jobs > 1 and len(items) >= PARALLEL_MIN:
        key_table = {}
        for it, _ in work:
            tid = id(it.tse)
            if tid not in key_table:
                key_table[tid] = ([key_to_der(k) for k in it.tse.keys], it.tse.hash_name)
        payload = [(it.idx, id(it.tse), it.sig_der, msgs) for it, msgs in work]
        size = max(200, len(payload) // (jobs * 4))
        chunks = [payload[i:i + size] for i in range(0, len(payload), size)]
        by_idx = {it.idx: it for it, _ in work}
        with ProcessPoolExecutor(max_workers=jobs, initializer=_worker_init, initargs=(key_table,)) as ex:
            for res in ex.map(_worker_verify, chunks):
                for idx, ok in res:
                    by_idx[idx].result = ok
                done += len(res)
                if progress:
                    progress("signatures", done, total)
    else:
        for n, (it, msgs) in enumerate(work, 1):
            it.result = verify_any(it.tse.keys, it.tse.hash_cls, it.sig_der, msgs)
            if progress and (n % 250 == 0 or n == total):
                progress("signatures", n, total)
    for it, _ in work:
        ncand = len(it.cands)
        if it.result >= 0:
            it.label = it.cands[it.result % ncand][0]
            it.tse.stats["ok"] += 1
        else:
            it.tse.stats["fail"] += 1


DIAG_ORDER = ("local_time", "client_id_case", "client_id_source", "pd_variant", "pd_net_amounts", "log_version",
              "time_precision", "pd_encoding", "serial_source", "alg_params")


def _variants(it):
    """Yield (cause, messages, labels) for one failed item; each variant changes one thing.

    labels[i] says, language-neutrally, what the TSE signed if messages[i] verifies (sig_* terms).
    """
    t = it.tse
    v0 = t.versions[0]
    base = it.cands
    raw = it.row.TSE_TA_ENDE
    nb = len(base)
    if LOCAL_TZ is not None:
        utc = raw.dt.replace(tzinfo=LOCAL_TZ).astimezone(UTC)
        yield "local_time", _messages(it, v0, base, utc=utc), [f"@sig_time|{utc.strftime('%Y-%m-%dT%H:%M:%SZ')}"] * nb
    cid = it.client_id
    alts = sorted({cid.upper(), cid.lower(), cid.strip()} - {cid})
    if alts:
        yield ("client_id_case", [m for a in alts for m in _messages(it, v0, base, client_id=a)],
               [f"@sig_client|{a}" for a in alts for _ in base])
    others = set()
    reg = getattr(it.closing.register, "KASSE_SERIENNR", None)
    if reg:
        others.add(reg)
    for trow in it.closing.terminals.values():
        if getattr(trow, "TERMINAL_SERIENNR", None):
            others.add(trow.TERMINAL_SERIENNR)
    others.discard(cid)
    if others:
        yield ("client_id_source", [m for o in sorted(others) for m in _messages(it, v0, base, client_id=o)],
               [f"@sig_client|{o}" for o in sorted(others) for _ in base])
    pv = variant_candidates(it.tx, it.closing, it.row.TSE_TA_VORGANGSART)
    if pv:
        yield "pd_variant", _messages(it, v0, pv), [f"@sig_pd|{pd}" for _, pd in pv]
    nv = variant_candidates(it.tx, it.closing, it.row.TSE_TA_VORGANGSART, ("net", "net_keep0"))
    if nv:
        yield "pd_net_amounts", _messages(it, v0, nv), [f"@sig_pd|{pd}" for _, pd in nv]
    if len(t.versions) > 1:
        yield ("log_version", [m for v in t.versions[1:] for m in _messages(it, v, base)],
               [f"@sig_logver|{v}" for v in t.versions[1:] for _ in base])
    tv = "der_fraction" if t.time_fmt == "generalizedTimeWithMilliseconds" else ("round" if t.time_fmt == "unixTime" else "")
    if tv:
        yield "time_precision", _messages(it, v0, base, tvariant=tv), ["@sig_time_precision"] * nb
    other_enc = "latin-1" if t.encoding == "utf-8" else "utf-8"
    if any(pd.encode(other_enc, "replace") != pd.encode(t.encoding, "replace") for _, pd in base):
        yield "pd_encoding", _messages(it, v0, base, enc=other_enc), [f"@sig_encoding|{other_enc}"] * nb
    if t.serial_alt:
        yield ("serial_source", [m for sa in t.serial_alt for m in _messages(it, v0, base, serial=sa)],
               [f"@sig_serial|{sa.hex()[:16]}" for sa in t.serial_alt for _ in base])
    yield "alg_params", _messages(it, v0, base, params=der.NULL), ["@sig_alg_params"] * nb


def expected_pd(it) -> str | None:
    """The processData DSFinV-K requires for this transaction (rebuilt, else the exported one)."""
    d = dict(it.cands)
    return d.get("rebuilt") or d.get("given")


def _diagnose(items, ctx):
    """Find why signatures fail, per physical TSE: full search for the first DIAG_LIMIT failures,
    then the cause learned from them (seen >= 3 times) is tried first for every later failure."""
    f = ctx.findings
    failed = [it for it in items if it.result is not None and it.result < 0]
    for lst in _by_device(failed).values():
        learned = None
        causes = {}
        for n, it in enumerate(lst):
            t = it.tse
            cause = signed = None
            if learned is not None:
                for cname, msgs, labels in _variants(it):
                    if cname == learned:
                        i = verify_any(t.keys, t.hash_cls, it.sig_der, msgs)
                        if i >= 0:
                            cause, signed = cname, labels[i]
                        break
            if cause is None and n < DIAG_LIMIT:
                for cname, msgs, labels in _variants(it):
                    i = verify_any(t.keys, t.hash_cls, it.sig_der, msgs)
                    if i >= 0:
                        cause, signed = cname, labels[i]
                        break
            if cause:
                t.causes[cause] = t.causes.get(cause, 0) + 1
                t.stats["explained"] += 1
                causes[cause] = causes.get(cause, 0) + 1
                if learned is None and causes[cause] >= 3:
                    learned = cause
            exp = expected_pd(it)
            f.add(517, it.tx.bon_id, closing=it.closing.key, bon_id=it.tx.bon_id, tse=str(t.tid[1]),
                  file="transactions_tse.csv", line=it.row.lineno, cause=cause,
                  found=signed or ("@sig_unknown" if n < DIAG_LIMIT else (f"@sig_not_learned|{learned}" if learned else f"@sig_not_diagnosed|{DIAG_LIMIT}")),
                  expected=f"@exp_pd|{exp}" if exp else None)
        if causes:
            top, cnt = max(causes.items(), key=lambda kv: kv[1])
            t0 = lst[0].tse
            f.add(9901, str(t0.tid[1]), top, cnt, len(lst), closing=t0.tid[0], tse=str(t0.tid[1]), file="tse.csv",
                  line=t0.row.lineno, cause=top)
