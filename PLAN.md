# Ten-day paper test: the plan, written before the first day

Written on 31 December 2026. Nothing below changes until the ten days are over.

- **Days:** the ten NSE trading days from 1 January to 14 January 2027.
- **Money:** ₹1,00,000 of pretend money. No real order is placed.
- **Account A, intraday:** the opening-range breakout with the pack's default settings, run by `run_day.py`. It scans the F&O stocks every 5
  minutes, takes the most traded stock that broke out on that bar, up to 3 trades a day, and is out by 3:05 PM.
- **Account B, swing:** market-lab's own paper log. It writes each signal down before the next market open and follows it.
- **Yardstick:** the same money left in the Nifty.

## What we expect

Account A should LOSE. It lost about 0.3 times the amount risked per trade in the last three months. It runs because it exercises every
tool each day, which is how bugs are found.

## What may change during the test

- Bugs in the tools are fixed as they are found and noted in the journal, with the version.
- Trading rules, sizes and stock choice are NOT changed. Changing them after seeing results would make the ten days worthless as a test.

## What ten days can and cannot show

They show whether the tools work every day and what charges cost. They cannot show that a method makes money: about 30 trades is far too
few. A profit here would not be proof, and neither would a loss.
