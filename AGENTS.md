# AI Instructions for faty-rpg-bot

Guidelines for AI agents (and humans) working on this repository.

## Project Structure

| Path | Purpose |
|---|---|
| `main.py` | **Minimal** entry point — bot setup + dispatch wiring only. Log file path configurable via `BOT_LOG_FILE` env var (default: `discord.log`). Do NOT add business logic here. |
| `bot/command_dispatch.py` | Pure message router: maps a message string to the right handler, no Discord imports. |
| `bot/slash_commands.py` | Native Discord slash commands (`/skill`, `/s`, `/dice`, `/d`, `/resource`, `/r`, `/table`, `/t`, `/help`): spec-driven wrappers that rebuild the canonical `/command args` text and route through `dispatch()`. Option tooltips come from `_OPTION_DESCRIPTIONS`; picker descriptions from `_COMMAND_SPECS`. |
| `bot/definitions/` | Shared static data: Fate dice emojis, skill ladder labels, built-in roll tables. |
| `bot/commands/skill_roll.py` | `/skill`, `/s` `[name] [+mod] [vs +N\|vs N]` — Fate 4dF skill checks, incl. contested rolls vs. fixed difficulty (overcome only). Note: `/r` is resource-only. |
| `bot/commands/dice_roll.py` | `/dice`, `/d` `[x]dy[+/-mod]` — Arbitrary dice rolls |
| `bot/commands/resource_roll.py` | `/resource`, `/r` `<name> [x]dy` — Resource usage rolls (xdy). Max = greater success with style, but may also cost the resource. |
| `bot/domain/table.py` | Composite `Table` model (entries are `LeafTableEntry` or owned subtable `Table`s, keyed by text/name) + JSON repository `load_tables`/`save_tables` (`roll_tables.json` at project root; override path via `ROLL_TABLES_FILE` env var for Docker volume mounts) |
| `bot/commands/roll_tables.py` | `/table`, `/t` (`list`, `show`, `new`, `add`, `delete` subcommands) — command parsing/formatting on top of the domain tables |
| `bot/commands/help_command.py` | `/help` — Dynamic help text from command registry |
| `tests/test_debug.py` | Test/debug harness: single-command simulation, REPL, smoke tests |

## Adding a New Roll/Command Module

When introducing a new slash-command (e.g. `/combat`, `/initiative`, etc.):

1. **Create a dedicated module** (`bot/commands/<command_name>.py`) with:
   - A `handle_<name>_command(msg: str) -> str | None` entry point that returns a reply string or `None`.
   - Parsing, rolling logic, and formatting all inside that module.
   - No imports from `main.py` (avoid circular dependencies).

2. **Register in the help system** — In `bot/commands/help_command.py`, add a `register_command(CommandInfo(...))` call inside `_register_all()`:
   ```python
   register_command(CommandInfo(
       name="/yourcmd",
       usage="/yourcmd <args>",
       description="One-line summary of what it does.",
       examples=["/yourcmd example1", "/yourcmd example2"],
   ))
   ```

3. **Wire into the dispatcher** — Add one `elif` branch in `bot/command_dispatch.py`'s `dispatch()`:
   ```python
   elif _starts_with_word(stripped, "/yourcmd"):
       return handle_yourcmd_command(msg)
   ```
   And add the corresponding import at the top of that file.
   Use `_starts_with_word()` (not raw `startswith`) so short aliases like `/d`
   don't swallow unrelated commands. (`main.py` only calls `dispatch()` — it
   should not change.)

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
- Put shared static data (dice emojis, skill ladder labels, built-in tables) in `bot/definitions/`, not inline in command modules.

## Testing Commands Locally

```bash
# Syntax check all files
.venv/bin/python -m py_compile main.py bot/command_dispatch.py bot/commands/*.py tests/test_debug.py

# Quick smoke test of a command module (without Discord connection)
.venv/bin/python -c "from bot.commands.resource_roll import handle_res_command; print(handle_res_command('/res wood 2d6'))"

# Full built-in smoke suite / REPL / single command via the test harness
.venv/bin/python tests/test_debug.py --test
.venv/bin/python tests/test_debug.py --repl
.venv/bin/python tests/test_debug.py "/skill climbing +2"
```

## What NOT to Do

- Don't add business logic to `main.py`.
- Don't create monolithic handler files — one command family per module.
- Don't forget to register new commands in the help system.
- Don't use Python 2-style `except X, Y:` syntax (use `except (X, Y):`).