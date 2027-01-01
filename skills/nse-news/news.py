#!/usr/bin/env python3
"""News Monitor for nse-news: company announcements filed with the NSE, and how far each stock moved.

    python3 news.py                              # watchlist + plan + portfolio, only what is new
    python3 news.py --symbols RELIANCE TCS --hours 24
    python3 news.py --all                        # show items already seen too
    python3 news.py --file Online_announcements.xml --no-prices

Source: NSE's public announcements feed (official filings, not press stories). It names companies, not
symbols, so names are matched through nse/universe.txt (scan.py universe). Press headlines are the AI app's
job, with web search. Exit code 0 when there is something new, 1 when there is not.
"""
import argparse
import datetime
import json
import re
import time
import xml.etree.ElementTree as ET

import nse
from nse import ToolError, inr

RSS = "https://nsearchives.nseindia.com/content/RSS/"
PAGE = "https://www.nseindia.com/companies-listing/corporate-filings-announcements"
FEEDS = (("Online_announcements.xml", "announcement"), ("Board_Meetings.xml", "board meeting"))
TAGS = [("results", r"financial result|quarterly result|unaudited|audited|earnings|press release.*quarter"),
        ("board meeting", r"board meeting|meeting of the board"), ("dividend", r"dividend|bonus|stock split|sub-?division|buy-?back"),
        ("deal", r"acqui|merger|amalgamation|demerger|joint venture|stake|takeover|slump sale"),
        ("order win", r"\border\b.*(receiv|bagg|win|won|award)|(receiv|bagg|award).*\border\b|order wins?\b|letter of (award|intent)|\bcontracts?\b"),
        ("capital", r"preferential|qualified institution|\bqip\b|rights issue|fund rais|warrants|allotment|debenture"),
        ("people", r"resign|appoint|cessation|change in (management|director|kmp)"),
        ("legal", r"actions?(\(s\))? *(initiated|taken)|orders? passed|litigation|penalt|\bfine\b|show cause|\btax\b.*(demand|order)|search|raid|\bsebi\b.*order|insolvency|nclt|default|fraud"),
        ("rating", r"credit rating|rating (action|revis|upgrad|downgrad)"), ("trading halt", r"suspension of trading|trading halt|surveillance")]
# An "order received" from a tax office is a demand on the company, not business won.
TAX = r"(?:state |income |central |commercial |goods and services? )*(?:tax|gst|cgst|sgst|customs|excise)"
AUTHORITY = re.compile(r"commissioner,? (?:of )?%s\b|commissionerate|\b%s (?:department|officer|authorit|demand|order)|assessment order|\bdrc-07" % (TAX, TAX))
IMPORTANT = {"results", "legal", "trading halt", "deal", "capital"}
NOISE = re.compile(r"\b(limited|ltd|the|company|co|india|\(india\)|corporation|corp)\b|[^a-z0-9 ]")


def norm(name):
    return " ".join(NOISE.sub(" ", str(name).lower().replace("&", " and ")).split())


def tags_of(text, company=""):
    t = text.lower()
    if company:                     # "SRM Contractors Limited" is a name, not a contract
        t = t.replace(company.lower(), " ")
    tags = [n for n, rx in TAGS if re.search(rx, t)]
    if AUTHORITY.search(t):
        tags = [n for n in tags if n not in ("order win", "legal")] + ["legal"]
    return tags


def feed_time(text):
    for f in ("%d-%b-%Y %H:%M:%S", "%d-%b-%Y %H:%M", "%d-%b-%Y"):
        try:
            return datetime.datetime.strptime(str(text).strip(), f)
        except ValueError:
            pass
    return None


def parse_feed(xml, kind):
    if "<!DOCTYPE" in xml[:2000] or "<!ENTITY" in xml:
        raise ToolError("the feed has a document type block; refusing to parse it")
    try:
        root = ET.fromstring(xml.strip().encode("utf-8"))
    except ET.ParseError as e:
        raise ToolError("the NSE feed is not valid XML: %s" % e)
    out = []
    for it in root.iter("item"):
        g = {c.tag: (c.text or "").strip() for c in it}
        body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", g.get("description", ""))).strip()
        text, _, subject = body.partition("|SUBJECT:")
        out.append({"company": g.get("title", ""), "text": text.strip(" |"), "subject": subject.strip(), "link": g.get("link", ""),
                    "time": feed_time(g.get("pubDate")), "kind": kind})
    return out


def match(items, watch, universe):
    """Keep the items about watched symbols. A name that fits two symbols is not guessed."""
    names = {}
    for sym, u in universe.items():
        names.setdefault(norm(u["name"]), set()).add(sym)
    out = []
    for it in items:
        syms = names.get(norm(it["company"]), set())
        if len(syms) == 1 and next(iter(syms)) in watch:
            sym = next(iter(syms))
            tags = tags_of(it["subject"] + " " + it["text"], it["company"])
            out.append(dict(it, symbol=sym, tags=tags, important=bool(IMPORTANT & set(tags)), id=it["link"] + "|" + str(it["time"])))
    return sorted(out, key=lambda x: x["time"] or datetime.datetime.min, reverse=True)


def watched(a):
    if a.symbols:
        return [nse.clean_symbol(s) for s in a.symbols]
    out = [h["symbol"] for h in (nse.read_json(a.watchlist, "watchlist", False) or {}).get("hits", [])[:a.limit]]
    for path, get in (("nse/plan.json", lambda d: [d["symbol"]]),
                      (nse.portfolio_file(nse.load_config()), lambda d: [p["symbol"] for p in d.get("positions", [])])):
        d = nse.read_json(path, path, False)
        out = (get(d) if d else []) + out
    return list(dict.fromkeys(out))


def main(argv=None):
    ap = argparse.ArgumentParser(description="News Monitor for NSE (nse-news).")
    ap.add_argument("--symbols", nargs="+")
    ap.add_argument("--watchlist", default="nse/watchlist.json")
    ap.add_argument("--limit", type=int, default=25)
    ap.add_argument("--hours", type=float, default=24)
    ap.add_argument("--universe", default="nse/universe.txt")
    ap.add_argument("--state", default="nse/state/news.json")
    ap.add_argument("--file", help="a downloaded Online_announcements.xml")
    ap.add_argument("--offline", help="folder of saved charts for the prices")
    ap.add_argument("--no-prices", action="store_true")
    ap.add_argument("--move-pct", type=float, default=3)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--now")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    now, watch, uni = nse.parse_now(a.now), watched(a), nse.load_universe(a.universe)
    if not watch:
        raise ToolError("nothing to watch: pass --symbols, or run scan.py first")
    if not uni:
        raise ToolError("no %s to match company names with: run scan.py universe" % a.universe)
    unknown = [s for s in watch if s not in uni]
    items, notes = [], []
    for name, kind in ((FEEDS[:1]) if a.file else FEEDS):
        try:
            items += parse_feed(nse.nse_file(RSS + name, a.file), kind)
        except ToolError as e:
            notes.append(str(e))
    if notes and not items:
        raise ToolError(notes[0])
    since = now - datetime.timedelta(hours=a.hours)
    starts = [x["time"] for x in items if x["kind"] == "announcement" and x["time"]]
    if starts and min(starts) > since:
        notes.append("INCOMPLETE: NSE's feed only goes back to %s, not the %g hours you asked for. For older filings open %s"
                     % (min(starts).strftime("%d %b %H:%M"), a.hours, PAGE))
    found = [x for x in match(items, set(watch), uni) if x["time"] and since <= x["time"] <= now + datetime.timedelta(minutes=5)]
    state = nse.read_json(a.state, "news state", False) or {"seen": {}}
    fresh = found if a.all else [x for x in found if x["id"] not in state["seen"]]
    moves = {}
    if not a.no_prices:
        for i, s in enumerate(watch):
            if i and not a.offline:
                time.sleep(nse.PAUSE)
            try:
                m = nse.get_chart(s, "1d", "5m", a.offline)["meta"]
                p, prev = nse.num(m.get("regularMarketPrice")), nse.num(m.get("previousClose") or m.get("chartPreviousClose"))
                if p and prev:
                    moves[s] = (p, 100 * (p / prev - 1))
            except ToolError as e:
                notes.append("%s price: %s" % (s, e))
    if not a.dry_run:
        for x in found:
            state["seen"][x["id"]] = now.date().isoformat()
        cut = (now - datetime.timedelta(days=30)).date().isoformat()
        state["seen"] = {k: v for k, v in state["seen"].items() if v >= cut}
        nse.write_json(a.state, state)
    if a.json:
        print(json.dumps({"items": [dict(x, time=nse.stamp(x["time"])) for x in fresh], "moves": moves, "notes": notes,
                          "not_matched": unknown}, indent=2, ensure_ascii=False))
        return 0 if fresh else 1
    print("NSE filings for %d symbols, last %g hours, %s IST: %d new." % (len(watch), a.hours, now.strftime("%Y-%m-%d %H:%M"), len(fresh)))
    for x in fresh:
        print("%s %s  %-11s [%s] %s" % ("!" if x["important"] else " ", x["time"].strftime("%d %b %H:%M"), x["symbol"],
                                       ", ".join(x["tags"]) or x["kind"], (x["subject"] or x["text"])[:110]))
        print("     " + x["link"])
    for s, (p, c) in sorted(moves.items(), key=lambda kv: -abs(kv[1][1])):
        print("  %-12s %12s  %+.2f%%%s" % (s, inr(p, True), c, "  MOVING" if abs(c) >= a.move_pct else ""))
    if unknown:
        notes.append("no company name for %s (not in the universe): their filings were not checked" % ", ".join(unknown))
    for n in notes:
        print("Note: " + n)
    return 0 if fresh else 1


if __name__ == "__main__":
    nse.run(main)
