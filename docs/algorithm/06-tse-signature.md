# A6 — TSE signature verification

Codes: 102, 510, 511, 516, 517, 524, 525, 528, 1307 (+ ours 9901)

## Background
For every finished transaction the TSE writes a log message (BSI TR-03151) and signs it. The DSFinV-K export contains the pieces (transactions_tse.csv, tse.csv, the transaction data); we rebuild the signed bytes and verify the ECDSA signature with the TSE's public key.

TR-03151 defines the signature input as the **concatenation of all log-message elements that precede the signature**, each DER-encoded, and explicitly **not** wrapped in an extra SEQUENCE.

## 1. Per TSE (once, cached)
```
prepare_tse(tse_row):
  key   = parse TSE_PUBLIC_KEY (raw EC point or SubjectPublicKeyInfo); if absent, from leaf certificate
          failure → 516, reported once for this TSE with a count of affected transactions
  curve = from certificate / SPKI parameters (brainpoolP256r1/P384r1/P512r1, P-256, P-384)
  hash, oid = SIG_ALGOS[TSE_SIG_ALGO]                # table below; unknown → 516
  serial_calc = SHA-256(key in the certificate)      # TR-03153 §7.5; hex octet string. ⚠ VERIFY exact bytes (raw point vs SPKI) — Q4
  if TSE_SERIAL != hex(serial_calc) → 102; use serial_calc
  versions = [2, 3]     # log format version: TR-03153 1.0.x TSEs use 2, TR-03151-1 based TSEs use 3
  pre-encode constant DER pieces: version, OID, serial, algorithm
```
| TSE_SIG_ALGO | OID ⚠ VERIFY (BSI TR-03111) | Hash |
|---|---|---|
| ecdsa-plain-SHA256 | 0.4.0.127.0.7.1.1.4.1.3 | SHA-256 |
| ecdsa-plain-SHA384 | 0.4.0.127.0.7.1.1.4.1.4 | SHA-384 |
| ecdsa-plain-SHA512 | 0.4.0.127.0.7.1.1.4.1.5 | SHA-512 |
| ecdsa-plain-SHA3-256 / 384 / 512 | 0.4.0.127.0.7.1.1.4.1.9 / 10 / 11 | SHA3 |

## 2. Per transaction
```
check_tx(T, closing):
  if T.tse is empty → 528(T)               # a TSE failure must be described instead (TSE_TA_FEHLER)
  for R in T.tse:
    if R.TSE_TA_FEHLER not empty → 1307(T, text)
    if R.TSE_TA_SIG empty → continue        # covered by 528 / 1307
    tse = closing.tses[R.TSE_ID] or { 524(T, R.TSE_ID); continue }
    client_id = T.terminal_id
                  ? closing.terminals[T.terminal_id]?.TERMINAL_SERIENNR   # missing → 511
                  : closing.register.KASSE_SERIENNR                       # empty → 525
    pds = candidates_from_A5(T, R)          # given and/or rebuilt; none → 512/514 already emitted
    for v in tse.versions (learned one first):
      for pd in pds:
        M = build_message(v, client_id, pd, R, tse)
        if ecdsa_verify(tse.key, tse.hash(M), plain_to_rs(base64(R.TSE_TA_SIG))):
            record OK(v, pd variant); next R
    diagnose(T, R, tse)  → 517(T) with cause, if one is found
  unexpected exception anywhere → 510(T)
```

## 3. build_message (transaction log, FinishTransaction) ⚠ VERIFY every tag against a TAR (M0)
```
M = INTEGER(version)
 || OID 0.4.0.127.0.7.3.7.1.1                       # id-SE-API-transaction-log
 || [0x80] PrintableString "FinishTransaction"      # operationType
 || [0x81] PrintableString client_id
 || [0x82] OCTET STRING  pd (bytes in TSE_PD_ENCODING)
 || [0x83] PrintableString processType (TSE_TA_VORGANGSART)
 ||                                                 # [0x84] additionalExternalData — absent
 || [0x85] INTEGER TSE_TANR
 ||                                                 # [0x86] additionalInternalData — absent
 || OCTET STRING serial (32 bytes)
 || SEQUENCE { OID sig-algo }                       # parameters absent ⚠ VERIFY
 ||                                                 # seAuditData — absent
 || INTEGER TSE_TA_SIGZ
 || TIME(TSE_TA_ENDE in UTC)
```
| TSE_ZEITFORMAT (string formats confirmed by the DSFinV-K 2.3 text) | Encoding of signatureCreationTime (ASN.1 type ⚠ VERIFY with TAR) |
|---|---|
| unixTime | INTEGER, seconds since epoch |
| utcTime | UTCTime `YYMMDDhhmmZ` |
| utcTimeWithSeconds | UTCTime `YYMMDDhhmmssZ` |
| generalizedTime | GeneralizedTime `YYYYMMDDhhmmssZ` |
| generalizedTimeWithMilliseconds | GeneralizedTime `YYYYMMDDhhmmss.fffZ` |

Signature value: `ecdsa-plain` = r ‖ s, each half of the bytes. Wrong total length for the curve → 516.

**M0 spike:** take one real TSE TAR, decode one Finish log, and confirm every byte of `M` against it. The TAR holds the authoritative encoding.

## 4. Diagnosis when verification fails (our addition)
AV stops at 517 ("format OK, content wrong") and suggests comparing with the TAR by hand. We try targeted variants, most common first, and attach the one that verifies as `cause`:

| Cause id | Variant tried | Real-world bug it reveals |
|---|---|---|
| local_time | TSE_TA_ENDE read as Europe/Berlin, converted to UTC | export wrote local time as if UTC |
| time_precision | ±1 s; milliseconds truncated vs rounded | time formatting |
| client_id_case | upper/lower-case variants of client_id | AV's own example |
| client_id_source | terminal serial ↔ register serial | wrong ClientId source |
| pd_variant | PV1–PV5 from A5 | aggregation / ordering of payments |
| log_version | version 2 ↔ 3 | TSE generation |
| pd_encoding | UTF-8 ↔ Latin-1 | umlauts in processData |

A matching variant still yields **517** (the export is wrong), but with a cause. The report can then say: "the TSE data is authentic; the export has a systematic defect — your POS vendor must fix the export." An **unexplained** 517 remains the high-risk case.

Cost control: diagnose the first 50 failures per TSE; once a cause explains ≥ 3 of them, try that variant first for the remaining failures (one extra verification each instead of up to ~10). One summary per TSE → 9901.

## 5. Interaction with PKI (A7)
After A7 finishes, mathematically valid signatures are graded by the TSE's trust level:
- `trusted` → OK.
- `crl_only` (unknown PKI) → valid, plus warning 1201 at TSE level.
- `untrusted` (wrong root, revoked) → the certificate finding (204 / 202 / 216) is the headline; signatures are listed as "valid against an untrusted key".

## 6. Performance
- Parse the key and precompute curve tables once per TSE.
- Verify in parallel across transactions; one brainpoolP384 verification is expected well under a millisecond ⚠ measure.
- Reuse buffers; constant DER parts are pre-encoded once per TSE.

## Sources
- TR-03151 signature input (concatenation, no extra SEQUENCE): https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Publikationen/TechnischeRichtlinien/TR03151/TR-03151.pdf?__blob=publicationFile
- Log version 2 (TR-03153) / 3 (TR-03153-1): https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Publikationen/TechnischeRichtlinien/TR03153/TR-03153.pdf?__blob=publicationFile&amp=&v=4 , https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Publikationen/TechnischeRichtlinien/TR03153/TR-03153-1_Version1-1-1.pdf?__blob=publicationFile&v=3
