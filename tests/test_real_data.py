"""Bugs found by replaying real NSE data from 5 Oct to 31 Dec 2026. Each test fails on version 1.1.0."""
import contextlib, datetime, io, os, tempfile, unittest
from unittest import mock  # noqa: F401
from test_pack import CFG, at, facts, insider, news, nse, order, risk, size, verdict, why


def item(title, when, link, desc=""):
    return "<item><title>%s</title><link>%s</link><description>%s</description><pubDate>%s</pubDate></item>" % (title, link, desc, when)


class RealData(unittest.TestCase):
    def run_in_tmp(self, main, argv, files):
        old = os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            os.chdir(d)
            try:
                for name, text in files.items():
                    nse.write_text(name, text)
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    main(argv)
                return out.getvalue()
            finally:
                os.chdir(old)

    def test_a_stock_that_crossed_1000_keeps_its_old_tick(self):
        # SBIN traded at 1,065.65 in November 2026: it was still on the 5 paise tick
        r = verdict(order(symbol="SBIN", qty=60, price=1065.65, stop_loss=1055.0, target=1090.0, plan={"entry": 1065.65}))
        self.assertEqual(r["reasons"], []); self.assertIn("may still be on 0.1", " ".join(r["warnings"]))
        self.assertIn("tick", why(verdict(order(symbol="SBIN", qty=60, price=1065.63, stop_loss=1055.0, target=1090.0, plan={"entry": 1065.63}))))
        self.assertIn("tick", why(verdict(order(price=1223.55))))          # far from a boundary there is no doubt

    def test_sized_orders_use_a_tick_that_is_valid_either_way(self):
        plan = {"symbol": "SBIN", "side": "buy", "date": "2026-12-31", "setup": "orb", "flat_by": "15:05", "entry": 1065.65, "stop": 1055.0, "target": 1090.0}
        o = size.order_of(size.size_trade(plan, CFG, "2026-12-31"), plan)
        self.assertEqual(o["price"], 1065.7); r = verdict(o); self.assertEqual((r["reasons"], r["warnings"]), ([], []))
        self.assertEqual((nse.tick(960), nse.fine_tick(960), nse.tick(1100), nse.fine_tick(1100)), (.1, .05, .1, .05))
        self.assertEqual((nse.tick(1223.5), nse.fine_tick(1223.5), nse.tick(500), nse.fine_tick(500)), (.1, .1, .05, .05))

    def test_every_tick_divides_the_next(self):
        ticks = [nse.band_tick(p) for p in (100, 500, 2000, 7000, 15000, 30000)]
        for a, b in zip(ticks, ticks[1:]): self.assertAlmostEqual(b / a, round(b / a))

    def test_regulator_actions_are_important(self):
        for s in ("Action(s) taken or orders passed", "Actions initiated/taken or orders passed-XBRL", "Action(s) initiated or orders passed"):
            self.assertIn("legal", news.tags_of(s), s)
        for s in ("Bagging/Receiving of orders/contracts", "Trading Window", "Corporate Action - dividend"): self.assertNotIn("legal", news.tags_of(s), s)

    def test_a_tax_order_is_not_an_order_win(self):
        for s in ("order received from Additional Commissioner, Chennai North Commissionerate, Tamil Nadu", "the order received from Deputy Commissioner of State Tax, Vadodara",
                  "received GST Demand order from the Deputy Commissioner, State Tax, Patna", "received an assessment order from the Deputy Commissioner of Income Tax",
                  "receipt of the orders from the Goods and Service Tax Department"):
            self.assertIn("legal", news.tags_of(s), s); self.assertNotIn("order win", news.tags_of(s), s)
        for s in ("has received an order worth Rs. 50 crore excluding GST from the Public Works Department", "received order from the Commissioner, Pune Municipal Corporation",
                  "Press Release for Order Wins", "wins a first ever overseas contract"):
            self.assertIn("order win", news.tags_of(s), s); self.assertNotIn("legal", news.tags_of(s), s)
        self.assertEqual(news.tags_of("SRM CONTRACTORS LIMITED has informed the Exchange about Closure of Trading Window", "SRM Contractors Limited"), [])
        self.assertEqual(news.tags_of("Ahluwalia Contracts (India) Limited has informed about Credit Rating- Revision", "Ahluwalia Contracts (India) Limited"), ["rating"])

    def test_news_says_when_the_feed_is_shorter_than_asked(self):
        feed = "<rss><channel>%s</channel></rss>" % item("Reliance Industries Limited", "31-Dec-2026 00:07:37", "https://x/1", "a|SUBJECT: Updates")
        files = {"f.xml": feed, "nse/universe.txt": "RELIANCE|Reliance Industries Ltd.||\n"}
        go = lambda h: self.run_in_tmp(news.main, ["--symbols", "RELIANCE", "--file", "f.xml", "--no-prices", "--now", "2026-12-31 21:15", "--hours", h], files)
        self.assertIn("INCOMPLETE: NSE's feed only goes back to 31 Dec 00:07", go("48")); self.assertNotIn("INCOMPLETE", go("12"))

    def test_old_results_are_called_out_of_date(self):
        d = datetime.date
        self.assertEqual(facts.overdue("2025-06-30", d(2026, 12, 31)), "2026-09-30")            # HDFCBANK on Yahoo
        self.assertIsNone(facts.overdue("2026-09-30", d(2026, 12, 31)))
        self.assertIsNone(facts.overdue("2026-06-30", d(2026, 11, 14))); self.assertEqual(facts.overdue("2026-06-30", d(2026, 11, 15)), "2026-09-30")
        self.assertIsNone(facts.overdue("2026-12-31", d(2027, 5, 30))); self.assertEqual(facts.overdue("2026-12-31", d(2027, 5, 31)), "2027-03-31")
        r = facts.analyse("HDFCBANK", {"2025-06-30": {"revenue": 8.5e11, "net": 1.6e11}}, d(2026, 12, 31))
        self.assertIn("OUT OF DATE: Q2 FY27", facts.report(r, 5)[0]); self.assertEqual(r["newer_quarter_due"], "Q2 FY27")
        self.assertEqual((facts.back("2026-12-31", -1), facts.back("2026-09-30", -1)), ("2027-03-31", "2026-12-31"))

    def test_a_repeated_insider_filing_is_shown_once(self):
        a = item("Bajaj Finserv Limited", "30-Apr-2026 22:26", "https://nsearchives.nseindia.com/a.xml"); b = item("HCL Technologies Limited", "30-Apr-2026 21:00", "https://nsearchives.nseindia.com/b.xml")
        with unittest.mock.patch.object(insider.nse, "fetch", return_value="<x/>") as f, unittest.mock.patch.object(insider.time, "sleep"):
            out = self.run_in_tmp(insider.main, ["new", "--file", "f.xml", "--all", "--now", "2026-12-31 21:00"], {"f.xml": "<rss>%s</rss>" % (a + a + b)})
        self.assertEqual(f.call_count, 2); self.assertIn("2 insider filings in NSE's feed (1 repeats left out)", out)


if __name__ == "__main__":
    unittest.main()
