# 00 — Overview

## Problem
German law (§146a AO, KassenSichV) requires every electronic cash register to have each transaction signed by a certified TSE and to export its data in the DSFinV-K format. During a **Kassennachschau** (unannounced inspection) or **Außenprüfung** (tax audit) the tax office receives this export and checks it with its own tools. Inconsistent sums, invalid TSE signatures or missing data undermine the credibility of the books and can lead to a **Hinzuschätzung** (the tax office estimating revenue and taxing it).

Restaurant owners usually cannot read the German, technical error lists that tools like AmadeusVerify produce, and they don't know whether a problem is theirs, the POS vendor's or the tax advisor's.

## What we build
A verifier that:
1. Reads a DSFinV-K export (CSV + index.xml); later also DFKA-Taxonomie JSON, TSE TAR exports and receipt QR codes.
2. Runs the same checks as AmadeusVerify and reports the same codes (100–1699).
3. Runs extra audit-relevant checks AV doesn't (codes 9000+).
4. Is noticeably faster (targets in project/performance.md).
5. Writes a **summary error report** in Vietnamese and English (German optional): what is wrong, how serious it is in an audit, who has to fix it and how.

## Users
| User | Needs | Language |
|---|---|---|
| Restaurant owner | Traffic-light verdict, plain explanation, who to call | vi |
| Tax advisor / bookkeeper | Exact findings, counts, evidence per closing | de / en |
| POS vendor support | File, line, field, expected vs. actual | en / de |
| Developers (us) | Logs, parity diffs vs. AV | en |

## Goals
- **G1 Compatibility** — same code = same condition as AV. Deviations are deliberate and documented.
- **G2 Speed** — parse once, parallelize per closing, check each TSE certificate once, work offline.
- **G3 Explainability** — group thousands of findings into root causes ("all signatures fail because times were exported in local time").
- **G4 Privacy** — data never leaves the machine, except optional certificate/CRL lookups that send only TSE serials and certificate URLs.
- **G5 Versioned rules** — DSFinV-K 2.x now, 3.0 next; rules live in data files, not in code.
- **G6 Bilingual output** — rendered from one language-neutral result file.

## Non-goals
- Not a certified or official tool; output is not legal or tax advice.
- Never modifies the export.
- Not a POS or TSE management tool.
- DSFinV-TW (taxi meters): codes reserved, not planned for restaurants.

## Scope by release
| Release | Contents |
|---|---|
| **MVP** | DSFinV-K CSV 2.0–2.4; field, linking and arithmetic checks; TSE signature check; offline certificate check; HTML + XLSX + JSON + CSV report in vi/en; CLI |
| v1.1 | Online PKI/CRL checks with cache; desktop GUI (drag & drop); Windows/macOS installers |
| v1.2 | TSE TAR reader + TAR↔DSFinV-K diff; extended audit checks |
| v1.3 | Taxonomie JSON; receipt QR (text + photo); PDF report |
| v2 | DSFinV-K 3.0 |

## Regulatory context
- **DSFinV-K 2.4** — announced by BMF letter of 12 Jan 2024; the version for today's records.
- **DSFinV-K 3.0** — published on the BZSt site on 30 Oct 2026; mandatory for records after 31 Dec 2028, optional for records after 31 Dec 2027. Business associations warned during consultation that backward compatibility may not be kept, so the tool must detect the version and load the matching rule set.
- **Restaurant VAT** — food has been permanently at 7 % since 1 Jan 2026 (eat-in and take-away); drinks stay at 19 %. Exports covering 2024–2025 have eat-in food at 19 %. Used by the VAT plausibility check (algorithm/10).

## Sources
- DSFinV-K 2.4 BMF letter: https://www.steuerschroeder.de/blog/?p=73529
- DSFinV-K 3.0 dates: https://www.datev.de/web/de/berufsgruppenuebergreifend/nachrichten/ndsr/steuern/bekanntmachung-eines-hinweises-auf-die-veroeffentlichung-der-akt , https://www.ebnerstolz.de/de/unser-angebot/leistungen/steuerberatung/allgemeine-steuerberatung/aeao-kassensysteme-115024.html
- 3.0 compatibility concerns: https://www.lobbyregister.bundestag.de/media/36/32/712665/Stellungnahme-Gutachten-SG2603260070.pdf
- Restaurant VAT 2026: https://www.ihk.de/kassel-marburg/brancheninformationen/tourismus/reduzierter-mehrwertsteuersatz-6846678
