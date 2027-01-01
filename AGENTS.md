# NSE Day Trader: instructions for AI agents

Fifteen skills for planning and paper trading NSE stocks. For learning and research only, not investment advice.

## Using the skills

Each skill is a folder in `skills/` with a `SKILL.md`. Read the one that fits the request, in full, before you run its tool.

| The user wants to | Skill |
| --- | --- |
| Find setups or breakouts | `nse-scanner` |
| Know what a company filed | `nse-news` |
| Know when to get in | `nse-entry` |
| Set a stop and target | `nse-exit` |
| See the odds after charges | `nse-timemachine` |
| Know how many shares | `nse-budget` |
| Check an order against the limits | `nse-risk` |
| Paper trade | `nse-broker` |
| Get price alerts or market hours | `nse-alerts` |
| See quarterly results | `nse-analyst` |
| See insider, bulk and block deals | `nse-insider` |
| Know what is due while holding | `nse-events` |
| Keep a trade diary | `nse-diary` |
| Check long-term holdings | `nse-portfolio` |
| Test a buying rule | `nse-lab` |

- In a `SKILL.md`, `SKILL_DIR` means the folder that holds that file.
- Run the tools from the user's own working folder. They save files in `nse/` there.
- If a site cannot be reached, say so. Never fill in a price from memory.

## Rules that always apply

- Paper trading is the default. Never switch it to live, and never loosen a limit to make an order pass.
- Record a yes only when the user typed it for that one order. Never write it for them.
- Never place a live order if the app runs tools without asking the user each time.
- Never ask for an API key, PIN or password.
- Never promise a profit or tell the user what to buy.

## Changing the code

Plain Python 3.8 and the standard library only. `nse.py` must be the same in every skill folder. Before you finish, run
`python3 -m unittest discover -s tests`. More in [docs/development.md](docs/development.md).
