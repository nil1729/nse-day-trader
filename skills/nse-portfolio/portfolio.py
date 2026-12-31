#!/usr/bin/env python3
"""Portfolio Check for nse-portfolio: is too much of your money in one place? For what you hold longer than a day.

    python3 portfolio.py add HDFCBANK --qty 5 --price 980 --stop 930 --sector "Financial Services"
    python3 portfolio.py add NIFTYBEES --qty 20 --price 270           # funds are recognised, or say --fund index / --fund gold
    python3 portfolio.py import holdings.csv                          # the holdings CSV of your broker
    python3 portfolio.py sell HDFCBANK --qty 5 --price 1010
    python3 portfolio.py check                                        # values, limits, risk to the stops, stocks that move together
    python3 portfolio.py cost HDFCBANK --qty 5 --price 980            # what buying and later selling costs at your broker

Limits come from nse/config.json: max_one_stock_pct 20, max_one_sector_pct 35, max_total_risk_pct 6. Index and gold funds are already
spread out, so the one-stock and one-sector limits skip them. Holdings stay in nse/holdings.json. It never trades.
Exit code 0 when inside every limit, 1 when a limit is broken or a price is missing.
"""
import argparse
import json
import math
import re

import nse
from nse import ToolError, inr

INDUSTRY = "https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv"
FUNDS = {"NIFTYBEES": "index fund", "JUNIORBEES": "index fund", "SETFNIF50": "index fund", "NIFTYIETF": "index fund", "HDFCNIFTY": "index fund",
         "MON100": "index fund", "GOLDBEES": "gold fund", "SETFGOLD": "gold fund", "GOLDIETF": "gold fund", "HDFCGOLD": "gold fund", "SILVERBEES": "gold fund"}
TOGETHER = 0.7


def load(path, cfg):
    return nse.read_json(path, "holdings", False) or {"cash": 0.0, "holdings": []}


def find(doc, sym):
    return next((h for h in doc["holdings"] if h["symbol"] == sym), None)


def add(doc, sym, qty, price, stop=None, sector=None, kind=None):
    if qty < 1 or price <= 0:
        raise ToolError("--qty and --price must be above 0")
    h = find(doc, sym)
    if h is None:
        h = {"symbol": sym, "qty": 0, "avg_price": 0.0, "kind": kind or FUNDS.get(sym, "stock"), "stop": None, "sector": None}
        doc["holdings"].append(h)
    h["avg_price"] = round((h["avg_price"] * h["qty"] + price * qty) / (h["qty"] + qty), 4)
    h["qty"] += qty
    h.update({k: v for k, v in (("stop", stop), ("sector", sector), ("kind", kind)) if v})
    return h


def read_csv(text):
    """A broker's holdings file: any with a symbol, a quantity and an average price column."""
    rows = nse.csv_rows(text, ())
    cols = {re.sub(r"[^a-z]", "", c.lower()): c for c in (rows[0] if rows else {})}
    pick = lambda names: next((cols[n] for n in names if n in cols), None)
    s = pick(("instrument", "symbol", "tradingsymbol", "stocksymbol", "scrip", "nsesymbol"))
    q = pick(("qty", "quantity", "quantityavailable", "netqty", "totalqty", "holdingqty"))
    p = pick(("avgcost", "avgprice", "averageprice", "averagecost", "avgcostprice", "averagebuyprice", "avgtradedprice", "buyavg"))
    if not (s and q and p):
        raise ToolError("the CSV needs columns for the symbol, the quantity and the average price; it has: %s" % ", ".join(list(rows[0])[:10] if rows else []))
    out, skipped = [], []
    for r in rows:
        sym = re.sub(r"-(EQ|BE)$", "", str(r.get(s) or "").upper())
        qty, price = nse.num(str(r.get(q) or "").replace(",", "")), nse.num(str(r.get(p) or "").replace(",", ""))
        if nse.SYMBOL.match(sym) and qty and qty >= 1 and price and price > 0:
            out.append((sym, int(qty), price))
        elif any(r.values()):
            skipped.append(sym or "?")
    return out, skipped


def closes(chart, now, cfg):
    out = {}
    for t, c in zip(chart["t"], chart["c"]):
        d = nse.ist_of(t).date()
        if c is not None and not (d == now.date() and nse.trading_day(d, cfg)[0] and now.time() < nse.DAILY_DONE):
            out[d] = c
    return out


def moves_together(a, b):
    """Correlation of daily moves over the days both traded, or None with fewer than 60 of them."""
    days = sorted(set(a) & set(b))
    x = [a[q] / a[p] - 1 for p, q in zip(days, days[1:])]
    y = [b[q] / b[p] - 1 for p, q in zip(days, days[1:])]
    n = len(x)
    if n < 60:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sx, sy = math.sqrt(sum((v - mx) ** 2 for v in x)), math.sqrt(sum((v - my) ** 2 for v in y))
    return sum((u - mx) * (v - my) for u, v in zip(x, y)) / (sx * sy) if sx and sy else None


def check(doc, prices, cfg, history=None):
    """prices: {symbol: price}. Shares are of the holdings with a price plus the cash you entered."""
    rows, missing = [], []
    for h in doc["holdings"]:
        p = prices.get(h["symbol"])
        if not p:
            missing.append(h["symbol"])
            continue
        value = h["qty"] * p
        out_cost = nse.delivery_charges(0, value, cfg["broker"], h["kind"])["total"]
        in_cost = nse.delivery_charges(h["qty"] * h["avg_price"], 0, cfg["broker"], h["kind"])["total"]
        rows.append(dict(h, price=p, value=value, gain=round(value - h["qty"] * h["avg_price"] - in_cost - out_cost, 2), costs=round(in_cost + out_cost, 2),
                         risk=max(0.0, h["qty"] * (p - h["stop"])) if h.get("stop") else None))
    total = sum(r["value"] for r in rows) + float(doc.get("cash") or 0)
    bad, notes, sectors = [], [], {}
    for r in rows:
        r["pct"] = 100 * r["value"] / total if total else 0
        if r["kind"] == "stock":
            sectors.setdefault(r.get("sector") or "sector unknown", []).append(r)
            if cfg["max_one_stock_pct"] and r["pct"] > cfg["max_one_stock_pct"] + 1e-9:
                bad.append("%s is %.0f%% of your money, your limit for one stock is %g%%." % (r["symbol"], r["pct"], cfg["max_one_stock_pct"]))
            if r["risk"] is not None and r["price"] <= r["stop"]:
                bad.append("%s is at %s, under the stop %s you wrote down." % (r["symbol"], inr(r["price"], True), inr(r["stop"], True)))
    for name, rs in sorted(sectors.items()):
        pct = sum(r["pct"] for r in rs)
        if name == "sector unknown":
            notes.append("No sector known for %s: the sector limit does not count them. Run portfolio.py sectors." % ", ".join(r["symbol"] for r in rs))
        elif cfg["max_one_sector_pct"] and pct > cfg["max_one_sector_pct"] + 1e-9:
            bad.append("%s is %.0f%% of your money (%s), your limit for one sector is %g%%." % (name, pct, ", ".join(r["symbol"] for r in rs), cfg["max_one_sector_pct"]))
    stocks = [r for r in rows if r["kind"] == "stock"]
    risk = sum(r["risk"] or 0 for r in stocks)
    risk_pct = 100 * risk / total if total else 0
    if cfg["max_total_risk_pct"] and risk_pct > cfg["max_total_risk_pct"] + 1e-9:
        bad.append("If every stop is hit you lose %s, %.1f%% of your money. Your limit is %g%%." % (inr(risk), risk_pct, cfg["max_total_risk_pct"]))
    open_risk = [r["symbol"] for r in stocks if r["risk"] is None]
    if open_risk:
        notes.append("No stop written for %s: the risk number leaves them out, so the real risk is higher." % ", ".join(open_risk))
    names = [r["symbol"] for r in stocks if r["symbol"] in (history or {})]
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            c = moves_together(history[a], history[b])
            if c is not None and c >= TOGETHER:
                notes.append("%s and %s move together (%.2f): treat them as one bet." % (a, b, c))
    if missing:
        bad.append("No price for %s: they are left out of every number above." % ", ".join(missing))
    return {"total": round(total, 2), "cash": float(doc.get("cash") or 0), "rows": rows, "risk": round(risk, 2), "risk_pct": round(risk_pct, 2), "broken": bad, "notes": notes}


def report(res):
    out = ["%-12s %6s %10s %10s %12s %7s %12s" % ("Holding", "qty", "paid", "now", "value", "share", "gain now")]
    for r in sorted(res["rows"], key=lambda r: -r["value"]):
        out.append("%-12s %6d %10.2f %10.2f %12s %6.1f%% %12s%s" % (r["symbol"], r["qty"], r["avg_price"], r["price"], inr(r["value"], False), r["pct"],
                   inr(r["gain"], False), "  " + r["kind"] if r["kind"] != "stock" else ""))
    out.append("%-12s %6s %10s %10s %12s %6.1f%%" % ("Cash", "", "", "", inr(res["cash"], False), 100 * res["cash"] / res["total"] if res["total"] else 0))
    out += ["Total %s. \"Gain now\" is what would be left after the charges of buying and selling." % inr(res["total"], False)]
    out.append("If every stop is hit: %s lost, %.1f%% of your money." % (inr(res["risk"], False), res["risk_pct"]))
    out += ["  ! " + x for x in res["broken"]] + ["  ~ " + x for x in res["notes"]]
    return out + ["Inside every limit." if not res["broken"] else "%d to look at. What to do about it is your decision." % len(res["broken"])]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Portfolio Check for NSE (nse-portfolio).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = {k: sub.add_parser(k) for k in ("add", "sell", "cash", "import", "sectors", "check", "cost")}
    for k in ("add", "sell", "cost"):
        p[k].add_argument("symbol")
        p[k].add_argument("--qty", type=int, required=True)
        p[k].add_argument("--price", type=float, required=True)
    for k in ("add", "cost"):
        p[k].add_argument("--fund", choices=("index", "gold"))
    p["add"].add_argument("--stop", type=float)
    p["add"].add_argument("--sector")
    p["cash"].add_argument("amount", type=float)
    p["import"].add_argument("file")
    p["sectors"].add_argument("--file", help="a downloaded ind_nifty500list.csv")
    p["check"].add_argument("--price", action="append", default=[], metavar="SYMBOL=PRICE")
    p["check"].add_argument("--offline", help="folder of saved daily charts")
    p["check"].add_argument("--json", action="store_true")
    for x in p.values():
        x.add_argument("--holdings", default="nse/holdings.json")
        x.add_argument("--config", default="nse/config.json")
        x.add_argument("--now")
    a = ap.parse_args(argv)
    now, cfg = nse.parse_now(a.now), nse.load_config(a.config)
    doc = load(a.holdings, cfg)
    kind = a.fund + " fund" if getattr(a, "fund", None) else None
    if a.cmd == "cost":
        v, k = a.qty * a.price, kind or FUNDS.get(nse.clean_symbol(a.symbol), "stock")
        if v <= 0:
            raise ToolError("--qty and --price must be above 0")
        rows = sorted((nse.delivery_charges(v, 0, b, k)["total"], nse.delivery_charges(0, v, b, k)["total"], b) for b in nse.BROKERS)
        print("%s of %s, kept overnight or longer:" % (inr(v, False), nse.clean_symbol(a.symbol)))
        for buy, sell, b in sorted(rows, key=lambda r: r[0] + r[1]):
            print("  %-10s buy %8s   sell %8s   both %5.2f%%%s" % (b, inr(buy, True), inr(sell, True), 100 * (buy + sell) / v, "   <- your config" if b == cfg["broker"] else ""))
        print("Published resident rates, checked 1 January 2027. Income tax on a profit is extra.")
        return 0
    if a.cmd == "check":
        if not doc["holdings"]:
            raise ToolError("no holdings yet: portfolio.py add or import")
        prices, hist = {}, {}
        for x in a.price:
            s, _, v = x.partition("=")
            if not nse.num(v) or nse.num(v) <= 0:
                raise ToolError("--price must look like HDFCBANK=980.5")
            prices[nse.clean_symbol(s)] = nse.num(v)
        errs = []
        for h in doc["holdings"]:
            try:
                c = closes(nse.get_chart(h["symbol"], "1y", "1d", a.offline), now, cfg)
            except ToolError as e:
                errs.append(str(e))
                continue
            if c:
                hist[h["symbol"]] = c
                last = max(c)
                if (now.date() - last).days <= 7:
                    prices.setdefault(h["symbol"], c[last])
        res = check(doc, prices, cfg, hist)
        res["notes"] += errs[:3]
        print(json.dumps(res, indent=2, ensure_ascii=False) if a.json else "\n".join(report(res)))
        return 1 if res["broken"] else 0
    if a.cmd == "add":
        sym = nse.clean_symbol(a.symbol)
        if a.stop and a.stop <= 0:
            raise ToolError("--stop must be above 0")
        h = add(doc, sym, a.qty, a.price, a.stop, a.sector, kind)
        print("%s: %d at an average of %s (%s)." % (sym, h["qty"], inr(h["avg_price"], True), h["kind"]))
    elif a.cmd == "sell":
        sym = nse.clean_symbol(a.symbol)
        h = find(doc, sym)
        if h is None or h["qty"] < a.qty or a.qty < 1 or a.price <= 0:
            raise ToolError("you hold %d %s" % (h["qty"] if h else 0, sym))
        fees = nse.delivery_charges(a.qty * h["avg_price"], 0, cfg["broker"], h["kind"])["total"] + nse.delivery_charges(0, a.qty * a.price, cfg["broker"], h["kind"])["total"]
        gain = a.qty * (a.price - h["avg_price"]) - fees
        h["qty"] -= a.qty
        doc["holdings"] = [x for x in doc["holdings"] if x["qty"] > 0]
        print("Sold %d %s: %s%s after about %s charges, before tax." % (a.qty, sym, "+" if gain >= 0 else "", inr(gain, True), inr(fees, True)))
    elif a.cmd == "cash":
        if a.amount < 0:
            raise ToolError("cash cannot be below 0")
        doc["cash"] = round(a.amount, 2)
        print("Cash set to %s." % inr(doc["cash"]))
    elif a.cmd == "import":
        rows, skipped = read_csv(nse.read_text(a.file))
        old, doc["holdings"] = {h["symbol"]: h for h in doc["holdings"]}, []
        for sym, qty, price in rows:
            o = old.get(sym, {})
            add(doc, sym, qty, price, o.get("stop"), o.get("sector"), o.get("kind"))
        gone = sorted(set(old) - {r[0] for r in rows})
        print("Read %d holdings. They replace the old list%s; stops and sectors were kept.%s" % (
            len(doc["holdings"]), " (gone: %s)" % ", ".join(gone) if gone else "", " Skipped: %s." % ", ".join(skipped[:8]) if skipped else ""))
    else:
        rows = nse.csv_rows(nse.nse_file(INDUSTRY, a.file), ("Symbol", "Industry"))
        ind, n = {r["Symbol"].upper(): r["Industry"] for r in rows}, 0
        for h in doc["holdings"]:
            if h["kind"] == "stock" and h["symbol"] in ind:
                h["sector"], n = ind[h["symbol"]], n + 1
        left = [h["symbol"] for h in doc["holdings"] if h["kind"] == "stock" and not h.get("sector")]
        print("Sector set for %d stocks.%s" % (n, " Not in the Nifty 500 list, use add --sector: %s." % ", ".join(left) if left else ""))
    nse.write_json(a.holdings, doc)
    return 0


if __name__ == "__main__":
    nse.run(main)
