# AI Instructions for faty-rpg-bot

Guidelines for AI agents (and humans) working on this repository.

## Project Structure

| Path | Purpose |
|---|---|
| `main.py` | **Minimal** entry point — bot setup + dispatch wiring only. Log file path configurable via `BOT_LOG_FILE` env var (default: `discord.log`). Do NOT add business logic here. |
| `bot/command_dispatch.py` | Pure message router: maps a message string to the right handler, no Discord imports. Commands are plain text (`/skill ...`), typed by users directly — no native slash-command registration. |
| `bot/command_utils.py` | **Helpers** shared by several command modules: prefix matching/stripping (`strip_prefix`, `matches_any`), dice-spec parsing and bounds (`parse_dice_spec`, `clamp_dice`), 4dF rolling and the ``**name**: dice`` / ``=> total [Quality]`` header (`roll_fate_dice`, `format_fate_roll`), and the `vs ±N` clause (`split_trailing_vs`, `split_modifiers`, `parse_signed_int`). Free of Discord imports and of state; **not** part of `definitions/` (that stays static data only). Add a helper here instead of copying it into a second command module. |
| `bot/definitions/` | Shared static data: Fate dice emojis, skill ladder labels, built-in roll tables, and outcome text split per action — shared machinery in `outcomes.py` (`STYLE_MARGIN`, `Outcome` enum, protocols, `outcome_line()`), attack in `attack.py`, defend in `defend.py`, overcome in `overcome.py`, create-advantage (new + existing) in `create_advantage.py`. |
| `bot/commands/skill_roll.py` | `/skill`, `/s` `[name] [+mod]` — plain Fate 4dF skill rolls (no opposition). Note: `/r` is resource-only. |
| `bot/commands/attack.py` | `/attack` (aliases `/atk`, `/att`, `/at`) `<attribute> [+mod] [vs ±N\|vs N]` — Fate Core attack action roll against static opposition (hits, boosts, success with style). |
| `bot/commands/defend.py` | `/defend` (alias `/def`) `<attribute> [+mod] [vs ±N\|vs N]` — Fate Core defend action roll against static opposition. No `/d` alias: it belongs to `/dice`. |
| `bot/commands/overcome.py` | `/overcome` (aliases `/oc`, `/o`) `<skill> [+mod] [vs ±N\|vs N]` — Fate Core overcome action rolls against static opposition. |
| `bot/commands/create_advantage.py` | `/create-advantage` (aliases `/ca`, `/adv`) `[new\|existing] <skill> [+mod] [vs ±N\|vs N]` — Fate Core create-an-advantage action rolls; mode keyword selects new vs. existing aspect outcome table. |
| `bot/commands/dice_roll.py` | `/dice`, `/d` `[x]dy[+/-mod]` — Arbitrary dice rolls |
| `bot/commands/resource_roll.py` | `/resource`, `/r` `<name> [x]dy` — Resource usage rolls (xdy). Max = greater success with style, but may also cost the resource. |
| `bot/domain/table.py` | Composite `Table` model (entries are `LeafTableEntry` or owned subtable `Table`s, keyed by text/name) + JSON repository `load_tables`/`save_tables` (`roll_tables.json` at project root; override path via `ROLL_TABLES_FILE` env var for Docker volume mounts) |
| `bot/commands/roll_tables.py` | `/table`, `/t` (`list`, `show`, `new`, `add`, `delete` subcommands) — command parsing/formatting on top of the domain tables |
| `bot/commands/help_command.py` | `/help` — Dynamic help text from command registry |
| `tests/test_debug.py` | Test/debug harness: single-command simulation, REPL, and the built-in suite (`--test`) — routing cases plus deterministic outcome-text cases in `OUTCOME_CASES` |

## Adding a New Roll/Command Module

When introducing a new command (e.e. `/combat`, `/initiative`, etc.):

1. **Create a dedicated module** (`bot/commands/<command_name>.py`) with:
   - A `handle_<name>_command(msg: str) -> str | None` entry point that returns a reply string or `None`.
   - Parsing, rolling logic, and formatting all inside that module.
   - No imports from `main.py` (avoid circular dependencies), and no imports
     from other `bot/commands/*` modules — reuse `bot/command_utils.py`
     instead of reaching into a sibling command.

2. **Register in the help system** — In `bot/commands/help_command.py`, add a `register_command(CommandInfo(...))` call inside `_register_all()`:
   ```python
   register_command(CommandInfo(
       name="/yourcmd",
       usage="/yourcmd <args>",
       description="One-line summary of what it does.",
       examples=["/yourcmd example1", "/yourcmd example2"],
   ))
   ```

3. **Wire into the dispatcher** — Add a prefix tuple and one `elif` branch in
   `bot/command_dispatch.py`'s `dispatch()`:
   ```python
   _YOURCMD_PREFIXES = ("/yourcmd", "/yc")   # longest first
   ...
   elif matches_any(stripped, _YOURCMD_PREFIXES):
       return handle_yourcmd_command(msg)
   ```
   And add the corresponding import at the top of that file.
   Use `matches_any()` (not raw `startswith`) so short aliases like `/d`
   don't swallow unrelated commands (`/defending` must not match `/d`);
   keep the same prefixes, longest-first, in the handler via `strip_prefix()`.
   (`main.py` only calls `dispatch()` — it should not change.)

4. **Update this file** — Add the new module to the Project Structure table above.

5. **Keep `main.py` minimal** — It should ONLY contain:
   - Bot/intents setup
   - The `on_message` dispatcher (routing only)
   - Logging/run configuration
   - Never put parsing, rolling logic, or formatting in main.py.

## Help Command Maintenance

The `/help` command is **registry-driven**. Commands auto-appear in help output when registered via `register_command()` in `help_command.py`. You do NOT need to edit the help text manually — just register your command's metadata.

If you add, rename, or remove a command:
- Update (or add) its `CommandInfo` registration in `_register_all()`.
- The `/help <command>` detail view also updates automatically from the same registry.

## Code Style

- Python ≥ 3.14 required (see `pyproject.toml`).
- Use type hints on all public functions.
- Return `str | None` from command handlers (`None` = not my command / no reply).
- Keep error handling in the dispatcher (`main.py`), not inside individual modules, unless the module needs to produce user-friendly error messages.
- Use emoji prefixes for Discord output consistency (e.g. `:game_die:` for rolls, `:book:` for help).
- Put shared static data (dice emojis, skill ladder labels, outcome text, built-in tables) in `bot/definitions/`, not inline in command modules.
- Put shared *behaviour* (parsing, rolling, formatting) in `bot/command_utils.py`, not in a second command module. Command modules must not import from each other — a `from bot.commands.X import ...` in `bot/commands/Y` means the logic belongs in `command_utils.py`.
- Resolve outcome-dependent text by classifying the margin once into a `bot.definitions.combat.Outcome` and calling exactly one text builder. Don't build all variants and pick one.

## Testing Commands Locally

```bash
# Syntax check all files
.venv/bin/python -m py_compile main.py bot/command_dispatch.py bot/commands/*.py tests/test_debug.py

# Full built-in suite (routing + deterministic outcome text) / REPL / one command
.venv/bin/python tests/test_debug.py --test
.venv/bin/python tests/test_debug.py --repl
.venv/bin/python tests/test_debug.py "/skill climbing +2"
```

Dice output is random, so assert on the *text* of a roll rather than its value:
stub the dice in the module that imported it (`attack_defend.roll_fate_dice = ...`),
the way `OUTCOME_CASES` in `tests/test_debug.py` does.

## What NOT to Do

- Don't add business logic to `main.py`.
- Don't create monolithic handler files — one command family per module.
- Don't forget to register new commands in the help system.
- Don't use Python 2-style `except X, Y:` syntax (use `except (X, Y):`).