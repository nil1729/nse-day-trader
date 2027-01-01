---
name: nse-insider
description: >-
  Insider Tracker for Indian stocks, the NSE version of the Pelosi tracker. Reads the
  insider-trading disclosures that promoters, directors and key staff must file under SEBI rules,
  plus the day's bulk and block deals, and turns them into plain lines: who, role, bought or sold,
  shares, rupees, how, and how many days it took to report. Filters out traders who bought and sold
  the same day. Use when the user says are promoters buying, insider trading disclosures, bulk
  deals today, block deals, who bought this stock, what are big investors buying, or is any FII
  selling.
license: MIT
compatibility: Needs Python 3.8 or newer and a terminal. Downloads public data from Yahoo Finance or nseindia.com.
---

# nse-insider

Indian politicians do not publish their trades, so there is no Pelosi list here. Two groups must disclose: company insiders, and
anyone behind a bulk deal (over 0.5% of a company's shares) or a block deal.

In the commands below, `SKILL_DIR` is the folder that holds this file. Put its full path there.

```bash
python3 "SKILL_DIR/insider.py" deals                      # last session's bulk and block deals, biggest first
python3 "SKILL_DIR/insider.py" deals --symbols RELIANCE --min-cr 5
python3 "SKILL_DIR/insider.py" deals --client "SOCIETE GENERALE"
python3 "SKILL_DIR/insider.py" new                        # insider filings not seen before
python3 "SKILL_DIR/insider.py" new --company "Ravindra Energy" --market-only
python3 "SKILL_DIR/insider.py" read FILE_OR_LINK          # one filing
```

## How to read it

- **Mode matters most.** A promoter buying on the open market with their own money says more than an ESOP allotment, a gift or an
  off-market transfer inside a family. `--market-only` keeps the first kind.
- **Same client on both sides** is a trading firm, not an investor. Those rows are hidden unless `--traders`.
- **It is late.** Bulk deals come out after the close, insider trades days later. Always say how late.

Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.
The market-lab MCP server, when connected, has `insider_trades` and `bulk_deals` with older dates. Pass on their warnings word for word.

## Steps

1. Run `deals` after 9 PM or the next morning, and `new` once a day. NSE's insider feed can
   stop updating for months: if the tool prints WARNING, tell the user it shows nothing recent, and use NSE's insider-trading page
   (the link it prints) in a browser instead, reading filings with `read`.
2. Report who, what, how much, how and when, with the filing link. For a big trade, check the filing itself.
3. If the user wants to act on it, it is a reason to look at a chart, not a setup: `/nse-scanner` and `/nse-entry` decide that.

## Never

Never say or hint that this is inside information, that copying insiders beats the market, or why someone traded unless they said so.
Only report people named in these public filings, in their role there; never dig into their private lives.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved it in the app's own permission prompt.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
