# /nse-lab: Strategy Tester

[Home](../../README.md) · [All guides](../README.md)

**Tests a buying rule on years of prices and says PASS or FAIL after six checks.**

![A rule buys at new 20-day highs on random prices. It shows a small profit, but four of six checks fail and the verdict is FAIL.](../img/nse-lab.gif)

*40 made-up stocks whose prices moved at random. FAIL is the right answer, because there is nothing to find.*

## What it is

You give a rule, such as "buy when the price makes a new 20-day high". The skill buys at the **next** morning's open each time, uses a stop and a
target, and takes off charges. Then the rule has to pass **all six** checks:

1. 100 trades or more.
2. A profit after charges.
3. Better than simply holding the average stock on the same days.
4. A lead too big to be luck.
5. Both halves of the period agree.
6. Better than buying on random days.

## When to use it

- **Before you trust any rule** from a video, a course, a tip or your own head.
- Before paper trading a new idea.

It uses daily prices. For opening-range trades, use the `backtest` in [`/nse-timemachine`](nse-timemachine.md).

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-lab` | Asks for your idea and turns it into a rule |
| "Does buying oversold stocks work?" | Tests the built-in `oversold` rule |
| "Test: RSI under 30 while above the 200-day average" | Tests your own rule |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-lab/lab.py rules
python3 skills/nse-lab/lab.py get --limit 100
python3 skills/nse-lab/lab.py test --rule breakout
python3 skills/nse-lab/lab.py test --entry "rsi(2) < 10 and close > sma(200)" --stop 2atr --target 2r --hold 10
```

## How to read the answer

```text
671 trades, 44% won. Average +0.61% before charges, +0.24% after. Worst -5%. Random days: -0.02%.
  ok   profit after charges                             +0.24% a trade
  NO   better than the average stock on the same days   -0.32% a trade
  NO   that lead is not luck                            t -1.9 over 35 separate periods, needs 3
FAIL: do not put money on this rule.
```

| Line | Meaning |
| --- | --- |
| `+0.24% after` | A profit. On its own it proves nothing |
| `NO better than the average stock` | Prices were rising anyway. You did better by just holding |
| `PASS` | Worth paper trading. It is not a promise |
| `This is rule 5 you tried` | The more you try, the likelier one passes by luck |

## How it helps

- Kills bad ideas in a minute, for free, instead of in months with your money.
- This example shows why: a rule on **pure chance** still printed a profit after charges.

## Good to know

- Companies that failed are missing from today's stock list, so results look better than they were.
- After a FAIL, do not adjust the numbers until it passes. The tool counts your tries.

---

Next: [`/nse-scanner`](nse-scanner.md), to go back to the start.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
