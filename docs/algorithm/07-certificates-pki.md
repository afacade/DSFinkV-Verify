# A7 — Certificates, PKI, CRL

Codes: 199–202, 204–226, 1200–1203 (203 is QR-only, see A9) (+ ours 9506)

Runs **once per distinct TSE certificate**, asynchronously from the start of the run (A0).

## 1. Get the certificate(s)
```
data = TSE_ZERTIFIKAT_I + _II + _III + _IV + _V …   # max 1 000 chars each; parts III+ only if > 2 000 chars,
                                                      # declared in index.xml — read every TSE_ZERTIFIKAT_* column in order
if data is PEM → 1121, strip armor
der = base64_decode(data) or 207(data prefix)
certs = one DER cert, concatenated DER certs, or a PEM bundle; leaf first
parse error → 207
leaf public key must equal TSE_PUBLIC_KEY, else 516 for this TSE
```

## 2. Identify the PKI (vendor)
```
org = leaf.issuer.O (or subject.O)
no org      → 200; provider = generic (CRL only)
provider    = providers.yaml match on org / root fingerprint
              else 201(org); provider = generic (CRL only)
```
`trust/providers.yaml` (data, updatable without a release):
```yaml
- id: swissbit
  match: { issuer_o: ["<tbd>"] }              # ⚠ VERIFY
  roots: [roots/<tbd>.cer]
  online: { kind: rest, url: "<tbd>" }         # codes 210–216
- id: ldap-pki
  match: { issuer_o: ["<tbd>"] }               # e.g. D-TRUST ⚠ VERIFY
  online: { kind: ldap, url: "<tbd>" }         # codes 220–223, 226
- id: gastromis
  online: { kind: "<tbd>" }                    # code 224
- id: generic
  online: { kind: crl_only }                   # 1201
```
Which TSE vendors exist, their roots and endpoints is research item Q6.

## 3. Build & validate the chain offline
```
chain = given certs + local trust store (trust/roots, trust/intermediates)
fill missing links by issuer/subject and AKI/SKI
no path to a root → 206(chain)                         # AV also fills from stored certs
PKI won't serve the whole chain and local copies missing → 225 (CRL check impossible)
length > 100 → 223
verify each signature, basic constraints, key usage
root ≠ provider's expected root → 204(expected)          # typical: test TSE with test certificate
any of the above failed → 208 (offline check summary)
```
Validity period is evaluated at **signing time** (min / max TSE_TA_ENDE of this TSE), not today. Invalid at signing time → ours 9506. Expired only today → info (normal for old data).

## 4. Revocation via CRL (online, cached)
```
for cert in chain except root:
  urls = CRL distribution points; none → 205(cert)
  crl  = cache.get(url) if now < nextUpdate else download(timeout 5 s, 2 retries)
         download failed → 217 (environment if network is down)
  CRL built from PKI information invalid → 218
  CRL not signed by the expected key → 199; signature invalid → 219
  cert.serial listed → 202(revocation date); add context: before / after the first and last signature of this TSE
```

## 5. Vendor PKI checks (online)
| Kind | Step | Codes |
|---|---|---|
| REST | status / chain by TSE serial | 210 unreachable, 211 bad HTTP status, 212 unparsable answer, 213 PKI not operational, 214 serial not found, 215 not valid, 216 revoked(reason, time) |
| LDAP | search certificate | 226 unreachable, 220 service error(code), 221 not found, 222 unparsable |
| any | chain from PKI ≠ chain in export | 209 |
| Gastro-MIS | vendor-specific | 224(message) |
| unknown vendor | CRL only; signatures graded as warnings | 1201 |

1200 is obsolete in AV; never emitted.

## 6. Result
```
TseTrust { level: trusted | crl_only | untrusted | unknown_offline, findings, checked_at, sources }
```
Network-caused results (210, 217, 226, 1202) go to the report section "could not be checked", not into the data verdict.

## 7. Cache (`~/.dsfv/cache`)
| Item | Key | Fresh until |
|---|---|---|
| CRL | URL hash | CRL nextUpdate |
| Vendor status | TSE serial | 7 days (config) |
| Built chain | leaf fingerprint | trust-store version changes |

`--offline` uses only the cache and states its age ("revocation status as of 2026-11-01").
