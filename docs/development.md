# Development

[Home](../README.md) · [All guides](README.md)

## Try it offline

No network and no AI app needed. This replays one real session (RELIANCE, 31 December 2026) from the test data. Run it from the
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

## Tests

```bash
python3 -m unittest discover -s tests
```

The tests run offline. They also check the guides: a quoted line, option or link that no longer exists fails. After changing what a tool prints,
update its guide and run `python3 docs/make_gifs.py` (needs `pip install pillow`). `tests/mutate.py` breaks the code on purpose and reports how many breaks the tests catch.

```
.claude-plugin/          plugin and marketplace manifests, for Claude
AGENTS.md                short instructions for any AI app that opens this folder
skills/nse-*/SKILL.md    instructions the AI app follows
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

Only the owner can change `main`. On GitHub the tests run on the owner's own pull requests, or when the owner starts them from the **Actions** tab. If you
send a pull request from a fork, run the tests on your computer first and say so in it.

`RELIANCE.json` holds one real session. `DEMO-60d.json` has 45 synthetic sessions before it and is for testing only: never read
its odds as real. Each December, add the next year's holidays from the NSE circular to `HOLIDAYS` in `nse.py`, and the
RBI, Fed and Budget dates to `MARKET_EVENTS`. Check `BROKERS` against the brokers' price pages at the same time.
