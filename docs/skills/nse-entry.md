# /nse-entry: Entry Timer

[Home](../../README.md) · [All guides](../README.md)

**Watches one stock bar by bar and says the moment your setup is confirmed.**

![Three candles set the opening range. Two more stay under it while the tool says wait. The 9:40 candle closes above the range and the tool says triggered at 9:45 AM.](../img/nse-entry.gif)

*Real 5-minute prices of RELIANCE on 31 December 2026.*

## What it is

The first 15 minutes of trading, 9:15 to 9:30, set a high and a low: the **opening range**. This skill waits for the first 5-minute bar
that **closes** above that high. A price that only pokes above it for a moment does not count.

You can also give it your own price level in place of the opening range.

## When to use it

- After you have picked **one** stock and read its news.
- When you feel the urge to buy "before it runs away". The tool tells you to wait, and how far the price still has to go.

It only looks for buys. It never places an order.

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-entry watch RELIANCE` | Checks after every bar and stops when it triggers |
| "Has RELIANCE broken out?" | Checks once |
| "Tell me if TCS closes above 3,300" | Uses your price instead of the opening range |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-entry/entry.py check RELIANCE --write
python3 skills/nse-entry/entry.py check RELIANCE --setup level --level 1250
python3 skills/nse-entry/entry.py watch RELIANCE --until 14:30
python3 skills/nse-entry/entry.py watchlist
```

## How to read the answer

```text
WAITING  last close ₹1,218.20 (09:35 bar), ₹4.80 under ₹1,223.00 (-0.39%).
TRIGGERED 9:45 AM at ₹1,223.50: the 09:40 bar closed above ₹1,223.00 (+0.04%, 2.04x volume).
```

| Word | Meaning | What to do |
| --- | --- | --- |
| `WAITING` | No bar has closed above the line yet | Nothing |
| `TRIGGERED` | A bar closed above it, at this time and price | Set the stop and target next, before you buy |
| `EXPIRED` | The time window for entries is over | Leave it for today |

`2.04x volume` means twice as many shares traded in that bar as in the opening bars.

## How it helps

- Gives one exact time and price, so there is nothing to argue with yourself about.
- Stops you from buying early on a hunch, or late out of fear of missing out.
- Writes the entry to a file, so the next skill starts from the right number.

## Good to know

- If it triggered more than one bar ago, you are late. A late entry is a different trade with a different stop.
- Entries count only from 9:30 AM to 2:30 PM, unless you change your rules. A sleeping computer pauses `watch`.

---

Next: [`/nse-exit`](nse-exit.md), to set the stop and the target.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
