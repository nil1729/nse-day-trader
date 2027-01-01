# /nse-analyst: Earnings Analyst

[Home](../../README.md) · [All guides](../README.md)

**Lines up a company's quarters in crore rupees and says plainly what changed.**

![Bars show TCS net profit by quarter. The latest, 13,884 crore, is 4.0 percent above the quarter before. One quarter is missing, so the comparison with last year says n/a.](../img/nse-analyst.gif)

*Real TCS figures from Yahoo's copy of the filed results.*

## What it is

Shows about five quarters of revenue, operating profit, profit before tax, net profit and earnings per share. It compares the latest quarter with the
**same quarter last year** and with the **quarter before**, and points out one-offs and gaps.

Indian financial years start in April, so **Q2 FY27** means July to September 2026.

## When to use it

- After a company reports, to see if business is growing.
- Before holding a stock for weeks or months.

It is little use for a trade that ends the same day.

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-analyst TCS` | Shows the quarters and explains the change |
| "Compare margins of TCS and INFY" | Puts them side by side |
| "Sum up this concall" | Paste the transcript and it lists what changed |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-analyst/facts.py TCS
python3 skills/nse-analyst/facts.py RELIANCE TCS SBIN --metrics
```

## How to read the answer

```text
TCS, latest Q2 FY27 (ended 2026-09-30), in crore rupees
  Net profit               12,760      10,657      13,718      13,349      13,884       n/a     +4.0%
  Missing from Yahoo: Q2 FY26. A comparison that needs it says n/a.
```

| Part | Meaning |
| --- | --- |
| `13,884` | Net profit of ₹13,884 crore in the latest quarter |
| `+4.0%` | Against the quarter before |
| `n/a` | The quarter to compare with is missing. The tool never fills the gap with a guess |
| `OUT OF DATE` | A newer quarter should exist. Do not treat the last column as the latest |

## How it helps

- You see the trend, not one flattering number from a headline.
- Comparing with the same quarter last year removes the effect of seasons, such as festival sales.
- Missing numbers are named, so you know what to check.

## Good to know

- The source is free and unofficial, and sometimes misses a quarter. Check what matters in the company's own PDF on the NSE.
- It never says a stock is cheap, or a buy.

---

Next: [`/nse-insider`](nse-insider.md), to see who is buying and selling.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
