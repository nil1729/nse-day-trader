# /nse-alerts: Price Alerts

[Home](../../README.md) · [All guides](../README.md)

**Watches your stop, your target and the clock, and tells you once when something is reached.**

![A price line runs between a green target and a red stop, with a blue dot at each look. At 11:42 the price reaches the stop and the bell rings.](../img/nse-alerts.gif)

*Real 5-minute prices of RELIANCE on 31 December 2026.*

## What it is

One command turns your plan into three alerts: the stop, the target and the time to be out. You can add your own for a price, a percent
move, the opening bell or any time of day.

It also knows the market's clock: NSE hours and the holidays of 2026 and 2027.

## When to use it

- Right after a trade starts.
- When you want to hear about a price without staring at a screen.
- To ask if the market is open today.

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-alerts add from my plan` | Sets the stop, target and time alerts |
| "Tell me if RELIANCE goes above 1,250" | Adds one alert |
| "Is the market open?" | Shows the market clock |
| "Price of SBIN?" | Fetches a free quote |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-alerts/alerts.py clock
python3 skills/nse-alerts/alerts.py quote RELIANCE --write
python3 skills/nse-alerts/alerts.py add --from-plan
python3 skills/nse-alerts/alerts.py add --symbol RELIANCE --above 1250
python3 skills/nse-alerts/alerts.py check
python3 skills/nse-alerts/alerts.py list
```

## How to read the answer

```text
Watching reliance-stop: RELIANCE stop ₹1,219.30, 2026-12-31 only
Nothing hit. RELIANCE ₹1,221.60
ALERT  RELIANCE ₹1,219.30 is at or below your stop ₹1,219.30.
```

| Line | Meaning |
| --- | --- |
| `Watching …` | The alert is saved, for that day only |
| `Nothing hit` | It looked, and nothing was reached. The latest price is shown |
| `ALERT` | Something was reached. Each alert rings once |

## How it helps

- You can do your job while the trade runs.
- You are reminded to close before the broker does it for you.
- You do not trade out of boredom from watching every tick.

## Good to know

- **It only knows what it sees when it looks.** The price can touch a level between two checks, so run `check` every few minutes.
- An alert never sells anything. You decide.

---

Next: [`/nse-diary`](nse-diary.md), to write down what happened.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
