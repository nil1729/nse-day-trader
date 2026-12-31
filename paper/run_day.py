#!/usr/bin/env python3
"""Paper-trades one finished day with the real skills, step by step, as if it were live. No orders, no money.

    python3 paper/run_day.py --store STORE --work WORK --day 2027-01-01
    python3 paper/run_day.py --store STORE --work WORK --from 2026-12-17 --to 2026-12-31

STORE holds bars.json   {symbol: {day: [[slot, open, high, low, close], ...]}}   5-minute bars, slot 0 = 9:15
           daily.json  {symbol: {day: [close, volume]}}                          for how much a stock trades
           nifty.json  {day: [[slot, open, high, low, close], ...]}
WORK keeps the paper account between days (WORK/nse) and the results (WORK/journal.json, WORK/journal.md).

Every 5 minutes from 9:36 to 14:26 it runs the scanner on the bars finished by then, takes the most traded stock that
broke out on that very bar, and passes it through entry, exit, budget, risk and broker. At most the config's trades a day.
A day is written once: running it again changes nothing. The rule is fixed in PLAN.md and is not tuned along the way.
"""
import argparse
import contextlib
import datetime
import importlib.util
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "nse-scanner"))
import nse  # noqa: E402


def load(skill, name):
    s = importlib.util.spec_from_file_location("p_" + name, os.path.join(ROOT, "skills", "nse-" + skill, name + ".py"))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


scan, entry, exitp = load("scanner", "scan"), load("entry", "entry"), load("exit", "exit")
size, risk, ticket, alerts = load("budget", "size"), load("risk", "check"), load("broker", "ticket"), load("alerts", "alerts")


def tool(mod, *argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = mod.main([str(a) for a in argv])
        except nse.ToolError as e:
            return 1, out.getvalue(), str(e)
    return code, out.getvalue(), err.getvalue()


class Store(object):
    def __init__(self, folder):
        self.folder = folder
        self.bars, self.daily, self.nifty = (nse.read_json(os.path.join(folder, n), n) for n in ("bars.json", "daily.json", "nifty.json"))

    def days(self):
        return sorted(self.nifty)

    def before(self, day):
        past = [d for d in self.days() if d < day]
        return past[-1] if past else None

    def turnover(self, sym, day):
        """Average shares a day over the 20 sessions BEFORE this one."""
        v = [x[1] for d, x in sorted(self.daily.get(sym, {}).items()) if d < day][-20:]
        return sum(v) / len(v) if len(v) >= 10 else 0

    def chart(self, sym, day, now):
        """The answer Yahoo would give for this stock at `now`: finished bars of the day, nothing later."""
        rows = [(nse.ts_of(nse.slot_time(datetime.date.fromisoformat(day), b[0])), b) for b in self.bars[sym].get(day, [])]
        rows = [(t, b) for t, b in rows if nse.ist_of(t) + datetime.timedelta(minutes=5) <= now]
        prev_day = self.before(day)
        prev = self.bars[sym].get(prev_day, []) if prev_day else []
        prev = prev[-1][4] if prev else None
        col = lambda i: [b[i] for _, b in rows]
        meta = {"symbol": sym + ".NS", "regularMarketPrice": rows[-1][1][4] if rows else None, "previousClose": prev, "chartPreviousClose": prev,
                "regularMarketTime": nse.ts_of(now), "regularMarketVolume": int(self.turnover(sym, day) * len(rows) / 75.0)}
        return {"chart": {"error": None, "result": [{"meta": meta, "timestamp": [t for t, _ in rows], "indicators": {"quote": [
            {"open": col(1), "high": col(2), "low": col(3), "close": col(4), "volume": [0] * len(rows)}]}}]}}

    def nifty_move(self, day):
        prev = self.before(day)
        return None if not prev else round(100 * (self.nifty[day][-1][4] / self.nifty[prev][-1][4] - 1), 2)


def one_day(store, day, note):
    """Runs inside WORK. Returns the day's journal entry."""
    cfg = nse.load_config()
    if not cfg["paper"]:
        raise nse.ToolError("the config says live: this runner only works on a paper account")
    syms = sorted(s for s in store.bars if len(store.bars[s].get(day, [])) >= 72)
    if len(syms) < 100:
        raise nse.ToolError("only %d stocks have bars for %s: not a usable day" % (len(syms), day))
    d0, taken, log = datetime.date.fromisoformat(day), 0, []
    last_entry = nse.parse_clock(cfg["no_entries_after"])

    def feed(now):
        for s in syms:
            nse.write_json("feed/%s.json" % s, store.chart(s, day, now))

    for slot in range(4, 72):
        now = nse.slot_time(d0, slot) + datetime.timedelta(minutes=1)
        if now.time() > last_entry:
            break
        stamp = now.strftime("%Y-%m-%d %H:%M")
        feed(now)
        if os.path.exists("nse/state/paper.json"):
            tool(ticket, "paper-update", "--now", stamp, "--offline", "feed")
        code, out, err = tool(scan, "orb", "--offline", "feed", "--now", stamp, "--json", "--no-write", "--max-confirm", 0)
        try:
            hits = [h for h in json.loads(out)["hits"] if h["bar_index"] == slot - 1]
        except ValueError:
            note("scanner failed at %s: %s" % (stamp, err or out))
            continue
        if not hits or taken >= cfg["max_trades_per_day"] or now.time() < nse.parse_clock(cfg["no_entries_before"]):
            continue
        sym = max(hits, key=lambda h: h["traded_value_cr"])["symbol"]
        if os.path.exists("nse/orders.json"):
            os.remove("nse/orders.json")
        steps = ((entry, ("check", sym, "--now", stamp, "--offline", "feed", "--write")), (exitp, ("plan", "--now", stamp, "--write")),
                 (alerts, ("quote", sym, "--write", "--offline", "feed", "--now", stamp)), (size, ("--now", stamp, "--write")),
                 (risk, ("--now", stamp)), (ticket, ("approve", "--index", 1, "--reply", "yes", "--now", stamp)),
                 (ticket, ("paper", "--index", 1, "--now", stamp)))
        for mod, argv in steps:
            code, out, err = tool(mod, *argv)
            if code != 0:
                why = err.strip() or next((x.strip() for x in out.splitlines() if x.startswith("No order") or x.strip().startswith("- ")), "refused")
                log.append({"at": nse.hm(now), "symbol": sym, "skipped_by": mod.__name__[2:], "why": why[:160]})
                break
        else:
            taken += 1
    end = datetime.datetime.combine(d0, datetime.time(15, 20))
    feed(end)
    if os.path.exists("nse/state/paper.json"):
        tool(ticket, "paper-update", "--now", end.strftime("%Y-%m-%d %H:%M"), "--offline", "feed")
    book = [t for t in (nse.read_json("nse/state/paper.json", "book", False) or {"trades": []})["trades"] if t["date"] == day]
    stuck = [t["symbol"] for t in book if t["status"] not in ("closed", "expired")]
    if stuck:
        note("still open after the close: %s" % ", ".join(stuck))
    done = [t for t in book if t["status"] == "closed"]
    cash = (nse.read_json(nse.portfolio_file(cfg), "portfolio", False) or {"cash": float(cfg["budget"])})["cash"]
    keep = ("symbol", "qty", "fill", "stop", "target", "exit", "exit_why", "charges", "pnl", "r_net")
    return {"day": day, "stocks": len(syms), "trades": [{k: t.get(k) for k in keep} for t in done], "never_filled": [t["symbol"] for t in book if t["status"] == "expired"],
            "skipped": log, "charges": round(sum(t["charges"] for t in done), 2), "net": round(sum(t["pnl"] for t in done), 2), "account": cash,
            "nifty_pct": store.nifty_move(day), "version": nse.VERSION}


def table(journal, start, goal=1000):
    rows = ["| Day | Trades | Won | Charges | Profit or loss | Account | Nifty that day |", "|---|---|---|---|---|---|---|"]
    for j in journal:
        rows.append("| %s | %d | %d | %s | %s%s | %s | %s |" % (
            j["day"], len(j["trades"]), sum(t["pnl"] > 0 for t in j["trades"]), nse.inr(j["charges"], False), "+" if j["net"] > 0 else "",
            nse.inr(j["net"], False), nse.inr(j["account"], False), "" if j["nifty_pct"] is None else "%+.2f%%" % j["nifty_pct"]))
    net = [j["net"] for j in journal]
    all_t = [t for j in journal for t in j["trades"]]
    hold = 1.0
    for j in journal:
        hold *= 1 + (j["nifty_pct"] or 0) / 100
    rows += ["", "%d days: %s%s in total, %s a day on average. %d of %d trades made money. Charges %s." % (
        len(net), "+" if sum(net) > 0 else "", nse.inr(sum(net), False), nse.inr(sum(net) / len(net), False), sum(t["pnl"] > 0 for t in all_t), len(all_t),
        nse.inr(sum(j["charges"] for j in journal), False)),
        "%sDays that lost money: %d. Worst day %s." % ("Days that made %s or more: %d. " % (nse.inr(goal, False), sum(n >= goal for n in net)) if goal else "",
                                                       sum(n < 0 for n in net), nse.inr(min(net), False)),
        "The same %s left in Nifty over these days: %s%s, before costs." % (nse.inr(start, False), "+" if hold > 1 else "", nse.inr(start * (hold - 1), False))]
    return "\n".join(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Paper-trade finished days with the real skills. Never places an order.")
    ap.add_argument("--store", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--day")
    ap.add_argument("--from", dest="first")
    ap.add_argument("--to", dest="last")
    a = ap.parse_args(argv)
    store = Store(os.path.abspath(a.store))
    want = [a.day] if a.day else [d for d in store.days() if (a.first or "") <= d <= (a.last or "9")]
    if not want or any(d not in store.nifty for d in want):
        raise nse.ToolError("no saved bars for %s" % (a.day or "those days"))
    os.makedirs(os.path.join(a.work, "nse"), exist_ok=True)
    os.chdir(a.work)
    journal = (nse.read_json("journal.json", "journal", False) or {"days": []})["days"]
    for day in want:
        if any(j["day"] == day for j in journal):
            print("%s is already in the journal: left as it is." % day)
            continue
        if journal and day < journal[-1]["day"]:
            raise nse.ToolError("%s comes before the last journal day %s: days are added in order" % (day, journal[-1]["day"]))
        problems = []
        j = one_day(store, day, problems.append)
        journal.append(dict(j, problems=problems))
        nse.write_json("journal.json", {"days": journal})
        for p in problems:
            print("PROBLEM %s: %s" % (day, p))
    text = table(journal, float(nse.load_config()["budget"]), nse.num(nse.load_config()["daily_goal_inr"]))
    nse.write_text("journal.md", text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    nse.run(main)
