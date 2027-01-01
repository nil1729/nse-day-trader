# Install

[Home](../README.md) · [All guides](README.md)

The skills follow the open [Agent Skills](https://agentskills.io) format: a folder with a `SKILL.md` file and a small Python tool. Any app that reads this
format and can run commands can use them, whichever AI model it runs.

**You need** Python 3.8 or newer. There is nothing to `pip install`, and no API key.

## The quick way

This needs [Node.js](https://nodejs.org). It asks which apps to install for:

```bash
npx skills add riki-nitdgp/nse-day-trader --skill '*' -g
```

`-g` installs for your whole computer. Leave it out to install only in the current folder. To pick the app yourself, add one of these:

| App | Add |
| --- | --- |
| OpenAI Codex | `-a codex` |
| Gemini CLI | `-a gemini-cli` |
| Cursor | `-a cursor` |
| GitHub Copilot | `-a github-copilot` |
| Claude Code | `-a claude-code` |

Run the same command again to update.

## Without Node.js

Copy the folders yourself:

```bash
git clone https://github.com/riki-nitdgp/nse-day-trader.git
mkdir -p ~/.agents/skills
cp -r nse-day-trader/skills/nse-* ~/.agents/skills/
```

Codex, Gemini CLI, Cursor and GitHub Copilot all read `~/.agents/skills`. For Claude Code, use `~/.claude/skills` instead.

## Claude

**Web and desktop:** open **Plugins** (some accounts show **Customize**, then **Plugins**), choose **Add**, then **Add marketplace**, enter
`riki-nitdgp/nse-day-trader`, and add **nse-day-trader** from the list.

**Claude Code**, as a plugin:

```
/plugin marketplace add riki-nitdgp/nse-day-trader
/plugin install nse-day-trader@nse-day-trader
```

## Any other app

If your app can run commands but does not know skills, open this repo's folder in it. Ask it to read [`AGENTS.md`](../AGENTS.md) and then the `SKILL.md` you
need. You can also run every tool yourself: each [guide](README.md) lists the commands.

A plain chat window with no way to run commands cannot use the tools.

## Let it reach the price sites

The tools download from `query1.finance.yahoo.com`, `query2.finance.yahoo.com` and `nsearchives.nseindia.com`. Many apps block this for commands until you
allow it:

- **Apps on your computer:** allow internet access when the app asks, or in its sandbox settings.
- **Claude on the web or desktop:** in **Settings**, then **Capabilities**, turn on **Use the internet while making files** (some accounts call it **Allow
  network egress**) and add the three sites under **Allowed websites**. Then start a new chat. This needs a paid plan, and on Team and Enterprise
  plans an Owner sets it.

Then ask the app to "run the nse-scanner doctor". Every line should say `OK`.

## How to call a skill

| App | Type |
| --- | --- |
| Most apps | `/nse-scanner` |
| Codex | `$nse-scanner` |
| Claude, as a plugin | `/nse-day-trader:nse-scanner` |

Or ask in your own words. If the app does not pick the skill, name it: "use the nse-scanner skill".

## What has been tested

| Check | Codex 0.180 | Gemini CLI 0.74 | Claude |
| --- | --- | --- | --- |
| All 15 skills install and are found | Yes | Yes | Yes |
| Used in real conversations | Not yet | Not yet | Yes |

Cursor and GitHub Copilot are supported by the installer but have not been tried here. The tools give the same answers in every app, because they are plain
Python. How well the app follows the instructions depends on its model, so **stay on paper** with any app you have not tested yourself.
