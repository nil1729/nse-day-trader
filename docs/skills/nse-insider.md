# /nse-insider: Insider Tracker

[Home](../../README.md) · [All guides](../README.md)

**Shows what company insiders and big traders had to tell the exchange about their own trades.**

![Four large deals are listed. Two from the same firm, one buy and one sell, are crossed out. Then a director's filing shows an ESOP allotment reported three days later.](../img/nse-insider.gif)

*The companies, people and deals are made up.*

## What it is

Two groups must disclose their trades in India:

- **Insiders:** promoters, directors and senior staff, under SEBI rules.
- **Big traders:** anyone behind a **bulk deal** (over 0.5% of a company's shares in a day) or a **block deal** (one large agreed trade).

The skill turns those filings into plain lines: who, what, how much, how, and how late.

## When to use it

- When you hold a stock, or are thinking of it for longer than a day.
- After 9 PM or the next morning, when the day's deals are out.

It gives you a reason to look closer. It is not a signal to copy.

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-insider deals` | The last session's bulk and block deals |
| "Are promoters buying RELIANCE?" | Insider filings for one stock |
| "Read this filing" | Explains one filing you link |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-insider/insider.py deals
python3 skills/nse-insider/insider.py deals --symbols RELIANCE --min-cr 5
python3 skills/nse-insider/insider.py new --market-only
```

## How to read the answer

```text
  bulk  BUY  EXSTEEL      ₹   15.20 cr  196,819 shares at ₹772.34  DEMO PENSION FUND
Left out 2 rows where the client bought and sold about the same amount that day (--traders shows them).
EXPOWER      Example Person, Director: Buy 70,000 Equity Shares worth ₹70,00,000 (holding 0.03%
    to 0.07%), by ESOP, on 2026-04-29, reported 3 days later
```

| Part | Meaning |
| --- | --- |
| `Left out 2 rows` | The same firm bought and sold. That is a trading firm, not an investor |
| `by ESOP` | Shares from a staff plan. This says much less than buying on the market with your own money |
| `reported 3 days later` | How old the news is when you read it |

## How it helps

- You see real disclosures, not "big players are buying" messages.
- It removes the noise: same-day traders, gifts and staff share plans.

## Good to know

- This is public information, and it is **late**. Copying it is not a proven way to make money.
- It shows who traded, never why. NSE's insider feed can stop for months, and the tool warns you when it does.

---

Next: [`/nse-events`](nse-events.md), to check what is due next.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
