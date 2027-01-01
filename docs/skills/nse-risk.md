# /nse-risk: Risk Manager

[Home](../../README.md) · [All guides](../README.md)

**Checks every order against your own limits and answers PASS or BLOCK.**

![An order passes ten checks and gets a green PASS stamp. A second order with 90 shares and no stop fails four checks and gets a red BLOCK stamp.](../img/nse-risk.gif)

*Order 1 is the example trade. Order 2 is made up to show a block.*

## What it is

A gate between the idea and the broker. Each buy has to pass **all** the checks: it has a stop, the loss is inside your limit, the reward is
worth the risk after charges, you are inside today's loss and trade limits, the market is open, the size fits, and the cash is yours.

After several losses it also **pauses** new trades. Three in a row stops you for the rest of that day and the next trading day. Losing 5% of your budget
in a week, or 10% in a month, stops you for longer.

Selling what you hold is never blocked by these limits. You must always be able to get out.

## When to use it

- **Before every order.** [`/nse-broker`](nse-broker.md) will not go on without a fresh PASS.
- When you want to know how much of today's limits you have used.

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-risk` | Checks the order you just sized |
| "Does this break my rules?" | The same |
| "How much have I risked today?" | Shows today's trades and losses |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-risk/check.py
python3 skills/nse-risk/check.py --no-write                 # look without recording
```

## How to read the answer

```text
BLOCK #1 BUY RELIANCE 90 shares, entry
      - size: ₹1,10,115 is over your ₹80,000 max order
      - position: ₹1,10,115 would be over your 75% cap of ₹75,000
      - stop: this order has no stop
```

| Word | Meaning |
| --- | --- |
| `PASS` | Inside every limit. It is a rules check, not advice to buy |
| `BLOCK` | At least one limit is broken. Each reason is on its own line |
| `~` | A warning: read it, but it does not block |

A PASS is good for 15 minutes and for that exact order. Change one number and it has to be checked again.

## How it helps

- Your calm self writes the rules. This makes your excited self follow them.
- It stops "one more trade to win it back", the most expensive habit there is.
- Real money stays blocked until 50 finished paper trades show a profit after charges.

## Good to know

- Fix a BLOCK with fewer shares, a new plan, or no trade. Never fix it by loosening a limit in the heat of the moment.
- Pauses limit damage. They do not turn a losing method into a winning one.

---

Next: [`/nse-broker`](nse-broker.md), to say yes or no.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
