#!/usr/bin/env python3
"""Event Warning for nse-events: what is due while you would be holding a stock.

    python3 events.py update                              # NSE's board-meeting feed -> nse/events.json
    python3 events.py update --file board-meetings.csv    # NSE's CSV download, its XML feed, or market-lab's announcements answer
    python3 events.py add TCS 2027-01-12 --what "Q3 results" --time 16:00
    python3 events.py check TCS --days 5                  # a trade you would hold for 5 trading days
    python3 events.py market --days 30                    # RBI, Fed, Budget and holidays only

check looks for: results and board meetings inside the holding time, days that move the whole market, holidays, and a stock that
fell hard on its last results. It warns, it never blocks. "Nothing on file" is not "nothing is due", and the tool says so.
Exit code 0 when nothing was found, 1 when there is a warning.
"""
import argparse
import datetime
import json
import re
import xml.etree.ElementTree as ET

import nse
from nse import ToolError

FEED = "https://nsearchives.nseindia.com/content/RSS/Board_Meetings.xml"
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
WORD = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
DATES = re.compile(r"\b(?:(\d{1,2})(?:st|nd|rd|th)?[ -]+(?:of )?%s\.?,?[ -]+(20\d\d)|%s\.? (\d{1,2})(?:st|nd|rd|th)?,? (20\d\d)|(\d{1,2})[/.-](\d{1,2})[/.-](20\d\d)|(20\d\d)-(\d\d)-(\d\d))\b"
                   % (WORD, WORD), re.I)
NOT_THE_DAY = re.compile(r"(end(ed|ing|s)?|as (at|on|of)|dated)( on)?:? *$", re.I)
KEEP_PAST = 45                 # days a past event stays on file: long enough for the 20 sessions after results
AHEAD = 120
WEAK_SESSIONS = 20
NOISE = re.compile(r"\b(limited|ltd|the|company|co|india|\(india\)|corporation|corp)\b|[^a-z0-9 ]")


def dates_in(text):
    """[(date, position)] for every date written in the text. Day comes before month in 12/01/2027, as in Indian filings."""
    out = []
    for m in DATES.finditer(text):
        g = m.groups()
        try:
            if g[0]:
                d = datetime.date(int(g[2]), MONTHS.index(g[1].lower()) + 1, int(g[0]))
            elif g[3]:
                d = datetime.date(int(g[5]), MONTHS.index(g[3].lower()) + 1, int(g[4]))
            elif g[6]:
                d = datetime.date(int(g[8]), int(g[7]), int(g[6]))
            else:
                d = datetime.date(int(g[9]), int(g[10]), int(g[11]))
        except ValueError:
            continue
        out.append((d, m.start()))
    return out


def kind_of(text):
    t = text.lower()
    return "results" if "result" in t else "board meeting" if re.search(r"board meeting|meeting of the board|meeting scheduled", t) else None


def from_text(sym, filed, subject, text, source):
    """Events a filing announces: a sentence about results or a board meeting that names a day after the filing."""
    out = []
    if re.search(r"financial result|outcome of board", subject, re.I) and re.search(r"financial result|audited", subject + " " + text, re.I):
        out.append(event(sym, filed.date(), "results filed", "results", source, filed.strftime("%H:%M") if filed.time() != datetime.time(0) else None))
    for s in re.split(r"(?<=[a-z0-9)])\. +(?=[A-Z])", text):
        kind = kind_of(s)
        for d, at in dates_in(s) if kind else []:
            if filed.date() < d <= filed.date() + datetime.timedelta(days=AHEAD) and not NOT_THE_DAY.search(s[:at]):
                out.append(event(sym, d, kind, kind, source))
    return out


def event(sym, day, what, kind, source, time=None):
    return {"symbol": sym, "date": day.isoformat(), "time": time, "what": what, "kind": kind, "from": source}


def stamp_of(text):
    for f in ("%d-%b-%Y %H:%M:%S", "%d-%b-%Y %H:%M", "%d-%b-%Y", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.datetime.strptime(str(text).strip(), f)
        except ValueError:
            pass
    return None


def norm(name):
    return " ".join(NOISE.sub(" ", str(name).lower().replace("&", " and ")).split())


def read_source(text, universe, name):
    """(events, how many rows were read). Knows NSE's CSV, NSE's XML feed and market-lab's announcements answer."""
    head, out, n = text.lstrip()[:1], [], 0
    if head == "<":
        if "<!DOCTYPE" in text[:2000] or "<!ENTITY" in text:
            raise ToolError("the feed has a document type block; refusing to parse it")
        if not universe:
            raise ToolError("the feed names companies, not symbols: run scan.py universe first")
        names = {}
        for sym, u in universe.items():
            names.setdefault(norm(u["name"]), set()).add(sym)
        try:
            root = ET.fromstring(text.strip().encode("utf-8"))
        except ET.ParseError as e:
            raise ToolError("the feed is not valid XML: %s" % e)
        for it in root.iter("item"):
            g, n = {c.tag: (c.text or "").strip() for c in it}, n + 1
            syms, filed = names.get(norm(g.get("title", "")), set()), stamp_of(g.get("pubDate"))
            if len(syms) == 1 and filed:
                body, _, subject = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", g.get("description", ""))).partition("|SUBJECT:")
                out += from_text(next(iter(syms)), filed, subject or "Board Meeting", body.strip(" |"), name)
        return out, n
    if head == "{":
        try:
            rows = json.loads(text)["newest_first"]
        except (ValueError, KeyError, TypeError):
            raise ToolError("that JSON is not an answer of market-lab's announcements tool")
        for r in rows:
            filed, n = stamp_of(r.get("time")), n + 1
            if filed and nse.SYMBOL.match(str(r.get("sym") or "")):
                out += from_text(r["sym"], filed, r.get("subject") or "", (r.get("text") or "") + ". " + (r.get("summary") or ""), name)
        return out, n
    rows = nse.csv_rows(text, ())
    cols = {re.sub(r"[^a-z]", "", c.lower()): c for c in (rows[0] if rows else {})}
    when = next((cols[c] for c in ("meetingdate", "eventdate", "date", "boardmeetingdate", "bmdate") if c in cols), None)
    if not when or "symbol" not in cols:
        raise ToolError("the CSV needs a SYMBOL column and a MEETING DATE or DATE column")
    for r in rows:
        d, sym, n = stamp_of(r.get(when)), str(r.get(cols["symbol"]) or "").upper(), n + 1
        about = " ".join(str(r.get(cols[c]) or "") for c in ("purpose", "details") if c in cols)
        if d and nse.SYMBOL.match(sym):
            out.append(event(sym, d.date(), kind_of(about) or "board meeting", kind_of(about) or "board meeting", name))
    return out, n


def merge(old, new, today):
    """One line per stock, day and kind. Drops what is long past."""
    first = (today - datetime.timedelta(days=KEEP_PAST)).isoformat()
    out = {}
    for e in old + new:
        key = (e["symbol"], e["date"], e["kind"])
        if e["date"] >= first and not (key in out and out[key].get("time") and not e.get("time")):
            out[key] = e
    return [out[k] for k in sorted(out, key=lambda k: (k[1], k[0], k[2]))]


def holding_days(start, n, cfg):
    """The n trading days a trade is held, the first being today or the next open day."""
    out, d = [], start
    while len(out) < n:
        if nse.trading_day(d, cfg)[0]:
            out.append(d)
        d += datetime.timedelta(days=1)
    return out


def market_notes(first, last, cfg):
    out = []
    for day, (at, what, sure) in sorted(nse.MARKET_EVENTS.items()):
        if first.isoformat() <= day <= last.isoformat():
            out.append("%s%s on %s: the whole market can jump." % (what, " at " + at if at else "", nice(day)))
    if last.isoformat() > nse.RBI_KNOWN_TO:
        out.append("RBI policy dates after %s are not in this tool: check rbi.org.in." % nice(nse.RBI_KNOWN_TO))
    d = first
    while d < last:
        d += datetime.timedelta(days=1)
        ok, why = nse.trading_day(d, cfg)
        if not ok and why != "weekend":
            out.append("The market is closed on %s (%s): you cannot sell that day." % (nice(d.isoformat()), why.replace("NSE holiday: ", "")))
    if nse.calendar_note(last):
        out.append(nse.calendar_note(last)[0].upper() + nse.calendar_note(last)[1:] + ".")
    return out


def nice(day):
    d = datetime.date.fromisoformat(day)
    return d.strftime("%a ") + "%d " % d.day + d.strftime("%b %Y")


def results_season(day):
    """Companies must file a quarter within 45 days, the year to March within 60. Outside that window results are rare."""
    for m, d, y, length in ((3, 31, 0, 60), (6, 30, 0, 45), (9, 30, 0, 45), (12, 31, -1, 45)):
        end = datetime.date(day.year + y, m, d)
        if end < day <= end + datetime.timedelta(days=length):
            return end + datetime.timedelta(days=length)
    return None


def reaction(bars, filed, time=None):
    """The move on the first session that could react to the results, in that stock's own usual daily range (ATR, 14 days before).
    With no filing time on record: the bigger move of that day and the next. bars: [(date, open, high, low, close)]."""
    after = time is not None and time >= "15:30"
    spots = [i for i, b in enumerate(bars) if (b[0] > filed if after else b[0] >= filed)][:1 if time else 2]
    best = None
    for i in spots:
        if i < 15:
            continue
        tr = [max(bars[k][2], bars[k - 1][4]) - min(bars[k][3], bars[k - 1][4]) for k in range(i - 14, i)]
        move = (bars[i][4] - bars[i - 1][4]) / (sum(tr) / 14.0)
        if best is None or abs(move) > abs(best["atr"]):
            best = {"date": bars[i][0], "atr": round(move, 2), "pct": round(100 * (bars[i][4] / bars[i - 1][4] - 1), 2), "sessions_since": len(bars) - 1 - i}
    return best


def daily_bars(s, now, cfg):
    out = []
    for i, t in enumerate(s["t"]):
        d, row = nse.ist_of(t).date(), [s[k][i] for k in "ohlc"]
        if None in row or d > now.date() or (d == now.date() and nse.trading_day(d, cfg)[0] and now.time() < nse.DAILY_DONE):
            continue
        out.append((d,) + tuple(row))
    return out


def check(sym, events, held, now, cfg, bars=None):
    """{warnings, notes} for one stock over the days it would be held."""
    first, last, warn, notes = held[0], held[-1], [], []
    mine = [e for e in events if e["symbol"] == sym]
    inside = [e for e in mine if first.isoformat() <= e["date"] <= last.isoformat() and e["what"] != "results filed"]
    days = {e["date"] for e in inside if e["kind"] == "results"}
    inside = [e for e in inside if e["kind"] == "results" or e["date"] not in days]        # the board meets to pass the results: one event
    for e in inside:
        at = " at %s" % e["time"] if e.get("time") else ""
        if len(held) == 1:
            warn.append("%s today%s. A stop can be jumped when the news comes out. (In our test same-day trades on results days did no worse than others.)"
                        % (e["what"].capitalize(), at))
        else:
            warn.append("%s on %s%s, while you would hold it. The price can open far below your stop. (In our test 10-day holds with results inside "
                        "fell 10%% or more in 16%% of cases, against 11%% without.)" % (e["what"].capitalize(), nice(e["date"]), at))
    past = [e for e in mine if e["kind"] == "results" and e["date"] <= now.date().isoformat() and e not in inside]
    if past and bars:
        r = reaction(bars, datetime.date.fromisoformat(past[-1]["date"]), past[-1].get("time"))
        if r and r["atr"] <= -1 and r["sessions_since"] < WEAK_SESSIONS:
            warn.append("It fell %.1f%% on its results (%s), %.1f times its usual daily range, %d sessions ago. In our test of 6,619 results days such "
                        "stocks did 1.3%% worse than usual over the next 20 sessions." % (-r["pct"], nice(r["date"].isoformat()), -r["atr"], r["sessions_since"]))
        elif r:
            notes.append("Last results reaction: %+.1f%% on %s." % (r["pct"], nice(r["date"].isoformat())))
    if not any(e["date"] >= first.isoformat() for e in mine):
        season = results_season(last) or results_season(first)
        notes.append("No results date on file for %s. That does not mean nothing is due%s: check the company's notices on nseindia.com."
                     % (sym, ", and it is results season until %s" % nice(season.isoformat()) if season else ""))
    return {"symbol": sym, "from": first.isoformat(), "to": last.isoformat(), "warnings": warn, "notes": notes}


def watched(cfg):
    out = []
    for path, get in (("nse/plan.json", lambda d: [d.get("symbol")]), (nse.portfolio_file(cfg), lambda d: [p["symbol"] for p in d.get("positions", [])]),
                      ("nse/holdings.json", lambda d: [p["symbol"] for p in d.get("holdings", [])])):
        d = nse.read_json(path, path, False)
        out += get(d) if d else []
    return list(dict.fromkeys(s for s in out if s))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Event Warning for NSE (nse-events).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    u, ad, c, m = sub.add_parser("update"), sub.add_parser("add"), sub.add_parser("check"), sub.add_parser("market")
    u.add_argument("--file", help="NSE's board-meetings CSV or XML, or market-lab's announcements answer saved as JSON")
    u.add_argument("--universe", default="nse/universe.txt")
    ad.add_argument("symbol")
    ad.add_argument("date")
    ad.add_argument("--what", default="results")
    ad.add_argument("--time", help="HH:MM, India time")
    c.add_argument("symbols", nargs="*", help="default: your plan, your open trades and your holdings")
    c.add_argument("--days", type=int, default=1, help="trading days you would hold it; 1 = out the same day")
    c.add_argument("--offline", help="saved daily chart, or a folder of them")
    c.add_argument("--no-prices", action="store_true")
    c.add_argument("--json", action="store_true")
    m.add_argument("--days", type=int, default=30, help="calendar days ahead")
    for p in (u, ad, c, m):
        p.add_argument("--events", default="nse/events.json")
        p.add_argument("--config", default="nse/config.json")
        p.add_argument("--now")
    a = ap.parse_args(argv)
    now, cfg = nse.parse_now(a.now), nse.load_config(a.config)
    if a.cmd == "market":
        notes = market_notes(now.date(), now.date() + datetime.timedelta(days=max(1, a.days)), cfg)
        print("\n".join(notes) if notes else "No market-wide event on file in the next %d days." % a.days)
        return 1 if notes else 0
    doc = nse.read_json(a.events, "events", False) or {"events": []}
    if a.cmd in ("update", "add"):
        if a.cmd == "add":
            try:
                day = datetime.date.fromisoformat(a.date)
            except ValueError:
                raise ToolError("the date must look like 2027-01-12")
            if a.time:
                nse.parse_clock(a.time)
            new, n = [event(nse.clean_symbol(a.symbol), day, a.what.strip()[:80], kind_of(a.what) or "other", "you", a.time)], 1
        else:
            src = "market-lab" if a.file and a.file.endswith(".json") else "NSE"
            new, n = read_source(nse.nse_file(FEED, a.file), nse.load_universe(a.universe), src)
            doc["updated_at"] = nse.stamp(now)
        doc["events"] = merge(doc["events"], new, now.date())
        nse.write_json(a.events, doc)
        ahead = [e for e in doc["events"] if e["date"] >= now.date().isoformat()]
        print("Read %d rows, found %d events. On file from today: %d.%s" % (n, len(new), len(ahead), " Next: " + "; ".join(
            "%s %s %s" % (e["symbol"], e["what"], nice(e["date"])) for e in ahead[:5]) if ahead else ""))
        return 0
    if not 1 <= a.days <= 260:
        raise ToolError("--days must be between 1 and 260")
    syms = [nse.clean_symbol(s) for s in a.symbols] or watched(cfg)
    if not syms:
        raise ToolError("nothing to check: name a stock")
    held = holding_days(now.date(), a.days, cfg)
    res = {"checked_at": nse.stamp(now), "market": market_notes(held[0], held[-1], cfg), "stocks": [], "age": None}
    at = nse.parse_stamp(doc.get("updated_at"))
    if at is None or (now - at).days >= 3:
        res["age"] = "The company list was %s: run events.py update." % ("never loaded" if at is None else "last loaded %d days ago" % (now - at).days)
    for s in syms:
        bars, why = None, None
        if not a.no_prices and any(e["symbol"] == s and e["kind"] == "results" and e["date"] <= now.date().isoformat() for e in doc["events"]):
            try:
                bars = daily_bars(nse.get_chart(s, "6mo", "1d", a.offline), now, cfg)
            except ToolError as e:
                why = "Could not check how it moved on its last results: %s." % e
        r = check(s, doc["events"], held, now, cfg, bars)
        r["notes"] += [why] if why else []
        res["stocks"].append(r)
    found = bool(res["market"] or any(r["warnings"] for r in res["stocks"]))
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 1 if found else 0
    print("Holding %s." % ("today only (%s)" % nice(held[0].isoformat()) if a.days == 1 else "%s to %s (%d trading days)"
                           % (nice(held[0].isoformat()), nice(held[-1].isoformat()), a.days)))
    print("\n".join(["  ! " + x for x in res["market"]] + (["  ~ " + res["age"]] if res["age"] else [])) or "  No market-wide event on file.")
    for r in res["stocks"]:
        print("%s: %s" % (r["symbol"], "WARNING" if r["warnings"] else "nothing found"))
        print("\n".join(["  ! " + x for x in r["warnings"]] + ["  ~ " + x for x in r["notes"]]) or "  Nothing on file in this time.")
    return 1 if found else 0


if __name__ == "__main__":
    nse.run(main)
