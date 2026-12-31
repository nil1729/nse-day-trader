"""Tests for version 1.3: broker charges, loss pauses, events, diary, portfolio and the strategy tester."""
import contextlib, datetime, io, json, os, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
from test_pack import nse, load, risk, size, tm, ticket, order, CFG  # noqa: E402
events, diary, folio, lab = load("events", "events"), load("diary", "diary"), load("portfolio", "portfolio"), load("lab", "lab")
D = datetime.date
def at(t): return nse.parse_now(t)
def cfg_of(**k):
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "c.json"); nse.write_json(p, k); return nse.load_config(p)
class Folder(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.old = os.getcwd(); os.chdir(self.t.name); os.makedirs("nse")
    def tearDown(self): os.chdir(self.old); self.t.cleanup()
    def go(self, mod, *a):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): code = mod.main([str(x) for x in a])
        return code, out.getvalue()


class Brokers(unittest.TestCase):
    def fee(self, b, v): return nse.charges(v, v, cfg_of(broker=b)["charges"])["brokerage"]
    def test_published_rates_by_hand(self):
        self.assertEqual([self.fee(b, 7500) for b in ("zerodha", "dhan", "upstox", "groww", "angelone")], [4.5, 4.5, 15, 15, 15])
        self.assertEqual([self.fee(b, 3000) for b in ("zerodha", "upstox", "groww")], [1.8, 6, 10])       # groww: 5 at least
        self.assertEqual([self.fee(b, 100000) for b in ("zerodha", "upstox", "groww")], [40, 40, 40])     # 20 at most
        self.assertEqual(self.fee("groww", 100), 5)                                                       # never over 2.5% of the order
    def test_the_default_did_not_change(self):
        self.assertEqual(nse.charges(50000, 50000), nse.charges(50000, 50000, cfg_of()["charges"])); self.assertEqual(nse.charges(50000, 50000)["total"], 53.14)
    def test_config(self):
        self.assertEqual(cfg_of(broker="Angel One")["broker"], "angelone"); self.assertEqual(cfg_of(broker="groww", charges={"brokerage_min": 0})["charges"]["brokerage_min"], 0)
        for bad in ({"broker": "robinhood"}, {"charges": 5}, {"pause_after_losses": -1}, {"daily_goal_inr": "lots"}): self.assertRaises(nse.ToolError, cfg_of, **bad)
    def test_delivery_by_hand(self):
        c = nse.delivery_charges(5000, 5000, "zerodha")       # stt 10 | exchange .31 | sebi .01 | stamp .75 | dp 13 | gst 18% of 13.317
        self.assertEqual((c["brokerage"], c["stt"], c["stamp"], c["dp"], c["gst"], c["total"]), (0, 10, .75, 13, 2.4, 26.47))
        self.assertEqual(nse.delivery_charges(5000, 0, "upstox")["brokerage"], 20); self.assertEqual(nse.delivery_charges(5000, 0, "dhan")["dp"], 0)
        self.assertEqual((nse.delivery_charges(5000, 5000, "dhan", "index fund")["stt"], nse.delivery_charges(5000, 5000, "dhan", "gold fund")["stt"]), (.05, 0))


class Small(unittest.TestCase):
    PLAN = {"symbol": "RELIANCE", "date": "2027-01-04", "entry": 500.0, "stop": 495.0, "target": 515.0}
    def test_warns_only_when_charges_are_heavy(self):
        s = size.size_trade(self.PLAN, cfg_of(broker="groww", budget=10000, max_loss_per_trade_inr=100), "2027-01-04")
        self.assertIn("SMALL TRADE", s["warning"]); self.assertGreater(s["cost_pct_of_risk"], 25); self.assertIn("SMALL TRADE", " ".join(size.report(s) if size.report.__code__.co_argcount == 1 else [s["warning"]]))
        self.assertIsNone(size.size_trade(self.PLAN, cfg_of(broker="zerodha"), "2027-01-04")["warning"]); self.assertIsNone(size.heavy(s, dict(CFG, charges_warn_pct=0)))
    def test_minimum_fee_is_named(self):
        s = size.size_trade(self.PLAN, cfg_of(broker="groww", budget=2000), "2027-01-04"); self.assertIn("at least ₹5", s["warning"])
        t = "\n".join(size.broker_table(s, cfg_of(broker="groww"))); self.assertLess(t.index("dhan"), t.index("groww")); self.assertIn("your config", t)


class Pauses(unittest.TestCase):
    def book(self, *rows): return {"trades": [{"status": "closed", "exit_at": a, "pnl": p, "date": a[:10]} for a, p in rows]}
    def say(self, now, rows, **k):
        r = risk.check([order()], dict(CFG, budget=100000, **k), at(now), book=self.book(*rows))["results"][0]; return [x for x in r["reasons"] if x.startswith("pause")]
    LOSS3 = [("2027-01-04 10:00", -10), ("2027-01-04 11:00", -10), ("2027-01-04 12:00", -10)]
    def test_three_in_a_row(self):
        for now, stop in (("2027-01-04 11:30", 0), ("2027-01-04 12:30", 1), ("2027-01-05 10:00", 1), ("2027-01-06 10:00", 0)): self.assertEqual(len(self.say(now, self.LOSS3)), stop, now)
        self.assertEqual(self.say("2027-01-04 12:30", self.LOSS3, pause_after_losses=0), [])
        self.assertEqual(self.say("2027-01-04 12:30", self.LOSS3[:1] + [("2027-01-04 10:30", 5)] + self.LOSS3[1:]), [])
    def test_the_count_starts_again_after_a_pause(self):
        one = [("2027-01-06 10:00", -10)]; self.assertEqual(self.say("2027-01-06 11:00", self.LOSS3 + one), [])
    def test_a_friday_pause_covers_monday(self):
        fri = [(a.replace("01-04", "01-08"), p) for a, p in self.LOSS3]; self.assertEqual(len(self.say("2027-01-11 10:00", fri)), 1); self.assertEqual(self.say("2027-01-12 10:00", fri), [])
    def test_week_and_month(self):
        r = [("2027-01-04 10:00", -5000)]; self.assertIn("this week", self.say("2027-01-08 10:00", r)[0]); self.assertEqual(self.say("2027-01-11 10:00", r), [])
        r = [("2027-01-04 10:00", -5000), ("2027-01-05 10:00", 100), ("2027-01-12 10:00", -5200)]; self.assertIn("this month", self.say("2027-01-19 10:00", r)[0]); self.assertEqual(self.say("2027-02-03 10:00", r), [])
        self.assertEqual(self.say("2027-01-08 10:00", r, max_weekly_loss_pct=0, max_monthly_loss_pct=0), [])
    def test_a_trade_still_open_or_later_is_not_counted(self):
        self.assertEqual(risk.finished(self.book(("2027-01-04 12:00", -5)), None, CFG, at("2027-01-04 11:59")), [])
        self.assertEqual(risk.finished({"trades": [{"status": "open", "pnl": None}]}, None, CFG, at("2027-01-04 11:59")), [])
    def test_exits_are_never_paused(self):
        o = order(side="SELL", order_type="MARKET", price=None, stop_loss=None, target=None); pf = {"cash": 0, "positions": [{"symbol": "RELIANCE", "qty": 61, "avg_price": 1200}]}
        r = risk.check([o], CFG, at("2027-01-04 12:30"), portfolio=pf, book=self.book(*self.LOSS3))["results"][0]; self.assertEqual(r["verdict"], "PASS")
    def test_real_account_uses_its_own_fills(self):
        live = dict(CFG, paper=False); st = {"orders": [{"status": "filled", "paper": p, "at": "2027-01-04T10:00:00+05:30", "pnl": -1} for p in (True, False)]}
        self.assertEqual(len(risk.finished(self.book(*self.LOSS3), st, live, at("2027-01-04 12:30"))), 1)
    def test_todays_events_are_repeated(self):
        ev = {"events": [{"symbol": "RELIANCE", "date": "2027-02-05", "what": "results"}]}; r = risk.check([order()], CFG, at("2027-02-05 10:00"), events=ev)
        self.assertIn("event: results today", r["results"][0]["warnings"]); self.assertIn("RBI", " ".join(r["warnings"]))


class LiveFill(Folder):
    def test_a_real_sell_records_what_it_made(self):
        nse.write_json("nse/config.json", {"paper": False}); nse.write_json("nse/portfolio.json", {"cash": 1000, "positions": [{"symbol": "TCS", "qty": 2, "avg_price": 3000}]})
        self.go(ticket, "fill", "--symbol", "TCS", "--side", "SELL", "--qty", 2, "--price", 2990, "--now", "2027-01-04 11:00")
        r = nse.read_json("nse/state/broker.json")["orders"][-1]; self.assertEqual(r["pnl"], round(-20 - nse.charges(6000, 0)["total"] - nse.charges(0, 5980)["total"], 2))


LAB = {"newest_first": [
    {"time": "2026-12-30 18:46", "sym": "TCS", "subject": "Con. Call Updates", "text": "Schedule of meet", "summary": "TCS will announce its Third Quarter results for the year ending December 31, 2026, on January 12, 2027, after market hours. More."},
    {"time": "2026-12-31 16:45", "sym": "RELIANCE", "subject": "Trading Window", "text": "x", "summary": "The closure begins on January 1, 2027. It ends 48 hours after the financial results for the quarter ending December 31, 2026, are out."},
    {"time": "2026-12-18 16:10", "sym": "ABC", "subject": "Outcome of Board Meeting", "text": "Unaudited financial results for the quarter", "summary": None}]}
class Events(Folder):
    def test_dates(self):
        f = lambda s: [d.isoformat() for d, _ in events.dates_in(s)]
        for s in ("12-Jan-2027", "12th January, 2027", "January 12, 2027", "12/01/2027", "2027-01-12", "12 of January 2027"): self.assertEqual(f(s), ["2027-01-12"], s)
        self.assertEqual(f("31-Feb-2027 and 45/01/2027"), [])
    def test_market_lab_filings(self):
        ev, n = events.read_source(json.dumps(LAB), {}, "market-lab"); self.assertEqual(n, 3)
        self.assertEqual([(e["symbol"], e["date"], e["what"], e["time"]) for e in ev], [("TCS", "2027-01-12", "results", None), ("ABC", "2026-12-18", "results filed", "16:10")])
    def test_nse_csv_and_feed(self):
        ev, _ = events.read_source('"SYMBOL","COMPANY","PURPOSE","MEETING DATE"\nINFY,Infosys,Financial Results,14-Jan-2027\nXYZ,X,Fund raising,15-Jan-2027\n', {}, "NSE")
        self.assertEqual([(e["symbol"], e["kind"]) for e in ev], [("INFY", "results"), ("XYZ", "board meeting")])
        xml = "<rss><channel><item><title>Infosys Limited</title><description>Board Meeting to be held on 14-Jan-2027 to consider financial results</description><pubDate>31-Dec-2026 10:00:00</pubDate></item></channel></rss>"
        ev, _ = events.read_source(xml, {"INFY": {"name": "Infosys Limited"}}, "NSE"); self.assertEqual([(e["symbol"], e["date"], e["kind"]) for e in ev], [("INFY", "2027-01-14", "results")])
        self.assertRaises(nse.ToolError, events.read_source, "<!DOCTYPE x>" + xml, {"INFY": {"name": "x"}}, "NSE"); self.assertRaises(nse.ToolError, events.read_source, "A,B\n1,2\n", {}, "NSE")
    def test_check(self):
        nse.write_json("l.json", LAB); self.go(events, "update", "--file", "l.json", "--now", "2027-01-01 10:00")
        c, out = self.go(events, "check", "TCS", "RELIANCE", "--days", 10, "--now", "2027-01-04 10:00"); self.assertEqual(c, 1); self.assertIn("Results on Tue 12 Jan 2027, while you would hold it", out)
        self.assertIn("No results date on file for RELIANCE. That does not mean nothing is due", out); self.assertIn("results season until Sun 14 Feb 2027", out)
        c, out = self.go(events, "check", "TCS", "--days", 2, "--now", "2027-01-04 10:00"); self.assertEqual(c, 0); self.assertIn("nothing found", out)
        c, out = self.go(events, "check", "TCS", "--no-prices", "--now", "2027-01-12 10:00"); self.assertIn("Results today", out)
    def test_market_days(self):
        n = " ".join(events.market_notes(D(2027, 1, 25), D(2027, 2, 5), CFG)); [self.assertIn(x, n) for x in ("Republic Day", "Fed decision overnight on Thu 28 Jan", "not announced yet", "RBI policy decision")]
        self.assertIn("rbi.org.in", " ".join(events.market_notes(D(2027, 4, 1), D(2027, 4, 9), CFG))); self.assertEqual(events.market_notes(D(2027, 1, 4), D(2027, 1, 8), CFG), [])
        for d in nse.MARKET_EVENTS: self.assertTrue(nse.trading_day(D.fromisoformat(d))[0], d)
    def test_a_hard_fall_after_results(self):
        bars = [(D(2026, 12, 1) + datetime.timedelta(days=i), 100, 101, 99, 100) for i in range(20)] + [(D(2026, 12, 21), 95, 96, 93, 94), (D(2026, 12, 22), 94, 95, 93, 94)]
        r = events.reaction(bars, D(2026, 12, 21), "11:00"); self.assertEqual((r["atr"], r["pct"], r["sessions_since"]), (-3.0, -6.0, 1)); self.assertEqual(events.reaction(bars, D(2026, 12, 20), "18:00")["pct"], -6.0)
        ev = [events.event("X", D(2026, 12, 21), "results filed", "results", "t", "11:00")]; w = events.check("X", ev, [D(2026, 12, 23)], at("2026-12-23 10:00"), CFG, bars)["warnings"]
        self.assertIn("It fell 6.0% on its results", w[0]); self.assertIsNone(events.reaction(bars[-3:], D(2026, 12, 21)))


class Diary(Folder):
    def test_a_reason_is_needed_and_joined(self):
        self.assertRaises(nse.ToolError, diary.main, ["write", "TCS", "--why", "tip", "--wrong-if", "it falls under 3000"])
        self.go(diary, "write", "TCS", "--why", "new high on volume", "--wrong-if", "it falls under 3000", "--now", "2027-01-04 09:40")
        t = {"id": 1, "symbol": "TCS", "date": "2027-01-04", "status": "closed", "qty": 2, "fill": 3050, "fill_at": "2027-01-04 09:45", "exit": 3040, "exit_why": "stop", "charges": 5, "pnl": -25, "r_net": -1, "setup": "orb"}
        nse.write_json("nse/state/paper.json", {"trades": [t, dict(t, id=2, symbol="SBIN", pnl=40), dict(t, id=3, status="open")]})
        self.assertIn("2 finished paper trades, 1 joined", self.go(diary, "import")[1]); self.assertIn("Brought in 0", self.go(diary, "import")[1])
        d = nse.read_json("nse/diary.json")["trades"]; self.assertEqual([(x["symbol"], bool(x["why"]), x["pnl"]) for x in d], [("TCS", True, -25), ("SBIN", False, 40)])
        out = self.go(diary, "review", "--by", "hour")[1]; self.assertIn("09:00 to 10:00", out); self.assertIn("few", out); self.assertIn("1 of 2 trades have no reason", out)
        self.assertEqual(json.loads(self.go(diary, "review", "--by", "setup", "--json")[1])["orb"]["net"], 15)
    def test_a_trade_made_elsewhere(self):
        self.go(diary, "write", "TCS", "--why", "new high on volume", "--wrong-if", "it falls under 3000", "--entry", 3000, "--stop", 2900, "--qty", 2, "--now", "2027-01-04 10:00")
        self.go(diary, "close", 1, "--exit", 3100, "--now", "2027-01-06 10:00"); t = nse.read_json("nse/diary.json")["trades"][0]
        self.assertEqual(t["pnl"], round(200 - nse.delivery_charges(6000, 6200, "dhan")["total"], 2)); self.assertRaises(nse.ToolError, diary.main, ["close", "1", "--exit", "5"]); self.assertRaises(nse.ToolError, diary.main, ["close", "9", "--exit", "5"])
    def test_charges_that_ate_the_profit(self):
        d = {"trades": [{"status": "closed", "pnl": p, "charges": 20, "date": "2027-01-04", "symbol": "A"} for p in (30, -35)]}; self.assertIn("Charges turned a profit of ₹35 into a loss of ₹5", " ".join(diary.review(d, "all")))


class Portfolio(Folder):
    def test_limits(self):
        doc = {"cash": 1000, "holdings": []}
        for s, q, p, stop, sec in (("A", 10, 300, 270, "Banks"), ("B", 10, 200, 100, "Banks"), ("C", 4, 100, None, None), ("NIFTYBEES", 13, 200, None, None)): folio.add(doc, s, q, p, stop, sec)
        r = folio.check(doc, {"A": 300, "B": 200, "C": 100, "NIFTYBEES": 200}, cfg_of()); b = " ".join(r["broken"]); self.assertEqual(r["total"], 9000)
        self.assertIn("A is 33%", b); self.assertIn("Banks is 56%", b); self.assertIn("lose ₹1,300, 14.4%", b); self.assertNotIn("NIFTYBEES", b); self.assertNotIn("C is", b)
        n = " ".join(r["notes"]); self.assertIn("No stop written for C", n); self.assertIn("No sector known for C", n)
        self.assertIn("No price for B", " ".join(folio.check(doc, {"A": 300}, cfg_of())["broken"])); self.assertIn("under the stop", " ".join(folio.check(doc, {"A": 260}, cfg_of())["broken"]))
        self.assertEqual(r["rows"][0]["gain"], -round(nse.delivery_charges(3000, 0)["total"] + nse.delivery_charges(0, 3000)["total"], 2))
    def test_csv_keeps_stops(self):
        self.go(folio, "add", "HDFCBANK", "--qty", 1, "--price", 900, "--stop", 850, "--sector", "Banks"); nse.write_text("h.csv", 'Instrument,Qty.,Avg. cost\nHDFCBANK,5,"1,000.00"\nGOLDBEES,10,90\nBAD ROW,1,1\n')
        out = self.go(folio, "import", "h.csv")[1]; self.assertIn("Read 2 holdings", out); self.assertIn("BAD ROW", out)
        h = nse.read_json("nse/holdings.json")["holdings"]; self.assertEqual([(x["symbol"], x["qty"], x["avg_price"], x["stop"], x["kind"]) for x in h], [("HDFCBANK", 5, 1000, 850, "stock"), ("GOLDBEES", 10, 90, None, "gold fund")])
        self.go(folio, "sell", "HDFCBANK", "--qty", 5, "--price", 1100); self.assertEqual(len(nse.read_json("nse/holdings.json")["holdings"]), 1); self.assertRaises(nse.ToolError, folio.main, ["sell", "HDFCBANK", "--qty", "5", "--price", "1"])
        self.assertRaises(nse.ToolError, folio.read_csv, "a,b\n1,2\n")
    def test_moving_together(self):
        a = {D(2026, 1, 1) + datetime.timedelta(days=i): 100 + (i * 7) % 11 for i in range(90)}; self.assertAlmostEqual(folio.moves_together(a, {k: v * 3 for k, v in a.items()}), 1); self.assertIsNone(folio.moves_together(a, dict(list(a.items())[:50])))


def made(n=400, seed=1, drift=0.0):
    r, s, p = lab.random.Random(seed), {k: [] for k in "dohlcv"}, 100.0
    for i in range(n):
        o = p * (1 + r.gauss(0, .003)); c = o * (1 + r.gauss(drift, .015))
        for k, v in zip("dohlcv", ((D(2020, 1, 1) + datetime.timedelta(days=i)).isoformat(), o, max(o, c) * 1.004, min(o, c) * .996, c, 1000 + i)): s[k].append(v)
        p = c
    return s
HOW = {"stop": (2, "atr"), "target": (2, "r"), "hold": 10, "size": 10000, "broker": "dhan", "rates": nse.CHARGES, "slip": 0, "warm": 20}
class Lab(Folder):
    def test_only_safe_rules(self):
        for bad in ("__import__('os').system('x') > 1", "close.__class__ == 1", "open('x') > 1", "close", "close > sma(0)", "close > sma(2.5)", "close > sma(500)", "close ** 9 > 1", "[close] > 1", "close > 'a'", "lambda: 1", "close > sma(n=5)",
                    "(close > open) + 1 > 0", "1 if close > 1 else 0", "close >", "ago(close, 0) > 1", "not close", "x > 1", "True"):
            self.assertRaises(nse.ToolError, lab.parse_rule, bad)
        for _, (r, _) in lab.RULES.items(): lab.parse_rule(r)
    def test_words_by_hand(self):
        s = {"o": [1, 2, 3, 4, 5], "h": [2, 5, 4, 6, 6], "l": [1, 2, 2, 3, 4], "c": [2, 4, 3, 5, 5], "v": [10, 20, 30, 40, 50], "d": list("abcde")}
        ev = lambda t: lab.evaluate(lab.parse_rule(t + " > 0").left, s)
        self.assertEqual(ev("sma(2)"), [None, 3, 3.5, 4, 5]); self.assertEqual(ev("highest(2)"), [None, None, 5, 5, 6]); self.assertEqual(ev("lowest(2)"), [None, None, 1, 2, 2]); self.assertEqual(ev("avgvol(2)"), [None, None, 15, 25, 35])
        self.assertEqual(ev("ago(close, 2)"), [None, None, 2, 4, 3]); self.assertEqual(ev("change(1)")[1], 100); self.assertEqual(ev("rsi(2)")[2], 100 - 100 / (1 + 1 / .5)); self.assertEqual(ev("atr(2)"), [None, 2, 2, 2.5, 2.25])
    def test_unknown_is_never_yes(self):
        s = made(30); self.assertEqual(sum(bool(x) for x in lab.evaluate(lab.parse_rule("not (close > sma(200))"), s)), 0); self.assertTrue(any(lab.evaluate(lab.parse_rule("close > sma(200) or close > 1"), s)))
    def test_tomorrow_cannot_change_today(self):
        s = made(); t = lab.parse_rule("rsi(5) < 40 and close > ema(20) - atr(14) and close < highest(10) and volume > avgvol(5) and ago(change(3), 1) < 5"); a = lab.evaluate(t, s)
        b = lab.evaluate(t, {k: v[:300] for k, v in s.items()}); self.assertEqual(a[:300], b); self.assertIn(True, b)
    def test_one_trade(self):
        flat = lambda **k: dict({"d": ["2027-01-%02d" % i for i in range(1, 7)], "o": [100.0] * 6, "h": [101.0] * 6, "l": [99.0] * 6, "c": [100.0] * 6, "v": [1] * 6}, **k); vol = [2.0] * 6; h = dict(HOW, hold=3)
        go = lambda s, how=h: lab.one_trade(s, 1, how, vol)
        r = go(flat()); self.assertEqual((r["why"], r["out"], r["gross"]), ("time", 3, 0)); self.assertAlmostEqual(r["net"], -nse.delivery_charges(10000, 10000)["total"] / 10000)
        self.assertEqual(go(flat(l=[99, 99, 95, 99, 99, 99], h=[101, 101, 120, 101, 101, 101]))["why"], "stop")                                            # both in one day: the stop
        r = go(flat(o=[100, 100, 90, 100, 100, 100], l=[99, 99, 89, 99, 99, 99])); self.assertAlmostEqual(r["gross"], -.10)                                    # opened under the stop
        r = go(flat(h=[101, 101, 109, 101, 101, 101])); self.assertEqual((r["why"], round(r["gross"], 4)), ("target", .08)); self.assertIsNone(lab.one_trade(flat(), 4, h, vol))      # data ends first
        self.assertAlmostEqual(go(flat(), dict(h, hold=1))["net"], -nse.charges(10000, 10000)["total"] / 10000)                                                # same day: intraday charges
    def test_luck_fails_and_a_real_edge_passes(self):
        data = {"S%02d" % i: made(600, i) for i in range(20)}; r = lab.judge(data, lab.run_rule(data, lab.parse_rule("close > open"), HOW), HOW); self.assertFalse(r["passed"]); self.assertGreater(r["trades"], 100)
        for s in data.values():                                        # after volume 9: up 1% a day for ten days
            for i in range(30, 580, 40):
                s["v"][i] = 9
                for j in range(i + 1, i + 11):
                    for k in "ohlc": s[k][j] = s["c"][i] * (1 + .01 * (j - i)) * {"o": .999, "h": 1.001, "l": .998, "c": 1}[k]
        lead = {k: dict(v, v=[9 if x == 9 and int(k[1:]) % 2 == 0 else 1000 for x in v["v"]]) for k, v in data.items()}
        for k, s in lead.items():
            if int(k[1:]) % 2: s.update({x: made(600, int(k[1:]))[x] for x in "ohlc"})
        r = lab.judge(lead, lab.run_rule(lead, lab.parse_rule("volume < 10"), HOW), HOW); self.assertTrue(r["passed"], r["tests"])
    def test_command_counts_tries_and_cuts_splits(self):
        os.makedirs("nse/lab-data")
        for i in range(3):
            s = made(300, i)
            if i == 0:
                for k in "ohlc": s[k] = s[k][:200] + [x / 5 for x in s[k][200:]]
            nse.write_json("nse/lab-data/S%d.json" % i, {"sym": "S%d" % i, "interval": "1d", "columns": ["start", "open", "high", "low", "close", "volume"], "candles": [list(r) for r in zip(*(s[k] for k in "dohlcv"))]})
        a = ("test", "--entry", "close > open", "--hold", 5, "--now", "2027-01-01 10:00"); c, out = self.go(lab, *a); self.assertEqual(c, 1); self.assertIn("FAIL", out); self.assertIn("S0 opened at 0.20 times", out); self.assertNotIn("This is rule", out)
        self.go(lab, *a); self.assertIn("This is rule 2 you tried", self.go(lab, "test", "--rule", "dip", "--now", "2027-01-01 10:00")[1])
        self.assertRaises(nse.ToolError, lab.main, ["test"]); self.assertRaises(nse.ToolError, lab.main, ["test", "--rule", "dip", "--stop", "none"]); self.assertRaises(nse.ToolError, lab.main, ["test", "--rule", "dip", "--stop", "150%"])


class Honest(unittest.TestCase):
    def test_descriptions_can_be_uploaded(self):
        for f in sorted(os.listdir(os.path.join(ROOT, "skills"))):
            head = nse.read_text(os.path.join(ROOT, "skills", f, "SKILL.md")).split("---")[1]; d = " ".join(head.split("description: >-")[1].split("argument-hint")[0].split())
            self.assertIn("name: %s\n" % f, head); self.assertLess(len(d), 1024, f); self.assertNotRegex(d, "[<>]", f)
    def test_time_machine_says_it_first(self):
        self.assertIn("did NOT help", nse.TM_RECORD); src = nse.read_text(os.path.join(ROOT, "skills", "nse-timemachine", "timemachine.py")); self.assertIn("out = [nse.TM_RECORD", src); self.assertIn("did not help pick better trades", nse.read_text(os.path.join(ROOT, "skills", "nse-timemachine", "SKILL.md")))
    def test_daily_goal(self):
        run = importlib_load(); j = [{"day": "2027-01-0%d" % i, "trades": [], "charges": 0, "net": n, "account": 0, "nifty_pct": 0} for i, n in ((4, 1200), (5, -50), (6, 999))]
        self.assertIn("Days that made ₹1,000 or more: 1", run.table(j, 10000)); self.assertIn("₹500 or more: 2", run.table(j, 10000, 500)); self.assertNotIn("or more", run.table(j, 10000, 0))
    def test_every_config_key_is_in_the_example_and_the_readme(self):
        ex = nse.read_json(os.path.join(ROOT, "skills", "nse-budget", "config.example.json")); self.assertEqual({k for k in nse.DEFAULTS if k not in ex} - {"allow_short"}, set()); self.assertEqual({k: ex[k] for k in ex if ex[k] != nse.DEFAULTS[k]}, {})
        text = nse.read_text(os.path.join(ROOT, "README.md")); [self.assertIn(k, text) for k in ("pause_after_losses", "daily_goal_inr", "charges_warn_pct", "max_one_stock_pct", "nse-events", "nse-diary", "nse-portfolio", "nse-lab")]
def importlib_load():
    import importlib.util
    s = importlib.util.spec_from_file_location("run_day", os.path.join(ROOT, "paper", "run_day.py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


if __name__ == "__main__":
    unittest.main()
