#!/usr/bin/env python3
"""Strategy Tester for nse-lab: does a buying rule make money after charges, or does it only sound good?

    python3 lab.py rules                                              # the built-in rules and the words you can use
    python3 lab.py test --rule breakout --data nse/lab-data
    python3 lab.py test --entry "rsi(2) < 10 and close > sma(200)" --stop 2atr --target 2r --hold 10 --data nse/lab-data
    python3 lab.py get --limit 100                                    # download 5 years of daily prices first (Yahoo)

The rule is read after the close and the buy happens at the NEXT day's open. If the stop and the target are both inside one day, the stop
counts. Charges are your broker's, on a trade of --size rupees, plus slippage. A rule passes only when ALL of this is true:
  1. 100 trades or more            2. a profit after charges           3. better than the average stock over the same days
  4. that lead is not luck (t of 3 or more)   5. both halves of the years agree   6. it beats random buying days with the same stop and target
Daily prices only: it does not test trades inside one day (nse-timemachine backtest does). Exit code 0 on PASS, 1 on FAIL.
"""
import argparse
import ast
import json
import math
import os
import random
import re

import nse
from nse import ToolError, inr

RULES = {
    "breakout": ("close > highest(20) and close > sma(200)", "a new 20-day high in an up-trend"),
    "breakout-volume": ("close > highest(55) and volume > 2 * avgvol(20)", "a new 55-day high on twice the usual volume"),
    "dip": ("rsi(2) < 10 and close > sma(200)", "a sharp dip in an up-trend"),
    "golden-cross": ("sma(50) > sma(200) and ago(sma(50), 1) <= ago(sma(200), 1)", "the 50-day average crosses over the 200-day"),
    "momentum": ("change(126) > 30 and close > sma(50)", "up 30% in six months and still rising"),
    "oversold": ("rsi(14) < 30", "fallen a lot, trend ignored"),
}
WORDS = {
    "open high low close volume": "today's bar", "sma(n) ema(n)": "average close of n days", "rsi(n)": "0 to 100", "atr(n)": "usual daily range in rupees",
    "highest(n) lowest(n)": "highest high and lowest low of the n days BEFORE today", "avgvol(n)": "average volume of the n days before today",
    "change(n)": "percent change over n days", "ago(x, n)": "x as it was n days ago", "and or not < <= > >= == + - * /": "put them together",
}
NEED_T, NEED_TRADES, NEED_BLOCKS = 3.0, 100, 10
SERIES = {"open": "o", "high": "h", "low": "l", "close": "c", "volume": "v"}


# ---------------------------------------------------------------- the rule language: parsed, never executed as Python

def parse_rule(text):
    if len(text) > 500:
        raise ToolError("the rule is too long")
    try:
        tree = ast.parse(text, mode="eval").body
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        raise ToolError("cannot read the rule %r. Example: close > sma(200) and rsi(14) < 40" % text)
    if sum(1 for _ in ast.walk(tree)) > 200:
        raise ToolError("the rule has too many parts")
    if type_of(tree) != "yes/no":
        raise ToolError("the rule must be a yes/no question, like close > sma(200)")
    return tree


def number(node):
    v = getattr(node, "value", None) if isinstance(node, ast.Constant) else getattr(node, "n", None)
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def period(node, low=1):
    n = number(node)
    if n is None or n != int(n) or not low <= n <= 400:
        raise ToolError("the number of days must be a whole number from %d to 400" % low)
    return int(n)


def type_of(node):
    """Checks every part of the rule against the few things allowed. Anything else is refused."""
    if number(node) is not None:
        if abs(number(node)) > 1e12:
            raise ToolError("a number in the rule is too big")
        return "number"
    if isinstance(node, ast.Name) and node.id in SERIES:
        return "number"
    if isinstance(node, ast.BoolOp) and all(type_of(v) == "yes/no" for v in node.values):
        return "yes/no"
    if isinstance(node, ast.UnaryOp):
        inner = type_of(node.operand)
        if isinstance(node.op, ast.Not) and inner == "yes/no" or isinstance(node.op, ast.USub) and inner == "number":
            return inner
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)) and type_of(node.left) == type_of(node.right) == "number":
        return "number"
    if isinstance(node, ast.Compare) and all(isinstance(o, (ast.Gt, ast.GtE, ast.Lt, ast.LtE, ast.Eq)) for o in node.ops):
        if all(type_of(v) == "number" for v in [node.left] + node.comparators):
            return "yes/no"
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
        f, args = node.func.id, node.args
        if f in FUNCS and len(args) == 1:
            period(args[0])
            return "number"
        if f == "ago" and len(args) == 2:
            period(args[1])
            return type_of(args[0])
    raise ToolError("the rule uses something this tool does not know: %s. Run lab.py rules for the list of words"
                    % (getattr(node, "id", None) or getattr(getattr(node, "func", None), "id", None) or type(node).__name__))


def sma(a, n):
    out, s = [None] * len(a), 0.0
    for i, v in enumerate(a):
        s += v
        if i >= n:
            s -= a[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


def smooth(a, n, k):
    """An exponential average with weight k, started from the plain average of the first n values."""
    out = [None] * len(a)
    if len(a) >= n:
        e = out[n - 1] = sum(a[:n]) / float(n)
        for i in range(n, len(a)):
            e += (a[i] - e) * k
            out[i] = e
    return out


def rsi(c, n):
    up = smooth([max(b - a, 0.0) for a, b in zip(c, c[1:])], n, 1.0 / n)
    down = smooth([max(a - b, 0.0) for a, b in zip(c, c[1:])], n, 1.0 / n)
    return [None] + [None if u is None else 50.0 if u == d == 0 else 100.0 if d == 0 else 100 - 100 / (1 + u / d) for u, d in zip(up, down)]


def atr(s, n):
    tr = [max(h, p) - min(l, p) for h, l, p in zip(s["h"], s["l"], [s["o"][0]] + s["c"][:-1])]
    return smooth(tr, n, 1.0 / n)


def before(a, n, pick):
    """pick (max or min) over the n days before each day, never including the day itself."""
    out, q = [None] * len(a), []
    for i in range(len(a)):
        if i >= n:
            while q and q[0] < i - n:
                q.pop(0)
            out[i] = a[q[0]]
        while q and pick(a[q[-1]], a[i]) == a[i]:
            q.pop()
        q.append(i)
    return out


def change(c, n):
    return [100.0 * (c[i] / c[i - n] - 1) if i >= n else None for i in range(len(c))]


FUNCS = {"sma": lambda s, n: sma(s["c"], n), "ema": lambda s, n: smooth(s["c"], n, 2.0 / (n + 1)), "rsi": lambda s, n: rsi(s["c"], n), "atr": atr,
         "highest": lambda s, n: before(s["h"], n, max), "lowest": lambda s, n: before(s["l"], n, min),
         "avgvol": lambda s, n: [None] + sma(s["v"], n)[:-1], "change": lambda s, n: change(s["c"], n)}
MATH = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b if b else None}
TEST = {ast.Gt: lambda a, b: a > b, ast.GtE: lambda a, b: a >= b, ast.Lt: lambda a, b: a < b, ast.LtE: lambda a, b: a <= b, ast.Eq: lambda a, b: a == b}


def evaluate(node, s):
    """One value per day. None means "cannot know yet" (not enough days) and never counts as yes."""
    n = len(s["c"])
    if number(node) is not None:
        return [float(number(node))] * n
    if isinstance(node, ast.Name):
        return s[SERIES[node.id]]
    if isinstance(node, ast.UnaryOp):
        flip = (lambda v: not v) if isinstance(node.op, ast.Not) else (lambda v: -v)
        return [None if v is None else flip(v) for v in evaluate(node.operand, s)]
    if isinstance(node, ast.BinOp):
        f = MATH[type(node.op)]
        return [None if a is None or b is None else f(a, b) for a, b in zip(evaluate(node.left, s), evaluate(node.right, s))]
    if isinstance(node, ast.BoolOp):
        parts, stop = [evaluate(v, s) for v in node.values], isinstance(node.op, ast.Or)
        return [stop if stop in day else None if None in day else not stop for day in zip(*parts)]
    if isinstance(node, ast.Compare):
        parts = [evaluate(v, s) for v in [node.left] + node.comparators]
        fs = [TEST[type(o)] for o in node.ops]
        return [None if None in day else all(f(a, b) for f, a, b in zip(fs, day, day[1:])) for day in zip(*parts)]
    if node.func.id == "ago":
        k = period(node.args[1])
        return ([None] * k + evaluate(node.args[0], s))[:n]
    return FUNCS[node.func.id](s, period(node.args[0]))


# ---------------------------------------------------------------- trades

def parse_size(text, units, name):
    m = re.match(r"^(\d+(?:\.\d+)?)(%s)$" % units, str(text or "").strip().lower())
    if not m or float(m.group(1)) <= 0 or m.group(2) == "%" and float(m.group(1)) >= (100 if name == "--stop" else 1e4):
        raise ToolError("%s must look like %s" % (name, "2atr, 5% or none" if name == "--stop" else "2r, 10% or none"))
    return float(m.group(1)), m.group(2)


def one_trade(s, i, how, vol):
    """Buy at the open of day i. Returns the trade, or None when it cannot be placed or the data ends before the trade does."""
    if i >= len(s["c"]) or s["o"][i] <= 0:
        return None
    slip = how["slip"]
    fill = s["o"][i] * (1 + slip)
    stop = target = None
    if how["stop"]:
        x, unit = how["stop"]
        if unit == "atr" and vol[i - 1] is None:
            return None
        stop = fill - x * vol[i - 1] if unit == "atr" else fill * (1 - x / 100)
        if stop <= 0:
            return None
    if how["target"]:
        x, unit = how["target"]
        target = fill + x * (fill - stop) if unit == "r" else fill * (1 + x / 100)
    for j in range(i, i + how["hold"]):
        if j >= len(s["c"]):
            return None
        o, why, px = s["o"][j], None, None
        if stop is not None and s["l"][j] <= stop:
            why, px = "stop", min(o, stop) if j > i else stop
        elif target is not None and s["h"][j] >= target:
            why, px = "target", max(o, target) if j > i else target
        elif j == i + how["hold"] - 1:
            why, px = "time", s["c"][j]
        if why:
            px *= 1 - slip
            return {"in": i, "out": j, "day": s["d"][i], "last": s["d"][j], "why": why, "gross": px / fill - 1, "net": px / fill - 1 - cost(fill, px, how, i == j)}
    return None


def cost(fill, px, how, same_day):
    """Charges as a share of the money put in, for a trade of how["size"] rupees."""
    buy, sell = how["size"], how["size"] * px / fill
    f = nse.charges(buy, sell, how["rates"]) if same_day else nse.delivery_charges(buy, sell, how["broker"])
    return f["total"] / buy


def run_rule(data, tree, how):
    """Every trade the rule makes: one at a time per stock."""
    out = []
    for sym in sorted(data):
        s, vol, free = data[sym], atr(data[sym], 14), 0
        for i, yes in enumerate(evaluate(tree, s)):
            if yes and i >= free and i >= how["warm"]:
                t = one_trade(s, i + 1, how, vol)
                if t:
                    out.append(dict(t, symbol=sym))
                    free = t["out"]
    return sorted(out, key=lambda t: (t["day"], t["symbol"]))


def average_stock(data):
    """f(first, last) = what the average stock did from the open of the first day to the close of the last."""
    at = {sym: {d: i for i, d in enumerate(s["d"])} for sym, s in data.items()}
    memo = {}

    def f(first, last):
        if (first, last) not in memo:
            r = [s["c"][at[sym][last]] / s["o"][at[sym][first]] - 1 for sym, s in data.items() if first in at[sym] and last in at[sym] and s["o"][at[sym][first]] > 0]
            memo[(first, last)] = sum(r) / len(r) if r else 0.0
        return memo[(first, last)]
    return f


def mean(x):
    return sum(x) / float(len(x)) if x else 0.0


def judge(data, trades, how, seed=7):
    """Numbers and verdict. The lead over the average stock is judged in blocks of time, because trades on the same days are not separate proof."""
    usual, days = average_stock(data), sorted({d for s in data.values() for d in s["d"]})
    place = {d: i for i, d in enumerate(days)}
    for t in trades:
        t["lead"] = t["net"] - usual(t["day"], t["last"])
    blocks = {}
    for t in trades:
        blocks.setdefault(place[t["day"]] // max(5, how["hold"]), []).append(t["lead"])
    b = [mean(v) for v in blocks.values()]
    sd = math.sqrt(sum((x - mean(b)) ** 2 for x in b) / (len(b) - 1)) if len(b) > 1 else 0.0
    t_value = mean(b) / (sd / math.sqrt(len(b))) if sd else 0.0
    mid = days[len(days) // 2] if days else ""
    halves = [[t for t in trades if t["day"] < mid], [t for t in trades if t["day"] >= mid]]
    net, lead = mean([t["net"] for t in trades]), mean([t["lead"] for t in trades])
    rng, pool, syms = random.Random(seed), [], [s for s in sorted(data) if len(data[s]["c"]) > how["warm"] + how["hold"] + 2]
    vols = {s: atr(data[s], 14) for s in syms}
    for _ in range(4000 if syms else 0):
        s = rng.choice(syms)
        t = one_trade(data[s], rng.randrange(how["warm"] + 1, len(data[s]["c"])), how, vols[s])
        if t:
            pool.append(t["net"])
    tries = [mean(rng.choices(pool, k=min(len(trades), 2000))) for _ in range(300)] if pool and trades else []
    lucky = sum(x >= net for x in tries) / float(len(tries)) if tries else 1.0
    years = {}
    for t in trades:
        years.setdefault(t["day"][:4], []).append(t)
    good_halves = all(h and mean([t["net"] for t in h]) > 0 and mean([t["lead"] for t in h]) > 0 for h in halves)
    tests = [("enough trades", len(trades) >= NEED_TRADES, "%d, needs %d" % (len(trades), NEED_TRADES)),
             ("profit after charges", net > 0, "%+.2f%% a trade" % (100 * net)),
             ("better than the average stock on the same days", lead > 0, "%+.2f%% a trade" % (100 * lead)),
             ("that lead is not luck", t_value >= NEED_T and len(b) >= NEED_BLOCKS, "t %.1f over %d separate periods, needs %g" % (t_value, len(b), NEED_T)),
             ("both halves agree", good_halves, " and ".join("%+.2f%% (lead %+.2f%%)" % (100 * mean([t["net"] for t in h]), 100 * mean([t["lead"] for t in h])) if h else "no trades"
                                                             for h in halves)),
             ("beats random buying days", lucky <= 0.01, "random days did as well or better in %.0f%% of tries" % (100 * lucky))]
    return {"trades": len(trades), "won_pct": round(100 * mean([t["net"] > 0 for t in trades]), 1), "gross_pct": round(100 * mean([t["gross"] for t in trades]), 3),
            "net_pct": round(100 * net, 3), "lead_pct": round(100 * lead, 3), "random_pct": round(100 * mean(pool), 3), "t": round(t_value, 2),
            "worst_pct": round(100 * min([t["net"] for t in trades] or [0]), 1), "exits": {w: sum(t["why"] == w for t in trades) for w in ("stop", "target", "time")},
            "years": {y: {"trades": len(v), "net_pct": round(100 * mean([t["net"] for t in v]), 2), "lead_pct": round(100 * mean([t["lead"] for t in v]), 2)} for y, v in sorted(years.items())},
            "tests": [{"name": n, "ok": bool(ok), "detail": why} for n, ok, why in tests], "passed": all(ok for _, ok, _ in tests)}


# ---------------------------------------------------------------- data and report

def daily(chart, now, cfg):
    s = {k: [] for k in "dohlcv"}
    for i, t in enumerate(chart["t"]):
        day, row = nse.ist_of(t).date(), [chart[k][i] for k in "ohlc"]
        if None in row or min(row) <= 0 or day > now.date() or (day == now.date() and nse.trading_day(day, cfg)[0] and now.time() < nse.DAILY_DONE):
            continue
        if s["d"] and day.isoformat() <= s["d"][-1]:
            continue
        s["d"].append(day.isoformat())
        for k, v in zip("ohlc", row):
            s[k].append(float(v))
        s["v"].append(float(chart["v"][i] or 0))
    return s


def load_data(folder, now, cfg, first=None, last=None):
    if not os.path.isdir(folder or ""):
        raise ToolError("no folder %s: run lab.py get first, or save market-lab's daily price_bars there as SYMBOL.json" % folder)
    out, bad, cut = {}, [], []
    for f in sorted(os.listdir(folder)):
        m = re.match(r"^(.+?)\.json(\.gz)?$", f)
        if not m:
            continue
        try:
            s = daily(nse.get_chart(m.group(1), offline=os.path.join(folder, f)), now, cfg)
        except ToolError as e:
            bad.append("%s (%s)" % (m.group(1), e))
            continue
        jump = [i for i in range(1, len(s["c"])) if not 0.6 < s["o"][i] / s["c"][i - 1] < 1.67]
        if jump:                                       # nearly always a split or bonus the prices were not corrected for
            i = jump[-1]
            cut.append("%s opened at %.2f times the last close on %s: only the days from then on are used" % (m.group(1), s["o"][i] / s["c"][i - 1], s["d"][i]))
            s = {k: v[i:] for k, v in s.items()}
        keep = [i for i, d in enumerate(s["d"]) if (not first or d >= first) and (not last or d <= last)]
        if len(keep) > 30:
            out[m.group(1).upper()] = {k: v[keep[0]:keep[-1] + 1] for k, v in s.items()}
    if len(out) < 2:
        raise ToolError("found prices for %d stocks in %s: the test needs at least 2%s" % (len(out), folder, ". Problems: " + "; ".join(bad[:3]) if bad else ""))
    return out, bad, cut


def get_prices(a, now):
    uni = sorted(nse.load_universe(a.universe))
    syms = [nse.clean_symbol(s) for s in a.symbols] if a.symbols else random.Random(a.seed).sample(uni, min(a.limit, len(uni)))
    if not syms:
        raise ToolError("no %s: run /nse-scanner universe, or pass --symbols" % a.universe)
    done = 0
    for s in syms:
        path = os.path.join(a.data, s + ".json")
        if os.path.exists(path) and not a.again:
            done += 1
            continue
        try:
            text = nse.yahoo(nse.chart_path(s, "5y", "1d"))
            nse.parse_chart(text, s)
        except ToolError as e:
            print("  %s: %s" % (s, e))
            continue
        nse.write_text(path, text)
        done += 1
    print("%d of %d stocks saved in %s." % (done, len(syms), a.data))
    return 0 if done else 1


def report(r):
    m = r["result"]
    out = ["Rule: %s" % r["entry"], "Buy at the next open. Stop %s, target %s, out after %d days. %s a trade at %s." % (
        r["stop"], r["target"], r["hold"], inr(r["size"]), r["broker"]),
        "%d stocks, %s to %s." % (r["stocks"], r["from"], r["to"]), "",
        "%d trades, %.0f%% won. Average %+.2f%% before charges, %+.2f%% after. Worst %.0f%%. Random days: %+.2f%%." % (
            m["trades"], m["won_pct"], m["gross_pct"], m["net_pct"], m["worst_pct"], m["random_pct"]),
        "Exits: %d stop, %d target, %d time." % (m["exits"]["stop"], m["exits"]["target"], m["exits"]["time"]), ""]
    out += ["  %s  %4d trades  %+6.2f%% a trade  lead %+6.2f%%" % (y, v["trades"], v["net_pct"], v["lead_pct"]) for y, v in m["years"].items()]
    out += [""] + ["  %-4s %-48s %s" % ("ok" if t["ok"] else "NO", t["name"], t["detail"]) for t in m["tests"]]
    out += ["", "PASS: it passed every check. Now paper trade it: a pass on old prices is not a promise." if m["passed"]
            else "FAIL: do not put money on this rule."]
    if r["cut"]:
        out.append("Looks like a split or bonus the data missed: %s." % "; ".join(r["cut"][:5]))
    if r["tries"] > 1:
        out.append("This is rule %d you tried. The more you try, the more likely one passes by luck." % r["tries"])
    out.append("Weak spot: today's stock list leaves out companies that failed or were delisted, so every result here looks better than it was.")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Strategy Tester for NSE (nse-lab).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("rules")
    g, t = sub.add_parser("get"), sub.add_parser("test")
    g.add_argument("--symbols", nargs="+")
    g.add_argument("--limit", type=int, default=100, help="that many stocks picked at random from the universe")
    g.add_argument("--universe", default="nse/universe.txt")
    g.add_argument("--seed", type=int, default=7)
    g.add_argument("--again", action="store_true")
    t.add_argument("--rule", choices=sorted(RULES))
    t.add_argument("--entry", help="your own rule, in quotes")
    t.add_argument("--stop", default="2atr", help="2atr, 5%% or none")
    t.add_argument("--target", default="2r", help="2r, 10%% or none")
    t.add_argument("--hold", type=int, default=20, help="most trading days to hold")
    t.add_argument("--size", type=float, default=10000, help="rupees in each trade")
    t.add_argument("--from", dest="first")
    t.add_argument("--to", dest="last")
    t.add_argument("--json", action="store_true")
    t.add_argument("--log", default="nse/lab.json")
    for p in (g, t):
        p.add_argument("--data", default="nse/lab-data")
        p.add_argument("--config", default="nse/config.json")
        p.add_argument("--now")
    a = ap.parse_args(argv)
    if a.cmd == "rules":
        print("Built in:\n" + "\n".join("  %-16s %-62s %s" % (k, v[0], v[1]) for k, v in sorted(RULES.items())))
        print("Words for your own rule:\n" + "\n".join("  %-34s %s" % kv for kv in WORDS.items()))
        return 0
    now, cfg = nse.parse_now(a.now), nse.load_config(a.config)
    if a.cmd == "get":
        return get_prices(a, now)
    if bool(a.rule) == bool(a.entry):
        raise ToolError("give --rule or --entry, one of them")
    if not 1 <= a.hold <= 260 or a.size <= 0:
        raise ToolError("--hold must be 1 to 260 days and --size above 0")
    for d in (a.first, a.last):
        if d and not re.match(r"^\d{4}-\d\d-\d\d$", d):
            raise ToolError("--from and --to must look like 2024-01-31")
    text = " ".join((a.entry or RULES[a.rule][0]).split())
    tree = parse_rule(text)
    stop = None if a.stop == "none" else parse_size(a.stop, "atr|%", "--stop")
    target = None if a.target == "none" else parse_size(a.target, "r|%", "--target")
    if target and target[1] == "r" and not stop:
        raise ToolError("a target in R needs a stop")
    how = {"stop": stop, "target": target, "hold": a.hold, "size": a.size, "broker": cfg["broker"], "rates": cfg["charges"],
           "slip": float(cfg.get("slippage_pct") or 0) / 100, "warm": 20}
    data, bad, cut = load_data(a.data, now, cfg, a.first, a.last)
    res = {"entry": text, "stop": a.stop, "target": a.target, "hold": a.hold, "size": a.size, "broker": cfg["broker"], "stocks": len(data),
           "from": min(s["d"][0] for s in data.values()), "to": max(s["d"][-1] for s in data.values()), "unreadable": bad, "cut": cut}
    res["result"] = judge(data, run_rule(data, tree, how), how)
    log = nse.read_json(a.log, "log", False) or {"tried": []}
    mine = {k: res[k] for k in ("entry", "stop", "target", "hold")}
    if not any(all(x.get(k) == v for k, v in mine.items()) for x in log["tried"]):
        log["tried"].append(dict(mine, at=nse.stamp(now), net_pct=res["result"]["net_pct"], t=res["result"]["t"], passed=res["result"]["passed"]))
        nse.write_json(a.log, log)
    res["tries"] = len(log["tried"])
    print(json.dumps(res, indent=2, ensure_ascii=False) if a.json else "\n".join(report(res) + (["Could not read: %s." % "; ".join(bad[:5])] if bad else [])))
    return 0 if res["result"]["passed"] else 1


if __name__ == "__main__":
    nse.run(main)
