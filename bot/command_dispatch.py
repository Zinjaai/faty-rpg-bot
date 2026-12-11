"""Pure command dispatch logic — no Discord imports required.

This module contains the core routing logic that maps an incoming message
string to a handler function and returns the reply (or None). It is used by
both the live bot (:mod:`main`) and the test/debug harness
(:mod:`test_debug`), ensuring identical behaviour in production and testing.
"""

from __future__ import annotations

from bot.commands.dice_roll import handle_dice_command
from bot.commands.help_command import handle_help_command
from bot.commands.resource_roll import handle_res_command
from bot.commands.roll_tables import handle_table_command
from bot.domain.table import Table
from bot.commands.skill_roll import handle_skill_command


def _starts_with_word(text: str, prefix: str) -> bool:
    """Return True if *text* starts with *prefix* followed by a word boundary.

    ``_starts_with_word("/s climbing", "/s")`` is True; ``_starts_with_word(
    "//skating", "/s")`` and bare ``"/sk"`` are False. A message that equals
    the prefix exactly (e.g. ``"/r"``) also matches.
    """
    return text == prefix or text.startswith(prefix + " ")


def dispatch(
    msg: str,
    custom_tables: dict[str, Table],
) -> str | None:
    """Route *msg* to the appropriate command handler.

    Returns the reply string, or *None* if no command matched.

    This is a **pure synchronous function** with no side effects beyond what
    individual handlers do (e.g. saving custom tables). It does NOT import or
    reference discord.py in any way.
    """
    stripped = msg.strip().lower()

    try:
        if stripped.startswith("/help"):
            return handle_help_command(msg)

        # Skill checks: /skill and short alias /s (word boundary enforced inside).
        elif _starts_with_word(stripped, "/skill") or _starts_with_word(stripped, "/s"):
            return handle_skill_command(msg)

        # Arbitrary dice rolls: /dice and short alias /d.
        elif _starts_with_word(stripped, "/dice") or _starts_with_word(stripped, "/d"):
            return handle_dice_command(msg)

        # Resource rolls: /resource and short alias /r.
        elif _starts_with_word(stripped, "/resource") or _starts_with_word(
            stripped, "/r"
        ):
            return handle_res_command(msg)

        # Roll tables: /t (short) and /table.
        elif _starts_with_word(stripped, "/table") or _starts_with_word(stripped, "/t"):
            return handle_table_command(msg, custom_tables)

    except (ValueError, KeyError, OSError) as e:
        return f"Uhhhh! Internal error: {e!r}"

    return None
