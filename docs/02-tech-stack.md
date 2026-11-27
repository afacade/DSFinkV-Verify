# 02 — Tech stack (decision D1)

## Decision (23 Nov 2026): Python
The team chose **Python 3.10+** for the MVP after measuring both options on the same machine:

| Measurement (2-core cloud VM) | Python 3.13 + `cryptography` 50 | Rust + `openssl` crate |
|---|---|---|
| ECDSA verify, brainpoolP384r1 | 1 297 / s per core | 1 360 / s per core |
| ECDSA verify, NIST P-256 | 10 095 / s per core | 11 662 / s per core |
| CSV parsing | 300 k rows in 1.0 s | — |

Both verify through OpenSSL, so signature checking — the largest cost of a full check — is about the same speed.
RustCrypto's `bp384` 0.6 marks its arithmetic "wip-arithmetic-do-not-use", so a pure-Rust Brainpool path was not
an option anyway. Python is slower at reading and linking (see project/performance.md for the measured one-year
numbers) but needs no compile step and was fastest to build.

Libraries in use: `cryptography` (ECDSA, X.509), `defusedxml` (index.xml), `PyYAML` (schema, catalogs),
`Jinja2` (HTML, autoescaped), `XlsxWriter` (XLSX), `pytest` + `openpyxl` (tests). Code: package `dsfv`
(see the code repository's README). The options table below is kept for the record.

## Hard requirements
| Need | Why |
|---|---|
| ECDSA verify on **Brainpool** (P256r1 / P384r1 / P512r1) **and NIST** (P-256 / P-384) curves | TSE signature algorithms are `ecdsa-plain-SHA256/384/…`; the curve depends on the TSE vendor ⚠ VERIFY per vendor |
| X.509 + CRL parsing, DER encoder | certificate checks, rebuilding the signed log message |
| Fast streaming CSV, fixed-point decimals | 10^5–10^6 rows per register per year |
| Multi-core | closings and signatures are independent |
| One installer for Windows (most restaurants) and macOS, nothing else to install | non-technical users |
| Works offline | privacy, unreliable restaurant Wi-Fi |

## Options
| | Rust + Tauri | Python | Go | C# / .NET |
|---|---|---|---|---|
| Raw speed | high | low for parsing (crypto is C, fine) | high | medium-high |
| Brainpool ECDSA | RustCrypto `bp256` / `bp384`, or OpenSSL binding for all curves | `cryptography` (OpenSSL) supports it | not in stdlib → third-party | Windows/Linux yes, macOS limited ⚠ VERIFY |
| Installer size | ~10–20 MB | 60–150 MB (PyInstaller), antivirus false positives | ~15 MB | 60 MB+ self-contained |
| GUI | Tauri (web UI → easy i18n and HTML report preview) | PySide6 / local web | Wails | WPF / Avalonia |
| Development speed | medium | fastest | fast | fast |

## Recommendation
**Rust core + Tauri desktop shell + CLI built from the same core.** It gives the "faster" goal real headroom, ships as one small installer, and the web-based UI makes switching between Vietnamese and English trivial.

Do the **M0 spike in Python** (throwaway, an afternoon): verify one real signature from a real export with `cryptography` + `asn1crypto`. It is the quickest way to pin down the exact log-message encoding before writing production code.

If the team prefers Python throughout, every other doc stays valid; only the targets in project/performance.md need re-calibrating.

## Candidate Rust crates (versions not pinned)
| Area | Crates |
|---|---|
| CSV | own state machine on `memchr` (needed for AV-style error detail); `csv-core` as reference |
| XML | `quick-xml` (index.xml; never fetch the external DTD) |
| Decimal | own `Dec { i128, scale }` or `rust_decimal` |
| Parallelism | `rayon` |
| Crypto | `p256`, `p384`, `bp256`, `bp384`, `ecdsa`, `sha2`, `sha3`; OpenSSL fallback for brainpoolP512r1 ⚠ VERIFY support |
| ASN.1 / X.509 | `der`, `x509-cert` or `x509-parser` |
| Network | `reqwest` + `rustls` (HTTP, CRL); `ldap3` (LDAP-based PKIs) |
| Time | `time` or `chrono` + `chrono-tz` (Europe/Berlin) |
| Archives | `zip`, `flate2`; own ustar parser (exact 160–162 diagnostics) |
| Report | `minijinja` (HTML), `rust_xlsxwriter` (XLSX); PDF via webview print or Typst |
| QR | `rqrr` (decode from photo) |
| JSON | `serde_json`, `jsonschema` |
| i18n | YAML catalogs + small renderer with named placeholders |

**PDF / font note:** embed a font with full Vietnamese coverage (e.g. Noto Sans, Be Vietnam Pro). Many default PDF fonts drop stacked diacritics such as "ệ, ữ, ở".
