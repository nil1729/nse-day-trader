# NSE Day Trader

**Fifteen Claude skills that help you plan, check and practise trades on India's National Stock Exchange, with brokerage and taxes counted in every
number.**

Say "find me breakouts" or "how many shares can I buy?" and Claude runs the numbers. You start with pretend money on real prices.

> **Disclaimer: for learning and research only. Invest at your own risk.** You can lose some or all of your money. Nothing here is investment
> advice or a recommendation to buy or sell. Read the [full disclaimer](#disclaimer).
>
> The breakout strategy used as the example here [lost money](#does-the-strategy-work) in our test. SEBI found that over 70% of individual intraday
> traders in the cash market lost money in FY23.

![Eight skills light up one after another: scanner, news, entry, exit, time machine, budget, risk and broker. The paper trade ends with a loss of 219.98 rupees.](docs/img/flow.gif)

*One trade from start to finish, on real RELIANCE prices. It loses, and a third of the loss is charges. The news step and the past days behind the
odds are examples.*

## Why use it

- **It counts the charges.** Brokerage, STT, stamp duty, GST and fees for Zerodha, Dhan, Groww, Angel One and Upstox.
- **It holds you to your own limits.** Every order gets a PASS or a BLOCK, with the reason.
- **It is honest.** It tells you when a strategy loses, when data is missing, and when a result is only luck.
- **It starts on paper.** Real money stays blocked until 50 finished paper trades show a profit after charges.
- **It is free and simple.** Public data, no API key, plain Python 3.8 or newer, nothing else to install.

## Things to ask

| Ask Claude | What you get |
| --- | --- |
| "Scan the NSE for opening-range breakouts" | A short list of charts that fit the rule |
| "I have ₹1 lakh and want to risk ₹500 a trade. Set my rules" | Your limits, saved and used from then on |
| "Plan the exit for RELIANCE, then tell me how many shares" | Stop, target, size, and the loss in rupees if you are wrong |
| "Is anything due if I hold HDFCBANK over the weekend?" | Results, RBI, Budget and holiday dates on file |
| "Does buying oversold stocks work?" | A test on years of prices, and a PASS or FAIL |

## Install

**Claude on the web or desktop**

1. Open **Plugins** in the sidebar. Some accounts show **Customize**, then **Plugins**.
2. Choose **Add**, then **Add marketplace**, and enter `riki-nitdgp/nse-day-trader-skill`.
3. Add **nse-day-trader** from the list.
4. Let it reach the price sites. In **Settings**, then **Capabilities**, turn on **Use the internet while making files** (some accounts call it
   **Allow network egress**). Under **Allowed websites**, add the [three addresses it uses](#what-it-connects-to-and-what-it-keeps). Then start a
   new chat. This needs a paid plan, and on Team and Enterprise plans an Owner sets it.

**Claude Code**

```
/plugin marketplace add riki-nitdgp/nse-day-trader-skill
/plugin install nse-day-trader@nse-day-trader
```

Then ask Claude to "run the nse-scanner doctor". It tries each data source once and prints `OK` or `FAIL`.

Skills from a plugin carry its name in front: `/nse-day-trader:nse-scanner`. The short names are used below.

## Your first day

Work in one folder of your own, and stay on paper.

| When (India time) | Say to Claude |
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

### Two of them at work

[![Candles set an opening range, stay under it, then one closes above it and the tool says triggered.](docs/img/nse-entry.gif)](docs/skills/nse-entry.md)

*`/nse-entry` waits for a bar to close above the line. Real RELIANCE prices.*

[![A rule is tested on random prices. Two checks pass, four fail, and the verdict is FAIL.](docs/img/nse-lab.gif)](docs/skills/nse-lab.md)

*`/nse-lab` is given prices that move purely by chance. The rule still shows a small profit, and the tool still says FAIL. That is the right answer.*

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

**Claude.** What you type, and what the tools print, is part of your chat with Claude, under Anthropic's own privacy terms. Claude may also search the web for
headlines. If you connect a broker, or the optional [market-lab](https://github.com/heysanjeevv/market-lab) server, their own terms apply.

Never put an API key, PIN or password in a chat or a file here. The skills never ask for one. Made for adults only.

## Before any real order

No script here can place an order. For live trading, `/nse-broker` prints the order fields, and your broker's own Claude connector sends them. Every
time, all five must be true:

1. `/nse-risk` passed that exact order in the last 15 minutes.
2. You typed `yes` for that one order. "ok" and "yes to all" are refused.
3. You approved the broker connector's own permission card.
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
| `could not reach …` in the Claude app | Do step 4 of [Install](#install), then start a new chat |
| The NSE refuses a download | Open the link the tool prints, save the file, and give it to Claude |
| `no nse/universe.txt` | Run `/nse-scanner universe` once |
| Results differ from your broker | Your broker's price and contract note are the ones that count |

Found a bug or a safety problem? [Open an issue](https://github.com/riki-nitdgp/nse-day-trader-skill/issues). Leave out account numbers and holdings.

**More to read:** [Guides](docs/README.md) · [All the rules](docs/rules.md) · [How it works](docs/how-it-works.md) · [Development](docs/development.md)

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

## Credits

The Indian version of [day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill) by Jake Schincariol: same eleven jobs
and method, with the tools rewritten for the NSE, plus four more. Not affiliated with him, the NSE, SEBI, Yahoo, Dhan or Zerodha.

[MIT License](LICENSE)
