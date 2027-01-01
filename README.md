# NSE Day Trader

**Fifteen skills for your AI assistant that help you plan, check and practise trades on India's National Stock Exchange, with brokerage and taxes
counted in every number.**

Say "find me breakouts" or "how many shares can I buy?" and your AI app runs the numbers. You start with pretend money on real prices.

**Works with** Claude, OpenAI Codex, Gemini CLI, Cursor, GitHub Copilot and other apps that read [Agent Skills](https://agentskills.io).

> **Disclaimer: for learning and research only. Invest at your own risk.** You can lose some or all of your money. Nothing here is investment
> advice or a recommendation to buy or sell. Read the [full disclaimer](#disclaimer).
>
> The breakout strategy used as the example here [lost money](#does-the-strategy-work) in our test. SEBI found that over 70% of individual intraday
> traders in the cash market lost money in FY23.

![Eight skills light up one after another: scanner, news, entry, exit, time machine, budget, risk and broker. The paper trade ends with a loss of 219.98 rupees.](docs/img/flow.gif)

*One trade from start to finish, on real RELIANCE prices. It loses, and a third of the loss is charges. The news step and the past days behind the
odds are examples.*

**Jump to:** [Install](#install) · [Your first day](#your-first-day) · [The skills](#the-skills) · [See every skill](#see-every-skill) ·
[Does it work?](#does-the-strategy-work) · [Privacy](#what-it-connects-to-and-what-it-keeps) · [Help](#help) · [Disclaimer](#disclaimer) · [Guides](docs/README.md)

## Why use it

- **It counts the charges.** Brokerage, STT, stamp duty, GST and fees for Zerodha, Dhan, Groww, Angel One and Upstox.
- **It holds you to your own limits.** Every order gets a PASS or a BLOCK, with the reason.
- **It is honest.** It tells you when a strategy loses, when data is missing, and when a result is only luck.
- **It starts on paper.** Real money stays blocked until 50 finished paper trades show a profit after charges.
- **It is free and simple.** Public data, no API key, plain Python 3.8 or newer, nothing else to install.

## Things to ask

| Ask | What you get |
| --- | --- |
| "Scan the NSE for opening-range breakouts" | A short list of charts that fit the rule |
| "I have ₹1 lakh and want to risk ₹500 a trade. Set my rules" | Your limits, saved and used from then on |
| "Plan the exit for RELIANCE, then tell me how many shares" | Stop, target, size, and the loss in rupees if you are wrong |
| "Is anything due if I hold HDFCBANK over the weekend?" | Results, RBI, Budget and holiday dates on file |
| "Does buying oversold stocks work?" | A test on years of prices, and a PASS or FAIL |

## Install

**Codex, Gemini CLI, Cursor, GitHub Copilot, Claude Code and others**

One command. It asks which of your apps to install for, and needs [Node.js](https://nodejs.org):

```bash
npx skills add riki-nitdgp/nse-day-trader --skill '*' -g
```

**Claude on the web or desktop**

Open **Plugins**, choose **Add**, then **Add marketplace**, enter `riki-nitdgp/nse-day-trader`, and add **nse-day-trader**.

**Then, in every app**

1. Let it reach the [three price sites](#what-it-connects-to-and-what-it-keeps). Many apps block internet access for commands until you allow it.
2. Ask it to "run the nse-scanner doctor". It tries each data source once and prints `OK` or `FAIL`.

The [install guide](docs/install.md) has the steps for each app, and a way without Node.js.

**How to call a skill:** type `/nse-scanner` in most apps, or `$nse-scanner` in Codex. Claude plugins add a name in front: `/nse-day-trader:nse-scanner`. You can
also just ask in your own words.

> You need an app that can run commands, with Python 3.8 or newer. A plain chat window cannot run the tools.

## Your first day

Work in one folder of your own, and stay on paper.

| When (India time) | Ask your AI app |
| --- | --- |
| The evening before | "Set my trading rules", then `/nse-scanner universe` |
| After 9:35 AM | `/nse-scanner orb`, then pick **one** stock |
| Before you go on | `/nse-news SYMBOL` and `/nse-events SYMBOL` |
| Waiting | `/nse-entry watch SYMBOL` |
| It triggers | `/nse-diary write SYMBOL`, `/nse-exit`, `/nse-budget`, `/nse-risk` |
| Your decision | `/nse-broker`, then type `yes` or `no` |
| While it is open | `/nse-alerts add from my plan` |
| After 3:15 PM | `/nse-broker` for the result, then `/nse-diary import` |

New to the words? The [guides](docs/README.md#the-words-you-will-meet) explain them in plain English.

## The skills

Each name opens its guide, with an animation and a worked example.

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

## See every skill

Each animation is drawn from what the tool really prints. Click one to open its guide.

### The eight steps of a trade

#### /nse-scanner

Reads hundreds of NSE charts and lists the few that fit a rule you can name.

[![25 small charts are read one by one. Three that closed above their first 15 minutes turn green, and the user picks RELIANCE.](docs/img/nse-scanner.gif)](docs/skills/nse-scanner.md)

*RELIANCE is real. The 24 DEMO charts are made up.*

#### /nse-news

Shows what your companies told the NSE since you last looked, and flags what matters.

[![Five company filings appear. Two are crossed out, one from a company not on the list and one older than 24 hours. A board meeting for results is flagged as important.](docs/img/nse-news.gif)](docs/skills/nse-news.md)

*The companies and filings are made up.*

#### /nse-entry

Watches one stock bar by bar and says the moment your setup is confirmed.

[![Three candles set the opening range. Two more stay under it while the tool says wait. The 9:40 candle closes above the range and the tool says triggered at 9:45 AM.](docs/img/nse-entry.gif)](docs/skills/nse-entry.md)

*Real 5-minute prices of RELIANCE on 31 December 2026.*

#### /nse-exit

Sets the price where you admit you were wrong and the price where you take the profit, before you buy.

[![The chart shows the entry at 1,223.50, then a red zone down to the stop and a green zone up to the target. Two bars show the reward to risk falling from 2.00 to 1.33 after charges.](docs/img/nse-exit.gif)](docs/skills/nse-exit.md)

*Real prices of RELIANCE on 31 December 2026, at 61 shares.*

#### /nse-timemachine

Replays your plan 10,000 times with pieces of the stock's own past days, then takes off the charges.

[![Many price paths spread out from the entry. Most hit the red stop line, fewer reach the green target line. Counters show 26.0 percent target first and 71.2 percent stop first.](docs/img/nse-timemachine.gif)](docs/skills/nse-timemachine.md)

*The entry is real. The 45 past sessions are made-up test data, so never read these odds as real.*

#### /nse-budget

Turns the most you are willing to lose into a number of shares.

[![Four bars show how many shares each limit allows: 205, 61, 65 and 73. The smallest, 61, is highlighted and becomes the size of the trade.](docs/img/nse-budget.gif)](docs/skills/nse-budget.md)

*Real prices of RELIANCE on 31 December 2026, with the default rules and ₹1,00,000.*

#### /nse-risk

Checks every order against your own limits and answers PASS or BLOCK.

[![An order passes ten checks and gets a green PASS stamp. A second order with 90 shares and no stop fails four checks and gets a red BLOCK stamp.](docs/img/nse-risk.gif)](docs/skills/nse-risk.md)

*Order 1 is the example trade. Order 2 is made up to show a block.*

#### /nse-broker

Shows you one order, asks for a clear yes, and runs it as a paper trade on real prices.

[![A ticket for 61 RELIANCE shares asks for a yes. The reply ok is refused and yes is recorded. The price then falls to the stop at 11:35 and the paper trade loses 219.98 rupees.](docs/img/nse-broker.gif)](docs/skills/nse-broker.md)

*Real 5-minute prices of RELIANCE on 31 December 2026. The money is pretend.*

### Skills for any time

#### /nse-alerts

Watches your stop, your target and the clock, and tells you once when something is reached.

[![A price line runs between a green target and a red stop, with a blue dot at each look. At 11:42 the price reaches the stop and the bell rings.](docs/img/nse-alerts.gif)](docs/skills/nse-alerts.md)

*Real 5-minute prices of RELIANCE on 31 December 2026.*

#### /nse-events

Tells you what is due while you would hold a stock, before you buy it.

[![A calendar from 15 January to 5 February shows HDFC Bank results, a market holiday, the US Fed, the Budget and the RBI. Holding for one day meets nothing. Holding three days runs through the results.](docs/img/nse-events.gif)](docs/skills/nse-events.md)

*Real dates for January and February 2027. HDFC Bank's results day comes from press reports of its notice. The Budget date is the usual day, not yet announced.*

#### /nse-diary

Writes down why you bought, then shows what your own record says.

[![A diary page is filled in: why I bought, and what would prove me wrong. The result, minus 219.98 rupees, appears beside it, then a lesson.](docs/img/nse-diary.gif)](docs/skills/nse-diary.md)

*The example trade on real RELIANCE prices, 31 December 2026.*

#### /nse-analyst

Lines up a company's quarters in crore rupees and says plainly what changed.

[![Bars show TCS net profit by quarter. The latest, 13,884 crore, is 4.0 percent above the quarter before. One quarter is missing, so the comparison with last year says n/a.](docs/img/nse-analyst.gif)](docs/skills/nse-analyst.md)

*Real TCS figures from Yahoo's copy of the filed results.*

#### /nse-insider

Shows what company insiders and big traders had to tell the exchange about their own trades.

[![Four large deals are listed. Two from the same firm, one buy and one sell, are crossed out. Then a director's filing shows an ESOP allotment reported three days later.](docs/img/nse-insider.gif)](docs/skills/nse-insider.md)

*The companies, people and deals are made up.*

#### /nse-portfolio

Shows if too much of your money sits in one stock or one sector, and what you lose if every stop is hit.

[![Bars show the share of each holding. EXBANK is at 34 percent, over the 20 percent limit. Two bank stocks together are 46 percent, over the 35 percent sector limit.](docs/img/nse-portfolio.gif)](docs/skills/nse-portfolio.md)

*The holdings are made up.*

#### /nse-lab

Tests a buying rule on years of prices and says PASS or FAIL after six checks.

[![A rule buys at new 20-day highs on random prices. It shows a small profit, but four of six checks fail and the verdict is FAIL.](docs/img/nse-lab.gif)](docs/skills/nse-lab.md)

*40 made-up stocks whose prices moved at random. FAIL is the right answer, because there is nothing to find.*

## Does the strategy work?

**No.** The opening-range breakout loses money after charges. Tested on real 5-minute bars, 5 October to 31 December 2026:

| Stocks | Trades | Won | Average after charges and slippage | Entering at random |
| --- | --- | --- | --- | --- |
| 100 | 3,203 | 36% | **−0.30R** | −0.13R |
| 123 others | 3,941 | 36% | **−0.31R** | −0.17R |

R is the amount risked on a trade. Before charges the average is about zero; charges and slippage of 0.2% a trade are the loss. Eight other
intraday ideas (gaps, morning leaders and losers, afternoon momentum and more) were also tried. Each one lost money in December, on days
that were not used to pick them.

So use the pack to learn, on paper. You can [repeat this test](docs/skills/nse-timemachine.md) yourself.

## Your rules

These matter most. The [full list](docs/rules.md) has every setting.

| Setting | Default | Meaning |
| --- | --- | --- |
| `budget` | 100000 | Money set aside for this, in rupees |
| `max_loss_per_trade_inr` | 1000 | Most you lose at the stop, charges included |
| `max_daily_loss_inr` | 3000 | Most at risk in a day |
| `max_trades_per_day` | 3 | New trades in a day |
| `pause_after_losses` | 3 | Losses in a row that stop new trades for that day and the next trading day |
| `broker` | dhan | Sets the charges: `zerodha`, `dhan`, `groww`, `angelone` or `upstox` |
| `paper` | true | Pretend money |

## What it connects to, and what it keeps

**Downloads.** The scripts only read public pages, from these addresses:

| Address | Why |
| --- | --- |
| `query1.finance.yahoo.com`, `query2.finance.yahoo.com` | Prices and quarterly results. Unofficial, and can lag or change |
| `nsearchives.nseindia.com` | Stock lists, company filings, insider trades, bulk and block deals |

If you give `/nse-insider` a link to one filing, it opens that link too, and only on `nseindia.com` or `nseindia.in`.

A request holds a stock symbol and a date range. It never holds your name, budget, trades or holdings. As with any website, they can see your
internet address.

**Files.** Your rules, paper trades, diary and holdings are saved as plain files in an `nse/` folder where you work. They stay until you delete them.
The scripts upload nothing. There are no accounts, no analytics and no ads.

**Your AI app.** What you type, and what the tools print, goes to the company behind your AI app, under its own privacy terms. The app may also search the web for
headlines. If you connect a broker, or the optional [market-lab](https://github.com/heysanjeevv/market-lab) server, their own terms apply.

Never put an API key, PIN or password in a chat or a file here. The skills never ask for one. Made for adults only.

## Before any real order

No script here can place an order. For live trading, `/nse-broker` prints the order fields, and your broker's own MCP server sends them. Every
time, all five must be true:

1. `/nse-risk` passed that exact order in the last 15 minutes.
2. You typed `yes` for that one order. "ok" and "yes to all" are refused.
3. You approved it in your AI app's own permission prompt. Never use live trading in an app set to run things without asking.
4. You set `"paper": false` yourself.
5. Your paper record shows 50 finished trades and a profit after charges.

**The live path has not been tested with a real order.** Start with one share, and ask your broker which SEBI rules for API orders apply to you.

## Good to know

- NSE cash stocks, buys only. No F&O, no short selling, no borrowed money.
- A stop is a plan, not a promise. A price can jump past it.
- Holidays are known for 2026 and 2027, and RBI dates to March 2027.

There is more in [known limits](docs/how-it-works.md#known-limits).

## Help

| Problem | Try this |
| --- | --- |
| `could not reach …` | Allow the price sites in your AI app: see the [install guide](docs/install.md#let-it-reach-the-price-sites) |
| The app does not use the skill | Call it by name: `/nse-scanner`, or `$nse-scanner` in Codex |
| The NSE refuses a download | Open the link the tool prints, save the file, and give it to your AI app |
| `no nse/universe.txt` | Run `/nse-scanner universe` once |
| Results differ from your broker | Your broker's price and contract note are the ones that count |

Found a bug or a safety problem? [Open an issue](https://github.com/riki-nitdgp/nse-day-trader/issues). Leave out account numbers and holdings.

**More to read:** [Install](docs/install.md) · [Guides](docs/README.md) · [All the rules](docs/rules.md) · [How it works](docs/how-it-works.md) · [Development](docs/development.md)

## Disclaimer

This project is for **learning and research only**. If you trade or invest, you do it **at your own risk**.

- **Not advice.** Nothing here is investment, financial, legal or tax advice, or a recommendation to buy, sell or hold anything.
- **Not registered with SEBI.** The author is not a SEBI-registered investment adviser or research analyst. Before you invest, speak to one who is.
- **You can lose money.** Trading shares carries a high risk, and a stop may not limit your loss.
- **Results are not promises.** Paper trades, tests on past prices and odds do not show what will happen next.
- **Data can be wrong.** Prices, results, dates and charges come from free sources. They can be late, missing or incorrect. Check them with the NSE
  and your broker.
- **You decide.** You are responsible for every order you place, and for following the law and your broker's rules.
- **No warranty.** The software is provided as it is, under the [MIT License](LICENSE). The authors are not liable for any loss.

## License

[MIT License](LICENSE). Not affiliated with the NSE, SEBI, Yahoo, or any AI company or broker named here.
