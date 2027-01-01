# /nse-portfolio: Portfolio Check

[Home](../../README.md) · [All guides](../README.md)

**Shows if too much of your money sits in one stock or one sector, and what you lose if every stop is hit.**

![Bars show the share of each holding. EXBANK is at 34 percent, over the 20 percent limit. Two bank stocks together are 46 percent, over the 35 percent sector limit.](../img/nse-portfolio.gif)

*The holdings are made up.*

## What it is

For shares and funds you keep longer than a day. For each holding it shows the gain **after the charges of buying and selling**. Then it
checks three limits: 20% in one stock, 35% in one sector, and 6% of your money lost if every stop is hit.

It also finds stocks that move together, and compares what it costs to buy and hold at five brokers.

## When to use it

- Before you add to something you already own.
- Once a month, and after a big rise or fall.
- Before a small purchase: run `cost` first.

Day trades belong to [`/nse-risk`](nse-risk.md).

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-portfolio check` | Checks the holdings on file |
| "Import my holdings" | Reads the CSV from your broker |
| "What does it cost to buy 20 NIFTYBEES?" | Compares five brokers |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-portfolio/portfolio.py import holdings.csv
python3 skills/nse-portfolio/portfolio.py add HDFCBANK --qty 5 --price 980 --stop 930 --sector "Financial Services"
python3 skills/nse-portfolio/portfolio.py check
python3 skills/nse-portfolio/portfolio.py cost NIFTYBEES --qty 20 --price 270
```

## How to read the answer

```text
If every stop is hit: ₹2,850 lost, 3.2% of your money.
  ! EXBANK is 34% of your money, your limit for one stock is 20%.
  ! Financial Services is 46% of your money (EXBANK, EXFINANCE), your limit for one sector is 35%.
  ~ EXBANK and EXFINANCE move together (0.86): treat them as one bet.
```

| Part | Meaning |
| --- | --- |
| `!` | Over one of your limits |
| `move together (0.86)` | 1 means they always move alike. Two such stocks are one bet, not two |
| `No stop written` | That holding is left out of the risk number, so the real risk is higher |

## How it helps

- "I own five stocks" can still be one bet. This shows it.
- You see a loss that is still small in time to think about it.
- It shows when selling fees would eat a small holding.

## Good to know

- The limits are common rules of thumb, not tested results. You can change them in your config.
- Gains are before income tax. It never says what to buy or sell, and never asks for a broker password.

---

Next: [`/nse-lab`](nse-lab.md), to test an idea on past prices.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
