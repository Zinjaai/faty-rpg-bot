"""Native Discord slash commands — spec-driven, thin wrappers over dispatch.

discord.py's ``commands.Bot`` only shows autocomplete for *message* commands,
not plain text starting with ``!``. To make commands appear in Discord's native
slash-command picker (the preview shown when a user types ``/``), we register
real application slash commands here.

Design: each command family is described once as data (:data:`_COMMAND_SPECS`)
— name, description and an option list — and mapped to one typed callback
implementation via :func:`register_slash_commands`. Aliases (``/s`` for
``/skill``, ``/t`` for ``/table``, etc.) reuse the *same* implementation: they
route through the identical text-dispatch path anyway, so there is no behavioural
difference. Every callback simply rebuilds the canonical ``/command args...``
string and routes it through :func:`bot.command_dispatch.dispatch`, keeping all
parsing, rolling and formatting in their own modules (see AGENTS.md).

Note: for these to be visible in Discord at all, the bot's invite must include
the ``applications.commands`` OAuth2 scope. The first sync may take up to an
hour to propagate; subsequent updates are usually fast.
"""

from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from bot.command_dispatch import dispatch

# Shared mutable custom-tables store, injected by main.py at startup so the
# slash path and the message path operate on the same table objects.
_CUSTOM_TABLES: dict = {}


def set_custom_tables_store(store: dict) -> None:
    """Point the slash-command path at the shared custom-tables store."""
    _CUSTOM_TABLES.clear()
    _CUSTOM_TABLES.update(store)


def _apply_descriptions(func) -> None:  # type: ignore[no-untyped-def]
    """Attach per-option tooltips to *func* using :data:`_OPTION_DESCRIPTIONS`.

    discord.py's ``@app_commands.describe`` decorator sets a private attribute
    (``__discord_app_commands_param_description__``) on the callback that is read
    when the command is serialised for Discord. We call it programmatically here so
    option descriptions live in one data table instead of scattered decorators.
    """
    param_names = [
        name for name in _OPTION_DESCRIPTIONS if name in func.__annotations__
    ]
    if param_names:
        app_commands.describe(**{k: _OPTION_DESCRIPTIONS[k] for k in param_names})(func)


async def _forward(interaction: discord.Interaction, text: str) -> None:
    """Dispatch *text* and reply with the result (or a usage hint)."""
    await interaction.response.send_message(
        dispatch(text, _CUSTOM_TABLES) or "(no response)"
    )


# ---------------------------------------------------------------------------
# Text builders: interaction options -> canonical "/command ..." dispatcher text.
# Aliases produce identical text — dispatch treats them equivalently.
# ---------------------------------------------------------------------------


def _skill_text(skill: str, modifier: str, difficulty: str) -> str:
    """``/skill [name] [+mod] [vs +N|vs N]``."""
    parts = []
    if skill.strip():
        # Discord passes multi-word input as a single string; keep spaces.
        parts.append(skill.strip())
    if modifier.strip() and modifier.strip().lstrip("+-") != "0":
        parts.append(modifier.strip())
    if difficulty.strip():
        parts.extend(["vs", difficulty.strip()])
    text = "/skill"
    for part in parts:
        text += f" {part}"
    return text


def _attack_text(action: str, attribute: str, modifier: str, opposition: str) -> str:
    """``/attack <attribute> [+mod] [vs ±N]`` and the ``/defend`` equivalent.

    Both commands share this builder: *action* is the command name
    (``"attack"`` or ``"defend"``), and the remaining slots map onto the
    attribute name, its optional modifier and the optional static opposition
    value (``vs`` clause).
    """
    parts = []
    if attribute.strip():
        # Discord passes multi-word input as a single string; keep spaces.
        parts.append(attribute.strip())
    if modifier.strip() and modifier.strip().lstrip("+-") != "0":
        parts.append(modifier.strip())
    if opposition.strip():
        parts.extend(["vs", opposition.strip()])
    text = f"/{action}"
    for part in parts:
        text += f" {part}"
    return text


def _dice_text(dice: str) -> str:
    """``/dice [x]dy[+/-mod]``."""
    dice = dice.strip()
    return f"/dice {dice}" if dice else "/dice"  # bare -> usage hint


def _resource_text(resource: str, dice_rolled: str) -> str:
    """``/resource <name> [x]dy``."""
    text = f"/resource {resource.strip()}"
    if dice_rolled.strip():
        text += f" {dice_rolled.strip()}"
    return text


def _table_text(table_name: str, times: int | str, definition: str) -> str:
    """``/table <name> [times]`` and its subcommand forms.

    The positional slots map onto ``<name>``, ``[times]`` and trailing free
    text. Subcommands (``list``, ``show x``, ``delete x``) and the free-form
    ``new`` form are rebuilt by rejoining all slots into one canonical
    single-line command string for the dispatcher.
    """
    a1 = str(table_name).strip() if table_name else ""

    # Collect trailing tokens (times may hold an int roll count or free text).
    extra_tokens: list[str] = []
    if isinstance(times, str) and times.strip():
        extra_tokens.append(times.strip())
    elif isinstance(times, int) and times not in (0, 1):
        extra_tokens.append(str(min(times, 20)))
    if definition and str(definition).strip():
        extra_tokens.append(str(definition).strip())

    if not a1:
        return "/table"  # bare /table -> usage hint from the dispatcher

    lowered = a1.lower()
    text = f"/table {lowered}"
    if extra_tokens:
        text += " " + " ".join(extra_tokens)
    return text


def _help_text(command: str) -> str:
    """``/help [command]``."""
    command = command.strip()
    return f"/help {command}" if command else "/help"


# ---------------------------------------------------------------------------
# Option metadata per argument name. These are applied programmatically with
# @app_commands.describe-equivalents at registration time, so the picker shows
# a helpful tooltip when a user focuses an option.
# ---------------------------------------------------------------------------

_OPTION_DESCRIPTIONS: dict[str, str] = {
    "skill": "Skill name (multi-word ok), e.g. 'athletics'",
    "attribute": "Attribute/skill used for the roll, e.g. 'fight' or 'athletics'",
    "modifier": "Modifier, e.g. +2 or -1",
    "difficulty": "Fixed difficulty to beat, e.g. +5 (omit for a plain roll)",
    "opposition": "Static opposition value to beat, e.g. -1 (omit for a plain roll)",
    "dice": "Dice spec, e.g. 2d6 or d20+1",
    "resource": "Resource name, e.g. wood or food",
    "dice_rolled": "Dice to roll, e.g. d8 or 3w6 (default 1d6)",
    "table": "Table name, or subcommand: list | show | new | add | delete",
    "times": "Number of rolls (default 1)",
    "definition": "Table definition for 'new', e.g. ':: sword~3 | shield'",
    "command": "Command to get details for, e.g. skill",
}


# ---------------------------------------------------------------------------
# Command implementations. Parameter order defines Discord's positional argument
# order — keep required options first. Each implementation is reused verbatim by
# its aliases (no separate code per alias).
# ---------------------------------------------------------------------------


async def _skill_cmd(
    interaction: discord.Interaction,
    skill: str = "",
    modifier: str = "",
    difficulty: str = "",
) -> None:
    await _forward(interaction, _skill_text(skill, modifier, difficulty))


async def _attack_cmd(
    interaction: discord.Interaction,
    attribute: str = "",
    modifier: str = "",
    opposition: str = "",
) -> None:
    await _forward(interaction, _attack_text("attack", attribute, modifier, opposition))


async def _defend_cmd(
    interaction: discord.Interaction,
    attribute: str = "",
    modifier: str = "",
    opposition: str = "",
) -> None:
    await _forward(interaction, _attack_text("defend", attribute, modifier, opposition))


async def _dice_cmd(interaction: discord.Interaction, dice: str = "") -> None:
    await _forward(interaction, _dice_text(dice))


async def _resource_cmd(
    interaction: discord.Interaction, resource: str, dice_rolled: str = ""
) -> None:
    # ``resource`` is required; Discord enforces required-before-optional order.
    await _forward(interaction, _resource_text(resource, dice_rolled))


async def _table_cmd(
    interaction: discord.Interaction,
    table: str = "",
    times: int = 1,
    definition: str = "",
) -> None:
    await _forward(interaction, _table_text(table, times, definition))


async def _help_cmd(interaction: discord.Interaction, command: str = "") -> None:
    await _forward(interaction, _help_text(command))


# ---------------------------------------------------------------------------
# Spec table + registration.
# ---------------------------------------------------------------------------

# (command name shown in Discord, description shown in the picker,
# implementation callback). Aliases point at shared implementations.
_COMMAND_SPECS: list[tuple[str, str, object]] = [
    ("skill", "Roll 4dF for a Fate skill check", _skill_cmd),
    ("s", "Short alias for /skill", _skill_cmd),
    ("attack", "Attack roll: <attribute> [+mod] [vs ±N]", _attack_cmd),
    ("defend", "Defend roll: <attribute> [+mod] [vs ±N]", _defend_cmd),
    ("dice", "Roll arbitrary dice: [x]dy[+/-mod]", _dice_cmd),
    ("d", "Short alias for /dice", _dice_cmd),
    ("resource", "Roll x dice for a resource: <name> [x]dy", _resource_cmd),
    ("r", "Short alias for /resource", _resource_cmd),
    (
        "table",
        "Roll on a random table: list | show <name> | new ... | add ... | delete ...",
        _table_cmd,
    ),
    ("t", "Short alias for /table", _table_cmd),
    ("help", "Show available bot commands", _help_cmd),
]


def register_slash_commands(bot: commands.Bot) -> None:
    """Attach native application slash commands to *bot*'s command tree."""

    def _command(name: str, description: str, func):  # type: ignore[no-untyped-def]
        bot.tree.command(name=name, description=description)(func)

    for name, description, impl in _COMMAND_SPECS:
        _apply_descriptions(impl)
        _command(name, description, impl)
