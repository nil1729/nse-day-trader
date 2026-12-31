#!/usr/bin/env python3
"""Insider Tracker for nse-insider: the Indian answer to the Pelosi tracker.

Indian politicians do not publish their trades. Two groups must: company insiders (promoters, directors,
key staff and their families, under SEBI's insider-trading rules) and anyone behind a bulk or block deal.

    python3 insider.py deals                          # bulk and block deals of the last session
    python3 insider.py deals --symbols RELIANCE TCS --min-cr 5
    python3 insider.py deals --client "SOCIETE GENERALE"
    python3 insider.py new                            # insider filings not seen before
    python3 insider.py new --company "Ravindra Energy" --all
    python3 insider.py read FILE_OR_URL               # one insider filing
    python3 insider.py deals --bulk-file bulk.csv --block-file block.csv

These are public disclosures made after the trade. They are not inside information and not a signal.
"""
import argparse
import datetime
import json
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET

import nse
from nse import ToolError, inr

BASE = "https://nsearchives.nseindia.com/"
BULK, BLOCK = BASE + "content/equities/bulk.csv", BASE + "content/equities/block.csv"
FEED = BASE + "content/RSS/Insider_Trading.xml"
PAGE = "https://www.nseindia.com/companies-listing/corporate-filings-insider-trading"
FIELD = {"person": "NameOfThePerson", "role": "CategoryOfPerson", "security": "TypeOfInstrument",
         "action": "SecuritiesAcquiredOrDisposedTransactionType", "qty": "SecuritiesAcquiredOrDisposedNumberOfSecurity",
         "value": "SecuritiesAcquiredOrDisposedValueOfSecurity", "mode": "ModeOfAcquisitionOrDisposal",
         "before_pct": "SecuritiesHeldPriorToAcquisitionOrDisposalPercentageOfShareholding",
         "after_pct": "SecuritiesHeldPostAcquistionOrDisposalPercentageOfShareholding",
         "from": "DateOfAllotmentAdviceOrAcquisitionOfSharesOrSaleOfSharesSpecifyFromDate",
         "to": "DateOfAllotmentAdviceOrAcquisitionOfSharesOrSaleOfSharesSpecifyToDate", "told": "DateOfIntimationToCompany"}


def parse_deals(text, kind):
    out = []
    for r in nse.csv_rows(text, ("Date", "Symbol", "Client Name", "Buy/Sell", "Quantity Traded")):
        qty = nse.num(r["Quantity Traded"].replace(",", ""))
        price = nse.num(next((v for k, v in r.items() if k.startswith("Trade Price")), "").replace(",", ""))
        if qty and price:
            out.append({"date": r["Date"], "symbol": r["Symbol"], "client": " ".join(r["Client Name"].split()), "side": r["Buy/Sell"].upper(),
                        "qty": int(qty), "price": price, "value_cr": round(qty * price / 1e7, 2), "kind": kind})
    return out


def mark_round_trips(deals):
    """A client that bought AND sold about the same amount that day was trading, not taking a position."""
    tot = {}
    for d in deals:
        k = (d["date"], d["symbol"], d["client"])
        tot.setdefault(k, {"BUY": 0, "SELL": 0})[d["side"]] = tot.get(k, {}).get(d["side"], 0) + d["qty"]
    for d in deals:
        b, s = (tot[(d["date"], d["symbol"], d["client"])][x] for x in ("BUY", "SELL"))
        d["round_trip"] = bool(b and s and min(b, s) / max(b, s) > 0.8)
    return deals


def _safe_xml(text):
    if "<!DOCTYPE" in text[:2000] or "<!ENTITY" in text:
        raise ToolError("the file has a document type block; refusing to parse it")
    try:
        return ET.fromstring(text.strip().encode("utf-8"))
    except ET.ParseError as e:
        raise ToolError("not valid XML: %s" % e)


def parse_filing(text):
    """One XBRL insider filing -> {company, symbol, trades}. Facts of one person share a contextRef."""
    root = _safe_xml(text)
    top, groups = {}, {}
    for el in root.iter():
        name, ref, val = el.tag.split("}")[-1], el.get("contextRef"), (el.text or "").strip()
        if not ref or not val:
            continue
        if name in ("NameOfTheCompany", "NSESymbol"):
            top[name] = val
        for k, want in FIELD.items():
            if name == want:
                groups.setdefault(ref, {})[k] = val
    trades = []
    for g in groups.values():
        if not g.get("person") or not g.get("action"):
            continue
        for k in ("qty", "value", "before_pct", "after_pct"):
            g[k] = nse.num(g.get(k))
        if g.get("to") and g.get("told"):
            try:
                g["days_to_report"] = (datetime.date.fromisoformat(g["told"]) - datetime.date.fromisoformat(g["to"])).days
            except ValueError:
                pass
        g["open_market"] = "market" in (g.get("mode") or "").lower() and "off" not in (g.get("mode") or "").lower()
        trades.append(g)
    return {"company": top.get("NameOfTheCompany", ""), "symbol": top.get("NSESymbol", ""), "trades": trades}


def line(f, t):
    money = " worth %s" % inr(t["value"]) if t.get("value") else ""
    pct = " (holding %.2f%% to %.2f%%)" % (t["before_pct"], t["after_pct"]) if t.get("before_pct") is not None and t.get("after_pct") is not None else ""
    late = ", reported %d days later" % t["days_to_report"] if t.get("days_to_report") is not None else ""
    return "%-12s %s, %s: %s %s %s%s%s, by %s, on %s%s" % (
        f["symbol"] or f["company"], t["person"], t.get("role") or "role not given", t["action"], "{:,.0f}".format(t["qty"] or 0),
        t.get("security") or "securities", money, pct, t.get("mode") or "mode not given", t.get("to") or t.get("from") or "date not given", late)


def nse_url(url):
    host = urllib.parse.urlsplit(url)
    if host.scheme != "https" or not (host.netloc.endswith(".nseindia.com") or host.netloc.endswith(".nseindia.in")):
        raise ToolError("only https links on nseindia.com are read")
    return url


def cmd_deals(a):
    deals = parse_deals(nse.nse_file(BULK, a.bulk_file), "bulk") if a.bulk_file or not a.block_file else []
    if a.block_file or not a.bulk_file:
        deals += parse_deals(nse.nse_file(BLOCK, a.block_file), "block")
    mark_round_trips(deals)
    want = {nse.clean_symbol(s) for s in a.symbols or []}
    rows = [d for d in deals if (not want or d["symbol"] in want) and d["value_cr"] >= a.min_cr
            and (not a.client or a.client.lower() in d["client"].lower()) and (a.traders or not d["round_trip"])]
    rows.sort(key=lambda d: -d["value_cr"])
    if a.json:
        print(json.dumps(rows, indent=2))
        return 0 if rows else 1
    hidden = sum(d["round_trip"] for d in deals)
    print("%d bulk and block deals%s; %d shown (at least ₹%g cr)." % (len(deals), " on " + deals[0]["date"] if deals else "", len(rows[:a.show]), a.min_cr))
    for d in rows[:a.show]:
        print("  %-5s %-4s %-12s ₹%8.2f cr  %s shares at %s  %s" % (d["kind"], d["side"], d["symbol"], d["value_cr"], "{:,}".format(d["qty"]), inr(d["price"], True), d["client"]))
    if hidden and not a.traders:
        print("Left out %d rows where the client bought and sold about the same amount that day (--traders shows them)." % hidden)
    print("Reported after the close. It says who traded, not why, and not what comes next.")
    return 0 if rows else 1


def feed_age(items, now):
    """Days since the newest filing in the feed, or None when it has no readable dates."""
    days = []
    for i in items:
        try:
            days.append((now - datetime.datetime.strptime(i["filed"][:11], "%d-%b-%Y")).days)
        except ValueError:
            pass
    return min(days) if days else None


def cmd_new(a):
    now = nse.parse_now(a.now)
    items, repeats = [], 0
    for it in _safe_xml(nse.nse_file(FEED, a.file)).iter("item"):
        g = {c.tag: (c.text or "").strip() for c in it}
        if g.get("link") and any(x["link"] == g["link"] for x in items):
            repeats += 1                       # NSE can list one filing several times
            continue
        items.append({"company": g.get("title", ""), "link": g.get("link", ""), "filed": g.get("pubDate", "")})
    state = nse.read_json(a.state, "insider state", False) or {"seen": []}
    seen = set(state["seen"])
    uni = nse.load_universe(a.universe)
    want = [uni[s]["name"].lower() if s in uni else s.lower() for s in (nse.clean_symbol(x) for x in a.symbols or [])]
    want += [a.company.lower()] if a.company else []
    strip = lambda t: re.sub(r"\b(limited|ltd)\b\.?", "", t.lower()).strip()
    todo = [i for i in items if (a.all or i["link"] not in seen) and (not want or any(strip(w) in strip(i["company"]) for w in want))]
    print("%d insider filings in NSE's feed%s, %d to show, %s IST." % (
        len(items), " (%d repeats left out)" % repeats if repeats else "", len(todo), now.strftime("%Y-%m-%d %H:%M")))
    if items:
        print("Newest in the feed: %s." % items[0]["filed"])
        old = feed_age(items, now)
        if old is None or old > 7:
            print("WARNING: this feed is stale (%s). It does not show recent insider trades. See %s" % (
                "no dates in it" if old is None else "%d days old" % old, PAGE))
    read = []
    for i, it in enumerate(todo[:a.limit]):
        try:
            if i:
                time.sleep(nse.PAUSE)
            f = parse_filing(nse.fetch(nse_url(it["link"])))
            for t in f["trades"]:
                if a.market_only and not t["open_market"]:
                    continue
                print("  " + line(f, t))
            read.append(it["link"])
        except ToolError as e:
            print("  %s: %s (%s)" % (it["company"], e, it["link"]))
    if len(todo) > a.limit:
        print("  ... %d more (--limit)" % (len(todo) - a.limit))
    if read:
        nse.write_json(a.state, {"seen": (state["seen"] + [l for l in read if l not in seen])[-5000:]})
    print("Public disclosures made after the trade. ESOP, gift and off-market entries are not a view on the price.")
    return 0 if todo else 1


def cmd_read(a):
    f = parse_filing(nse.fetch(nse_url(a.source)) if a.source.startswith("http") else nse.read_text(a.source))
    if not f["trades"]:
        raise ToolError("no insider trade found in that filing")
    for t in f["trades"]:
        print(line(f, t))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Insider Tracker for NSE (nse-insider).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("deals")
    d.add_argument("--symbols", nargs="+")
    d.add_argument("--client")
    d.add_argument("--min-cr", type=float, default=1)
    d.add_argument("--traders", action="store_true")
    d.add_argument("--bulk-file")
    d.add_argument("--block-file")
    d.add_argument("--show", type=int, default=40)
    d.add_argument("--json", action="store_true")
    n = sub.add_parser("new")
    n.add_argument("--symbols", nargs="+")
    n.add_argument("--company")
    n.add_argument("--market-only", action="store_true", help="only trades made on the open market")
    n.add_argument("--all", action="store_true")
    n.add_argument("--limit", type=int, default=20)
    n.add_argument("--file")
    n.add_argument("--state", default="nse/state/insider.json")
    n.add_argument("--universe", default="nse/universe.txt")
    n.add_argument("--now")
    r = sub.add_parser("read")
    r.add_argument("source")
    a = ap.parse_args(argv)
    return {"deals": cmd_deals, "new": cmd_new, "read": cmd_read}[a.cmd](a)


if __name__ == "__main__":
    nse.run(main)
