#!/usr/bin/env python3
"""Earnings Analyst for nse-analyst: quarterly results in crore rupees, and what changed.

    python3 facts.py TCS
    python3 facts.py RELIANCE TCS SBIN --metrics nse/metrics.json
    python3 facts.py TCS --offline TCS-results.json

Source: Yahoo Finance's quarterly results for NSE companies (free, unofficial, about five quarters). It
sometimes misses a quarter; the tool says which one and never fills it in. The company's own results PDF
on the NSE is the real thing: check any number that matters against it.
"""
import argparse
import datetime
import json
import time
import urllib.parse

import nse
from nse import ToolError

ROWS = (("revenue", "Revenue", ("OperatingRevenue", "TotalRevenue")), ("operating", "Operating profit", ("OperatingIncome",)),
        ("pretax", "Profit before tax", ("PretaxIncome",)), ("net", "Net profit", ("NetIncomeCommonStockholders", "NetIncome")),
        ("eps", "Diluted EPS (₹)", ("DilutedEPS", "BasicEPS")))


def url_path(sym):
    types = ",".join("quarterly" + t for _, _, ts in ROWS for t in ts)
    return "/ws/fundamentals-timeseries/v1/finance/timeseries/%s?type=%s&period1=1577836800&period2=%d" % (
        urllib.parse.quote(nse.ysym(sym)), types, nse.ts_of(nse.parse_now()) + 86400)


def parse(text, sym):
    try:
        res = json.loads(text)["timeseries"]["result"]
    except (ValueError, KeyError, TypeError):
        raise ToolError("Yahoo returned something unexpected for %s" % sym)
    raw, cur = {}, set()
    for r in res or []:
        for t in (r.get("meta") or {}).get("type") or []:
            for x in r.get(t) or []:
                if x and x.get("asOfDate") and (x.get("reportedValue") or {}).get("raw") is not None:
                    raw.setdefault(t.replace("quarterly", ""), {})[x["asOfDate"]] = float(x["reportedValue"]["raw"])
                    cur.add(x.get("currencyCode"))
    if not raw:
        raise ToolError("Yahoo has no quarterly results for %s" % sym)
    if cur - {"INR", None}:
        raise ToolError("%s reports in %s, not rupees: read its results PDF" % (sym, ", ".join(sorted(c for c in cur if c))))
    data = {}
    for key, _, types in ROWS:
        src = next((raw[t] for t in types if raw.get(t)), {})       # one source per row, never mixed
        for d, v in src.items():
            data.setdefault(d, {})[key] = v
    return dict(sorted(data.items()))


def back(d, quarters):
    """The quarter end this many quarters earlier (later when negative)."""
    y, m, _ = map(int, d.split("-"))
    m -= 3 * quarters
    while m <= 0:
        y, m = y - 1, m + 12
    while m > 12:
        y, m = y + 1, m - 12
    last = (datetime.date(y + (m == 12), m % 12 + 1, 1) - datetime.timedelta(days=1)).day
    return "%04d-%02d-%02d" % (y, m, last)


def growth(new, old):
    return None if new is None or old is None or old <= 0 else round(100 * (new / old - 1), 1)


def quarter_name(d):
    y, m = int(d[:4]), int(d[5:7])
    fy = y + 1 if m > 3 else y
    return "Q%d FY%02d" % ({6: 1, 9: 2, 12: 3, 3: 4}.get(m, 0), fy % 100)


def overdue(last, today):
    """The quarter that should be out by now but is not in the data, or None. SEBI allows 45 days after a
    quarter ends and 60 after March."""
    nxt, late = last, None
    while True:
        nxt = back(nxt, -1)
        end = datetime.date.fromisoformat(nxt)
        if end + datetime.timedelta(days=60 if end.month == 3 else 45) >= today:
            return late
        late = nxt


def analyse(sym, data, today=None):
    dates = list(data)
    last = dates[-1]
    yr, qtr = data.get(back(last, 4), {}), data.get(back(last, 1), {})
    now = data[last]

    def margin(row, k):
        return round(100 * row[k] / row["revenue"], 1) if row.get("revenue") and row.get(k) is not None else None
    missing = [quarter_name(back(last, i)) for i in range(1, 5) if back(last, i) not in data]
    flags, late = [], overdue(last, today or nse.parse_now().date())
    if now.get("net") is not None and now.get("operating") is not None and now["net"] > now["operating"] > 0:
        flags.append("net profit is above operating profit: other income or a one-off is inside it")
    if now.get("net") is not None and now["net"] < 0:
        flags.append("the company made a loss this quarter")
    if now.get("operating") is None:
        flags.append("no operating profit in the data (normal for banks and insurers)")
    return {"symbol": sym, "quarter": quarter_name(last), "ended": last, "numbers": now,
            "yoy_pct": {k: growth(now.get(k), yr.get(k)) for k, _, _ in ROWS}, "qoq_pct": {k: growth(now.get(k), qtr.get(k)) for k, _, _ in ROWS},
            "margins": {k: margin(now, k) for k in ("operating", "net")}, "margins_year_ago": {k: margin(yr, k) for k in ("operating", "net")},
            "missing_quarters": missing, "newer_quarter_due": quarter_name(late) if late else None, "flags": flags, "data": data}


def report(r, quarters):
    dates = list(r["data"])[-quarters:]
    out = ["%s, latest %s (ended %s), in crore rupees" % (r["symbol"], r["quarter"], r["ended"]),
           "  %-19s" % "" + "".join("%12s" % quarter_name(d) for d in dates) + "%10s%10s" % ("vs yr ago", "vs qtr")]
    if r["newer_quarter_due"]:
        out.insert(0, "OUT OF DATE: %s results should be filed by now, but Yahoo stops at %s. Do not call these the latest results."
                   % (r["newer_quarter_due"], r["quarter"]))
    for k, label, _ in ROWS:
        vals = [r["data"][d].get(k) for d in dates]
        if all(v is None for v in vals):
            continue
        cells = "".join("%12s" % ("-" if v is None else ("%.2f" % v if k == "eps" else nse.inr(v / 1e7, False).replace("₹", ""))) for v in vals)
        ch = "".join("%10s" % ("n/a" if g is None else "%+.1f%%" % g) for g in (r["yoy_pct"][k], r["qoq_pct"][k]))
        out.append("  %-19s%s%s" % (label, cells, ch))
    m, y = r["margins"], r["margins_year_ago"]
    for k, label in (("operating", "Operating margin"), ("net", "Net margin")):
        if m[k] is not None:
            out.append("  %s %.1f%%%s" % (label, m[k], " (a year ago %.1f%%)" % y[k] if y[k] is not None else ""))
    if r["missing_quarters"]:
        out.append("  Missing from Yahoo: %s. A comparison that needs it says n/a." % ", ".join(r["missing_quarters"]))
    return out + ["  Note: %s." % f for f in r["flags"]]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Earnings Analyst for NSE companies (nse-analyst).")
    ap.add_argument("symbols", nargs="+")
    ap.add_argument("--quarters", type=int, default=5)
    ap.add_argument("--metrics", nargs="?", const="nse/metrics.json")
    ap.add_argument("--offline", help="a saved results JSON (one symbol)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    done, bad = [], 0
    for i, s in enumerate(a.symbols):
        sym = nse.clean_symbol(s)
        try:
            if i and not a.offline:
                time.sleep(nse.PAUSE)
            done.append(analyse(sym, parse(nse.read_text(a.offline) if a.offline else nse.yahoo(url_path(sym)), sym)))
        except ToolError as e:
            bad += 1
            print("%s: %s" % (sym, e))
    if a.metrics and done:
        nse.write_json(a.metrics, {"created_by": "nse-analyst", "rows": [{k: r[k] for k in r if k != "data"} for r in done]})
    if a.json:
        print(json.dumps(done, indent=2, ensure_ascii=False))
    else:
        for r in done:
            print("\n".join(report(r, a.quarters)) + "\n")
        if done:
            print("Yahoo's copy of the filed results. Check anything that matters against the company's PDF on the NSE.")
    return 0 if done and not bad else 1


if __name__ == "__main__":
    nse.run(main)
