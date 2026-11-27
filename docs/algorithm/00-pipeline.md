# A0 — Pipeline

## Stages
| # | Stage | Input → output | Doc |
|---|---|---|---|
| S0 | Detect input & DSFinV-K version | path → file set, version | 04, A1 |
| S1 | index.xml | file set → table settings | A1 |
| S2+S3 | CSV read + field validation (fused, one pass) | bytes → typed rows | A1, A2 |
| S4 | Assemble closings | rows → `Closing` objects | A3 |
| S5 | Transaction & closing arithmetic | Closing → findings | A4 |
| S6 | processData rebuild / parse | Transaction → PD candidates | A5 |
| S7 | Signature verification | PD + TSE context → findings | A6 |
| S8 | Certificates / PKI (per TSE, async) | tse.csv → trust level | A7 |
| S9 | TAR (optional) | .tar → log index, diff | A8 |
| S10 | Extended checks | model → 9xxx findings | A10 |
| S11 | Re-grade, aggregate, render | findings → result.json → reports | output/report |

## Execution order (for speed)
```mermaid
sequenceDiagram
  participant M as Main thread
  participant P as PKI worker (async)
  participant W as Worker pool
  M->>M: S0 detect, S1 index.xml
  M->>M: read small master files first (tse.csv, cashregister.csv, vat.csv …)
  M-->>P: start S8 for each distinct TSE certificate
  M->>W: S2/S3 read big files in parallel (one file per worker)
  W->>M: typed rows
  M->>M: S4 assemble (hash joins)
  M->>W: per closing: S5, S6, S7
  P-->>M: trust level per TSE
  M->>M: S9, S10, S11 re-grade by trust, aggregate, render
```
Network latency hides behind CSV parsing: certificate lookups start before lines.csv is read.

## Profiles
| Profile | What changes | AV equivalent |
|---|---|---|
| `full` (default) | all checks; formatting slips are errors (114, 115, 119) | full check ⚠ VERIFY AV naming |
| `lenient` | formatting slips become warnings: 114→1114, 115→1115 (truncate), 119→1119; base64 serial → 1120; PEM chain → 1121 | "kleine Prüfung" |
| `quick` | stages S0–S5 only: no signatures, no PKI. Seconds even on large exports | — |
| `--offline` (flag) | no network; PKI from cache only; uncached → "not checked" note, not an error | — |

## Cascade suppression
| If … | then skip / downgrade | Why |
|---|---|---|
| 105 (no closings) | everything after S4 | nothing to check |
| 122 / 129 for a closing | S5–S7 for that closing; status "not checkable" | avoids hundreds of false arithmetic errors |
| 112 on a row | row excluded from sums | key unknown |
| 123 on an amount field | checks using that field → "not evaluable" | can't compute |
| 113 on BON_TYP | tx not treated as "Beleg" for 504–509; signature still checked | |
| 528, or empty signature | no 517 for that tx | nothing to verify |
| 512 / 514 (no usable processData) | no 517 | |
| TSE key unparsable (207 / 516) | one 516 per TSE with count, not one per tx | single root cause |
| unknown PKI (1201) | valid signatures still shown valid, flagged "key not anchored" | AV behaviour |
| network errors (210, 217, 226, 1202) | category "environment"; excluded from the data verdict | not the restaurant's fault |

## Limits & aggregation
- result.json keeps every finding.
- XLSX keeps at most N detail rows per (code, closing) (default 1 000) and summarizes the rest as counts.
- The summary groups findings sharing code + cause + parameters other than row ids (output/report).

## Error 100
Each closing runs inside a panic/exception guard. An unexpected failure becomes **100** for that closing, with a log reference, and the run continues. A run log (`dsfv-<timestamp>.log`) is always written so users can send it to support — the same idea as AV's LogFile.
