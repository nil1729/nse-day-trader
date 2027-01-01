# /nse-news: News Monitor

[Home](../../README.md) · [All guides](../README.md)

**Shows what your companies told the NSE since you last looked, and flags what matters.**

![Five company filings appear. Two are crossed out, one from a company not on the list and one older than 24 hours. A board meeting for results is flagged as important.](../img/nse-news.gif)

*The companies and filings are made up.*

## What it is

Listed companies must report important news to the exchange: results, board meetings, big orders, deals, fund raising, resignations and
legal trouble. This skill reads that official feed, keeps the stocks you watch, and hides what you have already seen.

If your AI app can search the web, it also searches the press, and tells you which facts come from a filing and which from a newspaper.

## When to use it

- **Before any trade:** a perfect chart can be ruined by results the next morning.
- **When a stock jumps or falls** and you want to know why.
- **Each morning,** for everything on your watchlist.

For dates that are still ahead, use [`/nse-events`](nse-events.md).

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-news` | Checks your watchlist, your plan and your open trades |
| "Any news on RELIANCE?" | Filings plus press headlines for one stock |
| "Why is TCS moving?" | Looks for a reason, and says so if there is none |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-news/news.py
python3 skills/nse-news/news.py --symbols RELIANCE TCS --hours 48
python3 skills/nse-news/news.py --all                       # include what you have already seen
```

## How to read the answer

```text
NSE filings for 3 symbols, last 24 hours, 2026-12-31 09:30 IST: 3 new.
! 31 Dec 08:40  EXSTEEL     [results, board meeting] Board Meeting Intimation
  31 Dec 08:20  EXBANK      [announcement] Copy of Newspaper Publication
```

| Part | Meaning |
| --- | --- |
| `!` | Important: results, a deal, fund raising, legal trouble or a trading halt. Read this filing |
| `[results, board meeting]` | The kind of news, worked out by simple word rules |
| `MOVING` | The stock is 3% or more away from yesterday's close |
| `INCOMPLETE` | The feed does not go back as far as you asked. Older news may be missing |

## How it helps

- You read the company's own words, not a rumour about them.
- You find out about results **before** you hold the stock.
- You never read the same filing twice.

## Good to know

- The feed names companies, not symbols, so run `/nse-scanner universe` first. A name that could be two companies is never guessed.
- "Order" is not always good news: an order from a tax office is a demand for money.

---

Next: [`/nse-entry`](nse-entry.md), to wait for the right moment.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
