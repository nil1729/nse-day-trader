# /nse-events: Event Warning

[Home](../../README.md) · [All guides](../README.md)

**Tells you what is due while you would hold a stock, before you buy it.**

![A calendar from 15 January to 5 February shows HDFC Bank results, a market holiday, the US Fed, the Budget and the RBI. Holding for one day meets nothing. Holding three days runs through the results.](../img/nse-events.gif)

*Real dates for January and February 2027. HDFC Bank's results day comes from press reports of its notice. The Budget date is the usual day, not yet announced.*

## What it is

Some days a stop cannot protect you. If results come out at night and the stock opens 8% lower, you are sold at the opening price, far below
your stop.

This skill checks the days you plan to hold for company results, board meetings, RBI policy days, the US Fed, the Union Budget and market holidays.
It warns. It never blocks.

## When to use it

- **Before holding any stock overnight,** and above all over a weekend.
- In results season: mid-January, mid-April, mid-July and mid-October onward.
- Once a month, to see the big market days ahead.

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-events HDFCBANK` | Checks one stock |
| "Is it safe to hold TCS over the weekend?" | Lists what is due. It never says "safe" |
| "When is the next RBI policy?" | Shows the market-wide dates |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-events/events.py update
python3 skills/nse-events/events.py check HDFCBANK --days 3
python3 skills/nse-events/events.py add HDFCBANK 2027-01-16 --what "Q3 results"
python3 skills/nse-events/events.py market --days 30
```

## How to read the answer

```text
Holding Fri 15 Jan 2027 to Tue 19 Jan 2027 (3 trading days).
HDFCBANK: WARNING
  ! Q3 results on Sat 16 Jan 2027, while you would hold it. The price can open far below your
      stop. (In our test 10-day holds with results inside fell 10% or more in 16% of cases,
      against 11% without.)
```

| Part | Meaning |
| --- | --- |
| `--days 3` | Three trading days, counting today. `1` means out the same day |
| `!` | Something is due while you would hold the stock |
| `No results date on file` | **Unknown, not safe.** Look on nseindia.com, then record it with `add` |
| `nothing found` | Nothing in the file. It can still be missing |

## How it helps

- Warns you before the nastiest surprise in trading: an overnight gap after results.
- Puts company dates, market dates and holidays in one answer.
- [`/nse-risk`](nse-risk.md) repeats today's events when you check an order.

## Good to know

- It never guesses which way the price will move.
- RBI and Fed dates are known only up to the date the tool prints.

---

Next: [`/nse-portfolio`](nse-portfolio.md), to check what you hold for longer.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
