# Performance plan

"Faster than AV" must be measured, not claimed. First step: time AV on the same exports (Q2) and record it below.

## Where time usually goes (hypotheses to verify with a profiler)
| Cost | Typical cause | Our answer |
|---|---|---|
| Network | certificate / CRL / PKI lookups, possibly repeated | once per TSE, async from t = 0, disk cache, `--offline` |
| Signature verification | one ECDSA verify per receipt | parallel on all cores; key parsed once; constant DER pre-encoded; learned variants |
| Parsing | generic CSV libraries, many string copies | memory-mapped files, byte-slice state machine, lazy conversion, one file per thread |
| Linking | nested loops / repeated lookups | hash joins on interned keys, O(rows) |
| Arithmetic | re-scanning tables per check | one pass per closing with accumulators |
| Reporting | millions of rows in Excel | grouped summary; detail rows capped per (code, closing) |
| Diagnosis of 517 | trying many variants | only after failure, capped at 50 per TSE, then learned cause first |

## Techniques checklist
- [ ] mmap input; no full copies of CSV text
- [ ] intern Z_KASSE_ID / Z_ERSTELLUNG / BON_ID → u32
- [ ] fixed-point `Dec` (no BigDecimal allocations)
- [ ] read master files first and start PKI work immediately
- [ ] parallel file reading; parallel per-closing checks (rayon)
- [ ] batch signatures per TSE; pre-encoded constant DER pieces
- [ ] CRL and PKI cache with nextUpdate / TTL
- [ ] `quick` profile for instant feedback (no crypto, no network)
- [ ] streaming XLSX writer

## Targets (to confirm with benchmarks)
Reference dataset "1 year, 1 register": ≈50 k receipts, ≈300 k lines, 1 TSE, ≈365 closings.

| Scenario | Target on a 4-core laptop |
|---|---|
| `quick`, 1 year | ≤ 2 s |
| `full --offline`, 1 year | ≤ 10 s |
| `full` online, cold cache | ≤ 10 s + network round-trips for 1 TSE |
| `full`, 10 registers × 1 year | ≤ 60 s |
| Peak memory, 1 year | ≤ 500 MB |

These targets were written for a Rust core. The `full` target cannot be met in any language with Brainpool
TSEs: 50 000 brainpoolP384r1 verifications at ~1 300 / s per core take ~9.6 s on 4 cores for the crypto alone.

## Measured (Python build, 23 Nov 2026)
Synthetic one-year export: 365 closings, 50 005 receipts, 124 605 lines (fewer lines per receipt than the
reference), 1 TSE with brainpoolP384r1, 66 MB of CSV. Machine: 2-core cloud VM, Python 3.13.

| Stage | `quick` | `full --offline` |
|---|---|---|
| read + validate | 4.9 s | 4.6 s |
| assemble (linking) | 1.6 s | 1.6 s |
| arithmetic | 0.3 s | 0.3 s |
| signatures (2 processes) | — | 21.8 s |
| certificates, extended | 0.1 s | 0.1 s |
| **total check** | **7.0 s** | **28.5 s** |
| reports vi + en (HTML, XLSX, CSV, JSON) | 0.2 s | 0.3 s |
| peak memory (main process) | 0.49 GB | 0.54 GB |

Expected on a 4-core laptop: `full` ≈ 15–18 s (signatures scale with cores); P-256 TSEs are ~8× faster to verify.
`pytest -m slow -s` re-runs the benchmark (`DSFV_BENCH_DAYS=365` for a full year).

What made reading fast enough: columns are validated as a whole and every distinct clean value is checked once
(dict lookup at C speed for repeats; switched off for columns of unique values); files whose physical lines are
one record each are parsed in 50 000-row chunks by the C `csv` reader; timestamps use `datetime.fromisoformat`
after a strict regex. Memory grows with the export (records are kept for linking): plan ~0.5 GB per register-year.

Real exports (25 Nov 2026, dsfv 0.2.2, 2-core cloud VM): Bless Bite 2022 (177 closings, 3 968 receipts, no TSE data)
1.4 s; Bless Bite 2023 (74 closings, 975 receipts) 0.6 s, all reports and dashboards included.

## Benchmark harness
- Synthetic generator (project/testing.md) at 1×, 10×, 100× the reference size.
- Report per-stage timings in result.json (`run.timings`).
- CI regression gate: fail if a stage gets > 20 % slower on the 10× dataset.

## Baseline vs. AV (fill in)
| Dataset | AV time | dsfv time | Notes |
|---|---|---|---|
| real-anon-01 | | | |
| synthetic-10x | | | |
