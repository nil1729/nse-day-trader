# Guides

[Home](../README.md) · [Install](install.md)

One page for each skill: what it is, when to use it, how to use it, how to read its answer, and how it helps. Each page opens with a short
animation made from the tool's real output.

**New to this?** Read [the words you will meet](#the-words-you-will-meet), watch one trade below, then open the guides in order.

![Eight skills light up one after another: scanner, news, entry, exit, time machine, budget, risk and broker. The paper trade ends with a loss of 219.98 rupees.](img/flow.gif)

*Real RELIANCE prices on 31 December 2026. The news step and the 45 past days behind the odds are examples. The trade loses, and that is on
purpose: a third of the loss is charges.*

## Which skill do I need?

| I want to… | Skill |
| --- | --- |
| Find something to look at | [`/nse-scanner`](skills/nse-scanner.md) |
| Know why a stock is moving | [`/nse-news`](skills/nse-news.md) |
| Know the moment to get in | [`/nse-entry`](skills/nse-entry.md) |
| Decide where to get out | [`/nse-exit`](skills/nse-exit.md) |
| See if the plan can pay for its charges | [`/nse-timemachine`](skills/nse-timemachine.md) |
| Know how many shares to buy | [`/nse-budget`](skills/nse-budget.md) |
| Be stopped from breaking my own rules | [`/nse-risk`](skills/nse-risk.md) |
| Practise with pretend money | [`/nse-broker`](skills/nse-broker.md) |
| Be told when a price is reached | [`/nse-alerts`](skills/nse-alerts.md) |
| See if a company is earning more | [`/nse-analyst`](skills/nse-analyst.md) |
| See what insiders and big traders did | [`/nse-insider`](skills/nse-insider.md) |
| Know if results or a holiday are coming | [`/nse-events`](skills/nse-events.md) |
| Learn from my own trades | [`/nse-diary`](skills/nse-diary.md) |
| Check the shares I keep for longer | [`/nse-portfolio`](skills/nse-portfolio.md) |
| Test an idea before I trust it | [`/nse-lab`](skills/nse-lab.md) |

## When each one is used

| Time of day | Skills |
| --- | --- |
| Before 9:15 AM | scanner (`daily`), news, events |
| 9:15 to 9:30 AM | None. Let the opening range form |
| After 9:35 AM | scanner (`orb`), then entry on **one** stock |
| The entry triggers | diary, exit, timemachine, budget, risk, broker |
| The trade is open | alerts, broker (`paper-update`) |
| After 3:15 PM | broker (`paper-report`), diary (`import`) |
| Evening or weekend | insider, analyst, portfolio, lab, diary (`review`) |

## The words you will meet

| Word | Meaning |
| --- | --- |
| **Bar** or **candle** | What the price did in five minutes: where it opened and closed, and how high and low it went |
| **Opening range** | The high and low of the first 15 minutes, 9:15 to 9:30 |
| **Breakout** | A bar that closes above a line the price had stayed under |
| **Stop** or **stop-loss** | The price where you sell because the idea has failed |
| **Target** | The price where you sell because it worked |
| **R** | The amount you risk on a trade. Risk ₹300 and make ₹600, and you made 2R |
| **Reward:risk** | How much you hope to make for each rupee you risk |
| **Break-even rate** | How often a plan has to win just to lose nothing |
| **Charges** | Brokerage, taxes and fees. You pay them when you win and when you lose |
| **Slippage** | The small difference between the price you wanted and the price you got |
| **Intraday** | Bought and sold on the same day |
| **Paper trade** | A trade with pretend money on real prices |
| **Limit order** | Buy at this price or better, or not at all |
| **Promoter** | The founders or owners who control an Indian company |
| **Lakh, crore** | 1,00,000 and 1,00,00,000 |

## Before you use real money

The opening-range breakout that these guides use as their example **lost money** in our test on 223 stocks. It is here because it uses every
tool, not because it works. Stay on paper: the [main page](../README.md#does-the-strategy-work) has the numbers.

**These pages are for learning and research only. Invest at your own risk.** Read the [full disclaimer](../README.md#disclaimer).

## How these pages are made

| File | What it does |
| --- | --- |
| [`demo.py`](demo.py) | Runs every tool on saved or made-up data, with no network |
| [`make_gifs.py`](make_gifs.py) | Draws the animations from that output. Needs Pillow, and nobody has to run it to use the skills |
| [`../tests/test_docs.py`](../tests/test_docs.py) | Fails if a guide quotes something a tool no longer prints, shows an option that does not exist, or has a broken link |
