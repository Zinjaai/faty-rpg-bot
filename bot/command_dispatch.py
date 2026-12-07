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
from bot.commands.roll_tables import (
    RollTable,
    all_tables,
    format_table_list,
    handle_table_command,
)
from bot.commands.skill_roll import handle_skill_command


def dispatch(
    msg: str,
    custom_tables: dict[str, RollTable],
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

        elif stripped.startswith(("/skill", "/sk", "/s ", "/roll")) or stripped == "/s":
            return handle_skill_command(msg)

        elif stripped.startswith(("/dice", "/d ")) or stripped == "/d":
            return handle_dice_command(msg)

        elif (
            stripped.startswith(("/rs", "/res", "/resource", "/r ")) or stripped == "/r"
        ):
            return handle_res_command(msg)

        elif stripped.startswith("/table") or stripped == "/tables":
            if stripped == "/tables":
                return format_table_list(all_tables(custom_tables))
            return handle_table_command(msg, custom_tables)

    except (ValueError, KeyError, OSError) as e:
        return f"Uhhhh! Internal error: {e!r}"

    return None
