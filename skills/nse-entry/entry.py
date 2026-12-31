#!/usr/bin/env python3
"""Entry Timer for nse-entry: watches a setup bar by bar and says the moment to get in.
Long side only. It never places an order.

    python3 entry.py check RELIANCE                         # 15-minute opening range, 5-minute bars
    python3 entry.py check RELIANCE --setup level --level 1250 --write
    python3 entry.py check RELIANCE --min-volume-x 1.5
    python3 entry.py watch RELIANCE --until 14:30           # one line per closed bar, stops on the trigger
    python3 entry.py watchlist                              # every hit in nse/watchlist.json

The trigger is the first COMPLETED bar after 9:30 that CLOSES above the level (the opening-range high, or
your --level). A wick above is not a trigger, and a close exactly at the level is not above it.
Volume: Yahoo reports 0 volume for NSE's 9:15 bar, so the volume check averages the range bars that have one.
Exit codes: check and watch 0 = triggered, 1 = anything else. watchlist 0 = at least one triggered.
"""
import argparse
import datetime
import json
import sys
import time

import nse
from nse import ToolError, inr


def evaluate(bars, day, now, cfg, setup="orb", level=None, or_minutes=15, min_volume_x=None, step=5, prev_close=None):
    """Pure: one session's completed bars -> where the setup stands at `now`."""
    n = or_minutes // step
    before = datetime.datetime.combine(day, nse.parse_clock(cfg["no_entries_before"] or "09:15"))
    after = datetime.datetime.combine(day, nse.parse_clock(cfg["no_entries_after"] or "15:10"))
    range_end = nse.slot_time(day, 0) + datetime.timedelta(minutes=or_minutes)
    res = {"setup": setup, "date": day.isoformat(), "now": nse.hm(now), "status": "waiting", "level": level,
           "opening_range": None, "trigger": None, "last": None, "prev_close": prev_close, "reason": ""}
    ok, why = nse.trading_day(day, cfg)
    if not ok:
        return dict(res, status="no-data", reason="the NSE is closed today (%s)" % why)
    if now < nse.slot_time(day, 0):
        return dict(res, reason="the NSE opens at 9:15 AM")
    bars = [b for b in bars if b["end"] <= now + datetime.timedelta(seconds=1)]
    rng = [b for b in bars if b["slot"] < n]
    avg = None
    if rng:
        vols = [b["v"] for b in rng if b["v"] > 0]
        avg = sum(vols) / len(vols) if vols else None
        res["opening_range"] = {"high": max(b["h"] for b in rng), "low": min(b["l"] for b in rng),
                                "minutes": or_minutes, "bars": len(rng), "of": n}
    if setup == "orb":
        if now < range_end:
            return dict(res, reason="the opening range is still forming; it is set at %s" % nse.ampm(range_end))
        if len(rng) < n:
            return dict(res, status="no-data", reason="Yahoo sent %d of the %d opening-range bars" % (len(rng), n))
        level = res["level"] = res["opening_range"]["high"]
    if not bars:
        return dict(res, status="no-data", reason="no completed bars yet")
    thin = None
    for b in bars:
        if (setup == "orb" and b["slot"] < n) or b["end"] < before or b["end"] > after or b["c"] <= level:
            continue
        vx = b["v"] / avg if avg else None
        if min_volume_x and (vx is None or vx < min_volume_x):
            thin = (b, vx)
            continue
        res["trigger"] = {"time": nse.ampm(b["end"]), "bar_start": nse.hm(b["at"]), "bar_index": b["slot"],
                          "price": b["c"], "pct_over": round((b["c"] / level - 1) * 100, 2),
                          "volume_x": round(vx, 2) if vx is not None else None,
                          "minutes_ago": int((now - b["end"]).total_seconds() // 60)}
        break
    last = bars[-1]
    gap = level - last["c"]
    res["last"] = {"close": last["c"], "bar_start": nse.hm(last["at"]), "to_level": round(gap, 2)}
    if res["trigger"]:
        return dict(res, status="triggered", reason="the %s bar closed above the level" % res["trigger"]["bar_start"])
    if now >= after:
        return dict(res, status="expired", reason="no close above %s by %s, your last entry time" % (inr(level, True), nse.hm(after)))
    if thin and last is thin[0]:
        return dict(res, reason="the %s bar closed above on thin volume (%s the range's average)"
                    % (nse.hm(last["at"]), "%.2fx" % thin[1] if thin[1] is not None else "unknown"))
    return dict(res, reason="last close %s (%s bar), %s %s %s (%.2f%%)" % (
        inr(last["c"], True), nse.hm(last["at"]), inr(abs(gap), True), "under" if gap >= 0 else "over",
        inr(level, True), 100 * (last["c"] / level - 1)))


def load(a, sym, now, cfg):
    step = 1 if a.interval == "1m" else 5
    if a.or_minutes < step or a.or_minutes % step or a.or_minutes > 120:
        raise ToolError("--or-minutes must be a multiple of the bar size, up to 120")
    if a.setup == "level" and not (a.level and a.level > 0):
        raise ToolError("--setup level needs --level PRICE")
    if a.setup == "orb" and a.level:
        raise ToolError("--level goes with --setup level; an opening-range breakout uses the range high")
    s = nse.get_chart(sym, nse.range_for(now.date(), nse.parse_now().date(), a.interval), a.interval, a.offline)
    bars = nse.day_bars(s, now.date(), now, step)
    res = evaluate(bars, now.date(), now, cfg, a.setup, a.level, a.or_minutes, a.min_volume_x, step,
                   s["meta"].get("chartPreviousClose"))
    return dict(res, symbol=sym, interval=a.interval), bars


def entry_doc(res, now):
    t = res["trigger"] or {}
    o = res["opening_range"]
    return {"created_by": "nse-entry", "symbol": res["symbol"], "setup": res["setup"], "side": "buy", "date": res["date"],
            "status": res["status"], "time": t.get("time"), "bar_index": t.get("bar_index"), "price": t.get("price"),
            "level": res["level"], "interval": res["interval"],
            "opening_range": {k: o[k] for k in ("high", "low", "minutes")} if o else None,
            "checked_at": nse.stamp(now), "reason": res["reason"]}


def describe(res):
    o, t = res["opening_range"], res["trigger"]
    out = ["%s  %s %s IST  %s on %s bars (Yahoo, free, can lag)" % (
        res["symbol"], res["date"], res["now"], "opening-range breakout" if res["setup"] == "orb" else "close above a level",
        "5-minute" if res["interval"] == "5m" else "1-minute")]
    if o:
        out.append("Opening range: high %s, low %s (%d of %d bars)." % (inr(o["high"], True), inr(o["low"], True), o["bars"], o["of"]))
    if t:
        out.append("TRIGGERED %s at %s: the %s bar closed above %s (+%.2f%%%s)." % (
            t["time"], inr(t["price"], True), t["bar_start"], inr(res["level"], True), t["pct_over"],
            ", %.2fx volume" % t["volume_x"] if t["volume_x"] is not None else ""))
        if t["minutes_ago"] > (5 if res["interval"] == "5m" else 1):
            out.append("That was %d minutes ago; the last close is %s. A late entry is a different trade."
                       % (t["minutes_ago"], inr(res["last"]["close"], True)))
        out.append("Nothing was placed. Next: set the stop and target BEFORE you buy: /nse-exit.")
    else:
        out.append("%s  %s." % (res["status"].upper(), res["reason"]))
    return out


def cmd_check(a, cfg):
    now = nse.parse_now(a.now)
    res, _ = load(a, nse.clean_symbol(a.symbol), now, cfg)
    if a.write:
        nse.write_json(a.write, entry_doc(res, now))
    print(json.dumps(res, indent=2) if a.json else "\n".join(describe(res)))
    if a.write and not a.json:
        print("Wrote %s." % a.write)
    return 0 if res["status"] == "triggered" else 1


def cmd_watch(a, cfg):
    """With --now or --offline it replays the day bar by bar without waiting."""
    sym = nse.clean_symbol(a.symbol)
    sim = bool(a.now or a.offline)
    now = nse.parse_now(a.now)
    until = datetime.datetime.combine(now.date(), nse.parse_clock(a.until or cfg["no_entries_after"], "--until"))
    ok, why = nse.trading_day(now.date(), cfg)
    if not ok:
        raise ToolError("the NSE is closed today (%s)" % why)
    seen, errors = -1, 0
    now = max(now, nse.slot_time(now.date(), 1)) if sim else now
    while True:
        try:
            res, bars = load(a, sym, now, cfg)
            errors = 0
        except ToolError as e:
            errors += 1
            print("%s  could not read bars: %s" % (nse.hm(now), e), flush=True)
            if sim or errors >= 5:
                return 1
            res, bars = None, []
        for b in bars:
            if b["slot"] > seen:
                seen = b["slot"]
                lvl = res["level"]
                print("%s bar closed %s%s" % (nse.hm(b["at"]), inr(b["c"], True), "" if lvl is None else
                      "  %s %s" % ("above" if b["c"] > lvl else "%s under" % inr(lvl - b["c"], True), inr(lvl, True))), flush=True)
        if res and res["status"] == "triggered":
            print("\n".join(describe(res)[1:]))
            nse.write_json(a.write or "nse/entry.json", entry_doc(res, now))
            print("Wrote %s." % (a.write or "nse/entry.json"))
            return 0
        if (res and res["status"] == "expired") or now >= until:
            print("Stopped at %s without a trigger. %s." % (nse.hm(now), res["reason"] if res else ""))
            return 1
        if sim:
            now += datetime.timedelta(minutes=1 if a.interval == "1m" else 5)
        else:
            time.sleep(max(10, a.every))
            now = nse.parse_now()


def cmd_watchlist(a, cfg):
    now = nse.parse_now(a.now)
    hits = nse.read_json(a.file, "watchlist (run scan.py first)").get("hits", [])[:a.limit]
    any_hit = False
    for h in hits:
        try:
            res, _ = load(a, nse.clean_symbol(h["symbol"]), now, cfg)
            any_hit = any_hit or res["status"] == "triggered"
            t = res["trigger"]
            print("%-12s %-10s %s" % (h["symbol"], res["status"], "%s at %s" % (t["time"], inr(t["price"], True)) if t else res["reason"]))
        except ToolError as e:
            print("%-12s %-10s %s" % (h["symbol"], "error", e))
        if not a.offline:
            time.sleep(nse.PAUSE)
    return 0 if any_hit else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Entry Timer for NSE (nse-entry). Never places an order.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("check", "watch", "watchlist"):
        p = sub.add_parser(name)
        if name != "watchlist":
            p.add_argument("symbol")
            p.add_argument("--write", nargs="?", const="nse/entry.json")
        else:
            p.add_argument("--file", default="nse/watchlist.json")
            p.add_argument("--limit", type=int, default=25)
        if name == "watch":
            p.add_argument("--until")
            p.add_argument("--every", type=int, default=30)
        p.add_argument("--setup", choices=("orb", "level"), default="orb")
        p.add_argument("--level", type=float)
        p.add_argument("--interval", choices=("5m", "1m"), default="5m")
        p.add_argument("--or-minutes", type=int, default=15)
        p.add_argument("--min-volume-x", type=float)
        p.add_argument("--offline", help="a saved chart JSON, or a folder of <SYMBOL>.json")
        p.add_argument("--now")
        p.add_argument("--config", default="nse/config.json")
        p.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    return {"check": cmd_check, "watch": cmd_watch, "watchlist": cmd_watchlist}[a.cmd](a, nse.load_config(a.config))


if __name__ == "__main__":
    nse.run(main)
