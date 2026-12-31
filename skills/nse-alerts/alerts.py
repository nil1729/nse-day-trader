#!/usr/bin/env python3
"""Price Alerts for nse-alerts: rings when a price, a stop, a target or a time hits. Never an order.

    python3 alerts.py clock                          # NSE open or closed, and the next open
    python3 alerts.py quote RELIANCE --write         # -> nse/prices.json
    python3 alerts.py quote --mine --write           # portfolio, plan and watchlist symbols
    python3 alerts.py add --from-plan                # stop, target and flat-by from nse/plan.json
    python3 alerts.py add --symbol RELIANCE --above 1250   (or --below 1200, --pct 3)
    python3 alerts.py add --at 15:05 --label "flat by close"
    python3 alerts.py add --opening-bell
    python3 alerts.py check                          # exit 0 = something rang; each rule rings once
    python3 alerts.py list | reset ID | remove ID
"""
import argparse
import datetime
import json
import time

import nse
from nse import ToolError, inr


def market_status(now, cfg=None):
    ok, why = nse.trading_day(now.date(), cfg)
    t = now.time()
    if not ok:
        state, text = "closed", why
    elif t < datetime.time(9, 0):
        state, text = "closed", "before the pre-open"
    elif t < nse.OPEN:
        state, text = "pre-open", "pre-open auction, trading starts 9:15 AM"
    elif t < nse.CLOSE:
        state, text = "open", "regular trading to 3:30 PM; plan to be out of intraday trades by 3:05 PM"
    elif t < nse.MARKET_CLOSE:
        state, text = "closing", "trading runs to 3:30 PM, but brokers are squaring off intraday positions"
    else:
        state, text = "closed", "after the close"
    today_next = ok and t < nse.OPEN
    return {"state": state, "text": text, "trading_day": ok,
            "next_open": "%s 09:15" % now.date().isoformat() if today_next else nse.next_open(now.date(), cfg)}


def quote(sym, offline=None):
    s = nse.get_chart(sym, "1d", "5m", offline)
    m = s["meta"]
    p = nse.num(m.get("regularMarketPrice"))
    if p is None:
        raise ToolError("Yahoo sent no price for %s" % sym)
    prev = nse.num(m.get("previousClose") or m.get("chartPreviousClose"))
    return {"price": p, "prev_close": prev, "pct": round(100 * (p / prev - 1), 2) if prev else None,
            "time": nse.stamp(nse.ist_of(m["regularMarketTime"])) if m.get("regularMarketTime") else None}


def quotes(symbols, offline=None):
    out, errors = {}, {}
    for i, s in enumerate(symbols):
        if i and not offline:
            time.sleep(nse.PAUSE)
        try:
            out[s] = quote(s, offline)
        except ToolError as e:
            errors[s] = str(e)
    return out, errors


def save_prices(path, qs, now):
    doc = nse.read_json(path, "prices", False) or {"prices": {}, "detail": {}}
    doc["as_of"] = nse.stamp(now)
    for s, q in qs.items():
        doc.setdefault("prices", {})[s] = q["price"]
        doc.setdefault("detail", {})[s] = {"time": q["time"], "prev_close": q["prev_close"]}
    nse.write_json(path, doc)


def evaluate(rules, qs, now, cfg=None):
    """Pure: which rules ring now. Rules that rang already, or belong to another day, stay quiet."""
    today, st, rang = now.date().isoformat(), market_status(now, cfg), []
    for r in rules:
        if (r.get("date") and r["date"] != today) or r.get("rang") == today or (r.get("rang") and not r.get("daily")):
            continue
        k, q = r["type"], qs.get(r.get("symbol"))
        msg = None
        if k == "time":
            if st["trading_day"] and now.time() >= nse.parse_clock(r["at"]):
                msg = "%s: it is %s IST (set for %s)." % (r.get("label") or "Time", nse.hm(now), r["at"])
                if r.get("symbol"):
                    msg += " If %s is still open, close it: /nse-broker flatten." % r["symbol"]
        elif k == "opening_bell":
            if st["state"] == "open":
                msg = "The NSE is open."
        elif q and str(q.get("time") or "")[:10] == today:
            p = q["price"]
            if k in ("above", "target") and p >= r["price"]:
                msg = "%s %s is at or above your %s %s." % (r["symbol"], inr(p, True), "target" if k == "target" else "level", inr(r["price"], True))
            elif k in ("below", "stop") and p <= r["price"]:
                msg = "%s %s is at or below your %s %s." % (r["symbol"], inr(p, True), "stop" if k == "stop" else "level", inr(r["price"], True))
            elif k == "pct" and q["pct"] is not None and abs(q["pct"]) >= r["pct"]:
                msg = "%s moved %+.2f%% from yesterday's close, to %s." % (r["symbol"], q["pct"], inr(p, True))
        if msg:
            rang.append((r, msg))
    return rang


def rules_from_plan(p):
    base = p["symbol"].lower()
    return [{"id": base + "-stop", "type": "stop", "symbol": p["symbol"], "price": p["stop"], "date": p["date"]},
            {"id": base + "-target", "type": "target", "symbol": p["symbol"], "price": p["target"], "date": p["date"]},
            {"id": base + "-flat", "type": "time", "symbol": p["symbol"], "at": p["flat_by"], "label": "Flat by close", "date": p["date"]}]


def mine(cfg):
    syms = [p["symbol"] for p in (nse.read_json(nse.portfolio_file(cfg), "portfolio", False) or {}).get("positions", [])]
    plan = nse.read_json("nse/plan.json", "plan", False)
    syms += [plan["symbol"]] if plan else []
    syms += [h["symbol"] for h in (nse.read_json("nse/watchlist.json", "watchlist", False) or {}).get("hits", [])[:20]]
    return list(dict.fromkeys(syms))


def cmd_add(a, cfg, now, rules):
    new = []
    if a.from_plan:
        new = rules_from_plan(nse.read_json(a.plan, "plan (run /nse-exit first)"))
    elif a.opening_bell:
        new = [{"id": "opening-bell", "type": "opening_bell", "daily": True}]
    elif a.at:
        at = nse.hm(nse.parse_clock(a.at, "--at"))
        new = [{"id": "at-" + at.replace(":", ""), "type": "time", "at": at, "label": a.label, "daily": a.daily,
                "date": None if a.daily else now.date().isoformat()}]
    elif a.symbol:
        s = nse.clean_symbol(a.symbol)
        for k in ("above", "below", "stop", "target"):
            v = getattr(a, k)
            if v:
                new.append({"id": "%s-%s-%g" % (s.lower(), k, v), "type": k, "symbol": s, "price": v})
        if a.pct:
            new.append({"id": "%s-pct" % s.lower(), "type": "pct", "symbol": s, "pct": a.pct, "daily": True})
    if not new:
        raise ToolError("say what to watch: --from-plan, --opening-bell, --at HH:MM, or --symbol with --above, --below, --stop, --target or --pct")
    ids = {r["id"] for r in new}
    rules = [r for r in rules if r["id"] not in ids] + new
    nse.write_json(a.file, {"rules": rules})
    for r in new:
        print("Watching %s: %s" % (r["id"], describe(r)))
    return 0


def describe(r):
    k = r["type"]
    if k == "time":
        what = "%s IST%s" % (r["at"], " (%s)" % r["label"] if r.get("label") else "")
    elif k == "opening_bell":
        what = "the opening bell"
    elif k == "pct":
        what = "%s moves %g%% from yesterday's close" % (r["symbol"], r["pct"])
    else:
        what = "%s %s %s" % (r["symbol"], {"above": "at or above", "target": "target", "below": "at or below", "stop": "stop"}[k], inr(r["price"], True))
    return what + (", %s only" % r["date"] if r.get("date") else "") + (", rang %s" % r["rang"] if r.get("rang") else "")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Price Alerts for NSE (nse-alerts). Never places an order.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    ps = {n: sub.add_parser(n) for n in ("clock", "quote", "add", "check", "list", "reset", "remove")}
    for p in ps.values():
        p.add_argument("--now")
        p.add_argument("--offline")
        p.add_argument("--file", default="nse/alerts.json")
        p.add_argument("--config", default="nse/config.json")
        p.add_argument("--prices", default="nse/prices.json")
    ps["quote"].add_argument("symbols", nargs="*")
    ps["quote"].add_argument("--mine", action="store_true")
    ps["quote"].add_argument("--write", action="store_true")
    for n in ("reset", "remove"):
        ps[n].add_argument("id")
    p = ps["add"]
    p.add_argument("--from-plan", action="store_true")
    p.add_argument("--plan", default="nse/plan.json")
    p.add_argument("--opening-bell", action="store_true")
    p.add_argument("--daily", action="store_true")
    for f in ("symbol", "at", "label"):
        p.add_argument("--" + f)
    for f in ("above", "below", "stop", "target", "pct"):
        p.add_argument("--" + f, type=float)
    a = ap.parse_args(argv)
    cfg, now = nse.load_config(a.config), nse.parse_now(a.now)
    rules = (nse.read_json(a.file, "alerts", False) or {}).get("rules", [])
    if a.cmd == "clock":
        st = market_status(now, cfg)
        print("%s IST: NSE %s (%s)." % (now.strftime("%a %Y-%m-%d %H:%M"), st["state"].upper(), st["text"]))
        if st["state"] != "open":
            print("Next open: %s IST." % st["next_open"])
        if nse.calendar_note(now.date()):
            print("Note: %s." % nse.calendar_note(now.date()))
        return 0 if st["state"] == "open" else 1
    if a.cmd == "quote":
        syms = [nse.clean_symbol(s) for s in a.symbols] or (mine(cfg) if a.mine else [])
        if not syms:
            raise ToolError("name a symbol, or use --mine")
        qs, errors = quotes(syms, a.offline)
        for s, q in qs.items():
            print("%-12s %12s  %s  at %s IST" % (s, inr(q["price"], True), "%+.2f%%" % q["pct"] if q["pct"] is not None else "", (q["time"] or "")[:16].replace("T", " ")))
        for s, e in errors.items():
            print("%-12s %s" % (s, e))
        if a.write and qs:
            save_prices(a.prices, qs, now)
            print("Saved to %s." % a.prices)
        print("Free Yahoo quotes: unofficial, can lag. Your broker's price is the one that fills.")
        return 0 if qs else 1
    if a.cmd == "add":
        return cmd_add(a, cfg, now, rules)
    if a.cmd == "check":
        if not rules:
            raise ToolError("no alerts yet: alerts.py add --from-plan")
        today = now.date().isoformat()
        syms = list(dict.fromkeys(r["symbol"] for r in rules if r.get("symbol") and r["type"] != "time"
                                  and (r.get("date") or today) == today and (not r.get("rang") or (r.get("daily") and r["rang"] != today))))
        qs, errors = quotes(syms, a.offline) if nse.trading_day(now.date(), cfg)[0] else ({}, {})
        if qs:
            save_prices(a.prices, qs, now)
        rang = evaluate(rules, qs, now, cfg)
        for r, msg in rang:
            r["rang"] = today
            print("ALERT  " + msg)
        for s, e in errors.items():
            print("could not check %s: %s" % (s, e))
        if rang:
            nse.write_json(a.file, {"rules": rules})
        else:
            print("Nothing hit. %s" % ", ".join("%s %s" % (s, inr(q["price"], True)) for s, q in qs.items()))
        return 0 if rang else 1
    if a.cmd == "list":
        for r in rules:
            print("%-24s %s" % (r["id"], describe(r)))
        print("%d alerts." % len(rules))
        return 0
    if a.id not in {r["id"] for r in rules}:
        raise ToolError("no alert called %s" % a.id)
    if a.cmd == "remove":
        rules = [r for r in rules if r["id"] != a.id]
    else:
        for r in rules:
            if r["id"] == a.id:
                r.pop("rang", None)
    nse.write_json(a.file, {"rules": rules})
    print("%s %s." % ("Removed" if a.cmd == "remove" else "Reset", a.id))
    return 0


if __name__ == "__main__":
    nse.run(main)
