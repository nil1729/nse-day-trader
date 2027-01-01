# NSE Day Trader

Fifteen [Claude](https://claude.ai) skills for planning, testing and paper trading on the National Stock Exchange of India.
Scan for a setup, read the filings, time the entry, set the exit, see the odds **after Indian charges**, size it, check it
against your limits, and paper trade it on real candles.

- Free public data, no API key
- Plain Python 3.8+, nothing to `pip install`
- Paper trading by default; no script in this repo can place an order

![Eight skills light up one after another: scanner, news, entry, exit, time machine, budget, risk and broker. The paper trade ends with a loss of 219.98 rupees.](docs/img/flow.gif)

*One trade from start to finish, on real RELIANCE prices. The news step and the past days behind the odds are examples.*

**[Read the guides](docs/README.md)**: one page for each skill, with an animation, in plain words for beginners.

> **Not financial advice.** This is software that reads public data and does arithmetic. SEBI found that over 70% of individual
> intraday traders in the cash market lost money in FY23. Use money you can afford to lose, or stay on paper.

## Contents

[The skills](#the-skills) · [Guides](docs/README.md) · [Install](#install) · [Quick start](#quick-start) · [Try it offline](#try-it-offline) ·
[A real example](#a-real-example) · [Your rules](#your-rules) · [How it works](#how-it-works) · [Does it work?](#does-the-strategy-work) · [Data sources](#data-sources) ·
[Safety](#safety) · [Limits](#known-limits) · [Development](#development) · [Credits](#credits)

## The skills

Click a name for its guide.

### Plan and place a trade, in this order

| Skill | Job | When |
| --- | --- | --- |
| [`/nse-scanner`](docs/skills/nse-scanner.md) | Finds opening-range breakouts, 20-day breakouts, bull flags and oversold stocks | At the start of the day |
| [`/nse-news`](docs/skills/nse-news.md) | Reads company filings with the NSE and flags the important ones | Before you trust a chart |
| [`/nse-entry`](docs/skills/nse-entry.md) | Watches bar by bar and says the moment to get in | You have picked one stock |
| [`/nse-exit`](docs/skills/nse-exit.md) | Sets the stop and target before the entry, on NSE tick sizes | Right after the trigger |
| [`/nse-timemachine`](docs/skills/nse-timemachine.md) | Replays the trade 10,000 times and re-runs the rule on past sessions | To see what charges do |
| [`/nse-budget`](docs/skills/nse-budget.md) | Works out the number of shares that fits your max loss, charges included | The stop is set |
| [`/nse-risk`](docs/skills/nse-risk.md) | PASS or BLOCK against your limits | Before every order |
| [`/nse-broker`](docs/skills/nse-broker.md) | Records your yes, runs the paper account, prints order fields for live trading | After a PASS |

### Use at any time

| Skill | Job | When |
| --- | --- | --- |
| [`/nse-alerts`](docs/skills/nse-alerts.md) | Price, stop, target and square-off alerts; NSE hours and holidays | While a trade is open |
| [`/nse-events`](docs/skills/nse-events.md) | Warns what is due while you hold a stock: results, RBI, Fed, Budget, holidays | Before holding overnight |
| [`/nse-diary`](docs/skills/nse-diary.md) | Why you bought, what would prove you wrong, and what your own record shows | Before and after each trade |
| [`/nse-analyst`](docs/skills/nse-analyst.md) | Quarterly results in crore rupees, against last year and last quarter | After a company reports |
| [`/nse-insider`](docs/skills/nse-insider.md) | Promoter and director trades, bulk deals and block deals | In the evening |
| [`/nse-portfolio`](docs/skills/nse-portfolio.md) | Too much in one stock or sector? Risk to your stops, delivery charges at five brokers | Monthly, for what you keep |
| [`/nse-lab`](docs/skills/nse-lab.md) | Tests a buying rule on years of prices and says PASS or FAIL | Before you trust an idea |

### See three of them at work

| Entry: wait for the close | Risk: pass or block |
| --- | --- |
| [![Candles set an opening range, stay under it, then one closes above it and the tool says triggered.](docs/img/nse-entry.gif)](docs/skills/nse-entry.md) | [![One order passes ten checks. A bigger one with no stop is blocked.](docs/img/nse-risk.gif)](docs/skills/nse-risk.md) |

**Lab: this rule made a small profit on prices that moved purely by chance.** The tool still says FAIL, which is the right answer.

[![A rule is tested on random prices. Two checks pass, four fail, and the verdict is FAIL.](docs/img/nse-lab.gif)](docs/skills/nse-lab.md)

## Install

### Claude Code, as skills

```bash
git clone https://github.com/riki-nitdgp/nse-day-trader-skill.git
mkdir -p ~/.claude/skills
cp -r nse-day-trader-skill/skills/nse-* ~/.claude/skills/
```

### Claude Code, as a plugin

```
/plugin marketplace add riki-nitdgp/nse-day-trader-skill
/plugin install nse-day-trader@nse-day-trader
```

Installed this way the skills are called `/nse-day-trader:nse-scanner` and so on.

### Check the data sources

```bash
python3 ~/.claude/skills/nse-scanner/scan.py doctor
```

It tries all eight sources once and prints `OK` or `FAIL` for each.

## Quick start

Work in one folder of your own. Every file the skills write goes into an `nse/` folder there.

| When (IST) | Say to Claude |
| --- | --- |
| Once a week | `/nse-scanner universe` |
| Before 9:15 AM | `/nse-scanner daily` |
| After 9:35 AM | `/nse-scanner orb`, then pick **one** stock |
| Before the entry | `/nse-news SYMBOL`, `/nse-events check SYMBOL`, `/nse-diary write SYMBOL` |
| Watching | `/nse-entry watch SYMBOL` |
| On the trigger | `/nse-exit`, `/nse-timemachine`, `/nse-budget`, `/nse-risk` |
| The decision | `/nse-broker`, then type `yes` or `no` |
| While it is open | `/nse-alerts check`, `/nse-broker` paper-update |
| After 3:15 PM | `/nse-broker` paper-report, `/nse-diary import` |
| Any time | `/nse-lab` to test an idea, `/nse-portfolio check` for what you hold longer |

## Try it offline

No network and no Claude needed. This replays one real session (RELIANCE, 31 December 2026) from the test data. Run it from the
repo folder; `$NOW` pins the clock.

```bash
S=skills; F=tests/fixtures; NOW="2026-12-31 09:46"
python3 $S/nse-entry/entry.py check RELIANCE --offline $F --now "$NOW" --write
python3 $S/nse-exit/exit.py plan --now "$NOW" --write
python3 $S/nse-budget/size.py --now "$NOW" --write
python3 $S/nse-risk/check.py --now "$NOW"
python3 $S/nse-broker/ticket.py approve --index 1 --reply "yes" --now "$NOW"
python3 $S/nse-broker/ticket.py paper --index 1 --now "$NOW"
python3 $S/nse-broker/ticket.py paper-update --offline $F --now "2026-12-31 15:20"
```

## A real example

What that replay prints:

| Step | Result |
| --- | --- |
| Opening range, 9:15 to 9:30 | ₹1,215.70 to ₹1,223.00 |
| Entry | 9:45 AM at ₹1,223.50, the first bar to close above the range |
| Stop and target | ₹1,219.30 (range midpoint) and ₹1,231.90 (2R) |
| Size | 61 shares, decided by the 75% position cap on ₹1,00,000 |
| Reward:risk | 2.00 before charges, **1.33 after** |
| Win rate needed to break even | about 43%, not 33% |
| Paper result | filled at ₹1,221.00, stopped at ₹1,218.60: **−₹219.98**, of which ₹73.58 was charges |

It is a losing trade on purpose. Showing what charges do to a tight stop is the point.

## Your rules

Copy `skills/nse-budget/config.example.json` to `nse/config.json` in your working folder, or let `/nse-budget` set it up with you.

| Key | Default | Meaning |
| --- | --- | --- |
| `budget` | 100000 | Money set aside for this, in rupees |
| `cash_buffer_pct` | 10 | Share of the budget that always stays in cash |
| `max_position_pct` / `max_order_inr` | 75 / 80000 | Largest position and largest order |
| `max_loss_per_trade_inr` | 1000 | Loss at the stop, charges included |
| `max_daily_loss_inr` | 3000 | Total at risk in a day |
| `max_trades_per_day` | 3 | New entries in a day |
| `min_reward_risk` | 1.0 | Measured after charges |
| `no_entries_before` / `no_entries_after` | 09:30 / 14:30 | Entry window, IST |
| `flat_by` | 15:05 | Out by then, win or lose (15:10 at the latest) |
| `slippage_pct` | 0.05 | Paid on paper market fills and stops |
| `blocked` | `[]` | Symbols never to trade |
| `broker` | dhan | Sets the charges: `zerodha`, `dhan`, `groww`, `angelone` or `upstox` |
| `charges` | `{}` | Your own rates, if they differ from the broker's published ones |
| `charges_warn_pct` | 25 | Warns when charges add this much to the price risk of a trade |
| `daily_goal_inr` | 1000 | Reports count the days that made this much. Nothing is traded to reach it |
| `pause_after_losses` | 3 | Losses in a row that stop new entries for that day and the next trading day |
| `max_weekly_loss_pct` / `max_monthly_loss_pct` | 5 / 10 | Share of the budget that stops new entries until Monday / next month |
| `max_one_stock_pct` / `max_one_sector_pct` / `max_total_risk_pct` | 20 / 35 / 6 | `/nse-portfolio` limits: rules of thumb, not tested results |
| `extra_holidays` | `{}` | Sudden NSE holidays, `{"YYYY-MM-DD": "reason"}` |
| `paper` | true | Paper account |
| `live_without_proof` | false | Real money stays blocked until 50 finished paper trades show a profit after charges |

## How it works

```
scanner → news → entry → exit → timemachine → budget → risk → broker
                  │        │         │           │        │       │
            entry.json  plan.json    │     orders.json  risk.json paper.json
                              timemachine.json
```

- **The day ends at 3:15 PM for this pack.** Since 7 December 2026 the NSE trades every stock to 3:30 PM, then holds a closing auction to
  3:40 PM for stocks with F&O contracts. (From 3 August to 4 December those stocks stopped at 3:15 PM.) Brokers square off intraday
  positions well before the close, so the pack plans nothing after 3:15 PM and is flat by 3:05 PM.
- **Charges are in every number.** Brokerage, STT, exchange and SEBI fees, stamp duty and GST. The defaults were checked on
  1 January 2027 and can be changed in the config.
- **The Time Machine** draws each 5-minute bar from the stock's own bars at the same time of day over about 60 days. A bar that touches
  both sides counts as the stop. Same data and same seed give the same numbers. **In our own test its odds did not help pick better trades**,
  and it says so before every result.
- **Your broker matters on small trades.** ₹7,500 bought and sold the same day costs about ₹8 at Zerodha or Dhan and ₹20 at Upstox, Groww
  or Angel One. `size.py --brokers` shows it for your trade, and small trades that pay too much get a warning.
- **Loss pauses limit damage, they do not make a losing method win.** Replayed on our 112 paper trades, the three-in-a-row pause cut the loss
  from ₹1,371 to ₹870 only by making 76 trades instead of 112: the loss per trade hardly changed (₹11 against ₹12).
- **Paper fills are strict.** A limit order fills only if a later bar trades at the price. There is no fill on hope.
- **Paper and live never mix.** Each has its own portfolio file, trade count and daily loss.
- **A yes lasts 5 minutes.** After that the order has to be checked and approved again.
- **Orders carry a fingerprint.** Change anything after the risk check and the order has to be checked again.

## Does the strategy work?

**No.** The opening-range breakout loses money after charges. Tested on real 5-minute bars, 5 October to 31 December 2026:

| Stocks | Trades | Won | Average after charges and slippage | Entering at random |
| --- | --- | --- | --- | --- |
| 100 | 3,203 | 36% | **−0.30R** | −0.13R |
| 123 others | 3,941 | 36% | **−0.31R** | −0.17R |

R is the amount risked on a trade. Before charges the average is about zero; charges and slippage of 0.2% a trade are the loss. Eight other
intraday ideas (gaps, morning leaders and losers, afternoon momentum and more) were also tried. Each one lost money in December, on days
that were not used to pick them.

So use the pack to learn, on paper. The risk manager blocks real money until your own paper record has 50 finished trades and a profit.
Repeat the test on your computer:

```bash
python3 skills/nse-scanner/scan.py universe
python3 skills/nse-timemachine/timemachine.py backtest --limit 100
```

## Ten-day paper test

`paper/run_day.py` runs a finished day through the real scanner, entry, exit, budget, risk and broker tools, bar by bar, and adds the
day's profit or loss to a journal. The rules were fixed before the first day: see [`paper/PLAN.md`](paper/PLAN.md).

## Data sources

| Source | Used for |
| --- | --- |
| Yahoo Finance (`.NS` symbols) | Candles, quotes, quarterly results |
| [market-lab](https://github.com/heysanjeevv/market-lab) MCP server (optional) | Saved candles, scans, trading rules and filings when the sites above cannot be reached |
| `nsearchives.nseindia.com` | Security list, Nifty 500, announcements, insider filings, bulk and block deals |

Both are public and free. Yahoo's endpoints are unofficial, can lag and can change. If the NSE refuses a scripted download, save the
file in a browser and pass it in with the tool's file option (`--file`, `--index-file`, `--bulk-file` or `--block-file`).

## Safety

A real order needs all of these, every time:

1. `/nse-risk` passed that exact order within the last 15 minutes.
2. You typed an explicit `yes` for that one order. "ok", "sure" and "yes to all" are refused.
3. You approved the broker connector's own permission card in Claude.
4. You set `"paper": false` yourself.
5. Your paper record has 50 finished trades with a profit after charges.

`ticket.py` never talks to a broker. For live trading it prints the fields for a Dhan Super Order (entry, target and stop-loss
together), which goes through Dhan's own connector. **That live path has not been tested with a real order.** Set every order tool
to "Needs approval", start with one share, and ask your broker which SEBI rules for API orders (such as a static IP) apply to you.

Never put API keys, PINs or passwords in a chat or in this repo. `.gitignore` keeps your `nse/` folder, with your trades and
rules, out of git.

## Known limits

- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
- The holiday list covers 2026 and 2027. Muhurat sessions are not included.
- Yahoo sometimes misses a quarter of results. The tool names it and prints `n/a`.
- NSE's insider feed can go stale for months. The tool warns when it does.
- RBI policy dates after March 2027 were not published yet, and the Budget day is only the usual one. `/nse-events` says so.
- `/nse-lab` uses today's stock list: companies that failed are missing, so its results look better than they were.
- A stop is a plan, not a guarantee: gaps and lower circuits can fill far past it.

## Development

```bash
python3 -m unittest discover -s tests
```

The tests run offline. They also check the guides: a quoted line, option or link that no longer exists fails. After changing what a tool prints,
update its guide and run `python3 docs/make_gifs.py` (needs `pip install pillow`). `tests/mutate.py` breaks the code on purpose and reports how many breaks the tests catch.

```
.claude-plugin/          plugin and marketplace manifests
skills/nse-*/SKILL.md    instructions Claude follows
skills/nse-*/*.py        the tool for that skill
skills/nse-*/nse.py      shared engine: calendar, ticks, charges, data readers
docs/                    a guide and an animation for each skill, and the scripts that make them
paper/                   ten-day paper test: plan, runner, daily data step
tests/                   test suite and fixtures
```

`nse.py` is copied into every skill folder so each one works on its own, and a test fails if the copies differ. After editing one:

```bash
for d in skills/nse-*/; do [ "$d" = "skills/nse-scanner/" ] || cp skills/nse-scanner/nse.py "$d"; done
```

`RELIANCE.json` holds one real session. `DEMO-60d.json` has 45 synthetic sessions before it and is for testing only: never read
its odds as real. Each December, add the next year's holidays from the NSE circular to `HOLIDAYS` in `nse.py`, and the
RBI, Fed and Budget dates to `MARKET_EVENTS`. Check `BROKERS` against the brokers' price pages at the same time.

## Credits

The Indian version of [day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill) by Jake Schincariol: same eleven jobs
and method, with the tools rewritten for the NSE, plus four more. Not affiliated with him, the NSE, SEBI, Yahoo, Dhan or Zerodha.

[MIT License](LICENSE)
