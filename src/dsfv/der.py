"""Minimal DER encoder for rebuilding TSE log messages (BSI TR-03151)."""
from __future__ import annotations


def length(n: int) -> bytes:
    if n < 0x80:
        return bytes([n])
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(b)]) + b


def tlv(tag: int, content: bytes) -> bytes:
    return bytes([tag]) + length(len(content)) + content


def int_content(v: int) -> bytes:
    """Two's-complement minimal content octets of an INTEGER."""
    if v >= 0:
        return v.to_bytes((v.bit_length() + 8) // 8, "big")
    return v.to_bytes(((v + 1).bit_length() + 8) // 8, "big", signed=True)


def integer(v: int) -> bytes:
    return tlv(0x02, int_content(v))


def oid(dotted: str) -> bytes:
    arcs = [int(x) for x in dotted.split(".")]
    out = bytearray()
    first = arcs[0] * 40 + arcs[1]
    for a in [first] + arcs[2:]:
        chunk = [a & 0x7F]
        a >>= 7
        while a:
            chunk.append(0x80 | (a & 0x7F))
            a >>= 7
        out.extend(reversed(chunk))
    return tlv(0x06, bytes(out))


def octet_string(b: bytes) -> bytes:
    return tlv(0x04, b)


def sequence(*parts: bytes) -> bytes:
    return tlv(0x30, b"".join(parts))


NULL = b"\x05\x00"


def read_tlv(buf: bytes, pos: int = 0):
    """Return (tag, content_start, content_end) of the TLV at pos (definite lengths only)."""
    tag = buf[pos]
    l0 = buf[pos + 1]
    if l0 < 0x80:
        return tag, pos + 2, pos + 2 + l0
    n = l0 & 0x7F
    if n == 0 or n > 4:
        raise ValueError("unsupported length")
    ln = int.from_bytes(buf[pos + 2:pos + 2 + n], "big")
    start = pos + 2 + n
    return tag, start, start + ln
