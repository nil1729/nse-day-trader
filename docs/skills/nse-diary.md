# /nse-diary: Trade Diary

[Home](../../README.md) · [All guides](../README.md)

**Writes down why you bought, then shows what your own record says.**

![A diary page is filled in: why I bought, and what would prove me wrong. The result, minus 219.98 rupees, appears beside it, then a lesson.](../img/nse-diary.gif)

*The example trade on real RELIANCE prices, 31 December 2026.*

## What it is

Two questions before every trade: **why this one**, and **what would prove me wrong?** When a paper trade ends, its result joins your note.

Later, `review` groups your trades by setup, hour, weekday, exit or stock, always after charges, so you can see what really works for you.

## When to use it

- **Before you buy:** `write`. If you cannot finish the two sentences, skip the trade.
- **After the close:** `import`, then add one lesson.
- **Every few weeks:** `review`.

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-diary write RELIANCE` | Asks you the two questions |
| `/nse-diary import` | Brings in finished paper trades |
| "What time of day do I trade best?" | Reviews your record by hour |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-diary/diary.py write RELIANCE --stop 1219.30 \
  --why "broke the morning range on double volume" \
  --wrong-if "it falls back under the middle of the range"
python3 skills/nse-diary/diary.py import
python3 skills/nse-diary/diary.py lesson 1 "a third of the loss was charges"
python3 skills/nse-diary/diary.py review --by hour
```

## How to read the answer

```text
After charges            trades   won      result   charges   avg win  avg loss   avg R
09:00 to 10:00                1    0%       -₹220       ₹74         -     -₹220   -0.67  few
```

| Column | Meaning |
| --- | --- |
| `won` | The share of trades that made money |
| `result`, `charges` | Rupees, after charges, and how much of it was charges |
| `avg R` | The average result, where 1 is the amount you risked |
| `few` | Under 30 trades. Luck decides groups this small |

## How it helps

- Shows the difference between what you remember and what happened.
- Separates a bad method from bad habits, such as trades with no reason written down.
- Tells you when charges, not your ideas, are the problem.

## Good to know

- Do not change your rules because of a group marked `few`.
- For a trade made elsewhere, use `write` with `--entry` and `--qty`, then `close`.

---

Next: [`/nse-analyst`](nse-analyst.md), to look at a company's results.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
