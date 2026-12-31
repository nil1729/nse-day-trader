#!/usr/bin/env python3
"""Budget Manager for nse-budget: turns a plan into a number of shares. It never places anything.

    python3 size.py                       # nse/plan.json + nse/config.json
    python3 size.py --write               # write one proposed order to nse/orders.json
    python3 size.py --limit 1224          # another limit price
    python3 size.py --market --write      # a market order (Indian brokers add price protection)
    python3 size.py --brokers             # what the same trade costs at each broker
    python3 size.py --weights RELIANCE=40,TCS=35,SBIN=25   # split a budget across a list (needs prices)

shares = the smallest of
  max loss       the most shares whose loss at the stop PLUS charges fits max_loss_per_trade_inr
  position cap   budget x max_position_pct / entry
  max order      max_order_inr / entry
  cash           cash after the buffer / entry

A buy uses your own cash only: intraday leverage from the broker is never counted.
Refused, with the reason: zero shares, a plan for another day, a reward:risk under min_reward_risk after
charges, a price that already ran past the target, a blocked symbol.
"""
import argparse
import json
import math
import os

import nse
from nse import ToolError, inr

REF = {"plan": "the plan's entry", "price": "the latest price, above the plan's entry", "limit": "your limit price"}


def qty_for_loss(entry, stop, cap, cfg):
    """Most shares with qty x risk + charges <= cap (the loss grows with qty, so bisect)."""
    lo, hi = 0, int(cap / (entry - stop)) + 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if nse.net_numbers(entry, stop, None, mid, cfg)["max_loss"] <= cap + 1e-9:
            lo = mid
        else:
            hi = mid
    return lo


def size_trade(plan, cfg, today, budget=None, limit=None, price=None, cash=None, market=False):
    for k in ("symbol", "entry", "stop", "target", "date"):
        if not plan.get(k):
            raise ToolError("the plan has no %s: make one with /nse-exit" % k)
    if plan.get("side", "buy") != "buy":
        raise ToolError("this pack plans buys only")
    if plan["date"] != today:
        raise ToolError("the plan is for %s and today is %s: make a new plan" % (plan["date"], today))
    sym = nse.clean_symbol(plan["symbol"])
    if sym in {str(b).upper() for b in cfg["blocked"]}:
        raise ToolError("%s is on your blocked list" % sym)
    budget = float(budget or cfg["budget"])
    ref, src = nse.to_tick(float(plan["entry"]), "up"), "plan"
    if limit:
        ref, src = nse.to_tick(limit), "limit"
    elif price and price > ref:
        ref, src = nse.to_tick(price, "up"), "price"
    stop, target = float(plan["stop"]), float(plan["target"])
    if nse.tick(ref) != nse.tick(float(plan["entry"])):      # the price crossed into another tick band
        stop, target = nse.to_tick(stop, "down", nse.tick(ref)), nse.to_tick(target, "down", nse.tick(ref))
    if stop >= ref:
        raise ToolError("the stop %s is not below the entry %s" % (inr(stop, True), inr(ref, True)))
    if target <= ref:
        raise ToolError("the target %s is not above the price %s: the move already happened" % (inr(target, True), inr(ref, True)))
    have = min(budget, cash if cash is not None else budget)
    usable = max(0.0, have - budget * cfg["cash_buffer_pct"] / 100.0)
    cap = budget * cfg["max_position_pct"] / 100.0
    limits = [("max loss", qty_for_loss(ref, stop, cfg["max_loss_per_trade_inr"], cfg),
               "%s, charges included, at %s risk a share" % (inr(cfg["max_loss_per_trade_inr"]), inr(ref - stop, True))),
              ("position cap", int(cap / ref + 1e-9), "%g%% of %s = %s" % (cfg["max_position_pct"], inr(budget), inr(cap))),
              ("max order", int(cfg["max_order_inr"] / ref + 1e-9), inr(cfg["max_order_inr"])),
              ("cash", int(usable / ref + 1e-9), "%s after the %g%% buffer" % (inr(usable), cfg["cash_buffer_pct"]))]
    qty = min(q for _, q, _ in limits)
    bound = next(n for n, q, _ in limits if q == qty)
    s = {"symbol": sym, "entry": ref, "entry_from": src, "stop": stop, "target": target, "qty": qty, "bound_by": bound,
         "limits": [{"name": n, "shares": q, "how": h} for n, q, h in limits], "value": round(qty * ref, 2),
         "order_type": "MARKET" if market else "LIMIT", "flat_by": plan.get("flat_by") or cfg["flat_by"], "refusal": None}
    if qty < 1:
        s["refusal"] = ("one share risks more than your %s max loss once charges are added" % inr(cfg["max_loss_per_trade_inr"])
                        if bound == "max loss" else "one share at %s is over your %s limit" % (inr(ref, True), bound))
        return s
    s.update(nse.net_numbers(ref, stop, target, qty, cfg))
    s["warning"] = heavy(s, cfg)
    if s["value"] < cfg["min_order_inr"]:
        s["refusal"] = "%s is under your %s minimum order" % (inr(s["value"]), inr(cfg["min_order_inr"]))
    elif s["net_reward_risk"] < cfg["min_reward_risk"]:
        s["refusal"] = ("reward:risk is %.2f after charges (you would lose %s or make %s), under your minimum %g"
                        % (s["net_reward_risk"], inr(s["max_loss"]), inr(s["net_gain"]), cfg["min_reward_risk"]))
    return s


def heavy(s, cfg):
    """A warning when charges eat too much of a small trade, or None."""
    share, limit = s.get("cost_pct_of_risk"), nse.num(cfg.get("charges_warn_pct"))
    if not limit or share is None or share < limit:
        return None
    pct = 100.0 * s["charges_at_stop"] / s["value"]
    text = ("SMALL TRADE: charges are %s, which is %.0f%% on top of the %s you risk on the price (%.2f%% of the trade). The share has to rise %s just to "
            "pay them." % (inr(s["charges_at_stop"], True), share, inr(s["price_risk"], True), pct, inr(s["charges_at_stop"] / s["qty"], True)))
    least = nse.num((cfg.get("charges") or {}).get("brokerage_min")) or 0
    if least and s["value"] * cfg["charges"]["brokerage_pct"] / 100 < least:
        text += " Your broker takes at least %s an order, so smaller orders cost even more." % inr(least)
    return text


def broker_table(s, cfg):
    rows = sorted((nse.charges(s["value"], s["qty"] * s["stop"], b)["total"], n) for n, b in nse.BROKERS.items())
    out = ["The same %d shares (%s), bought and stopped out, at each broker:" % (s["qty"], inr(s["value"]))]
    out += ["  %-10s %9s  %.2f%% of the trade%s" % (n, inr(c, True), 100 * c / s["value"], "   <- your config" if n == cfg["broker"] else "") for c, n in rows]
    return out + ["Published resident rates, checked 1 January 2027. Your contract note has the last word."]


def order_of(s, plan):
    return {"symbol": s["symbol"], "side": "BUY", "qty": s["qty"], "exchange": "NSE_EQ", "product": "INTRADAY",
            "order_type": s["order_type"], "price": s["entry"], "target": s["target"], "stop_loss": s["stop"],
            "why": "%s: %d shares, decided by your %s" % (
                "opening-range breakout" if plan.get("setup") == "orb" else "close above a level", s["qty"], s["bound_by"]),
            "plan": {"date": plan["date"], "entry": plan["entry"], "stop": s["stop"], "target": s["target"],
                     "max_loss": s["max_loss"], "flat_by": s["flat_by"], "setup": plan.get("setup")}}


def report(s, notes):
    out = ["%s buy at %s (%s), stop %s, target %s." % (s["symbol"], inr(s["entry"], True), REF[s["entry_from"]],
                                                     inr(s["stop"], True), inr(s["target"], True))] + notes + ["", "Whole shares; the smallest limit wins:"]
    for l in s["limits"]:
        out.append("  %-13s %6d shares  %s%s" % (l["name"], l["shares"], l["how"], "   <- decides" if l["name"] == s["bound_by"] else ""))
    out.append("")
    warn = [s["warning"], ""] if s.get("warning") else []
    if s["refusal"]:
        return out + warn + ["No order: %s." % s["refusal"]]
    return out + warn + ["Size: %d shares = %s." % (s["qty"], inr(s["value"], True)),
                  "  If the stop fills:   -%s (%s price + %s charges)" % (inr(s["max_loss"], True), inr(s["price_risk"], True), inr(s["charges_at_stop"], True)),
                  "  If the target fills: +%s after %s charges" % (inr(s["net_gain"], True), inr(s["charges_at_target"], True)),
                  "  Reward:risk after charges %.2f; it has to win about %.0f%% of the time to break even." % (s["net_reward_risk"], s["breakeven_win_pct"]),
                  "Flat by %s IST. A stop can fill worse than its price in a fast market." % s["flat_by"],
                  "Next: /nse-risk checks it, then /nse-broker asks you yes or no."]


# ---------------------------------------------------------------- weights mode

def split(weights, cfg, prices, budget=None):
    """Cap each stock, share the excess by weight, then buy whole shares, furthest-behind first."""
    budget = float(budget or cfg["budget"])
    blocked = {str(b).upper() for b in cfg["blocked"]}
    w = {s: v for s, v in weights.items() if v > 0 and s not in blocked}
    miss = [s for s in w if not prices.get(s)]
    if not w or miss:
        raise ToolError("no price for %s: run alerts.py quote %s --write" % (", ".join(miss), " ".join(miss)) if miss else "no weights to split")
    cash, cap = budget * (1 - cfg["cash_buffer_pct"] / 100.0), budget * cfg["max_position_pct"] / 100.0
    want, left, live = {}, cash, dict(w)
    while live:
        tot = sum(live.values())
        over = [s for s in live if left * live[s] / tot > cap + 1e-9]
        if not over:
            want.update({s: left * v / tot for s, v in live.items()})
            break
        for s in over:
            want[s] = cap
            del live[s]
        left = max(0.0, cash - cap * sum(1 for s in want))
    qty = {s: int(want[s] / prices[s]) for s in want}
    spare = cash - sum(qty[s] * prices[s] for s in qty)
    while True:
        can = [s for s in qty if prices[s] <= spare + 1e-9 and (qty[s] + 1) * prices[s] <= cap + 1e-9]
        if not can:
            break
        s = max(can, key=lambda x: want[x] - qty[x] * prices[x])
        qty[s] += 1
        spare -= prices[s]
    return want, qty, round(spare, 2)


def cmd_weights(a, cfg):
    weights = {}
    for part in a.weights.split(","):
        s, _, v = part.partition("=")
        if nse.num(v) is None:
            raise ToolError("--weights wants SYMBOL=NUMBER pairs, got %r" % part)
        weights[nse.clean_symbol(s)] = float(v)
    prices = {k: float(v) for k, v in (nse.read_json(a.prices, "prices", False) or {}).get("prices", {}).items()}
    want, qty, spare = split(weights, cfg, prices, a.budget)
    for s in sorted(qty, key=lambda x: -want[x]):
        print("  %-12s %5d shares at %s = %s" % (s, qty[s], inr(prices[s], True), inr(qty[s] * prices[s])))
    print("Left idle: %s, plus your cash buffer. A split for holding, with no stop: it writes no order." % inr(spare))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Budget Manager for NSE (nse-budget). Never places an order.")
    ap.add_argument("--plan", default="nse/plan.json")
    ap.add_argument("--config", default="nse/config.json")
    ap.add_argument("--prices", default="nse/prices.json")
    ap.add_argument("--portfolio", help="default: the paper or live file your config points to")
    ap.add_argument("--budget", type=float)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--limit", type=float)
    g.add_argument("--market", action="store_true")
    ap.add_argument("--weights")
    ap.add_argument("--brokers", action="store_true", help="compare the charges at each broker")
    ap.add_argument("--now")
    ap.add_argument("--write", nargs="?", const="nse/orders.json")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    cfg, now = nse.load_config(a.config), nse.parse_now(a.now)
    if a.weights:
        return cmd_weights(a, cfg)
    plan = nse.read_json(a.plan, "plan (run /nse-exit first)")
    notes, price = [], None
    p, t, fresh = nse.fresh_price(nse.read_json(a.prices, "prices", False), str(plan.get("symbol")), now)
    if p is not None and not a.limit:
        if fresh:
            price = p
        else:
            notes.append("The saved %s price is older than %d minutes: not used." % (plan["symbol"], nse.FRESH_MINUTES))
    pf = nse.read_json(nse.portfolio_file(cfg, a.portfolio), "portfolio", False)
    s = size_trade(plan, cfg, now.date().isoformat(), a.budget, a.limit, price, nse.num((pf or {}).get("cash")), a.market)
    order = None if s["refusal"] else order_of(s, plan)
    if order and a.write:
        nse.write_json(a.write, {"created_by": "nse-budget", "created_at": nse.stamp(now), "status": "proposed",
                                 "paper": bool(cfg["paper"]), "orders": [order]})
    print(json.dumps({"sizing": s, "order": order}, indent=2, ensure_ascii=False) if a.json else "\n".join(report(s, notes)))
    if a.brokers and s.get("value") and not a.json:
        print("\n" + "\n".join(broker_table(s, cfg)))
    if order and a.write and not a.json:
        print("Wrote 1 proposed order to %s." % a.write)
    return 0 if order else 1


if __name__ == "__main__":
    nse.run(main)
