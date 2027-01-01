# /nse-budget: Budget Manager

[Home](../../README.md) · [All guides](../README.md)

**Turns the most you are willing to lose into a number of shares.**

![Four bars show how many shares each limit allows: 205, 61, 65 and 73. The smallest, 61, is highlighted and becomes the size of the trade.](../img/nse-budget.gif)

*Real prices of RELIANCE on 31 December 2026, with the default rules and ₹1,00,000.*

## What it is

Four limits each allow a number of shares, and the **smallest one wins**:

1. **Max loss:** what you lose if the stop is hit, charges included.
2. **Position cap:** the share of your budget in one trade.
3. **Max order:** the largest order in rupees.
4. **Cash:** what you really have, after a buffer. Money lent by the broker is never counted.

It also holds your rules file, `nse/config.json`, and compares what the same trade costs at five brokers.

## When to use it

- **Once, at the start:** to set your rules in rupees.
- **Before every trade,** after the exit plan. The size depends on the stop, so the stop comes first.
- When choosing a broker for small trades.

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-budget` | Sizes the saved plan |
| "I only want to risk ₹500 a trade" | Sets that rule for you |
| "What would this cost at each broker?" | Compares the charges |
| "Split ₹50,000 across RELIANCE, TCS and SBIN" | Shares out a holding budget, with no order |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-budget/size.py --write
python3 skills/nse-budget/size.py --brokers
python3 skills/nse-budget/size.py --weights RELIANCE=40,TCS=35,SBIN=25
```

## How to read the answer

```text
  max loss         205 shares  ₹1,000, charges included, at ₹4.20 risk a share
  position cap      61 shares  75% of ₹1,00,000 = ₹75,000   <- decides
  max order         65 shares  ₹80,000
  cash              73 shares  ₹90,000 after the 10% buffer
Size: 61 shares = ₹74,633.50.
  If the stop fills:   -₹329.80 (₹256.20 price + ₹73.60 charges)
```

| Line | Meaning |
| --- | --- |
| `<- decides` | The limit that set the size |
| `If the stop fills: -₹329.80` | Your planned worst case. Be sure you can live with it |
| `SMALL TRADE` | Charges are a big part of this trade. Read that line before anything else |

Every setting is explained in [Your rules](../rules.md).

## How it helps

- One bad trade cannot ruin you, because the loss is decided before the size.
- It answers "how much should I buy?" with arithmetic, not mood.
- It shows when a trade is too small to pay its own charges.

## Good to know

- Never raise a limit or tighten a stop just to get more shares.
- A fast market can sell you below your stop, so the real loss can be larger than the planned one.

---

Next: [`/nse-risk`](nse-risk.md), to check the order against your limits.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
