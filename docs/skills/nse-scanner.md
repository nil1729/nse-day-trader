# /nse-scanner: Chart Scanner

[Home](../../README.md) · [All guides](../README.md)

**Reads hundreds of NSE charts and lists the few that fit a rule you can name.**

![25 small charts are read one by one. Three that closed above their first 15 minutes turn green, and the user picks RELIANCE.](../img/nse-scanner.gif)

*RELIANCE is real. The 24 DEMO charts are made up.*

## What it is

The NSE lists more than 2,000 stocks. Nobody can look at them all before breakfast. This skill downloads free charts for the stocks on
your list and keeps the ones that match a **setup**: a pattern described by an exact rule, not by a feeling.

| Setup | The chart has to show |
| --- | --- |
| `orb` | A 5-minute bar that closed above the high of the first 15 minutes (the "opening range") |
| `breakout_20d` | A close above every close of the last 20 sessions |
| `bull_flag` | Up over 10% in ten sessions, then five quiet closes inside a 5% range |
| `reclaim_ma20` | A close back above the 20-day average |
| `oversold`, `oversold_bounce` | RSI under 30, or under 30 yesterday and up today |

It also drops stocks you could get stuck in: trade-to-trade stocks, 2% and 5% price bands, and stocks under NSE surveillance.

## When to use it

- **Once a week:** `universe`, to refresh the list of stocks it may look at.
- **Before 9:15 AM:** `daily`, for setups on yesterday's closing prices.
- **After 9:35 AM:** `orb`, for stocks breaking out this morning.

Do not use it to be told what to buy. It finds charts, and you choose.

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-scanner universe` | Builds your list from the Nifty 500 |
| `/nse-scanner daily` | Lists setups before the market opens |
| `/nse-scanner orb` | Lists this morning's breakouts |
| "Scan only RELIANCE and TCS" | Looks at just those two |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-scanner/scan.py doctor                 # first time: do the data sources answer?
python3 skills/nse-scanner/scan.py universe
python3 skills/nse-scanner/scan.py daily
python3 skills/nse-scanner/scan.py orb --at 10:15 --symbols RELIANCE,TCS
```

## How to read the answer

```text
3 closed above their 15-minute range:
   9:45 AM  RELIANCE      ₹1,223.50  range 1215.70 to 1223.00  +0.04%  ₹995.6 cr
Saved to nse/watchlist.json.
```

| Part | Meaning |
| --- | --- |
| `9:45 AM` | When the breakout bar closed |
| `₹1,223.50` | The price at that close |
| `range 1215.70 to 1223.00` | The low and high of the first 15 minutes |
| `+0.04%` | How far above the range it closed. Here, barely |
| `₹995.6 cr` | Rupees traded, in crore. Bigger means easier to buy and sell |

## How it helps

- Turns hours of looking at charts into a short list.
- Applies the same rule to every stock, so a stock you like gets no special treatment.
- Keeps you away from stocks that cannot be sold the same day.

## Good to know

- **A match is not a reason to buy.** In our test on 223 stocks the breakout rule lost about 0.3 times the amount risked on each trade, after charges.
- Yahoo's prices are free and unofficial, and they can lag.
- If it prints `PARTIAL`, some candidates were not checked. Run it again with a higher `--max-confirm`.

---

Next: [`/nse-news`](nse-news.md), to read what the company told the exchange.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
