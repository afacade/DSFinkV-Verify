# Design system — added 30 Nov 2026

One look for everything SuperVerify shows: the browser app (`dsfv serve` and GitHub Pages), the dashboard and the
HTML report. It comes from the logo (claude.ai design "Super Verify Logo"): a black square with a check mark that
breaks out through the top-right corner, its tip in signal red, and the lowercase wordmark **super verify** in
Inter Tight ExtraBold. The style is modernist: a grid, hairlines and 2 px rules, square corners, no shadows on
content, large tight headings, colour only where it means something.

## Logo
| File | Use |
|---|---|
| `src/dsfv/web/static/mark.svg` | the mark: square 120 u, stroke 18 u, viewBox `0 -24 156 144` (the tip leaves the square) |
| `src/dsfv/web/static/favicon.svg` | app icon: rounded black tile, white check, red corner square (browser tab) |
| `src/dsfv/web/static/favicon.ico`, `windows/tools/SuperVerify.ico` | the app icon at 16–256 px (browsers, the Windows desktop shortcut) |
| `src/dsfv/web/static/apple-touch-icon.png` | 180 px app icon |
| `brand.mark_svg()` | the mark as inline SVG for single-file pages; colours from CSS classes `.mk-sq` `.mk-ck` `.mk-tip` |

Lockups: **horizontal** (mark + wordmark on one line, baseline on the bottom of the square) in the app header,
dashboard and report masthead.
Clear space: one stroke width (18 u) on every side, measured from the square and the red tip.
The wordmark is set in lowercase, two words; the product name in running text stays **SuperVerify**.

## Colour
Light theme only (decided 30 Nov 2026): the app, dashboard and report ignore the device's dark mode.

| Token | Value | Use |
|---|---|---|
| `--ink` | #111111 | text, rules, primary buttons, active tab, the mark's square |
| `--paper` | #FFFFFF | background |
| `--signal` | #E2231A | the mark's tip, hover on primary actions, focus ring, sort arrows |
| `--ink-2` / `--ink-3` | #5C5C5C / #8F8F8F | secondary text / placeholders, dashed drop zone |
| `--wash` / `--line` | #F2F2F2 / #DCDCDC | hover and tiles / hairlines |
| `--err` | #E2231A | errors, red light (same red as the signal) |
| `--warn` | #F5B400 | warnings, yellow light (text on it is ink) |
| `--ok` | #00873E | no findings, green light |
| `--nc` | #BDBDBD | not checked, grey light |

Rules: actions are black, not red, so red keeps meaning "problem". A status colour never stands alone: it comes
with the icon (✕ ! ✓ –), a label, a tooltip or the table. Plain magnitudes in charts (revenue, "who needs to act")
are ink.

## Type
Inter Tight (variable, SIL Open Font License, `OFL-InterTight.txt`), latin + vietnamese subsets (55 KB). The app
serves the two woff2 files; the dashboard and report embed them as `data:` URIs (`brand.embedded_font_css()`,
about 75 KB per file) so a saved file still looks right offline. Fallback: Segoe UI, Helvetica Neue, Arial.

| Role | Size / weight / tracking |
|---|---|
| Page title (h1) | 44 px, 800, −0.03 em |
| Section title | 19–26 px, 700–800, −0.015 to −0.022 em |
| Figures (dashboard tiles) | 40 px, 800, tabular numbers |
| Body | 14 px, 400, line height 1.45 |
| Labels, kickers | 12–13 px, 500–600 |
| Wordmark | 800, −0.045 em, lowercase |

## Layout and components
- **Section rule:** every section starts with a 2 px ink rule and a kicker line: a two-digit number and a label
  (`01 New check`, `02 Uploaded`, `03 Results`; the dashboard and report number their sections with CSS counters).
- **Corners** are square everywhere (buttons, inputs, tiles, chart bars, calendar cells). Status dots are squares.
- **Buttons:** primary = ink fill, paper text, signal red on hover; secondary = 1 px ink outline, fills ink on hover;
  delete = red text, red fill on hover. Heights 30 / 36 / 40 / 48 px.
- **Tabs:** sit on a 2 px rule; the active tab is filled ink.
- **File types** are shown as black tags (`ZIP`, `XLSX`, `HTML`, `CSV`, `JSON`) and a folder glyph, not emoji.
- **Verdict:** the overall result is a solid block in its status colour; the five areas are grey tiles with a
  6 px status bar on top.
- **Tables:** header row 12 px semibold with a 1 px ink line, hairline rows, hover in wash.
- **Spacing:** 4 px steps; page padding 32 px; sections 40–56 px apart.

## Where it lives
| What | File |
|---|---|
| App styles (tokens at the top) | `src/dsfv/web/static/app.css` |
| App header markup | `src/dsfv/web/static/index.html`, `pages/index.html.j2` (keep the two in step) |
| Dashboard / report styles | `src/dsfv/report/templates/dashboard.html.j2`, `report.html.j2` |
| Shared constants, inline mark, embedded fonts | `src/dsfv/brand.py` |
| Static files served by `dsfv serve` | `STATIC_FILES` in `src/dsfv/web/server.py` |
| Files copied to the Pages site | `ASSETS` in `scripts/build_pages.py` |

CSP: `font-src data:` was added for the dashboard and report (server `CSP_REPORT`, Pages `font-src 'self' data:`);
nothing is loaded from other servers.
