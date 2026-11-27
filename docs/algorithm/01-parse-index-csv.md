# A1 — index.xml & CSV reading

Codes: 101, 110 → 1101, 111, 121, 124, 125, 126, 127, 128, 1130–1134, 9510, 9511, 9908

## 1. Discover files
**Built in dsfv 0.3.0** (`src/dsfv/exports.py`, 27 Nov 2026) after the Bless Bite case (25 Nov 2026: a Google Drive
download holding the export zips, where 0.2.2 found nothing). As built — differences from the plan below:
- One export per container: the input itself if it has DSFinV-K files, plus each inner archive that has them.
  Exports are listed input first, then by name.
- Inner archives in a zip or tar are always copied to a temp folder (`dsfv-inner-*`, removed after the run);
  inner archives in a folder are read in place. No in-place view for stored members yet.
- An inner archive without DSFinV-K files and without deeper archives is ignored (only named in the
  "nothing found" message); one with deeper archives reports each of them as 9511 "nested too deep".
- `open_source` looks at the file header first (tar `ustar`, gzip, bz2, xz) and only then asks zipfile, so a tar
  whose last member is a zip is read as a tar.
- Not built: `check --export`, `check --list`, `overview.html`, TSE TAR inside the input (A8 is not built).
- The browser app (output/web.md) uses the same discovery and shows every export with its origin.
```
discover(path):
  root = open_container(path, depth = 0)        # folder, or .zip / .tar / .tgz as virtual file system
  containers = [root]
  for c in containers:                          # grows while we walk
      for entry in c.walk():                    # recursive, case-insensitive names
          if ignorable(entry): continue         # __MACOSX/, "._*", Thumbs.db, desktop.ini
          if is_archive(entry) and c.depth < MAX_NEST:          # .zip / .tar / .tgz / .tar.gz
              inner = open_inner(entry, c)      # see 1a; on failure: emit 9511(entry, reason); continue
              inner.depth = c.depth + 1
              containers.push(inner)
          elif is_archive(entry):
              skipped.push(entry, "nested too deep")            # shown in the "nothing found" message
  for c in containers:
      if c has *.log + certificate files and no index.xml → it is a TSE TAR → A8 (see 1c)
      index_files = every "index.xml" in c (not in its inner archives — they are their own containers)
      each index.xml defines one dataset; its CSVs are resolved relative to it
      a folder with spec CSV names but no index.xml is also a dataset (→ 125 later)
  exports = group_datasets(containers)          # see 1b
  if exports is empty: fail_no_export(containers, skipped)       # see 1d
  if any export comes from an inner archive: emit 9908(count, names)
  return exports
```
`MAX_NEST = 1`: the input and one level of archives inside it. That covers Google Drive downloads ("Folder-20261125T125833Z-1-001.zip" holding the POS export zips) and mail attachments zipped once more. Deeper nesting is listed in the "nothing found" message rather than opened.

### 1a. Opening an inner archive
```
open_inner(entry, parent):
  if entry.compressed_size == 0 or not magic_matches(entry): fail "not an archive"
  if entry.uncompressed_size > MAX_INNER (2 GB) or ratio > 200: fail "too large / zip bomb"
  if encrypted: fail "password protected"
  if entry is stored (no compression) and parent is a seekable file:
      open it in place (offset + length view)            # no copy
  else:
      copy to a temp file in the run's temp folder, deleted at the end of the run
      # Python's ZipExtFile can seek, but every backwards seek re-decompresses from the start;
      # a temp copy is faster for anything above a few MB.
  return container(name = parent.name + "/" + entry.path)
```
This is the only case where A1 writes input data to disk. Total temp size counts against the same 2 GB limit.

### 1b. Grouping datasets into exports
```
group_datasets(containers):
  each container that holds at least one dataset → one export
  inside one container: per-closing sub-folders → several datasets, merged by closing key (unchanged)
  datasets from different containers are never merged
  export.name = container name without extension, e.g. "DSFinK_2022-01-01_2022-12-31"
```
Reason: two inner zips are almost always two separate exports (different years, registers or
locations) with their own index.xml. Merging them would mix periods and give false 9001 / 9002 findings.

### 1c. TSE TAR inside the input
A TSE TAR found as an inner archive goes to A8 like a top-level one. It is attached to the export in the
same parent folder. If the folder holds several exports, it is attached to the ones whose closings overlap
the TAR's time range. If that is still unclear, it goes to all of them, with a note in the report.

### 1d. Nothing found
Exit code 3 with a message that says where the tool looked, so the user can fix the input without the log:
```
en: No DSFinV-K files (index.xml or the 20 CSV files) found.
    Looked in: {containers, max 10, then "+N more"}
    Archives not opened: {name — reason}            # only if there are any
vi: Không tìm thấy tệp DSFinV-K (index.xml hoặc 20 tệp CSV).
    Đã tìm trong: {…}
    Tệp nén chưa mở: {tên — lý do}
```
Reasons in both languages: nested too deep / lồng quá sâu; password protected / có mật khẩu;
corrupt / bị hỏng; too large / quá lớn.

### 1e. Several exports in one run
- `check` checks every export, one after the other, and writes one report folder per export:
  `Reports/<input>_<timestamp>/<export name>/…`. A short `overview.html` in the run folder lists each export
  with its period, register IDs, error / warning counts and links to its dashboard and report.
- `check --export <name>` (substring match, case-insensitive) checks only matching exports.
  `check --list` prints the exports found and exits.
- Exit code = the worst exit code of all exports.
- The console shows one line per export as it starts: `[1/2] DSFinK_2022-01-01_2022-12-31 …`.
- `tools/run_check.ps1` opens the overview instead of the first report when there is more than one export.

### New codes
| Code | Level | Params | en | vi |
|---|---|---|---|---|
| 9908 | Info | count, names | Found {0} DSFinV-K exports inside archives within the input; each was checked separately: {1} | Tìm thấy {0} bản xuất DSFinV-K nằm trong tệp nén bên trong; mỗi bản được kiểm tra riêng: {1} |
| 9511 | Warning | archive, reason | Inner archive {0} could not be opened ({1}) and was skipped | Không mở được tệp nén bên trong {0} ({1}); đã bỏ qua |

9510 is taken (built: "Lines end with a column delimiter"), so the archive warning is 9511.
Owner: OWN (packaging of the export, not a POS fault). Both are discovery findings: they go into the
run overview and into every export's report, not into per-closing detail. Catalog entries: `area: structure`,
9908 `sev: I, risk: L`, 9511 `sev: W, risk: M`.

### Tests
- Google Drive layout: outer zip → folder → two export zips (real case "Bless Bite", 25 Nov 2026) →
  2 exports, 9908, two report folders.
- Outer zip with one export zip → 1 export, 9908.
- Export zip inside a zip inside a zip → nothing found, message lists the skipped archive.
- Inner zip corrupt / encrypted / zip bomb → 9511, other exports still checked.
- `__MACOSX/` copies of the inner zips are ignored.
- Folder input containing export zips → same behaviour as zip input.
- Existing per-closing sub-folder exports still merge into one export.

## 2. Load index.xml
```
load_index(dataset):
  if no index.xml:
      emit 125; settings = DEFAULT[version]; return
  parse XML strictly; never resolve the external DTD (security + offline)
  on XML error: emit 128(xml_error); settings = DEFAULT[version]; return
  for table in <Table>:
      file = table.URL   (fallback: match <Name> against spec table names)
      s = { col: ColumnDelimiter, rec: RecordDelimiter, quote: TextEncapsulator,
            dec: DecimalSymbol, grp: DigitGroupingSymbol, from_row: Range.From }
      for each empty s.x:
          emit 1130 (quote) | 1131 (dec) | 1132 (grp) | 1133 (col) | 1134 (rec)
          s.x = DEFAULT.x
      if not distinct(s.col, s.rec, s.quote, s.dec):       # e.g. col == dec
          emit 127(table); s = DEFAULT
      columns[file] = ordered [{name, type, max_len?, accuracy?, date_fmt?}]
  for each spec file present on disk but absent from index.xml:
      emit 126(file); use spec columns + DEFAULT settings
```
`grp` may be empty in data, but must not equal `dec` or `col`.

## 3. Read one CSV (streaming)
```
read_csv(file, s, columns):
  if missing:
      emit 1101(file)          # AV turned 110 into this warning; emit 110 only in strict AV-compat mode
      return []
  buf = mmap(file); skip UTF-8 BOM
  rd = sniff_record_delimiter(buf[..64 KiB], s.quote)    # CRLF | LF | CR, counted outside quotes
  if rd != s.rec:
      emit 101(file, declared = s.rec, found = rd)       # AV's classic cause: "\r\n" declared, "\r" used
      s.rec = rd                                         # recover and keep going
  header = first record
  if header != columns.names (exact, ordered):
      emit 121(file, diff)          # missing / extra / reordered names
      if every needed column is found by name (case-insensitive): map by name (recover)
      else: treat file as empty for later stages
  bad = []
  for record in records(buf, s):
      if record.malformed: bad.push(record); continue     # unterminated quote, stray quote …
      if len(record) < len(header): emit 124(field, file, line) for each missing column
      if len(record) > len(header): bad.push(record)
      yield Row(slices, line_no)
  if bad: emit 111(file, len(bad), first example)
```
Built: a delimiter at the end of every line (an extra empty column) is ignored and reported once per file as 9510.

### Record state machine
`FIELD_START → UNQUOTED | QUOTED`; `QUOTED → QUOTE_SEEN` on a quote; `QUOTE_SEEN → QUOTED` on a second quote (escaped `""`), `→ FIELD_START` on the column delimiter, `→ END` on the record delimiter. Delimiters inside quotes are data (multi-line text is legal). Use `memchr3(col, quote, first byte of rec)` to jump between special bytes.

Fields stay as byte slices into the mapped file; only columns needed later are converted (lazy).

### Line numbers
Count physical lines (record delimiters outside quotes) so "Zeile N" matches a text editor; also keep the record index. ⚠ VERIFY which one AV reports (Q10).

## 4. Parallelism
- Small master files first, on the main thread (they feed the PKI worker early).
- Large files (lines.csv, lines_vat.csv, transactions*.csv, itemamounts.csv, datapayment.csv) read concurrently, one file per worker.
- Splitting one file into parallel chunks isn't worth it at restaurant scale (one thread already outpaces disk). Revisit only if benchmarks say so.
- Several exports in one run (§1e) are checked one after the other, not in parallel: each already uses all cores for signatures, and peak memory stays at one export.

## Our additions (not in AV)
- 121 lists exactly which columns differ instead of a generic message.
- 101 shows declared vs. detected delimiter and still checks the data.
- Archives inside the input (one level) are opened, and each export found is checked separately (§1, built in 0.3.0). AV expects the user to unpack them first.
