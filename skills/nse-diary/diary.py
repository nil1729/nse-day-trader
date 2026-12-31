#!/usr/bin/env python3
"""Trade Diary for nse-diary: why you bought, what would prove you wrong, and what your own record says.

    python3 diary.py write RELIANCE --why "broke the morning high on 3x volume" --wrong-if "it falls back under 1220"
    python3 diary.py import                             # brings in the finished paper trades and joins them to your notes
    python3 diary.py close 4 --exit 1240.5 --lesson "sold too early"      # a trade made outside this pack
    python3 diary.py lesson 4 "do not chase after 1 PM"
    python3 diary.py list
    python3 diary.py review --by hour                   # all, setup, hour, weekday, exit, symbol, reason

Everything stays in nse/diary.json on your computer. Results are always after charges.
"""
import argparse
import datetime
import json

import nse
from nse import ToolError, inr

DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
FEW = 30


def sentence(text, what):
    t = " ".join(str(text or "").split())
    if len(t.split()) < 3:
        raise ToolError("%s needs a real sentence, not %r" % (what, t))
    return t[:400]


def close_trade(t, price, at, cfg):
    if t["status"] == "closed":
        raise ToolError("trade %d is already closed" % t["id"])
    if not (t.get("fill") and t.get("qty")):
        raise ToolError("trade %d has no price and quantity: write it again with --entry and --qty" % t["id"])
    buy, sell = t["qty"] * t["fill"], t["qty"] * price
    same_day = t["date"] == at.date().isoformat()
    fees = nse.charges(buy, sell, cfg["charges"]) if same_day else nse.delivery_charges(buy, sell, cfg["broker"])
    t.update(status="closed", exit=price, exit_at=nse.stamp(at), charges=fees["total"], pnl=round(sell - buy - fees["total"], 2), exit_why=t.get("exit_why") or "by hand")
    risk = t["qty"] * (t["fill"] - t["stop"]) if t.get("stop") else 0
    t["r_net"] = round(t["pnl"] / risk, 2) if risk > 0 else None
    return t


def bring_in(diary, book):
    """Copies finished paper trades in once each. A note written for the same stock on the same day is joined to the trade."""
    new = joined = 0
    have = {t.get("paper_id") for t in diary["trades"]}
    for p in book.get("trades", []):
        key = "%s-%s" % (p.get("date"), p.get("id"))
        if p.get("status") != "closed" or key in have:
            continue
        note = next((t for t in diary["trades"] if t["status"] == "open" and t["symbol"] == p["symbol"] and t["date"] == p["date"] and not t.get("paper_id")), None)
        if note is None:
            note = {"id": 1 + max([t["id"] for t in diary["trades"]] or [0]), "symbol": p["symbol"], "date": p["date"], "why": None, "wrong_if": None}
            diary["trades"].append(note)
        else:
            joined += 1
        note.update({k: p.get(k) for k in ("qty", "fill", "stop", "target", "exit", "exit_at", "exit_why", "charges", "pnl", "r_net")})
        note.update(status="closed", paper_id=key, setup=note.get("setup") or p.get("setup"), bought_at=p.get("fill_at") or p.get("placed_at"))
        new += 1
    return new, joined


def group_of(t, by):
    if by == "setup":
        return t.get("setup") or "not named"
    if by == "hour":
        at = nse.parse_stamp(t.get("bought_at"))
        return "%02d:00 to %02d:00" % (at.hour, at.hour + 1) if at else "time unknown"
    if by == "weekday":
        return DAYS[datetime.date.fromisoformat(t["date"]).weekday()]
    if by == "exit":
        return t.get("exit_why") or "unknown"
    if by == "symbol":
        return t["symbol"]
    if by == "reason":
        return "reason written before" if t.get("why") else "no reason written"
    return "all trades"


def stats(ts):
    won, lost = [t["pnl"] for t in ts if t["pnl"] > 0], [t["pnl"] for t in ts if t["pnl"] <= 0]
    rs = [t["r_net"] for t in ts if t.get("r_net") is not None]
    return {"trades": len(ts), "won": len(won), "net": round(sum(won) + sum(lost), 2), "charges": round(sum(t.get("charges") or 0 for t in ts), 2),
            "avg_win": round(sum(won) / len(won), 2) if won else None, "avg_loss": round(sum(lost) / len(lost), 2) if lost else None,
            "avg_r": round(sum(rs) / len(rs), 2) if rs else None}


def review(diary, by):
    done = [t for t in diary["trades"] if t["status"] == "closed"]
    if not done:
        return ["No finished trades yet. Paper trade with /nse-broker, then run diary.py import."]
    groups = {}
    for t in done:
        groups.setdefault(group_of(t, by), []).append(t)
    rows = [(k, stats(v)) for k, v in groups.items()]
    rows.sort(key=lambda r: DAYS.index(r[0]) if by == "weekday" else r[0] if by == "hour" else -r[1]["net"])
    out = ["%-24s %6s %5s %11s %9s %9s %9s %7s" % ("After charges", "trades", "won", "result", "charges", "avg win", "avg loss", "avg R")]
    money = lambda v: inr(v, False) if v is not None else "-"
    for k, s in rows:
        out.append("%-24s %6d %4.0f%% %11s %9s %9s %9s %7s%s" % (k[:24], s["trades"], 100.0 * s["won"] / s["trades"], money(s["net"]), money(s["charges"]),
                   money(s["avg_win"]), money(s["avg_loss"]), "%+.2f" % s["avg_r"] if s["avg_r"] is not None else "-", "  few" if s["trades"] < FEW else ""))
    a = stats(done)
    out.append("")
    if a["avg_win"] and a["avg_loss"]:
        need = 100.0 * -a["avg_loss"] / (a["avg_win"] - a["avg_loss"])
        out.append("With your average win and loss you need to win %.0f%% of trades to break even. You win %.0f%%." % (need, 100.0 * a["won"] / a["trades"]))
    before = a["net"] + a["charges"]
    if a["net"] <= 0 < before:
        out.append("Charges turned a profit of %s into a loss of %s." % (money(before), money(-a["net"])))
    blank = sum(1 for t in done if not t.get("why"))
    if blank:
        out.append("%d of %d trades have no reason written down." % (blank, len(done)))
    if any(s["trades"] < FEW for _, s in rows):
        out.append("\"few\" = under %d trades: luck decides groups that small. Do not change your rules because of them." % FEW)
    return out


def line(t):
    out = "#%-3d %s %-12s %s" % (t["id"], t["date"], t["symbol"], t["status"])
    if t["status"] == "closed":
        out += ", %s%s after charges (%s)" % ("+" if t["pnl"] >= 0 else "", inr(t["pnl"], True), t.get("exit_why"))
    for k, name in (("why", "why"), ("wrong_if", "wrong if"), ("lesson", "lesson")):
        if t.get(k):
            out += "\n       %s: %s" % (name, t[k])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Trade Diary for NSE (nse-diary).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("write", help="before you buy")
    w.add_argument("symbol")
    w.add_argument("--why", required=True)
    w.add_argument("--wrong-if", required=True)
    w.add_argument("--setup")
    w.add_argument("--date", help="default today")
    for f in ("entry", "stop", "target"):
        w.add_argument("--" + f, type=float)
    w.add_argument("--qty", type=int)
    i = sub.add_parser("import")
    i.add_argument("--book", default="nse/state/paper.json")
    c = sub.add_parser("close")
    c.add_argument("id", type=int)
    c.add_argument("--exit", type=float, required=True)
    c.add_argument("--lesson")
    n = sub.add_parser("lesson")
    n.add_argument("id", type=int)
    n.add_argument("text")
    li, r = sub.add_parser("list"), sub.add_parser("review")
    li.add_argument("--last", type=int, default=20)
    r.add_argument("--by", choices=("all", "setup", "hour", "weekday", "exit", "symbol", "reason"), default="all")
    r.add_argument("--json", action="store_true")
    for p in (w, i, c, n, li, r):
        p.add_argument("--diary", default="nse/diary.json")
        p.add_argument("--config", default="nse/config.json")
        p.add_argument("--now")
    a = ap.parse_args(argv)
    now, cfg = nse.parse_now(a.now), nse.load_config(a.config)
    d = nse.read_json(a.diary, "diary", False) or {"trades": []}
    if a.cmd in ("close", "lesson"):
        t = next((x for x in d["trades"] if x["id"] == a.id), None)
        if t is None:
            raise ToolError("there is no trade %d in %s" % (a.id, a.diary))
    if a.cmd == "write":
        for name in ("entry", "stop", "target", "qty"):
            if getattr(a, name) is not None and getattr(a, name) <= 0:
                raise ToolError("--%s must be above 0" % name)
        if a.entry and a.stop and a.stop >= a.entry:
            raise ToolError("the stop must be below the entry")
        try:
            day = datetime.date.fromisoformat(a.date).isoformat() if a.date else now.date().isoformat()
        except ValueError:
            raise ToolError("--date must look like 2027-01-12")
        t = {"id": 1 + max([x["id"] for x in d["trades"]] or [0]), "symbol": nse.clean_symbol(a.symbol), "date": day, "status": "open", "written_at": nse.stamp(now),
             "why": sentence(a.why, "--why"), "wrong_if": sentence(a.wrong_if, "--wrong-if"), "setup": a.setup, "fill": a.entry, "stop": a.stop, "target": a.target, "qty": a.qty}
        d["trades"].append(t)
        print(line(t))
        if not a.stop:
            print("  No stop written. \"Wrong if\" should also be a price: /nse-exit sets one.")
    elif a.cmd == "import":
        new, joined = bring_in(d, nse.read_json(a.book, "paper book (paper trade with /nse-broker first)"))
        print("Brought in %d finished paper trades, %d joined to a note you wrote. The diary has %d trades." % (new, joined, len(d["trades"])))
    elif a.cmd == "close":
        if a.exit <= 0:
            raise ToolError("--exit must be above 0")
        close_trade(t, a.exit, now, cfg)
        t["lesson"] = a.lesson or t.get("lesson")
        print(line(t))
    elif a.cmd == "lesson":
        t["lesson"] = sentence(a.text, "the lesson")
        print(line(t))
    elif a.cmd == "list":
        print("\n".join(line(t) for t in d["trades"][-max(1, a.last):]) or "The diary is empty.")
        return 0
    else:
        if a.json:
            g = {}
            for t in d["trades"]:
                if t["status"] == "closed":
                    g.setdefault(group_of(t, a.by), []).append(t)
            print(json.dumps({k: stats(v) for k, v in g.items()}, indent=2, ensure_ascii=False))
        else:
            print("\n".join(review(d, a.by)))
        return 0
    nse.write_json(a.diary, d)
    return 0


if __name__ == "__main__":
    nse.run(main)
