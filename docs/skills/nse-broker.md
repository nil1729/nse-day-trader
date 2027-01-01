# /nse-broker: Order Executor

[Home](../../README.md) · [All guides](../README.md)

**Shows you one order, asks for a clear yes, and runs it as a paper trade on real prices.**

![A ticket for 61 RELIANCE shares asks for a yes. The reply ok is refused and yes is recorded. The price then falls to the stop at 11:35 and the paper trade loses 219.98 rupees.](../img/nse-broker.gif)

*Real 5-minute prices of RELIANCE on 31 December 2026. The money is pretend.*

## What it is

The only skill that can lead to an order, so it is the strictest. By default it runs a **paper account**: pretend money on real prices, with
real charges.

The paper account is strict on purpose. A limit order fills only if the price really trades there. If one bar touches both the stop and the target,
it counts as the stop. You pay a little extra on market orders and stops, as you would in real life.

For live trading it only **prints** the fields for your broker's own connector. The script itself cannot place an order.

## When to use it

- After [`/nse-risk`](nse-risk.md) says PASS.
- During the day, to update open paper trades.
- After 3:15 PM, for the day's result.

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-broker` | Shows the ticket and asks yes or no |
| "How are my paper trades doing?" | Updates and reports them |
| "Get me out of RELIANCE" | Prepares a sell ticket |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-broker/ticket.py show
python3 skills/nse-broker/ticket.py approve --index 1 --reply "yes"
python3 skills/nse-broker/ticket.py paper --index 1
python3 skills/nse-broker/ticket.py paper-update
python3 skills/nse-broker/ticket.py paper-report
```

## How to read the answer

```text
  READY: risk check passed, waiting for your yes
Not recorded: only a reply that starts with "yes" counts (not ok, sure, haan, go ahead). Show
    the ticket and ask again.
#1 RELIANCE: bought ₹1,221.00, out ₹1,218.60 (stop), -₹219.98 after ₹73.58 charges
```

| Part | Meaning |
| --- | --- |
| `READY` | The risk check is fresh and passed |
| `bought ₹1,221.00` | The price dipped, so the order filled below its ₹1,223.50 limit |
| `out ₹1,218.60 (stop)` | Sold at the stop, a little worse than the ₹1,219.30 planned |
| `-₹219.98 after ₹73.58 charges` | The true result. A third of the loss is charges |

## How it helps

- You find out what a method costs without paying for the lesson.
- One yes covers one order, for 5 minutes. Nothing happens by accident.
- It keeps the record that decides if real money is ever allowed.

## Good to know

- **The live path has not been tested with a real order.** Going live is your own step, in your own config. Start with one share.
- Never type an API key, PIN or password into the chat.

---

Next: [`/nse-alerts`](nse-alerts.md), to watch the trade while it is open.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
