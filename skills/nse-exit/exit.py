#!/usr/bin/env python3
"""Exit Planner for nse-exit: sets the stop and the target BEFORE you enter. Long side only.

    python3 exit.py plan --write                       # nse/entry.json: midpoint stop, 2R target
    python3 exit.py plan --stop or-low --target 1.5R
    python3 exit.py plan --stop atr:1.5                # needs the session's bars
    python3 exit.py plan --symbol RELIANCE --entry 1223.50 --or-high 1223 --or-low 1215.70
    python3 exit.py show

Stops: or-mid (default), or-low, price:X, pct:X, atr:K. A stop rounds DOWN to NSE's tick, a target to the
nearest tick. Targets: 2R (default), 1R, 1.5R ... or price:X.
Refused: a stop at or above the entry, a target at or below it, a risk under 0.05% of the price, an entry
that has not triggered. It also shows what charges do to the plan at your usual position size.
"""
import argparse
import datetime
import json
import os
import re

import nse
from nse import ToolError, inr

NOTE = "A stop is a plan, not a guarantee: a gap, a fast market or a lower circuit can fill past it."


def parse_stop(text):
    t = str(text).strip().lower().replace("_", "-")
    if t in ("or-mid", "or-low"):
        return t, None
    m = re.match(r"^(price|pct|atr):₹?([\d,]*\.?\d+)$", t)
    if not m or float(m.group(2).replace(",", "")) <= 0:
        raise ToolError("--stop is or-mid, or-low, price:X, pct:X or atr:K (got %r)" % text)
    return m.group(1), float(m.group(2).replace(",", ""))


def parse_target(text):
    t = str(text).strip().lower()
    m = re.match(r"^(\d*\.?\d+)r$", t)
    if m and float(m.group(1)) > 0:
        return "r", float(m.group(1))
    m = re.match(r"^price:₹?([\d,]*\.?\d+)$", t)
    if m:
        return "price", float(m.group(1).replace(",", ""))
    raise ToolError("--target is 2R, 1R, 1.5R ... or price:X (got %r)" % text)


def atr(bars, n=14):
    trs, prev = [], None
    for b in bars:
        trs.append(b["h"] - b["l"] if prev is None else max(b["h"] - b["l"], abs(b["h"] - prev), abs(b["l"] - prev)))
        prev = b["c"]
    use = trs[-n:]
    return sum(use) / len(use), len(use)


def compute(entry, stop, target, or_high=None, or_low=None, atr_value=None):
    """Pure: entry + rules -> stop, target and risk on NSE's tick."""
    if not entry or entry <= 0:
        raise ToolError("the entry must be a price above 0")
    kind, val = stop
    t = nse.tick(entry)
    if kind in ("or-mid", "or-low"):
        if or_high is None or or_low is None:
            raise ToolError("an %s stop needs the opening range" % kind)
        if or_high <= or_low:
            raise ToolError("the opening-range high must be above its low")
        raw = (or_high + or_low) / 2 if kind == "or-mid" else or_low
        label = "opening-range midpoint" if kind == "or-mid" else "opening-range low"
    elif kind == "price":
        raw, label = val, "your price"
    elif kind == "pct":
        if val >= 100:
            raise ToolError("--stop pct:X needs X under 100")
        raw, label = entry * (1 - val / 100), "%g%% under the entry" % val
    else:
        raw, label = entry - val * atr_value, "%g x ATR under the entry" % val
    sl = nse.to_tick(raw, "down", t)
    if sl <= 0 or sl >= entry:
        raise ToolError("the stop %s (%s) is not below the entry %s" % (inr(sl, True), label, inr(entry, True)))
    risk = round(entry - sl, 2)
    if risk < entry * 0.0005:
        raise ToolError("the stop is only %s away, under 0.05%% of the price: normal wiggle would stop you out"
                        % inr(risk, True))
    tk, tv = target
    tgt = nse.to_tick(entry + tv * risk if tk == "r" else tv, "near", t)
    if tgt <= entry:
        raise ToolError("the target %s is not above the entry %s" % (inr(tgt, True), inr(entry, True)))
    return {"entry": round(entry, 2), "stop": sl, "stop_label": label, "target": tgt, "tick": t,
            "target_r": tv if tk == "r" else round((tgt - entry) / risk, 2), "risk_per_share": risk,
            "reward_risk": round((tgt - entry) / risk, 2)}


def cmd_plan(a):
    cfg, now = nse.load_config(a.config), nse.parse_now(a.now)
    if a.symbol:
        if a.entry is None:
            raise ToolError("--symbol needs --entry PRICE")
        e = {"symbol": nse.clean_symbol(a.symbol), "price": a.entry, "date": now.date().isoformat(), "time": a.time,
             "bar_index": None, "interval": "5m",
             "setup": "orb" if a.or_high is not None and a.or_low is not None else "level",
             "opening_range": {"high": a.or_high, "low": a.or_low, "minutes": 15} if a.or_high is not None and a.or_low is not None else None}
    else:
        e = nse.read_json(a.source, "entry (run /nse-entry first, or give --symbol and --entry)")
        if e.get("status") != "triggered" and a.entry is None:
            raise ToolError("%s says %s is %s, not triggered. Wait for it, or give --entry PRICE to plan ahead"
                            % (a.source, e.get("symbol"), e.get("status")))
        if a.entry is not None:
            e = dict(e, price=a.entry, time=None, bar_index=None)
    orr = e.get("opening_range") or {}
    stop = parse_stop(a.stop or ("or-mid" if e["setup"] == "orb" else ""))  if (a.stop or e["setup"] == "orb") else None
    if stop is None:
        raise ToolError("a level setup has no default stop: give --stop price:X, pct:X or atr:K")
    atr_value = None
    if stop[0] == "atr":
        day = datetime.date.fromisoformat(e["date"])
        bars = nse.day_bars(nse.get_chart(e["symbol"], nse.range_for(day, now.date()), "5m", a.offline), day, now)
        if e.get("bar_index") is not None:
            bars = [b for b in bars if b["slot"] <= e["bar_index"]]
        if len(bars) < 3:
            raise ToolError("an ATR stop needs at least 3 completed bars; found %d" % len(bars))
        atr_value, n_atr = atr(bars)
    c = compute(float(e["price"]), stop, parse_target(a.target), orr.get("high"), orr.get("low"), atr_value)
    flat = nse.parse_clock(a.flat_by or cfg["flat_by"], "--flat-by")
    if flat > datetime.time(15, 10):
        raise ToolError("flat by %s is too late: brokers square off F&O stocks around 3:10 PM" % nse.hm(flat))
    if e.get("time") and nse.parse_clock(e["time"]) >= flat:
        raise ToolError("the entry at %s is at or after your flat-by time %s" % (e["time"], nse.hm(flat)))
    # charges at the biggest position the rules allow, and at the size the max loss allows
    cap = min(cfg["budget"] * cfg["max_position_pct"] / 100.0, cfg["max_order_inr"])
    qty = max(1, int(min(cap / c["entry"], cfg["max_loss_per_trade_inr"] / c["risk_per_share"]) + 1e-9))
    net = nse.net_numbers(c["entry"], c["stop"], c["target"], qty, cfg)
    plan = dict({"created_by": "nse-exit", "symbol": e["symbol"], "side": "buy", "date": e["date"], "setup": e["setup"],
                 "entry_time": e.get("time"), "entry_bar": e.get("bar_index"), "interval": e.get("interval", "5m"),
                 "opening_range": orr or None, "stop_rule": stop[0], "stop_param": stop[1], "flat_by": nse.hm(flat),
                 "created_at": nse.stamp(now), "note": NOTE,
                 "after_charges": dict(net, qty=qty)}, **c)
    if a.write:
        nse.write_json(a.write, plan)
    print(json.dumps(plan, indent=2, ensure_ascii=False) if a.json else "\n".join(describe(plan, cfg)))
    if a.write and not a.json:
        print("Wrote %s. Next: /nse-timemachine replays it, then /nse-budget sizes it. Nothing was placed." % a.write)
    return 0


def describe(p, cfg):
    n = p["after_charges"]
    out = ["Exit plan: %s long, %s%s" % (p["symbol"], p["date"], ", " + p["entry_time"] if p.get("entry_time") else ""),
           "  Entry         %s" % inr(p["entry"], True),
           "  Stop          %s  %s" % (inr(p["stop"], True), p["stop_label"]),
           "  Target        %s  %gR" % (inr(p["target"], True), p["target_r"]),
           "  Risk a share  %s (%.2f%% of the entry)" % (inr(p["risk_per_share"], True), 100 * p["risk_per_share"] / p["entry"]),
           "  Reward:risk   %.2f before charges, %s after (at %d shares)" % (p["reward_risk"], "%.2f" % n["net_reward_risk"]
                                                                       if n.get("net_reward_risk") is not None else "n/a", n["qty"]),
           "  Charges       about %s a round trip, %.0f%% of what the stop risks" % (inr(n["charges_at_stop"], True), n["cost_pct_of_risk"]),
           "  Flat by       %s IST, win or lose" % p["flat_by"]]
    if n.get("breakeven_win_pct"):
        out.append("  Break-even    this plan has to win about %.0f%% of the trades that hit the stop or target" % n["breakeven_win_pct"])
    if n["net_reward_risk"] is not None and n["net_reward_risk"] < cfg["min_reward_risk"]:
        out.append("Note: after charges the reward:risk is under your minimum %g. /nse-risk will block it." % cfg["min_reward_risk"])
    elif n["cost_pct_of_risk"] > 20:
        out.append("Note: the stop is tight, so charges eat a big share of the trade. A wider stop or a bigger target pays them back.")
    return out + [NOTE]


def cmd_show(a):
    p = nse.read_json(a.plan, "plan (make one with exit.py plan --write)")
    print("\n".join(describe(p, nse.load_config(a.config))))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Exit Planner for NSE (nse-exit). Never places an order.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--from", dest="source", default="nse/entry.json")
    p.add_argument("--symbol")
    p.add_argument("--entry", type=float)
    p.add_argument("--time", help="the entry time, like 9:45 AM (with --symbol)")
    p.add_argument("--or-high", type=float)
    p.add_argument("--or-low", type=float)
    p.add_argument("--stop")
    p.add_argument("--target", default="2R")
    p.add_argument("--flat-by")
    p.add_argument("--offline")
    p.add_argument("--now")
    p.add_argument("--write", nargs="?", const="nse/plan.json")
    p.add_argument("--json", action="store_true")
    s = sub.add_parser("show")
    s.add_argument("--plan", default="nse/plan.json")
    for q in (p, s):
        q.add_argument("--config", default="nse/config.json")
    a = ap.parse_args(argv)
    return cmd_plan(a) if a.cmd == "plan" else cmd_show(a)


if __name__ == "__main__":
    nse.run(main)
