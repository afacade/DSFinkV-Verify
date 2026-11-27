"""Findings: language-neutral results (code + positional params + location)."""
from __future__ import annotations

from collections import Counter


class Finding:
    __slots__ = ("code", "params", "file", "line", "closing", "bon_id", "pos", "field",
                 "tse", "cause", "count", "sev", "found", "expected", "when")

    def __init__(self, code, params=(), file=None, line=None, closing=None, bon_id=None,
                 pos=None, field=None, tse=None, cause=None, count=1, sev=None,
                 found=None, expected=None, when=None):
        self.code = code
        self.params = tuple(params)
        self.file = file
        self.line = line
        self.closing = closing      # (Z_KASSE_ID, Z_ERSTELLUNG, Z_NR) raw strings
        self.bon_id = bon_id
        self.pos = pos
        self.field = field
        self.tse = tse
        self.cause = cause
        self.count = count          # occurrences this finding stands for (aggregated findings)
        self.sev = sev              # severity override; None = catalog default
        self.found = found          # the value in the export (language-neutral; may be a term token)
        self.expected = expected    # what DSFinV-K / the other files require
        self.when = when            # receipt date-time (BON_ENDE as exported) for receipt-level findings

    def to_dict(self):
        d = {"code": self.code, "params": [str(p) for p in self.params]}
        for k in ("file", "line", "bon_id", "pos", "field", "tse", "cause", "sev", "found", "expected", "when"):
            v = getattr(self, k)
            if v is not None:
                d[k] = v
        if self.closing is not None:
            d["closing"] = list(self.closing)
        if self.count != 1:
            d["count"] = self.count
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(d["code"], d.get("params", ()), d.get("file"), d.get("line"),
                   tuple(d["closing"]) if d.get("closing") else None, d.get("bon_id"),
                   d.get("pos"), d.get("field"), d.get("tse"), d.get("cause"),
                   d.get("count", 1), d.get("sev"), d.get("found"), d.get("expected"), d.get("when"))

    def __repr__(self):
        return f"Finding({self.code}, {self.params}, file={self.file}, line={self.line}, bon={self.bon_id}, cause={self.cause})"


class Findings:
    """Collector with a cap per (code, file, closing) so a systematic defect cannot flood memory.

    `total[code]` always holds the exact number of occurrences; `suppressed` the ones not stored.
    """

    def __init__(self, cap: int = 2000):
        self.items: list[Finding] = []
        self.total: Counter = Counter()
        self.suppressed: Counter = Counter()
        self._per: Counter = Counter()
        self.cap = cap
        self.adds = 0               # number of add() calls; lets callers see whether a check reported anything
        # exact statistics per report group (code, cause, field, file): [count, {closing keys}]
        self.groups: dict = {}

    def _group(self, code, cause, field, file, closing, count):
        g = self.groups.get((code, cause, field, file))
        if g is None:
            g = self.groups[(code, cause, field, file)] = [0, set()]
        g[0] += count
        if closing is not None:
            g[1].add(closing)

    def add(self, code: int, *params, count: int = 1, **loc) -> None:
        self.adds += 1
        self.total[code] += count
        self._group(code, loc.get("cause"), loc.get("field"), loc.get("file"), loc.get("closing"), count)
        key = (code, loc.get("file"), loc.get("closing"))
        if self._per[key] >= self.cap:
            self.suppressed[code] += count
            return
        self._per[key] += 1
        self.items.append(Finding(code, params, count=count, **loc))

    def add_finding(self, f: Finding) -> None:
        self.total[f.code] += f.count
        self._group(f.code, f.cause, f.field, f.file, f.closing, f.count)
        key = (f.code, f.file, f.closing)
        if self._per[key] >= self.cap:
            self.suppressed[f.code] += f.count
            return
        self._per[key] += 1
        self.items.append(f)

    def codes(self) -> set:
        return set(self.total)

    def __len__(self):
        return len(self.items)
