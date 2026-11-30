"""Dashboard: a one-page overview with charts, rendered from the same view model as the report.

Nothing is recalculated here that the report also shows: lights, groups, risks, owners and "could not be
checked" come from build_view(), so the dashboard and the report can never disagree. The dashboard only adds
charts (calendar, revenue, unsigned receipts per month, who needs to act).

Charts are inline SVG built here; the page is self-contained (no scripts or fonts from the network), works
offline, prints on A4, and is light only. Design system (docs/output/design.md): square marks, status
palette for state (always with an icon, label, tooltip or the table), ink for plain magnitudes.
"""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from functools import lru_cache

from jinja2 import Environment, PackageLoader, StrictUndefined, select_autoescape
from markupsafe import Markup, escape

from ..brand import report_context
from ..i18n import fill_ui, fmt_date, fmt_int, fmt_money, fmt_pct, meta

ICON = {"red": "✕", "yellow": "!", "green": "✓", "grey": "–"}
DAY_RANK = {"E": 3, "W": 2, "ok": 1, "none": 0}
RISK_ORDER = {"H": 0, "M": 1, "L": 2, "-": 3}
SEV_ORDER = {"E": 0, "W": 1, "I": 2}
TOP = 12


@lru_cache(maxsize=1)
def _env() -> Environment:
    return Environment(loader=PackageLoader("dsfv.report", "templates"),
                       autoescape=select_autoescape(["html", "j2"], default=True),
                       undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)


# ---------------------------------------------------------------- small helpers
def _d(iso):
    try:
        return date.fromisoformat(str(iso)[:10]) if iso else None
    except ValueError:
        return None


def _num(v) -> float:
    try:
        return float(Decimal(str(v))) if v not in (None, "") else 0.0
    except InvalidOperation:
        return 0.0


def _money(x: float, lang: str) -> str:
    return fmt_money(f"{x:.2f}", lang)


def _compact(n: float, lang: str) -> str:
    """Axis ticks: in full under 10,000, compact above (12K, 1.2M)."""
    if abs(n) < 10_000:
        return fmt_int(round(n), lang)
    v, suf = (n / 1000, "K") if abs(n) < 1_000_000 else (n / 1_000_000, "M")
    s = f"{v:.0f}" if v == int(v) else f"{v:.1f}"
    return (s.replace(".", ",") if lang == "vi" else s) + suf


def _ticks(vmax: float, n: int = 4) -> list:
    if vmax <= 0:
        return [0, 1]
    raw = vmax / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    k = int(math.ceil(vmax / step - 1e-9))
    return [step * i for i in range(k + 1)]


def _bar_v(x, y, w, h, r=0.0):
    """Column from the baseline up; square ends (design system), r rounds the data end."""
    if h <= 0:
        return ""
    r = min(r, w / 2, h)
    b = y + h
    return (f"M{x:.1f},{b:.1f}V{y + r:.1f}Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f}"
            f"H{x + w - r:.1f}Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f}V{b:.1f}Z")


def _bar_h(x, y, length, h, r=0.0):
    """Bar from the baseline x to the right; square ends (design system), r rounds the data end."""
    if length <= 0:
        return ""
    r = min(r, h / 2, length)
    e = x + length
    return (f"M{x:.1f},{y:.1f}H{e - r:.1f}Q{e:.1f},{y:.1f} {e:.1f},{y + r:.1f}"
            f"V{y + h - r:.1f}Q{e:.1f},{y + h:.1f} {e - r:.1f},{y + h:.1f}H{x:.1f}Z")


def _a(v) -> str:
    return str(escape(v))


def _next_month(y, m):
    return (y + (m == 12), m % 12 + 1)


# ---------------------------------------------------------------- data from the view
def _closings(view) -> list:
    """Closing rows of the report, with the raw numbers the charts need."""
    raw = view["result"].get("closings", [])
    out = []
    for row, c in zip(view["closings"], raw):
        d = _d(c.get("date"))
        if d is None:
            continue
        st = [v for v in row["status"].values()]
        day = max(st, key=lambda v: DAY_RANK[v]) if st else "none"
        out.append({"date": d, "row": row, "status": day, "receipts": c.get("receipts", 0) or 0,
                    "revenue": _num(c.get("revenue")), "valid": c.get("signatures_valid", 0) or 0,
                    "invalid": c.get("signatures_invalid", 0) or 0,
                    "checkable": c.get("checkable", True)})
    out.sort(key=lambda c: (c["date"], c["row"]["kasse"], c["row"]["z_nr"]))
    return out


def _issues(view) -> list:
    """The report's groups merged per (code, cause): one line per problem, not one per file / field."""
    closings_of, dates_of = defaultdict(set), defaultdict(list)
    for g in view["result"].get("groups", []):
        k = (g["code"], g.get("cause"))
        closings_of[k].update(tuple(x) for x in g.get("closings", []))
        dates_of[k] += [d for d in (g.get("from"), g.get("to")) if d]
    merged = {}
    for g in view["groups"]:
        k = (g["code"], g.get("cause_key"))
        m = merged.get(k)
        if m is None:
            m = merged[k] = dict(g, count=0, scopes=set(), fields=[])
        m["count"] += g["count"]
        if g.get("scope"):
            m["scopes"].add(g["scope"])
        if g.get("field") and g["field"] not in m["fields"]:
            m["fields"].append(g["field"])
    out = []
    for k, m in merged.items():
        dates = dates_of.get(k, [])
        m["n_closings"] = len(closings_of.get(k, ()))
        m["dates_iso"] = (min(dates), max(dates)) if dates else None
        m["scope"] = "systematic" if "systematic" in m["scopes"] else ("isolated" if m["scopes"] else None)
        out.append(m)
    out.sort(key=lambda x: (RISK_ORDER.get(x["risk"], 9), SEV_ORDER.get(x["sev"], 9), -x["count"], x["code"]))
    return out


# ---------------------------------------------------------------- charts
def svg_calendar(closings, view) -> str:
    if not closings:
        return ""
    L, D, lang = view["L"], view["L"]["dash"], view["lang"]
    days = {}
    for c in closings:
        cur = days.setdefault(c["date"], {"status": c["status"], "items": []})
        cur["items"].append(c)
        if DAY_RANK[c["status"]] > DAY_RANK[cur["status"]]:
            cur["status"] = c["status"]
    first, last = closings[0]["date"], closings[-1]["date"]
    cell, gap, left, top = 12, 2, 40, 18
    year_h = top + 7 * (cell + gap) + 12
    years = list(range(first.year, last.year + 1))
    width = left + 54 * (cell + gap)
    label = {"E": D["cal_E"], "W": D["cal_W"], "ok": D["cal_ok"], "none": D["cal_none"]}
    out = [f'<svg class="cal" viewBox="0 0 {width} {year_h * len(years)}" role="img" aria-label="{_a(D["cal_title"])}">']
    for yi, year in enumerate(years):
        y0 = yi * year_h
        start = max(date(year, 1, 1), first)
        base = start - timedelta(days=start.weekday())          # Monday of the first week shown
        stop = min(date(year, 12, 31), last)
        out.append(f'<text class="yr" x="0" y="{y0 + 11}">{year}</text>')
        for r, wd in enumerate(D["weekdays"]):
            if wd:
                out.append(f'<text class="tick" x="{left - 5}" y="{y0 + top + r * (cell + gap) + 9.5}" '
                           f'text-anchor="end">{_a(wd)}</text>')
        d, month = start, 0
        while d <= stop:
            col = (d - base).days // 7
            x, y = left + col * (cell + gap), y0 + top + d.weekday() * (cell + gap)
            if d.month != month:
                month = d.month
                nxt = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
                if d.day == 1 or (min(nxt, stop + timedelta(days=1)) - d).days >= 14:
                    out.append(f'<text class="tick" x="{x}" y="{y0 + 11}">{_a(D["months"][month - 1])}</text>')
            info = days.get(d)
            if info:
                z = ", ".join(f"Z_NR {i['row']['z_nr']}" for i in info["items"])
                rev = sum(i["revenue"] for i in info["items"])
                tip = f"{fmt_date(d.isoformat(), lang)} · {z} · {label[info['status']]} · {_money(rev, lang)}"
                n = sum(i["row"]["issues"] for i in info["items"])
                if n:
                    tip += f" · {L['col_issues']}: {fmt_int(n, lang)}"
                out.append(f'<rect class="c-{info["status"]}" x="{x}" y="{y}" width="{cell}" height="{cell}" '
                           f'data-tip="{_a(tip)}"/>')
            else:
                tip = f"{fmt_date(d.isoformat(), lang)} · {D['cal_empty']}"
                out.append(f'<rect class="c-empty" x="{x}" y="{y}" width="{cell}" height="{cell}" '
                           f'data-tip="{_a(tip)}"/>')
            d += timedelta(days=1)
    out.append("</svg>")
    return "".join(out)


def svg_revenue(closings, view) -> str:
    lang, D = view["lang"], view["L"]["dash"]
    per_day = defaultdict(float)
    for c in closings:
        per_day[c["date"]] += c["revenue"]
    if len(per_day) < 2 or not any(per_day.values()):
        return ""
    days = sorted(per_day)
    first, last = days[0], days[-1]
    span = max((last - first).days, 1)
    W, H, L0, R, T, B = 960, 230, 56, 14, 12, 26
    pw, ph = W - L0 - R, H - T - B
    ticks = _ticks(max(per_day.values()))
    top = ticks[-1] or 1

    def X(d):
        return L0 + (d - first).days / span * pw

    def Y(v):
        return T + ph - v / top * ph

    out = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="{_a(D["rev_title"])}">']
    for t in ticks:
        out.append(f'<line class="grid" x1="{L0}" x2="{W - R}" y1="{Y(t):.1f}" y2="{Y(t):.1f}"/>'
                   f'<text class="tick num" x="{L0 - 6}" y="{Y(t) + 4:.1f}" text-anchor="end">{_compact(t, lang)}</text>')
    out.append(f'<line class="axis" x1="{L0}" x2="{W - R}" y1="{T + ph}" y2="{T + ph}"/>')
    n_months = (last.year - first.year) * 12 + last.month - first.month + 1
    every = 1 if n_months <= 14 else (3 if n_months <= 40 else 6)
    labels = []
    y, m = first.year, first.month
    while date(y, m, 1) <= last:
        md = date(y, m, 1)
        is_first = md <= first
        if (m - 1) % every == 0 or is_first:
            labels.append([X(first) if is_first else X(md), "start" if is_first else "middle", m, y, is_first])
        y, m = _next_month(y, m)
    if len(labels) > 1 and labels[1][0] - labels[0][0] < 48:     # partial first month: label the next one
        labels.pop(0)
        labels[0][4] = True
    for x, anchor, m, y, is_first in labels:
        lbl = D["months"][m - 1] + (f" {y}" if m == 1 or is_first else "")
        out.append(f'<text class="tick" x="{x:.1f}" y="{H - 8}" text-anchor="{anchor}">{_a(lbl)}</text>')
    segs, cur = [], [days[0]]
    for a, b in zip(days, days[1:]):          # no line across gaps of more than 3 days
        if (b - a).days > 3:
            segs.append(cur)
            cur = []
        cur.append(b)
    segs.append(cur)
    for s in segs:
        pts = " ".join(f"{X(d):.1f},{Y(per_day[d]):.1f}" for d in s)
        if len(s) > 1:
            out.append(f'<polygon class="wash" points="{X(s[0]):.1f},{T + ph} {pts} {X(s[-1]):.1f},{T + ph}"/>'
                       f'<polyline class="line" points="{pts}"/>')
        else:
            out.append(f'<circle class="dot" cx="{X(s[0]):.1f}" cy="{Y(per_day[s[0]]):.1f}" r="4"/>')
    band = max(pw / (span + 1), 3)
    for d in days:
        tip = f"{fmt_date(d.isoformat(), lang)} · {_money(per_day[d], lang)}"
        out.append(f'<rect class="hit" x="{X(d) - band / 2:.1f}" y="{T}" width="{band:.1f}" height="{ph}" '
                   f'data-tip="{_a(tip)}" data-cx="{X(d):.1f}" data-cy="{Y(per_day[d]):.1f}"/>')
    out.append(f'<line class="xhair" x1="0" x2="0" y1="{T}" y2="{T + ph}"/><circle class="xdot" r="4" cx="0" cy="0"/>')
    out.append("</svg>")
    return "".join(out)


def svg_unsigned(closings, view):
    """(svg, ok_message): stacked columns per month, invalid + not checkable; or a ✓ line if none."""
    lang, D = view["lang"], view["L"]["dash"]
    months = defaultdict(lambda: [0, 0, 0])        # receipts, invalid, missing
    for c in closings:
        k = (c["date"].year, c["date"].month)
        months[k][0] += c["receipts"]
        months[k][1] += c["invalid"]
        months[k][2] += max(0, c["receipts"] - c["valid"] - c["invalid"])
    total = sum(v[0] for v in months.values())
    if not total:
        return "", ""
    if not any(v[1] + v[2] for v in months.values()):
        return "", fill_ui(D["sig_all_ok"], n=fmt_int(total, lang))
    keys = sorted(months)
    allk, k = [], keys[0]
    while k <= keys[-1]:
        allk.append(k)
        k = _next_month(*k)
    W, H, L0, R, T, B = 960, 230, 56, 14, 18, 26
    pw, ph = W - L0 - R, H - T - B
    ticks = _ticks(max(months[k][1] + months[k][2] for k in allk))
    top = ticks[-1] or 1
    slot = pw / len(allk)
    bw = min(24.0, slot * 0.62)
    gap = 2.0
    out = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="{_a(D["sig_title"])}">']
    for t in ticks:
        y = T + ph - t / top * ph
        out.append(f'<line class="grid" x1="{L0}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}"/>'
                   f'<text class="tick num" x="{L0 - 6}" y="{y + 4:.1f}" text-anchor="end">{_compact(t, lang)}</text>')
    out.append(f'<line class="axis" x1="{L0}" x2="{W - R}" y1="{T + ph}" y2="{T + ph}"/>')
    every = 1 if len(allk) <= 14 else (3 if len(allk) <= 40 else 6)
    for i, k in enumerate(allk):
        rec, inv, mis = months.get(k, (0, 0, 0))
        cx = L0 + slot * (i + 0.5)
        if (k[1] - 1) % every == 0:
            lbl = D["months"][k[1] - 1] + (f" {k[0]}" if k[1] == 1 or i == 0 else "")
            out.append(f'<text class="tick" x="{cx:.1f}" y="{H - 8}" text-anchor="middle">{_a(lbl)}</text>')
        h_inv, h_mis = inv / top * ph, mis / top * ph
        base = T + ph
        if h_inv and h_mis:                      # 2 px surface gap between the two segments
            out.append(f'<rect class="seg-inv" x="{cx - bw / 2:.1f}" y="{base - h_inv:.1f}" width="{bw:.1f}" height="{h_inv:.1f}"/>')
            out.append(f'<path class="seg-mis" d="{_bar_v(cx - bw / 2, base - h_inv - h_mis, bw, max(h_mis - gap, 0.5))}"/>')
        elif h_inv:
            out.append(f'<path class="seg-inv" d="{_bar_v(cx - bw / 2, base - h_inv, bw, h_inv)}"/>')
        elif h_mis:
            out.append(f'<path class="seg-mis" d="{_bar_v(cx - bw / 2, base - h_mis, bw, h_mis)}"/>')
        bad = inv + mis
        if bad and len(allk) <= 14:
            out.append(f'<text class="val num" x="{cx:.1f}" y="{base - h_inv - h_mis - 5:.1f}" '
                       f'text-anchor="middle">{_compact(bad, lang)}</text>')
        tip = (f"{D['months'][k[1] - 1]} {k[0]} · {fmt_int(bad, lang)} / {fmt_int(rec, lang)} "
               f"({fmt_pct(bad, rec, lang)})")
        if inv:
            tip += f" · {D['sig_invalid']}: {fmt_int(inv, lang)}"
        if mis:
            tip += f" · {D['sig_missing']}: {fmt_int(mis, lang)}"
        out.append(f'<rect class="hit" x="{cx - slot / 2:.1f}" y="{T}" width="{slot:.1f}" height="{ph}" '
                   f'data-tip="{_a(tip)}"/>')
    out.append("</svg>")
    has = {"inv": any(months[k][1] for k in months), "mis": any(months[k][2] for k in months)}
    return Markup("".join(out)), has


def svg_owners(issues, view) -> str:
    lang = view["lang"]
    cnt = defaultdict(int)
    for i in issues:
        if i["sev"] != "I":
            cnt[i["owner"]] += 1
    if not cnt:
        return ""
    rows = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))
    W, rowh, L0, R, bh = 960, 32, 250, 50, 20
    H = rowh * len(rows) + 6
    vmax = rows[0][1]
    out = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="{_a(view["L"]["dash"]["who_title"])}">',
           f'<line class="axis" x1="{L0}" x2="{L0}" y1="0" y2="{H - 2}"/>']
    for i, (owner, n) in enumerate(rows):
        y = 4 + i * rowh
        length = n / vmax * (W - L0 - R)
        out.append(f'<text class="lbl" x="{L0 - 10}" y="{y + 15}" text-anchor="end">{_a(owner)}</text>'
                   f'<path class="bar" d="{_bar_h(L0, y, length, bh)}"/>'
                   f'<text class="val num" x="{L0 + length + 8:.1f}" y="{y + 15}">{fmt_int(n, lang)}</text>'
                   f'<rect class="hit" x="{L0}" y="{y}" width="{W - L0 - R}" height="{bh}" '
                   f'data-tip="{_a(owner)} · {fmt_int(n, lang)}"/>')
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------- page
def build(view: dict, report_href: str = "") -> dict:
    lang, L = view["lang"], view["L"]
    D = L["dash"]
    result = view["result"]
    stats = result.get("stats", {})
    closings = _closings(view)
    issues = _issues(view)
    profile = result.get("run", {}).get("profile")
    sig_on = profile != "quick"

    areas = []
    for a in view["areas"]:
        n = sum(1 for i in issues if i["area"] == a["area"] and i["sev"] != "I")
        txt = D["not_checked"] if a["light"] == "grey" else (
            D["issues_0"] if n == 0 else D["issues_1"] if n == 1 else fill_ui(D["issues_n"], n=n))
        areas.append(dict(a, icon=ICON[a["light"]], count_text=txt))

    by_sev = defaultdict(int)
    for code, n in stats.get("findings_by_code", {}).items():
        by_sev[meta(int(code))["sev"]] += n
    n_cl = len(view["closings"])
    sums_bad = sum(1 for c in view["closings"] if c["status"].get("sums") == "E")
    chk, val = stats.get("signatures_checked", 0), stats.get("signatures_valid", 0)
    rec = stats.get("transactions", 0)
    tiles = [
        (D["tile_closings"], fmt_int(n_cl, lang), ""),
        (D["tile_receipts"], fmt_int(rec, lang), ""),
        (D["tile_sig"], fmt_pct(val, rec, lang) if sig_on and rec else "–",
         f'{fmt_int(val, lang)} {fill_ui(D["of_n"], n=fmt_int(rec, lang))}' if sig_on and rec
         else D["not_checked"]),
        (D["tile_sums"], fmt_int(n_cl - sums_bad, lang), fill_ui(D["of_n"], n=fmt_int(n_cl, lang))),
        (D["tile_errors"], fmt_int(by_sev["E"], lang), ""),
        (D["tile_warnings"], fmt_int(by_sev["W"], lang), ""),
    ]

    nc = [fill_ui(D["nc_profile"], area=a) for a in view["skipped_areas"]]
    seen = set()
    for g in view["not_checked"]:
        if g["code"] not in seen:
            seen.add(g["code"])
            nc.append((g["title"], g["code"]))

    sig_svg, sig_info = (svg_unsigned(closings, view) if sig_on else ("", ""))
    top = []
    for i in issues[:TOP]:
        per = ""
        if i["dates_iso"]:
            a, b = i["dates_iso"]
            per = fmt_date(a, lang) + ("" if a == b else " – " + fmt_date(b, lang))
        top.append({"sev": i["sev"], "sev_label": i["sev_label"], "code": i["code"], "title": i["title"],
                    "fields": ", ".join(i["fields"][:3]) + (" …" if len(i["fields"]) > 3 else ""),
                    "cause": i["cause"], "count": fmt_int(i["count"], lang),
                    "closings": fmt_int(i["n_closings"], lang) if i["n_closings"] else "–", "period": per or "–",
                    "risk": i["risk"] if i["risk"] in ("H", "M", "L") else "na", "risk_label": L["risk"][i["risk"]], "owner": i["owner"],
                    "scope": L["scope_" + i["scope"]].split(" — ")[0] if i["scope"] else ""})

    table = []
    for c in closings:
        r = c["row"]
        table.append(dict(r, day=c["status"], day_label={"E": D["cal_E"], "W": D["cal_W"], "ok": D["cal_ok"],
                                                         "none": D["cal_none"]}[c["status"]]))
    cal_used = {c["status"] for c in closings}
    return {
        "lang": lang, "L": L, "D": D, "header": view["header"], "report_href": report_href,
        "overall": view["overall"], "overall_label": view["overall_label"], "overall_text": view["overall_text"],
        "overall_icon": ICON[view["overall"]], "areas": areas, "tiles": tiles, "not_checked": nc,
        "calendar": Markup(svg_calendar(closings, view)),
        "cal_legend": [(k, D["cal_" + k]) for k in ("E", "W", "ok", "none") if k in cal_used],
        "revenue": Markup(svg_revenue(closings, view)),
        "sig_on": sig_on and bool(rec), "sig_svg": sig_svg,
        "sig_has": sig_info if isinstance(sig_info, dict) else {},
        "sig_ok": sig_info if isinstance(sig_info, str) else "",
        "top": top, "more": max(0, len(issues) - TOP),
        "owners": Markup(svg_owners(issues, view)),
        "table": table, "multi_register": len({c["row"]["kasse"] for c in closings}) > 1,
    }


def render(view: dict, report_href: str = "") -> str:
    return _env().get_template("dashboard.html.j2").render(**build(view, report_href), **report_context())


def write(view: dict, path: str, report_href: str = "") -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(render(view, report_href))
