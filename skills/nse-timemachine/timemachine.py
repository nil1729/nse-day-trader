#!/usr/bin/env python3
"""Time Machine for nse-timemachine: replays a planned trade before you risk a rupee.

    python3 timemachine.py run                 # nse/plan.json, 10,000 replays to your flat-by time, seed 19
    python3 timemachine.py run --write         # also save nse/timemachine.json
    python3 timemachine.py run --until 14:30 --seed 7
    python3 timemachine.py run --symbol RELIANCE --entry 1223.5 --stop 1219.3 --target 1231.9 --entry-time "9:45 AM"
    python3 timemachine.py chart               # text fan chart of the saved run
    python3 timemachine.py backtest --limit 100    # the rule on many stocks: does it pay at all?

How it works (the original pack's method, on NSE's day):
  1. Fetch 60 days of 5-minute bars. Keep only full sessions before the plan's date: 72 bars, 9:15 to 3:15.
  2. Each bar becomes ratios to the bar before it. One replay starts at the entry and, for every bar left,
     draws a past bar from the same time of day (+-2 bars). A bar that touches stop and target counts as the stop.
  3. 10,000 replays give the odds: target first, stop first, or neither by the flat-by time.
  4. The same rule is run on every one of those real sessions: that part is history, not simulation.
  5. NEW: charges. Brokerage, STT, stamp duty, exchange fees and GST for your position size are taken off
     every result, and the verdict compares the odds with the win rate you need AFTER charges.

A simulation from the stock's own last 60 days is not a prediction. Same data and seed, same numbers.
"""
import argparse
import datetime
import json
import random
import statistics
import sys
import time

import nse
from nse import ToolError, inr

BARS = nse.SESSION_BARS
MIN_SESSIONS = 20
BAND_PATHS, BAND_Q = 2000, (0.05, 0.25, 0.5, 0.75, 0.95)


def sessions_of(bars):
    days = {}
    for b in bars:
        days.setdefault(b["at"].date(), {})[b["slot"]] = b
    return days


def full_sessions(days, before):
    full = [(d, [s[i] for i in range(BARS)]) for d, s in sorted(days.items()) if d < before and len(s) == BARS]
    short = [d.isoformat() for d, s in sorted(days.items()) if d < before and len(s) != BARS]
    return full, short


def build_pool(full):
    pool = [[] for _ in range(BARS)]
    for _, s in full:
        for i in range(1, BARS):
            pc = s[i - 1]["c"]
            pool[i].append((s[i]["h"] / pc, s[i]["l"] / pc, s[i]["c"] / pc))
    return pool


def pct(a, q):
    return a[min(len(a) - 1, int(q * len(a)))]


def simulate(pool, entry, stop, target, k, last, replays, seed, window, cost_r):
    """Bars k+1..last from the entry. cost_r: charges as a share of the price risk."""
    risk, r_t = entry - stop, (target - entry) / (entry - stop)
    rng = random.Random(seed)

    def draw(i):
        j = i if window == 0 else min(BARS - 1, max(1, i + rng.randint(-window, window)))
        return rng.choice(pool[j])
    n = {"target": 0, "stop": 0, "neither": 0}
    ends, rs = [], []
    for _ in range(replays):
        p, out = entry, "neither"
        for i in range(k + 1, last + 1):
            h, l, c = draw(i)
            if p * l <= stop:
                out = "stop"
                break
            if p * h >= target:
                out = "target"
                break
            p *= c
        n[out] += 1
        r = r_t if out == "target" else -1.0 if out == "stop" else (p - entry) / risk
        rs.append(r)
        if out == "neither":
            ends.append(p)
    rng = random.Random(seed)
    paths = []
    for _ in range(BAND_PATHS):
        p, path = entry, [entry]
        for i in range(k + 1, last + 1):
            p *= draw(i)[2]
            path.append(p)
        paths.append(path)
    bands = [[round(pct(sorted(x[j] for x in paths), q), 2) for q in BAND_Q] for j in range(last - k + 1)]
    return {"replays": replays, "seed": seed, "window": window, "bars_left": last - k,
            "p_target": n["target"] / replays, "p_stop": n["stop"] / replays, "p_neither": n["neither"] / replays,
            "avg_r": round(statistics.mean(rs), 3), "avg_r_net": round(statistics.mean(rs) - cost_r, 3),
            "p_profit_net": sum(1 for r in rs if r > cost_r) / replays,
            "median_open": round(statistics.median(ends), 2) if ends else None, "bands": bands}


def stop_for(plan, oh, ol, entry):
    rule, val = plan.get("stop_rule"), plan.get("stop_param")
    if rule == "or-mid":
        raw = (oh + ol) / 2
    elif rule == "or-low":
        raw = ol
    elif rule == "pct" and val:
        raw = entry * (1 - val / 100)
    else:                                   # price or atr: keep the same distance in percent
        raw = entry * (1 - plan["risk_per_share"] / plan["entry"])
    return nse.to_tick(raw, "down", nse.tick(entry))


def history(full, plan, last, first_entry, last_entry, cost_pct):
    """The plan's opening-range rule on every past session. cost_pct: charges as a share of the position."""
    n = int((plan.get("opening_range") or {}).get("minutes") or 15) // 5
    trades = []
    for d, s in full:
        oh, ol = max(b["h"] for b in s[:n]), min(b["l"] for b in s[:n])
        k = next((i for i in range(n, last) if s[i]["c"] > oh and first_entry <= s[i]["end"].time() <= last_entry), None)
        if k is None:
            continue
        e = s[k]["c"]
        sl = stop_for(plan, oh, ol, e)
        risk = e - sl
        if risk <= 0:
            continue
        tgt = nse.to_tick(e + plan["target_r"] * risk, "near", nse.tick(e))
        out, r = "neither", (s[last]["c"] - e) / risk
        for b in s[k + 1:last + 1]:
            if b["l"] <= sl:
                out, r = "stop", -1.0
                break
            if b["h"] >= tgt:
                out, r = "target", (tgt - e) / risk
                break
        trades.append({"date": d.isoformat(), "time": nse.ampm(s[k]["end"]), "entry": e, "stop": sl, "target": tgt,
                       "outcome": out, "r": round(r, 2), "r_net": round(r - cost_pct * e / risk, 2)})
    c = {o: sum(1 for t in trades if t["outcome"] == o) for o in ("target", "stop", "neither")}
    return dict(c, sessions=len(full), fired=len(trades), trades=trades,
                avg_r=round(statistics.mean(t["r"] for t in trades), 3) if trades else None,
                avg_r_net=round(statistics.mean(t["r_net"] for t in trades), 3) if trades else None)


def verdict(mc, target_r, cost_r):
    """Compares the target's share of the replays that hit a side with the share needed after charges."""
    pt, ps = mc["p_target"], mc["p_stop"]
    if pt + ps == 0:
        return "No replay reached the stop or the target: the price at your flat-by time decides every one."
    share, need = pt / (pt + ps), (1 + cost_r) / (1 + target_r)
    if need >= 1:
        return "Charges are bigger than the reward: this plan loses money even when it is right."
    gap = share - need
    head = ("Close to break-even after charges" if abs(gap) < 0.05 else
            ("Leans" if abs(gap) < 0.15 else "Strongly") + (" toward the target" if gap > 0 else " toward the stop") + ", after charges")
    return "%s: the target has to come first in %.0f%% of the replays that hit a side; it did in %.0f%%." % (head, 100 * need, 100 * share)


def time_machine(s, plan, cfg, now, replays=10000, seed=19, window=2, until=None):
    if not 100 <= replays <= 200000:
        raise ToolError("--replays must be between 100 and 200,000")
    if not 0 <= window <= 10:
        raise ToolError("--window must be between 0 and 10")
    day = datetime.date.fromisoformat(plan["date"])
    entry, stop, target = plan["entry"], plan["stop"], plan["target"]
    if not 0 < stop < entry < target:
        raise ToolError("a buy needs stop < entry < target")
    k = plan.get("entry_bar")
    if k is None:
        if not plan.get("entry_time"):
            raise ToolError("the plan has no entry time: it is known once /nse-entry triggers, or pass --entry-time")
        t = nse.parse_clock(plan["entry_time"], "the entry time")
        mins = (t.hour - 9) * 60 + t.minute - 15
        if mins % 5 or mins <= 0:
            raise ToolError("the entry time must be a 5-minute bar's close, like 9:45 AM")
        k = mins // 5 - 1
    end = nse.parse_clock(until or plan.get("flat_by") or cfg["flat_by"], "--until")
    last = ((end.hour - 9) * 60 + end.minute - 15) // 5 - 1
    if last > BARS - 1 or (end.minute % 5):
        raise ToolError("--until must be on the 5-minute grid and no later than 3:15 PM")
    if last <= k:
        raise ToolError("nothing is left to replay between the entry and %s" % nse.ampm(end))
    days = sessions_of(nse.day_bars(s, None, now))
    today = days.get(day, {})
    if k not in today:
        raise ToolError("the entry bar (closing %s on %s) is not in the data" % (nse.ampm(nse.slot_time(day, k + 1)), day))
    full, short = full_sessions(days, day)
    if len(full) < MIN_SESSIONS:
        raise ToolError("only %d full sessions before %s; at least %d are needed" % (len(full), day, MIN_SESSIONS))
    # charges at the size your rules would give this trade
    cap = min(cfg["budget"] * cfg["max_position_pct"] / 100.0, cfg["max_order_inr"])
    risk = round(entry - stop, 2)
    qty = max(1, int(min(cap / entry, cfg["max_loss_per_trade_inr"] / risk) + 1e-9))
    cost = nse.charges(qty * entry, qty * stop, cfg.get("charges"))["total"]
    cost_r, cost_pct = cost / (qty * risk), cost / (qty * entry)
    mc = simulate(build_pool(full), entry, stop, target, k, last, replays, seed, window, cost_r)
    target_r = (target - entry) / (entry - stop)
    hist = None
    if plan.get("setup") == "orb":
        hist = history(full, plan, last, nse.parse_clock(cfg["no_entries_before"] or "09:15"),
                       nse.parse_clock(cfg["no_entries_after"] or "15:10"), cost_pct)
    warn = []
    b = today[k]
    if not b["l"] - 0.01 <= entry <= b["h"] + 0.01:
        warn.append("the plan's entry %s is outside that bar's range" % inr(entry, True))
    return {"created_by": "nse-timemachine", "created_at": nse.stamp(now), "plan": plan, "entry_bar": k, "until": nse.hm(end),
            "pool": {"sessions": len(full), "from": full[0][0].isoformat(), "to": full[-1][0].isoformat(), "left_out": short},
            "charges": {"qty": qty, "round_trip": cost, "in_r": round(cost_r, 3)},
            "mc": mc, "history": hist, "verdict": verdict(mc, target_r, cost_r), "warnings": warn}


# ---------------------------------------------------------------- backtest: does the rule pay at all?

def random_entry(full, trades, seed, cost_pct, target_r, last):
    """The same days, stop distance and target, but a random entry bar: what luck alone would give."""
    rng, days, out = random.Random(seed), {d.isoformat(): s for d, s in full}, []
    for t in trades:
        s, dist = days[t["date"]], (t["entry"] - t["stop"]) / t["entry"]
        k = rng.randint(3, last - 1)
        e = s[k]["c"]
        risk = e * dist
        r = (s[last]["c"] - e) / risk
        for b in s[k + 1:last + 1]:
            if b["l"] <= e - risk:
                r = -1.0
                break
            if b["h"] >= e + target_r * risk:
                r = target_r
                break
        out.append(r - cost_pct / dist)
    return out


def day_interval(trades, seed=19, rounds=2000):
    """95% range of the average net R. Whole days are redrawn, because stocks move together within a day."""
    days = {}
    for t in trades:
        days.setdefault(t["date"], []).append(t["r_net"])
    groups, rng, means = list(days.values()), random.Random(seed), []
    for _ in range(rounds):
        pick = [r for g in rng.choices(groups, k=len(groups)) for r in g]
        means.append(sum(pick) / len(pick))
    means.sort()
    return round(pct(means, 0.025), 3), round(pct(means, 0.975), 3)


def summarise(trades, luck, seed=19):
    rs = [t["r_net"] for t in trades]
    dates = sorted({t["date"] for t in trades})
    cut = dates[len(dates) // 2]
    halves = [[t["r_net"] for t in trades if (t["date"] < cut) == first] for first in (True, False)]
    lo, hi = day_interval(trades, seed)
    n = len(trades)
    if n < 200 or len(dates) < 30:
        v = "TOO LITTLE DATA to judge (%d trades on %d days; want 200 trades on 30 days)." % (n, len(dates))
    elif hi < 0:
        v = "IT LOSES: even the good end of the range is below zero after charges. Do not trade this rule."
    elif lo <= 0:
        v = "NO EDGE SHOWN: the range includes zero, so this could be luck. Do not go live on it."
    elif statistics.mean(rs) <= statistics.mean(luck):
        v = "NO EDGE SHOWN: entering at random did as well. The market rose; the rule added nothing."
    else:
        v = "POSITIVE SO FAR: test it on new days, on paper, before believing it."
    return {"trades": n, "days": len(dates), "from": dates[0], "to": dates[-1], "avg_r": round(statistics.mean(t["r"] for t in trades), 3),
            "avg_r_net": round(statistics.mean(rs), 3), "range_95": [lo, hi], "win_pct": round(100 * sum(r > 0 for r in rs) / n, 1),
            "halves": [round(statistics.mean(h), 3) if h else None for h in halves], "random_entry": round(statistics.mean(luck), 3), "verdict": v}


def cmd_backtest(a, cfg, now):
    syms = [nse.clean_symbol(x) for x in a.symbols.split(",")] if a.symbols else sorted(nse.load_universe(a.universe))
    if not syms:
        raise ToolError("no symbols: pass --symbols, or run scan.py universe first")
    if a.limit and not a.symbols:                     # an even spread, not the first letters of the alphabet
        syms = random.Random(a.seed).sample(syms, min(a.limit, len(syms)))
    kind = {"or-mid": "or-mid", "or-low": "or-low"}[a.stop]
    slip = 2 * float(cfg["slippage_pct"]) / 100.0
    end = nse.parse_clock(cfg["flat_by"])
    last = ((end.hour - 9) * 60 + end.minute - 15) // 5 - 1
    cap = min(cfg["budget"] * cfg["max_position_pct"] / 100.0, cfg["max_order_inr"])
    cost_pct = nse.charges(cap, cap, cfg["charges"])["total"] / cap + slip
    trades, luck, failed = [], [], 0
    for i, sym in enumerate(syms):
        try:
            if i and not a.offline:
                time.sleep(nse.PAUSE)
            full, _ = full_sessions(sessions_of(nse.day_bars(nse.get_chart(sym, "60d", "5m", a.offline), None, now)),
                                    now.date() + datetime.timedelta(days=1))
        except ToolError as e:
            failed += 1
            print("  %s skipped: %s" % (sym, e), file=sys.stderr)
            continue
        h = history(full, {"stop_rule": kind, "target_r": a.target_r, "opening_range": {"minutes": 15}}, last,
                    nse.parse_clock(cfg["no_entries_before"] or "09:15"), nse.parse_clock(cfg["no_entries_after"] or "15:10"), cost_pct)
        trades += [dict(t, symbol=sym) for t in h["trades"]]
        luck += random_entry(full, h["trades"], a.seed + i, cost_pct, a.target_r, last)
    if not trades:
        raise ToolError("the rule never fired, or no data came back")
    s = summarise(trades, luck, a.seed)
    if a.write:
        nse.write_json(a.write, dict(s, rule={"stop": kind, "target_r": a.target_r}, trades_list=trades))
    if a.json:
        print(json.dumps(s, indent=2))
        return 0
    print("Backtest: opening-range breakout, %s stop, %gR target, %d stocks%s, %s to %s." % (
        kind, a.target_r, len(syms) - failed, " (%d failed)" % failed if failed else "", s["from"], s["to"]))
    print("  %d trades on %d days. %.1f%% made money after costs." % (s["trades"], s["days"], s["win_pct"]))
    print("  Average %+.3fR before costs, %+.3fR after charges and slippage (%.2f%% of the position)." % (s["avg_r"], s["avg_r_net"], 100 * cost_pct))
    print("  95%% range of that average: %+.3fR to %+.3fR." % tuple(s["range_95"]))
    print("  First half %s, second half %s. Random entry on the same days: %+.3fR." % (
        tuple("%+.3fR" % x if x is not None else "n/a" for x in s["halves"]) + (s["random_entry"],)))
    print(s["verdict"])
    print("About 60 days is one kind of market. Stocks listed today are the survivors. Trying many settings and keeping the best is not a test.")
    return 0


def report(d):
    p, m, h, c = d["plan"], d["mc"], d["history"], d["charges"]
    out = [nse.TM_RECORD, "", "%s, %s: entry %s, stop %s, target %s (%gR, risk %s a share)." % (
        p["symbol"], p["date"], inr(p["entry"], True), inr(p["stop"], True), inr(p["target"], True), p["target_r"], inr(p["risk_per_share"], True)),
        "%s replays from the %s entry to %s IST (%d bars), seed %d, drawn from %d full sessions (%s to %s)." % (
            "{:,}".format(m["replays"]), nse.ampm(nse.slot_time(datetime.date.fromisoformat(p["date"]), d["entry_bar"] + 1)), d["until"],
            m["bars_left"], m["seed"], d["pool"]["sessions"], d["pool"]["from"], d["pool"]["to"]), "",
        "  target first      %5.1f%%" % (100 * m["p_target"]), "  stop first        %5.1f%%" % (100 * m["p_stop"]),
        "  neither           %5.1f%%   still open at %s%s" % (100 * m["p_neither"], d["until"],
                                                      ", median price %s" % inr(m["median_open"], True) if m["median_open"] else ""),
        "  profit after charges %.1f%% of replays" % (100 * m["p_profit_net"]), "",
        "  Charges: %s for %d shares = %.2fR on every trade." % (inr(c["round_trip"], True), c["qty"], c["in_r"]),
        "  Average result: %+.3fR before charges, %+.3fR after." % (m["avg_r"], m["avg_r_net"]), ""]
    if h and h["fired"]:
        out.append("History: the same rule fired on %d of those %d real sessions: %d target, %d stop, %d neither. "
                   "Average %+.3fR before charges, %+.3fR after." % (h["fired"], h["sessions"], h["target"], h["stop"], h["neither"],
                                                                  h["avg_r"], h["avg_r_net"]))
        if h["fired"] < 30:
            out.append("%d trades is a small sample: treat it as a hint." % h["fired"])
    elif h:
        out.append("History: the same rule never fired in those sessions.")
    else:
        out.append("History: skipped, it replays opening-range breakouts only.")
    out += ["", d["verdict"]]
    if m["p_neither"] > 0.4:
        out.append("%.0f%% of the replays hit neither: the price at %s decides those." % (100 * m["p_neither"], d["until"]))
    out += ["Note: %s." % w for w in d["warnings"]]
    return out + ["Built from this stock's last %d sessions. Not a prediction: results, news and circuits can do what they never did."
                  % d["pool"]["sessions"]]


def chart(d, height=15):
    b, p = d["mc"]["bands"], d["plan"]
    lo, hi = min([x[0] for x in b] + [p["stop"]]), max([x[4] for x in b] + [p["target"]])
    step = (hi - lo) / (height - 1) or 1

    def row(v):
        return max(0, min(height - 1, int(round((hi - v) / step))))
    grid = [[" "] * len(b) for _ in range(height)]
    for j, q in enumerate(b):
        for r in range(row(q[4]), row(q[0]) + 1):
            grid[r][j] = "."
        for r in range(row(q[3]), row(q[1]) + 1):
            grid[r][j] = ":"
        grid[row(q[2])][j] = "*"
    marks = {row(p["entry"]): "entry", row(p["stop"]): "stop", row(p["target"]): "target"}
    out = ["%9.2f |%s%s" % (p[marks[r]] if r in marks else hi - r * step, "".join(grid[r]), "  " + marks[r] if r in marks else "")
           for r in range(height)]
    return out + ["* median   : middle half of the paths   . 90% of the paths"]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Time Machine for NSE (nse-timemachine).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--plan", default="nse/plan.json")
    for f in ("symbol", "date", "entry-time", "until", "offline", "now"):
        r.add_argument("--" + f)
    for f in ("entry", "stop", "target"):
        r.add_argument("--" + f, type=float)
    r.add_argument("--replays", type=int, default=10000)
    r.add_argument("--seed", type=int, default=19)
    r.add_argument("--window", type=int, default=2)
    r.add_argument("--write", nargs="?", const="nse/timemachine.json")
    r.add_argument("--json", action="store_true")
    r.add_argument("--config", default="nse/config.json")
    c = sub.add_parser("chart")
    c.add_argument("--from", dest="source", default="nse/timemachine.json")
    b = sub.add_parser("backtest")
    b.add_argument("--symbols")
    b.add_argument("--universe", default="nse/universe.txt")
    b.add_argument("--limit", type=int, default=100)
    b.add_argument("--stop", choices=("or-mid", "or-low"), default="or-mid")
    b.add_argument("--target-r", type=float, default=2.0)
    b.add_argument("--seed", type=int, default=19)
    b.add_argument("--offline")
    b.add_argument("--now")
    b.add_argument("--json", action="store_true")
    b.add_argument("--write", nargs="?", const="nse/backtest.json")
    b.add_argument("--config", default="nse/config.json")
    a = ap.parse_args(argv)
    if a.cmd == "backtest":
        if a.target_r <= 0:
            raise ToolError("--target-r must be above 0")
        return cmd_backtest(a, nse.load_config(a.config), nse.parse_now(a.now))
    if a.cmd == "chart":
        d = nse.read_json(a.source, "result (use run --write first)")
        print("\n".join([nse.TM_RECORD, ""] + chart(d) + [d["verdict"]]))
        return 0
    cfg, now = nse.load_config(a.config), nse.parse_now(a.now)
    if a.symbol:
        if None in (a.entry, a.stop, a.target, a.entry_time):
            raise ToolError("with --symbol also give --entry, --stop, --target and --entry-time")
        risk = a.entry - a.stop
        if risk <= 0:
            raise ToolError("the stop must be below the entry")
        plan = {"symbol": nse.clean_symbol(a.symbol), "date": a.date or now.date().isoformat(), "entry": a.entry, "stop": a.stop,
                "target": a.target, "entry_time": a.entry_time, "setup": "orb", "risk_per_share": round(risk, 2),
                "target_r": round((a.target - a.entry) / risk, 2)}
    else:
        plan = nse.read_json(a.plan, "plan (run /nse-exit first)")
    if plan.get("interval", "5m") != "5m":
        raise ToolError("the time machine needs a plan made on 5-minute bars")
    d = time_machine(nse.get_chart(plan["symbol"], "60d", "5m", a.offline), plan, cfg, now, a.replays, a.seed, a.window, a.until)
    d["read_first"] = nse.TM_RECORD
    if a.write:
        nse.write_json(a.write, d)
    print(json.dumps(d, indent=2, ensure_ascii=False) if a.json else "\n".join(report(d)))
    if a.write and not a.json:
        print("Wrote %s." % a.write)
    return 0


if __name__ == "__main__":
    nse.run(main)
