# How it works

[Home](../README.md) · [All guides](README.md)

```
scanner → news → entry → exit → timemachine → budget → risk → broker
                  │        │         │           │        │       │
            entry.json  plan.json    │     orders.json  risk.json paper.json
                              timemachine.json
```

- **The day ends at 3:15 PM for this pack.** Since 7 December 2026 the NSE trades every stock to 3:30 PM, then holds a closing auction to
  3:40 PM for stocks with F&O contracts. (From 3 August to 4 December those stocks stopped at 3:15 PM.) Brokers square off intraday
  positions well before the close, so the pack plans nothing after 3:15 PM and is flat by 3:05 PM.
- **Charges are in every number.** Brokerage, STT, exchange and SEBI fees, stamp duty and GST. The defaults were checked on
  1 January 2027 and can be changed in the config.
- **The Time Machine** draws each 5-minute bar from the stock's own bars at the same time of day over about 60 days. A bar that touches
  both sides counts as the stop. Same data and same seed give the same numbers. **In our own test its odds did not help pick better trades**,
  and it says so before every result.
- **Your broker matters on small trades.** ₹7,500 bought and sold the same day costs about ₹8 at Zerodha or Dhan and ₹20 at Upstox, Groww
  or Angel One. `size.py --brokers` shows it for your trade, and small trades that pay too much get a warning.
- **Loss pauses limit damage, they do not make a losing method win.** Replayed on our 112 paper trades, the three-in-a-row pause cut the loss
  from ₹1,371 to ₹870 only by making 76 trades instead of 112: the loss per trade hardly changed (₹11 against ₹12).
- **Paper fills are strict.** A limit order fills only if a later bar trades at the price. There is no fill on hope.
- **Paper and live never mix.** Each has its own portfolio file, trade count and daily loss.
- **A yes lasts 5 minutes.** After that the order has to be checked and approved again.
- **Orders carry a fingerprint.** Change anything after the risk check and the order has to be checked again.

## A real example

RELIANCE on 31 December 2026, with the default rules and ₹1,00,000:

| Step | Result |
| --- | --- |
| Opening range, 9:15 to 9:30 | ₹1,215.70 to ₹1,223.00 |
| Entry | 9:45 AM at ₹1,223.50, the first bar to close above the range |
| Stop and target | ₹1,219.30 (range midpoint) and ₹1,231.90 (2R) |
| Size | 61 shares, decided by the 75% position cap on ₹1,00,000 |
| Reward:risk | 2.00 before charges, **1.33 after** |
| Win rate needed to break even | about 43%, not 33% |
| Paper result | filled at ₹1,221.00, stopped at ₹1,218.60: **−₹219.98**, of which ₹73.58 was charges |

It is a losing trade on purpose. Showing what charges do to a tight stop is the point.

## Data sources

| Source | Used for |
| --- | --- |
| Yahoo Finance (`.NS` symbols) | Candles, quotes, quarterly results |
| [market-lab](https://github.com/heysanjeevv/market-lab) MCP server (optional) | Saved candles, scans, trading rules and filings when the sites above cannot be reached |
| `nsearchives.nseindia.com` | Security list, Nifty 500, announcements, insider filings, bulk and block deals |

Yahoo and the NSE files are public and free. Yahoo's endpoints are unofficial, can lag and can change. If the NSE refuses a scripted download, save the
file in a browser and pass it in with the tool's file option (`--file`, `--index-file`, `--bulk-file` or `--block-file`).

## Known limits

- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
- The holiday list covers 2026 and 2027. Muhurat sessions are not included.
- Yahoo sometimes misses a quarter of results. The tool names it and prints `n/a`.
- NSE's insider feed can go stale for months. The tool warns when it does.
- RBI policy dates after March 2027 were not published yet, and the Budget day is only the usual one. `/nse-events` says so.
- `/nse-lab` uses today's stock list: companies that failed are missing, so its results look better than they were.
- A stop is a plan, not a guarantee: gaps and lower circuits can fill far past it.

## Ten-day paper test

`paper/run_day.py` runs a finished day through the real scanner, entry, exit, budget, risk and broker tools, bar by bar, and adds the
day's profit or loss to a journal. The rules were fixed before the first day: see [`paper/PLAN.md`](../paper/PLAN.md).
