# Fate RPG Discord Bot

A Discord bot for rolling dice and running checks according to the **Fate** tabletop ruleset (4dF skill rolls, contested rolls, resource management, and roll tables).

Want to add the bot to your own server? [Invite link](https://discord.com/oauth2/authorize?client_id=1535572945194319982)

> **Note:** Commands are plain text — just type them in the chat (e.g. `/skill climbing +2`). To enable the "Message Content Intent" in the Discord Developer Portal (Bot settings), which the bot needs to read messages.

## Commands

| Command | Description |
|---|---|
| `/help` `[command]` | Show all commands, or details for one (e.g. `/help skill`) |
| `/skill` `/s` `[name] [+mod]` | Roll 4dF Fate dice for a plain skill check |
| `/attack` `/atk` `/att` `/at` `<attribute> [+mod] [vs ±N\|vs N]` | Attack action roll — optionally against a static opposition value (hits, boosts, success with style) |
| `/defend` `/def` `<attribute> [+mod] [vs ±N\|vs N]` | Defend action roll — optionally against a static attack value (avoid it, or suffer a hit) |
| `/overcome` `/oc` `/o` `<skill> [+mod] [vs ±N\|vs N]` | Overcome action roll — attain your goal, with outcomes ranging from serious cost to boost |
| `/create-advantage` `/ca` `/adv` `[new\|existing] <skill> [+mod] [vs ±N\|vs N]` | Create an Advantage — create a new aspect or use an existing one |
| `/dice` `/d` `[x]dy[+/-mod]` | Arbitrary dice roll (supports `d` or `w` as separator, optional modifier) |
| `/resource` `/r` `<name> [x]dy` | Resource usage roll — **1** = downgrade; max = greater success *with style*, but may also cost you the resource |
| `/table list` `/t list` | List all available roll tables |
| `/table <name>` `[times]` (alias: `/t`) | Roll weighted random entries from a table |
| `/table show <name>` (`/t show …`) | Show entries and weights of a table |
| `/table new <name> :: e1~w \| e2 \| ...` (`/t new …`) | Create a custom table (weight optional, default 1) |
| `/table add <parent[/sub]> <name[~w]> :: e1 \| e2 \| ...` (`/t add …`) | Add a weighted subtable to a custom table |
| `/table delete <name[/sub]>` (`/t delete …`) | Delete a custom table or subtable (built-ins are protected) |

## Skill Checks (`/skill`, `/s`)

Rolls 4dF (classic Fate/Fudge dice: each die is −1, 0, or +1). The sum plus an optional modifier maps to a quality ladder label (Mediocre → Legendary+++, etc.).

- `/skill` — bare check with no skill name
- `/s climbing` — named skill (short alias)
- `/skill athletics +2` — multi-word skill names and trailing `+/-mod` modifiers are supported

This is a plain roll — for contested checks against a difficulty, use `/overcome` or `/create-advantage` instead.

## Overcome Rolls (`/overcome`, `/oc`, `/o`)

Rolls 4dF for an overcome action. Add `vs ±N` (or `vs N`) to roll against a **static opposition value**:

```
/overcome athletics +2 vs +5
**Overcome [athletics]**: :green_square:  :brown_square:  :white_large_square:  :green_square: => +1+2 = **+3 [Good]**
:scales: vs **+5 [Superb]**
:x: **Failure** (2 shifts) — you don't attain your goal. Alternatively, you may succeed at a **serious cost**…
```

| Result | Outcome |
|---|---|
| Failure | You don't attain your goal, or succeed at a serious cost |
| Tie | You attain your goal at a minor cost |
| Success | You attain your goal without any cost |
| Success with style (3+ shifts) | Goal attained **and** you gain a :sparkles: **boost** |

## Create an Advantage (`/create-advantage`, `/ca`, `/adv`)

Rolls 4dF for a create-an-advantage action. Optionally specify `new` (default) or `existing` before the skill name to choose between creating a new situation aspect or using one that's already in play:

```
/ca athletics +3 vs -1
**New Advantage [athletics]**: :green_square:  :green_square:  :brown_square:  :white_large_square: => +2+3 = **+5 [Superb]**
:scales: vs **-1 [Mediocre+]**
:sparkles: **Success with style** (+6 shifts) — you create a situation aspect with **2 free invocations**.

/adv existing will +2 vs +3
**Existing Advantage [will]**: :brown_square:  :green_square:  :white_large_square:  :green_square: => +1+2 = **+3 [Good]**
:scales: vs **+3 [Good]**
:white_check_mark: **Success** (+0 shifts) — you place a :sparkles: **free invocation** on the aspect.
```

| Result | New Aspect | Existing Aspect |
|---|---|---|
| Failure | Don't create it, or someone else gets the free invoke | Give a free invoke to someone else |
| Tie | Get a :sparkles: **boost** instead of the aspect | Place a free invocation on the aspect |
| Success | Create aspect with **1 free invoke** | Place a free invocation on the aspect |
| Success with style (3+ shifts) | Create aspect with **2 free invocations** | Place **2 free invocations** on the aspect |

## Attack & Defend Rolls (`/attack` `/atk` `/att` `/at`, `/defend` `/def`)

Rolls 4dF for an attribute (the attribute name is required), with an optional trailing `+/-mod`. Add `vs ±N` (or `vs N`) to roll against a **static opposition value** — only you roll dice; the result is compared directly to that value and the outcome explains what it causes, per the Fate Core rules for the attack and defend actions.

```
/attack fight +1 vs -3
**Attack [fight]**: :green_square:  :green_square:  :brown_square:  :brown_square: => +1+1 = **+2 [Fair]**
:scales: vs **-3 [Terrible+]**
:sparkles: **Success with style** (+5 shifts) — inflict a **5-shift hit**, or take a **4-shift hit** and gain a :sparkles: **boost** instead.

/defend athletics +2 vs +3
**Defend [athletics]**: :green_square:  :green_square:  :brown_square:  :brown_square: => +1+2 = **+3 [Good]**
:scales: vs **+3 [Good]**
:broken_heart: **Failure** (1 shift) — the attack lands: suffer a **1-shift hit** (take stress or consequences, or be taken out of the conflict).
```

| Result | Attack | Defend |
|---|---|---|
| Failure | No harm inflicted; the target's defend succeeded | You suffer a hit of that many shifts (stress/consequences, or taken out) |
| Tie | No harm, but you gain a **boost** | You grant your opponent a **boost** |
| Success | Inflict a hit equal to the shifts | You avoid the attack / advantage attempt |
| Success with style (3+ shifts) | As a success, plus a **boost** (or trade one shift of the hit for it) | Avoid the attack **and** gain a **boost** |

## Resource Rolls (`/resource`, `/r`)

- `/resource wood` → 1d6 (default)
- `/r food d8` → 1d8
- `/resource supplies 3w6` → three six-sided dice (German `w` separator also works for all commands)
- Rolling a **1** = resource downgrade
- Rolling the **max** = greater success — you succeed *with style*, but there is a cost: the resource may also downgrade

## Roll Tables (`/table`, short alias `/t`)

Built-in tables: `weather`, `random_event`, `npc_mood`, `npc_motivation`, `npc_quirk`, `scene_complication`, `story_twist`.

- `/table list` (or `/t list`) — list all tables
- `/table weather` — roll once on a table (weighted)
- `/table random_event 5` — roll five times (`/t random_event 5` also works)
- `/table show npc_mood` — inspect entries and weights
- `/table new my_loot :: sword~3 | shield~2 | potion` — create a custom table (weight optional)
- `/table add my_loot gems~2 :: ruby | opal~3` — add a subtable; rolls report the path, e.g. `my_loot > gems: ruby`
- `/table delete my_loot` — remove a custom table (`my_loot/gems` removes just the subtable)

Custom tables persist in `roll_tables.json`. In Docker deployments the file is stored on a named volume at `/data` (see `compose.yml`). Paths are configurable via environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `ROLL_TABLES_FILE` | `roll_tables.json` (project root) | Roll table persistence path |
| `BOT_LOG_FILE` | `discord.log` (`/data/discord.log` in Docker) | Bot log file path |

## For Contributors / AI Agents

See [AGENTS.md](AGENTS.md) for project structure, guidelines on adding new commands, and how the registry-driven help system works.

Shared parsing/rolling/formatting helpers live in `bot/command_utils.py`; shared static data (dice faces, skill ladder, outcome text) lives in `bot/definitions/`.

```bash
# Syntax check
python -m py_compile main.py bot/*.py bot/commands/*.py bot/definitions/*.py tests/test_debug.py

# Built-in test suite: routing + deterministic outcome-text assertions
python tests/test_debug.py --test

# Try a single command without connecting to Discord
python tests/test_debug.py "/attack fight +2 vs -1"
```