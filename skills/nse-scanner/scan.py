#!/usr/bin/env python3
"""Chart Scanner for nse-scanner: finds NSE charts that match a rule. It never says what to buy.

    python3 scan.py universe                 # Nifty 500, intraday-friendly stocks -> nse/universe.txt
    python3 scan.py universe --all           # every EQ-series stock on NSE
    python3 scan.py daily                    # before the open: breakouts, flags, oversold -> nse/watchlist.json
    python3 scan.py orb                      # after 9:35 AM: opening-range breakouts so far
    python3 scan.py orb --at 10:15 --symbols RELIANCE,TCS
    python3 scan.py doctor                   # which data sources answer from this computer

universe keeps EQ-series stocks and drops the ones that are bad for intraday: trade-to-trade series,
2% and 5% price bands, and anything NSE flags in its remarks (GSM, ASM, ESM).
Exit code 0 when something was found, 1 when nothing was or the scan could not run.
"""
import argparse
import datetime
import json
import os
import sys
import time
import urllib.parse

import nse
from nse import ToolError, inr

ARCHIVE = "https://nsearchives.nseindia.com/content/"
NIFTY500 = ARCHIVE + "indices/ind_nifty500list.csv"
SEC_LIST = ARCHIVE + "equities/sec_list.csv"
EQUITY_L = ARCHIVE + "equities/EQUITY_L.csv"
BATCH = 20
MIN_DAILY = 30


def build_universe(sec_text, index_text=None):
    """sec_list.csv + the Nifty 500 list -> ({SYM: (name, band, isin)}, counts of what was dropped)."""
    sec = nse.csv_rows(sec_text, ("Symbol", "Series", "Security Name", "Band", "Remarks"))
    index = None
    if index_text is not None:
        index = {r["Symbol"]: r for r in nse.csv_rows(index_text, ("Symbol", "Company Name", "ISIN Code"))}
    kept, drop = {}, {}
    for r in sec:
        sym = r["Symbol"]
        if index is not None and sym not in index:
            continue
        band = nse.num(r["Band"])
        why = None
        if r["Series"] != "EQ":
            why = "trade-to-trade or other series (%s)" % r["Series"]
        elif band is not None and band <= 5:
            why = "price band of 5% or less"
        elif r["Remarks"].strip('" ') not in ("", "-"):
            why = "NSE surveillance remark"
        if why:
            drop[why] = drop.get(why, 0) + 1
            continue
        info = (index or {}).get(sym, {})
        kept[sym] = (info.get("Company Name") or r["Security Name"], "" if band is None else "%g" % band,
                     info.get("ISIN Code", ""))
    for sym in set(index or ()) - {r["Symbol"] for r in sec}:
        drop["not in NSE's security list"] = drop.get("not in NSE's security list", 0) + 1
    return kept, drop


# ---------------------------------------------------------------- rules (closes only)

def rsi(c, n=14):
    """Wilder's RSI."""
    if len(c) < n + 1:
        return None
    up = [max(0.0, b - a) for a, b in zip(c, c[1:])]
    dn = [max(0.0, a - b) for a, b in zip(c, c[1:])]
    au, ad = sum(up[:n]) / n, sum(dn[:n]) / n
    for u, d in zip(up[n:], dn[n:]):
        au, ad = (au * (n - 1) + u) / n, (ad * (n - 1) + d) / n
    return 100 - 100 / (1 + au / ad) if ad else 100.0


def find_setups(c):
    last, tags = c[-1], []
    hi20, ma, ma_prev = max(c[-21:-1]), sum(c[-20:]) / 20.0, sum(c[-21:-1]) / 20.0
    r, r_prev = rsi(c), rsi(c[:-1])
    if last > hi20:
        tags.append("breakout_20d")
    if c[-6] / c[-16] - 1 > 0.10 and (max(c[-5:]) - min(c[-5:])) / last < 0.05:
        tags.append("bull_flag")
    if c[-2] < ma_prev and last > ma:
        tags.append("reclaim_ma20")
    if r is not None and r < 30:
        tags.append("oversold")
    if r_prev is not None and r_prev < 30 and last > c[-2]:
        tags.append("oversold_bounce")
    return tags, {"rsi": round(r, 1) if r is not None else None, "high_20d": round(hi20, 2), "ma20": round(ma, 2)}


def daily_closes(s, now, cfg=None):
    """Complete daily closes only: today's bar waits for the closing auction to finish."""
    out = {}
    for t, c in zip(s["t"], s["c"]):
        if c is None:
            continue
        d = nse.ist_of(t).date()
        if d > now.date() or (d == now.date() and nse.trading_day(d, cfg)[0] and now.time() < nse.DAILY_DONE):
            continue
        out[d] = float(c)
    return sorted(out.items())


def scan_daily(data, now, min_price, min_value, cfg=None):
    hits, n = [], {"fetched": len(data), "illiquid": 0, "short_history": 0, "scanned": 0}
    for sym, s in data.items():
        days = daily_closes(s, now, cfg)
        vol = nse.num(s["meta"].get("regularMarketVolume")) or 0
        price = nse.num(s["meta"].get("regularMarketPrice")) or (days[-1][1] if days else 0)
        if price < min_price or price * vol < min_value:
            n["illiquid"] += 1
            continue
        if len(days) < MIN_DAILY:
            n["short_history"] += 1
            continue
        n["scanned"] += 1
        tags, info = find_setups([c for _, c in days])
        if tags:
            hits.append(dict({"symbol": sym, "setups": tags, "price": round(days[-1][1], 2),
                              "date": days[-1][0].isoformat(), "traded_value_cr": round(price * vol / 1e7, 1)}, **info))
    hits.sort(key=lambda h: -h["traded_value_cr"])
    return hits, n


def usable(bars, day, cutoff):
    """Every bar from 9:15 to the cutoff is there: a gap means a halt or a thin stock."""
    want = int((min(cutoff, datetime.datetime.combine(day, nse.CLOSE)) - nse.slot_time(day, 0)).total_seconds() // 300)
    return len(bars) == want and all(b["slot"] == i for i, b in enumerate(bars))


def orb_hit(bars, n):
    """The first completed bar after the opening range that CLOSES above the range high."""
    hi, lo = max(b["h"] for b in bars[:n]), min(b["l"] for b in bars[:n])
    for b in bars[n:]:
        if b["c"] > hi:
            return {"price": b["c"], "at": nse.ampm(b["end"]), "bar_start": nse.hm(b["at"]), "bar_index": b["slot"],
                    "or_high": hi, "or_low": lo, "pct_over": round((b["c"] / hi - 1) * 100, 2)}
    return None


def scan_orb(stage1, day, cutoff, n, confirm, min_price, min_value, max_confirm):
    """Stage 1 on closes from the batch feed, stage 2 on real highs and lows, most traded first."""
    c = {"fetched": len(stage1), "unusable": 0, "illiquid": 0, "scanned": 0, "candidates": 0, "confirmed": 0,
         "not_checked": 0}
    cands, hits, failed = [], [], {}
    for sym, s in stage1.items():
        bars = nse.day_bars(s, day, cutoff)
        if len(bars) <= n or not usable(bars, day, cutoff):
            c["unusable"] += 1
            continue
        value = bars[-1]["c"] * (nse.num(s["meta"].get("regularMarketVolume")) or sum(b["v"] for b in bars))
        if bars[-1]["c"] < min_price or value < min_value:
            c["illiquid"] += 1
            continue
        c["scanned"] += 1
        top = max(b["c"] for b in bars[:n])        # the range high is never below this
        if any(b["c"] >= top for b in bars[n:]):
            cands.append((value, sym))
    cands.sort(reverse=True)
    c["candidates"] = len(cands)
    if max_confirm and len(cands) > max_confirm:
        c["not_checked"] = len(cands) - max_confirm
        cands = cands[:max_confirm]
    for value, sym in cands:
        try:
            bars = nse.day_bars(confirm(sym), day, cutoff)
        except ToolError as e:
            failed[sym] = str(e)
            continue
        if not usable(bars, day, cutoff):
            failed[sym] = "a bar is missing"
            continue
        c["confirmed"] += 1
        h = orb_hit(bars, n)
        if h:
            hits.append(dict({"symbol": sym, "setups": ["orb"], "traded_value_cr": round(value / 1e7, 1)}, **h))
    hits.sort(key=lambda h: (h["bar_index"], -h["traded_value_cr"]))
    return hits, c, failed


# ---------------------------------------------------------------- fetching

def parse_spark(text):
    try:
        sp = json.loads(text)["spark"]
        rows = sp.get("result") or []
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ToolError("Yahoo's batch answer is not the shape this tool knows")
    out = {}
    for item in rows:
        if item.get("response"):
            sym = str(item.get("symbol") or "").upper()
            out[sym[:-3] if sym.endswith(".NS") else sym] = nse.series(item["response"][0])
    return out


def fetch_batch(symbols, rng, interval):
    data, errors, last = {}, 0, None
    for i in range(0, len(symbols), BATCH):
        part = symbols[i:i + BATCH]
        q = ",".join(urllib.parse.quote(nse.ysym(s)) for s in part)
        try:
            data.update(parse_spark(nse.yahoo("/v7/finance/spark?symbols=%s&range=%s&interval=%s" % (q, rng, interval))))
        except ToolError as e:
            errors, last = errors + 1, e
            if errors >= 3 and not data:
                raise
            print("  batch %d skipped: %s" % (i // BATCH + 1, e), file=sys.stderr)
        time.sleep(nse.PAUSE)
    if not data:
        raise last or ToolError("Yahoo sent no data for these symbols")
    return data


def offline_data(folder, symbols):
    if not os.path.isdir(folder):
        raise ToolError("--offline wants a folder of <SYMBOL>.json charts")
    names = symbols or sorted(f[:-5] for f in os.listdir(folder) if f.endswith(".json"))
    out = {}
    for s in names:
        try:
            out[s] = nse.get_chart(s, offline=folder)
        except ToolError as e:
            print("  %s skipped: %s" % (s, e), file=sys.stderr)
    return out


def pick_symbols(a):
    if a.symbols:
        return [nse.clean_symbol(s) for s in a.symbols.split(",") if s.strip()]
    if a.watchlist:
        return [nse.clean_symbol(h["symbol"]) for h in nse.read_json(a.watchlist, "watchlist").get("hits", [])]
    if a.offline:
        return []
    u = sorted(nse.load_universe(a.universe))
    if not u:
        raise ToolError("no %s yet: run scan.py universe first, or pass --symbols" % a.universe)
    return u[:a.limit] if a.limit else u


# ---------------------------------------------------------------- commands

def cmd_universe(a):
    sec = nse.nse_file(SEC_LIST, a.file)
    index = None if a.all else nse.nse_file(NIFTY500, a.index_file)
    kept, drop = build_universe(sec, index)
    if not kept:
        raise ToolError("no stocks left after the filters")
    lines = ["# SYMBOL|Name|Band %|ISIN   (blank band = No Band: an F&O stock)"]
    lines += ["%s|%s|%s|%s" % ((s,) + kept[s]) for s in sorted(kept)]
    nse.write_text(a.out, "\n".join(lines) + "\n")
    print("Kept %d stocks (%s) in %s." % (len(kept), "all of NSE" if a.all else "Nifty 500", a.out))
    for why in sorted(drop, key=lambda k: -drop[k]):
        print("  dropped %4d  %s" % (drop[why], why))
    return 0


def cmd_daily(a):
    cfg, now = nse.load_config(a.config), nse.parse_now(a.now)
    syms = pick_symbols(a)
    data = offline_data(a.offline, syms) if a.offline else fetch_batch(syms, "3mo", "1d")
    hits, n = scan_daily(data, now, a.min_price, a.min_value_cr * 1e7, cfg)
    save(a, "daily", now, len(syms) or len(data), n, hits)
    if a.json:
        print(json.dumps({"counts": n, "hits": hits}, indent=2))
        return 0 if hits else 1
    print("Daily scan, %s IST. Fetched %d of %d charts; %d under %s price or ₹%g cr traded; %d scanned."
          % (now.strftime("%a %Y-%m-%d %H:%M"), n["fetched"], len(syms) or len(data), n["illiquid"],
             inr(a.min_price), a.min_value_cr, n["scanned"]))
    if nse.OPEN <= now.time() < nse.DAILY_DONE and nse.trading_day(now.date(), cfg)[0]:
        print("Note: the session is on, so traded value is today's so far and today's bar is left out.")
    print("%d matched a rule:" % len(hits))
    for h in hits[:a.show]:
        print("  %-12s %10s  %-32s RSI %-5s ₹%s cr traded" % (h["symbol"], inr(h["price"], True), ", ".join(h["setups"]),
                                                            h["rsi"], h["traded_value_cr"]))
    tail(a, hits)
    return 0 if hits else 1


def cmd_orb(a):
    cfg, now = nse.load_config(a.config), nse.parse_now(a.now)
    if a.or_minutes % 5 or not 5 <= a.or_minutes <= 120:
        raise ToolError("--or-minutes wants a multiple of 5 from 5 to 120")
    day = now.date()
    ok, why = nse.trading_day(day, cfg)
    if not ok:
        raise ToolError("the market is closed on %s (%s)" % (day, why))
    cutoff = datetime.datetime.combine(day, nse.parse_clock(a.at, "--at")) if a.at else now.replace(second=0)
    if cutoff > now + datetime.timedelta(minutes=1):
        raise ToolError("--at %s is later than now (%s IST)" % (a.at, nse.hm(now)))
    first = nse.slot_time(day, a.or_minutes // 5 + 1)
    if cutoff < first:
        raise ToolError("it is %s IST: the first bar after the %d-minute range closes at %s"
                        % (nse.ampm(cutoff), a.or_minutes, nse.ampm(first)))
    last = nse.parse_clock(cfg["no_entries_after"], "no_entries_after")
    if cutoff.time() > last:
        raise ToolError("it is %s IST, after your last entry time %s. Replay today with --at 10:15"
                        % (nse.ampm(cutoff), nse.hm(last)))
    syms = pick_symbols(a)
    stage1 = offline_data(a.offline, syms) if a.offline else fetch_batch(syms, "1d", "5m")

    def confirm(sym):
        if a.offline:
            return stage1[sym]
        time.sleep(nse.PAUSE)
        return nse.get_chart(sym)
    hits, n, failed = scan_orb(stage1, day, cutoff, a.or_minutes // 5, confirm, a.min_price, a.min_value_cr * 1e7,
                               a.max_confirm)
    save(a, "orb", now, len(syms) or len(stage1), n, hits)
    if a.json:
        print(json.dumps({"counts": n, "hits": hits, "failed": failed}, indent=2))
        return 0 if hits else 1
    print("Opening-range scan, %s, bars to %s IST. %d charts fetched, %d usable and liquid, %d candidates, "
          "%d confirmed on real highs and lows." % (day.strftime("%a %Y-%m-%d"), nse.ampm(cutoff), n["fetched"], n["scanned"],
                                                  n["candidates"], n["confirmed"]))
    if n["not_checked"]:
        print("PARTIAL: %d more candidates were not checked (--max-confirm %d)." % (n["not_checked"], a.max_confirm))
    print("%d closed above their %d-minute range:" % (len(hits), a.or_minutes))
    for h in hits[:a.show]:
        print("  %8s  %-12s %10s  range %s to %s  +%.2f%%  ₹%s cr" % (
            h["at"], h["symbol"], inr(h["price"], True), nse.p2(h["or_low"]), nse.p2(h["or_high"]), h["pct_over"],
            h["traded_value_cr"]))
    tail(a, hits)
    if hits:
        print(nse.ORB_RESULT)
    return 0 if hits else 1


def tail(a, hits):
    if len(hits) > a.show:
        print("  ... and %d more" % (len(hits) - a.show))
    if hits and not a.no_write:
        print("Saved to %s." % a.out)
    print("A match is a chart that fits a rule, not a buy call. Next: /nse-news and /nse-entry on the one you pick.")


def save(a, mode, now, asked, counts, hits):
    if hits and not a.no_write:
        nse.write_json(a.out, {"created_by": "nse-scanner", "mode": mode, "as_of": nse.stamp(now), "asked": asked,
                               "counts": counts, "hits": hits})


def cmd_doctor(a):
    """Try every data source the pack uses, once, and say what answered."""
    tests = [("Yahoo 5-minute chart", lambda: "%d bars" % len(nse.get_chart("RELIANCE", "5d")["t"])),
             ("Yahoo batch prices", lambda: "%d symbols" % len(fetch_batch(["RELIANCE", "TCS", "M&M"], "5d", "1d"))),
             ("Yahoo quarterly results", lambda: "ok" if "timeseries" in nse.yahoo(
                 "/ws/fundamentals-timeseries/v1/finance/timeseries/TCS.NS?type=quarterlyNetIncome"
                 "&period1=1640995200&period2=1900000000") else "unexpected")]
    for name, url in (("NSE security list", SEC_LIST), ("NSE Nifty 500 list", NIFTY500),
                      ("NSE announcements", ARCHIVE + "RSS/Online_announcements.xml"),
                      ("NSE insider filings", ARCHIVE + "RSS/Insider_Trading.xml"),
                      ("NSE bulk deals", ARCHIVE + "equities/bulk.csv")):
        tests.append((name, lambda u=url: "%d KB" % (len(nse.fetch(u)) // 1024)))
    bad = 0
    for name, fn in tests:
        try:
            print("  OK    %-26s %s" % (name, fn()))
        except ToolError as e:
            bad += 1
            print("  FAIL  %-26s %s" % (name, e))
    print("%d of %d sources answered." % (len(tests) - bad, len(tests)))
    if bad:
        print("If your AI app blocks internet access for commands, allow these sites in its settings. For NSE files you can also "
              "download them in a browser and pass --file.")
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Chart Scanner for NSE (nse-scanner).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    u = sub.add_parser("universe", help="build the list of intraday-friendly stocks")
    u.add_argument("--all", action="store_true", help="every EQ stock, not only the Nifty 500")
    u.add_argument("--file", help="a downloaded sec_list.csv")
    u.add_argument("--index-file", help="a downloaded ind_nifty500list.csv")
    u.add_argument("--out", default="nse/universe.txt")
    for name in ("daily", "orb"):
        p = sub.add_parser(name)
        p.add_argument("--symbols", help="RELIANCE,TCS,...")
        p.add_argument("--watchlist", nargs="?", const="nse/watchlist.json")
        p.add_argument("--universe", default="nse/universe.txt")
        p.add_argument("--limit", type=int)
        p.add_argument("--min-price", type=float, default=50)
        p.add_argument("--min-value-cr", type=float, default=10 if name == "daily" else 2,
                       help="least traded value, in crore rupees")
        p.add_argument("--offline", metavar="FOLDER")
        p.add_argument("--now")
        p.add_argument("--config", default="nse/config.json")
        p.add_argument("--out", default="nse/watchlist.json")
        p.add_argument("--no-write", action="store_true")
        p.add_argument("--show", type=int, default=25)
        p.add_argument("--json", action="store_true")
        if name == "orb":
            p.add_argument("--at", help="cut the clock at this IST time")
            p.add_argument("--or-minutes", type=int, default=15)
            p.add_argument("--max-confirm", type=int, default=100)
    sub.add_parser("doctor", help="check which data sources answer")
    a = ap.parse_args(argv)
    return {"universe": cmd_universe, "daily": cmd_daily, "orb": cmd_orb, "doctor": cmd_doctor}[a.cmd](a)


if __name__ == "__main__":
    nse.run(main)
