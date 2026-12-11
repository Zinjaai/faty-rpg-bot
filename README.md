# Fate RPG Discord Bot

A Discord bot for rolling dice and running checks according to the **Fate** tabletop ruleset (4dF skill rolls, contested rolls, resource management, and roll tables).

Want to add the bot to your own server? [Invite link](https://discord.com/oauth2/authorize?client_id=1535572945194319982)

> **Note:** All commands also exist as native Discord slash commands, so they appear in the `/` picker with argument previews (see `bot/slash_commands.py`). The first sync after deploying may take up to an hour to show everywhere; if a command doesn't appear, re-invite the bot using the link above (it includes the required `applications.commands` scope).

## Commands

| Command | Description |
|---|---|
| `/help` `[command]` | Show all commands, or details for one (e.g. `/help skill`) |
| `/skill` `/s` `[name] [+mod] [vs +N\|vs N]` | Roll 4dF Fate dice for a skill check — optionally against a fixed difficulty |
| `/attack` `/a` `<attribute> [+mod] [vs ±N\|vs N]` | Attack action roll — optionally against a static opposition value (hits, boosts, success with style) |
| `/defend` `<attribute> [+mod] [vs ±N\|vs N]` | Defend action roll — optionally against a static attack value (avoid it, or suffer a hit) *(no short alias: `/d` belongs to `/dice`)* |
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

### Contested rolls vs. fixed difficulty

Append `vs +N` or `vs N` to roll an **overcome** check against a fixed target value (no second dice roll):

```
/skill athletics +2 vs +5
=> +1+2 = **+3 [Good]**
:scales: vs **+5** (fixed difficulty)
 Failure (2 shifts)

/skill athletics +2 vs 1
=> +2+2 = **+4 [Great]**
:scales: vs **+1** (fixed difficulty)
:sparkles: Succeeded with **style**! (+3 shifts)
```

The result must exceed the target to succeed; ties go to the obstacle. A margin of **3 or more shifts** is a success *with style*.

## Attack & Defend Rolls (`/attack` `/a`, `/defend`)

Rolls 4dF for an attribute (the attribute name is required), with an optional trailing `+/-mod`. Add `vs ±N` (or `vs N`) to roll against a **static opposition value** — only you roll dice; the result is compared directly to that value and the outcome explains what it causes, per the Fate Core rules for the attack and defend actions.

```
/attack fight +1 vs -3
**fight**: :green_square:  :green_square:  :brown_square:  :brown_square:
=> +1+1 = **+2 [Fair]**
:scales: vs **-3** (static opposition)
:sparkles: **Success with style** (+5 shifts) — inflict a **5-shift hit**, or take a **4-shift hit** and gain a :sparkles: **boost** instead.

/defend athletics +2 vs +3
**athletics**: :green_square:  :green_square:  :brown_square:  :brown_square:
=> +1+2 = **+3 [Good]**
:scales: vs **+3** (static opposition)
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