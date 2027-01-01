"""Runs every tool on saved or made-up data and returns what it printed. Needs no network.

    python3 docs/demo.py              # print everything
    python3 docs/demo.py entry-hit    # print one step

The guides in docs/skills quote these outputs and make_gifs.py draws them. tests/test_docs.py fails when a guide quotes
something a tool no longer prints.

What is real: RELIANCE's 5-minute prices on 31 December 2026, TCS's quarterly profits (Yahoo) and HDFC Bank's results date.
What is made up: everything called DEMO or EXAMPLE, the 45 earlier sessions behind the Time Machine, and the portfolio.
"""
import datetime
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, "tests", "fixtures")
TOOLS = {"scanner": "scan", "news": "news", "entry": "entry", "exit": "exit", "timemachine": "timemachine", "budget": "size", "risk": "check",
         "broker": "ticket", "alerts": "alerts", "analyst": "facts", "insider": "insider", "events": "events", "diary": "diary",
         "portfolio": "portfolio", "lab": "lab"}
DAY = "2026-12-31 "
START = 1798688700                                          # 31 Dec 2026, 9:15 AM in India

UNIVERSE = "# SYMBOL|Name|Band %|ISIN\nEXSTEEL|Example Steel Ltd.||X1\nEXBANK|Example Bank Ltd.||X2\nEXPOWER|Example Power Ltd.||X3\nRELIANCE|Reliance Industries Ltd.||X4\n"
NEWS = (("Example Steel Limited", "Board Meeting Intimation", "Board meeting on 4 January 2027 to consider financial results", "31-Dec-2026 08:40:00"),
        ("Example Bank Limited", "Copy of Newspaper Publication", "Newspaper advertisement", "31-Dec-2026 08:20:00"),
        ("Another Example Limited", "Updates", "A company you do not watch", "31-Dec-2026 08:10:00"),
        ("Example Power Limited", "Resignation", "Resignation of the Chief Financial Officer", "30-Dec-2026 19:30:00"),
        ("Example Power Limited", "Updates", "Loss of share certificate", "30-Dec-2026 08:00:00"))
DEALS = """Date,Symbol,Security Name,Client Name,Buy/Sell,Quantity Traded,Trade Price / Wght. Avg. Price,Remarks
30-DEC-2026,EXSTEEL,Example Steel Limited,DEMO TRADING FIRM,BUY,341454,761.49,-
30-DEC-2026,EXSTEEL,Example Steel Limited,DEMO TRADING FIRM,SELL,341000,762.10,-
30-DEC-2026,EXSTEEL,Example Steel Limited,DEMO PENSION FUND,BUY,196819,772.34,-
30-DEC-2026,EXPOWER,Example Power Limited,DEMO FAMILY TRUST,SELL,410000,188.20,-
"""


def write(path, text):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text if isinstance(text, str) else json.dumps(text))


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def chart(sym, rows, prev, step="5m"):
    t, o, h, l, c, v = zip(*rows)
    return {"chart": {"result": [{"meta": {"currency": "INR", "symbol": sym + ".NS", "regularMarketPrice": c[-1], "regularMarketTime": t[-1] + 300,
            "previousClose": prev, "chartPreviousClose": prev, "regularMarketVolume": sum(v), "dataGranularity": step},
            "timestamp": list(t), "indicators": {"quote": [{"open": o, "high": h, "low": l, "close": c, "volume": v}]}}], "error": None}}


def demo_stock(i, breaks):
    """A made-up morning: five minutes a bar, closing above its opening range or not."""
    r, p, rows = random.Random(i), 200.0 + 55 * i, []
    base = p
    for k in range(8):
        move = (.0035 if breaks and k == 5 else 0) + r.gauss(0, .0007)
        c = p * (1 + move)
        if not breaks and k > 2:
            c = min(c, base * 1.0005)
        rows.append((START + 300 * k, round(p, 1), round(max(p, c) * 1.0006, 1), round(min(p, c) * .9994, 1), round(c, 1), 400000))
        p = c
    return chart("DEMO%02d" % i, rows, base)


def demo_years(seed, n=900):
    """Made-up daily prices with no pattern in them at all: a coin flipped every day."""
    r, p, rows, d = random.Random(seed), 100.0 + seed, [], datetime.date(2023, 5, 1)
    while len(rows) < n:
        d += datetime.timedelta(days=1)
        if d.weekday() > 4:
            continue
        o = p * (1 + r.gauss(0, .003))
        c = o * (1 + r.gauss(.0004, .015))
        rows.append([d.isoformat(), round(o, 2), round(max(o, c) * 1.004, 2), round(min(o, c) * .996, 2), round(c, 2), 100000 + int(r.random() * 90000)])
        p = c
    return {"sym": "DEMO%02d" % seed, "interval": "1d", "columns": ["start", "open", "high", "low", "close", "volume"], "candles": rows}


def demo_daily(name, seed, shared, price):
    """Ninety made-up days that follow a shared mood more or less closely. Ends on 31 December 2026."""
    r, mood, p, rows = random.Random(seed), random.Random(99), price * .9, []
    for i in range(90):
        p *= 1 + shared * mood.gauss(0, .012) + (1 - shared) * r.gauss(0, .012)
        rows.append((START - 86400 * (89 - i), p, p, p, round(p, 2), 1000))
    return chart(name, rows, price, "1d")


def at_time(clock):
    """RELIANCE's real chart as it stood at that minute: the last finished bar is the latest price."""
    doc = load(os.path.join(FX, "RELIANCE.json"))
    r = doc["chart"]["result"][0]
    h, m = map(int, clock.split(":"))
    n = ((h - 9) * 60 + m - 15) // 5
    r["timestamp"] = r["timestamp"][:n]
    q = r["indicators"]["quote"][0]
    for k in q:
        q[k] = q[k][:n]
    r["meta"].update(regularMarketPrice=q["close"][-1], regularMarketTime=r["timestamp"][-1] + 300)
    return doc


def collect():
    """{step: (the command as a user would type it, what the tool printed)}"""
    out, home, old = OrderedDict(), tempfile.mkdtemp(prefix="nse-demo-"), os.getcwd()

    def run(step, skill, *args, **k):
        script = os.path.join(ROOT, "skills", "nse-" + skill, TOOLS[skill] + ".py")
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        p = subprocess.run([sys.executable, script] + [str(a) for a in args] + [str(a) for a in k.get("hidden", ())],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        shown = " ".join('"%s"' % a if " " in str(a) or "<" in str(a) else str(a) for a in args)
        out[step] = ("%s.py %s" % (TOOLS[skill], shown), p.stdout.decode("utf-8").rstrip())

    def now(t):
        return ("--now", t if len(t) > 5 else DAY + t)

    try:
        # one real trade from the scan to the result, with the clock pinned to 31 December 2026
        os.chdir(home)
        write("news.xml", "<rss><channel>%s</channel></rss>" % "".join(
            "<item><title>%s</title><link>https://example.com/%d.pdf</link><description>%s |SUBJECT: %s</description><pubDate>%s</pubDate></item>"
            % (n, i, t, s, d) for i, (n, s, t, d) in enumerate(NEWS)))
        run("universe", "scanner", "universe", hidden=("--file", os.path.join(FX, "sec_list.csv"), "--index-file", os.path.join(FX, "nifty500.csv")))
        write("nse/universe.txt", UNIVERSE)
        for i in range(1, 25):
            write("charts/DEMO%02d.json" % i, demo_stock(i, i in (7, 18)))
        shutil.copy(os.path.join(FX, "RELIANCE.json"), "charts/RELIANCE.json")
        names = ",".join(["RELIANCE"] + ["DEMO%02d" % i for i in range(1, 25)])
        run("scan-orb", "scanner", "orb", hidden=("--symbols", names, "--offline", "charts", "--min-value-cr", "1") + now("09:46"))
        os.remove("nse/watchlist.json")
        run("news", "news", "--symbols", "EXSTEEL", "EXBANK", "EXPOWER", hidden=("--file", "news.xml", "--no-prices") + now("09:30"))
        for t in ("09:41", "09:46"):
            run({"09:41": "entry-wait", "09:46": "entry-hit"}[t], "entry", "check", "RELIANCE", "--write", hidden=("--offline", FX) + now(t))
        run("diary-write", "diary", "write", "RELIANCE", "--why", "broke the morning range on double volume", "--wrong-if",
            "it falls back under the middle of the range", "--stop", "1219.30", hidden=now("09:46"))
        run("exit", "exit", "plan", "--write", hidden=now("09:46"))
        run("timemachine", "timemachine", "run", "--write", hidden=("--offline", os.path.join(FX, "DEMO-60d.json")) + now("09:46"))
        run("budget", "budget", "--write", hidden=now("09:46"))
        run("risk-pass", "risk", hidden=now("09:46"))
        orders = load("nse/orders.json")
        orders["orders"][0].update(stop_loss=None, qty=90)
        write("bad.json", orders)
        run("risk-block", "risk", hidden=("--orders", "bad.json", "--no-write") + now("09:46"))
        run("ticket", "broker", "show", hidden=now("09:46"))
        run("ticket-ok", "broker", "approve", "--index", 1, "--reply", "ok", hidden=now("09:46"))
        run("ticket-yes", "broker", "approve", "--index", 1, "--reply", "yes", hidden=now("09:46"))
        run("paper", "broker", "paper", "--index", 1, hidden=now("09:46"))
        run("alerts-add", "alerts", "add", "--from-plan", hidden=now("09:46"))
        for t in ("10:00", "11:42"):
            write("live/RELIANCE.json", at_time(t))
            run({"10:00": "alerts-quiet", "11:42": "alerts-ring"}[t], "alerts", "check", hidden=("--offline", "live") + now(t))
        run("clock", "alerts", "clock", hidden=now("09:46"))
        run("paper-update", "broker", "paper-update", hidden=("--offline", FX) + now("15:20"))
        run("paper-report", "broker", "paper-report", hidden=now("15:20"))
        run("diary-import", "diary", "import", hidden=now("15:30"))
        run("diary-lesson", "diary", "lesson", 1, "a third of the loss was charges", hidden=now("15:30"))
        run("diary-review", "diary", "review", "--by", "hour", hidden=now("15:30"))

        # the skills that stand on their own
        run("analyst", "analyst", "TCS", hidden=("--offline", os.path.join(FX, "TCS-results.json")))
        write("deals.csv", DEALS)
        write("none.csv", DEALS.split("\n")[0] + "\n")
        run("deals", "insider", "deals", hidden=("--bulk-file", "deals.csv", "--block-file", "none.csv"))
        with open(os.path.join(FX, "insider.xml"), encoding="utf-8") as fh:
            write("filing.xml", fh.read().replace("RELTD", "EXPOWER").replace("Ravindra Energy", "Example Power"))
        run("insider-read", "insider", "read", "filing.xml")
        run("events-add", "events", "add", "HDFCBANK", "2027-01-16", "--what", "Q3 results", hidden=now("2027-01-15 10:00"))
        for n in (1, 3):
            run("events-%d" % n, "events", "check", "HDFCBANK", "--days", n, hidden=now("2027-01-15 10:00"))
        run("events-market", "events", "market", "--days", 30, hidden=now("2027-01-15 10:00"))

        os.makedirs("folio")
        os.chdir("folio")
        for i, (name, shared, price) in enumerate((("EXBANK", .75, 1010), ("EXFINANCE", .7, 900), ("EXSTEEL", 0, 745), ("NIFTYBEES", .4, 280))):
            write("daily/%s.json" % name, demo_daily(name, i, shared, price))
        for a in (("EXBANK", 30, 980, "--stop", 930, "--sector", "Financial Services"), ("EXFINANCE", 12, 870, "--sector", "Financial Services"),
                  ("EXSTEEL", 10, 760, "--stop", 700, "--sector", "Metals"), ("NIFTYBEES", 90, 270, "--fund", "index")):
            run("folio-add", "portfolio", "add", a[0], "--qty", a[1], "--price", a[2], *a[3:])
        run("folio-cash", "portfolio", "cash", 15000)
        run("portfolio", "portfolio", "check", hidden=("--offline", "daily", "--price", "EXBANK=1010", "--price", "EXFINANCE=900", "--price", "EXSTEEL=745", "--price", "NIFTYBEES=280") + now("15:45"))
        run("cost", "portfolio", "cost", "NIFTYBEES", "--qty", 20, "--price", 270)
        os.chdir(home)

        os.makedirs("lab")
        os.chdir("lab")
        for i in range(1, 41):
            write("nse/lab-data/DEMO%02d.json" % i, demo_years(i))
        run("lab-rules", "lab", "rules")
        run("lab", "lab", "test", "--rule", "breakout", hidden=now("2027-01-01 10:00"))
    finally:
        os.chdir(old)
        shutil.rmtree(home, ignore_errors=True)
    return out


if __name__ == "__main__":
    want = sys.argv[1:]
    for step, (cmd, text) in collect().items():
        if not want or step in want:
            print("== %s\n$ %s\n%s\n" % (step, cmd, text))
