# A8 — TSE TAR export

Codes: 150, 160, 161, 162 (+ ours 9003, 9008, 9502, 9508)

The TAR export from the TSE (BSI TR-03153 format) holds the original signed log messages and certificates. It is the ground truth for explaining 517 and for completeness checks. Optional input (`--tar`).

## 1. Container check
```
size % 512 != 0                          → 161
last 1024 bytes not all zero             → 162   (often a truncated copy)
walk 512-byte headers (ustar; GNU 'L' long names; pax 'x' headers):
  bad header checksum, non-octal size, entry running past the end → 160
```
Entries are read straight from the archive bytes; nothing is extracted to disk.

## 2. Classify entries ⚠ VERIFY name patterns against TR-03153 and real exports
| Pattern (example) | Content |
|---|---|
| `Unixt_<t>_Sig-<n>_Log-Tra_No-<tx>_<Start|Update|Finish>_Client-<id>.log` | transaction log |
| `Unixt_<t>_Sig-<n>_Log-Sys_<event>.log` | system log |
| `Unixt_<t>_Sig-<n>_Log-Aud.log` | audit log |
| `*_X509.cer` / `*.pem` | certificates |
| `info.csv` | TSE info |

## 3. Parse log messages
Strict DER decode into `LogMessage { version, certifiedDataType, certifiedData…, serialNumber, signatureAlgorithm, seAuditData?, signatureCounter, signatureCreationTime, signatureValue }`. Not decodable per TR-03151 → 150(hex of the first 256 bytes).

## 4. Verify each log
Signed bytes = the raw DER of all elements before signatureValue, taken **verbatim from the file** (no re-encoding). Key = the certificate in the TAR whose SHA-256 serial equals serialNumber. Parallel; very fast.

## 5. Index
`(serial, transactionNumber, operation) → log` and `(serial, signatureCounter) → log`.

## 6. TAR ↔ DSFinV-K diff (our main addition)
For every transactions_tse row (serial = tse.TSE_SERIAL, tx = TSE_TANR), find the Finish log and compare field by field:
| Field | DSFinV-K source | Typical finding |
|---|---|---|
| clientId | KASSE_SERIENNR / TERMINAL_SERIENNR | case; wrong source |
| processType | TSE_TA_VORGANGSART | |
| processData | given or rebuilt | byte diff with first differing position |
| signatureCounter | TSE_TA_SIGZ | |
| signatureCreationTime | TSE_TA_ENDE | local vs UTC; precision |
| signatureValue | TSE_TA_SIG | different signature = different event |

This turns an unexplained 517 into an exact cause. AV's KB recommends exactly this comparison, but by hand.

## 7. Completeness checks (ours)
| Code | Check |
|---|---|
| 9003 (E) | Finish log with processType Kassenbeleg-V1 inside the export period has no matching transactions_tse row → a signed receipt is missing from the DSFinV-K data |
| 9502 (W) | transaction-number gaps per TSE; many are legitimate (orders, other processes) → report counts and ranges |
| 9008 (E) | signatureCounter not strictly increasing in signing order (9004 is the duplicate-counter check on the CSV export, A10) |
| 9508 (W) | Start log without Finish (open transactions) |

Only logs whose time falls inside the export's closing range are compared.
