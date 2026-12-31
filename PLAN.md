# Ten-day paper test: the plan, written before the first day

Written on 31 December 2026. Changed once, at 00:30 on 1 January 2027, before the first trading day: the amount is now ₹10,000 (what Riki
plans to start with) instead of ₹1,00,000, and account C was added. Nothing below changes from here until the ten days are over.

- **Days:** the ten NSE trading days from 1 January to 14 January 2027.
- **Money:** ₹10,000 of pretend money in each account. No real order is placed. At most ₹100 lost per trade and ₹300 a day, one position
  up to ₹7,500, no borrowed money.
- **Goal Riki set:** ₹1,000 a day. That is 10% a day; it is reported each day, not used to change the rules.
- **Account A, intraday:** the opening-range breakout with the pack's default settings, run by `run_day.py`. It scans the F&O stocks every 5
  minutes, takes the most traded stock that broke out on that bar, up to 3 trades a day, and is out by 3:05 PM.
- **Account B, swing:** market-lab's own paper log. It writes each signal down before the next market open and follows it.
  Its log uses ₹10 lakh in 10 slots, which is fixed in market-lab, so it is compared in percent. With ₹10,000 some of its stocks cost more
  than a whole slot and could not be bought.
- **Account C, hold:** on 1 January at the open, half in NIFTYBEES and half in GOLDBEES, then left alone. Chosen after seeing 2023 to 2026
  results, so it is a comparison, not proof.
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

## When real money could be considered

Not after these ten days. The pack asks for 50 finished paper trades first. All of these must be true: 50 or more trades, a profit after
charges, better than the same money in the Nifty, and no rule broken. If any is false, the answer is no.
