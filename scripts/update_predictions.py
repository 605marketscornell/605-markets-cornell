#!/usr/bin/env python3
"""Refresh the live prediction tracker for 6:05 Markets at Cornell.

Pulls each claim's series from FRED (public CSV, no API key), then rewrites
the marked regions in predictions.html and the report pages:
  <!--live:ID:spark-->...<!--/live-->     sparkline chart
  <!--live:ID:progress-->...<!--/live-->  status + progress bar
  <!--live:ID:value-->...<!--/live-->     latest value (report sidebar)
  <!--live:counts-->...<!--/live-->       "3 made · 3 open · 0 settled"

Usage: python3 scripts/update_predictions.py [site_dir]
"""
import csv, datetime as dt, io, re, sys, urllib.request
from pathlib import Path

SITE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "site"
TODAY = dt.date.today()

# One entry per published claim. "series" claims settle on the last FRED
# observation on or before the deadline; "event" claims are settled by hand
# by setting "result" to "hit" or "missed".
CLAIMS = [
    {
        "id": "lme", "page": "report-lme-exit-ramp.html", "kind": "series",
        "series": ["BAMLH0A3HYC", "BAMLH0A1HYBB"], "combine": lambda a, b: (a - b) * 100,
        "entry": dt.date(2026, 10, 15), "deadline": dt.date(2027, 3, 31),
        "target": 1000, "direction": ">=", "fmt": lambda v: f"{v:,.0f}bp",
        "color": "var(--d-rx)",
    },
    {
        "id": "hy", "page": "report-weakest-junk-bonds.html", "kind": "series",
        "series": ["BAMLH0A1HYBB"], "combine": lambda a: a,
        "entry": dt.date(2026, 11, 4), "deadline": dt.date(2027, 3, 31),
        "target": 2.50, "direction": "<=", "fmt": lambda v: f"{v:.2f}%",
        "color": "var(--d-rx)",
    },
    {
        "id": "rates", "page": "report-who-buys-the-long-end.html", "kind": "series",
        "series": ["T10Y2Y"], "combine": lambda a: a,
        "entry": dt.date(2026, 10, 6), "deadline": dt.date(2026, 12, 31),
        "target": 0.60, "direction": ">=", "fmt": lambda v: f"{v:.2f}",
        "color": "var(--d-fi)",
    },
    {
        "id": "diesel", "page": "report-us-diesel-export-ban.html", "kind": "event",
        "entry": dt.date(2026, 10, 1), "deadline": dt.date(2026, 12, 31),
        "result": None,  # set to "hit" or "missed" once settled
    },
    {
        "id": "perps", "page": "report-if-they-survive.html", "kind": "event",
        "entry": dt.date(2026, 12, 6), "deadline": dt.date(2027, 12, 31),
        "result": None,  # set to "hit" or "missed" once settled
    },
]


def fetch(series_id, start):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start:%Y-%m-%d}"
    with urllib.request.urlopen(url, timeout=30) as r:
        rows = csv.reader(io.StringIO(r.read().decode()))
        next(rows)
        return {dt.date.fromisoformat(d): float(v) for d, v in rows if v not in ("", ".")}


def load_series(c):
    # Start a few days early so the entry date has an observation on or before it.
    data = [fetch(s, c["entry"] - dt.timedelta(days=7)) for s in c["series"]]
    dates = sorted(set.intersection(*(set(d) for d in data)))
    pts = [(d, c["combine"](*(s[d] for s in data))) for d in dates]
    before = [p for p in pts if p[0] <= c["entry"]]
    start = before[-1][0] if before else pts[0][0]
    end = min(TODAY, c["deadline"])
    return [p for p in pts if start <= p[0] <= end]


def meets(c, v):
    return v >= c["target"] if c["direction"] == ">=" else v <= c["target"]


def spark_svg(c, pts):
    w, h, pad = 180, 48, 4
    vals = [v for _, v in pts] + [c["target"]]
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1
    lo, hi = lo - span * .12, hi + span * .12
    t0, t1 = pts[0][0].toordinal(), c["deadline"].toordinal()
    x = lambda d: pad + (d.toordinal() - t0) / (t1 - t0) * (w - 2 * pad)
    y = lambda v: h - pad - (v - lo) / (hi - lo) * (h - 2 * pad)
    line = " ".join(f"{x(d):.1f},{y(v):.1f}" for d, v in pts)
    ty = y(c["target"])
    lx, ly = x(pts[-1][0]), y(pts[-1][1])
    label = (f"{c['series'][0] if len(c['series']) == 1 else 'Spread'} from "
             f"{c['fmt'](pts[0][1])} on {pts[0][0]:%b %-d} to {c['fmt'](pts[-1][1])} on "
             f"{pts[-1][0]:%b %-d}, target {c['fmt'](c['target'])} by {c['deadline']:%b %-d, %Y}")
    return (f'<svg class="spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none" role="img" aria-label="{label}">'
            f'<rect x="{pad}" y="0" width="{w - 2 * pad}" height="{h}" fill="var(--ground-2)"/>'
            f'<line x1="{pad}" x2="{w - pad}" y1="{ty:.1f}" y2="{ty:.1f}" stroke="var(--accent)" stroke-opacity=".7" stroke-dasharray="3 3" vector-effect="non-scaling-stroke"/>'
            f'<polyline points="{line}" fill="none" stroke="{c["color"]}" stroke-width="1.75" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
            f'<line x1="{lx:.1f}" x2="{lx:.1f}" y1="{ly - .01:.2f}" y2="{ly:.2f}" stroke="{c["color"]}" stroke-width="6" stroke-linecap="round" vector-effect="non-scaling-stroke"/>'
            f'</svg>')


def status(c, pts=None):
    """Return (state, label, fill 0-1, value text)."""
    if c["kind"] == "event":
        if c["result"]:
            return c["result"], "Hit" if c["result"] == "hit" else "Missed", 1, "Settled"
        total = (c["deadline"] - c["entry"]).days
        left = max((c["deadline"] - TODAY).days, 0)
        return "open", "Open", 1 - left / total, f"{left} days left"
    v = pts[-1][1]
    if TODAY > c["deadline"]:
        return ("hit", "Hit", 1, c["fmt"](v)) if meets(c, v) else ("missed", "Missed", 1, c["fmt"](v))
    entry = pts[0][1]
    gap = c["target"] - entry
    fill = 1 if meets(c, v) else max(0, min(1, (v - entry) / gap)) if gap else 0
    return ("on-track" if meets(c, v) else "behind",
            "On track" if meets(c, v) else "Behind", fill, c["fmt"](v))


def progress_html(state, label, fill, value):
    return (f'<div class="progress is-{state}"><div class="row"><span>{label}</span><span>{value}</span></div>'
            f'<div class="bar"><span style="width:{fill * 100:.0f}%"></span></div></div>')


def replace(html, key, new):
    pat = re.compile(rf"(<!--live:{re.escape(key)}-->).*?(<!--/live-->)", re.S)
    if not pat.search(html):
        print(f"  warning: marker live:{key} not found")
    return pat.sub(lambda m: m.group(1) + new + m.group(2), html)


def main():
    tracker = SITE / "predictions.html"
    html = tracker.read_text()
    open_n = settled_n = 0
    stamp = None
    for c in CLAIMS:
        page = SITE / c["page"]
        report = page.read_text()
        if c["kind"] == "series":
            pts = load_series(c)
            stamp = max(stamp or pts[-1][0], pts[-1][0])
            st = status(c, pts)
            spark = spark_svg(c, pts)
            html = replace(html, f"{c['id']}:spark", spark)
            report = replace(report, f"{c['id']}:spark", spark)
            report = replace(report, f"{c['id']}:value", st[3])
            print(f"{c['id']}: {len(pts)} obs, {pts[0][0]} {c['fmt'](pts[0][1])} -> {pts[-1][0]} {st[3]} ({st[1]})")
        else:
            st = status(c)
            print(f"{c['id']}: {st[1]}, {st[3]}")
        report = replace(report, f"{c['id']}:progress", progress_html(*st))
        html = replace(html, f"{c['id']}:progress", progress_html(*st))
        page.write_text(report)
        if st[0] in ("hit", "missed"):
            settled_n += 1
        else:
            open_n += 1
    html = replace(html, "counts", f"{len(CLAIMS)} made · {open_n} open · {settled_n} settled")
    if stamp:
        html = replace(html, "stamp", f"Data through {stamp:%b %-d, %Y} · FRED · refreshed {TODAY:%b %-d, %Y}")
    tracker.write_text(html)


if __name__ == "__main__":
    main()
