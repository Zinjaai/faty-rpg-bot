"""Pure command dispatch logic — no Discord imports required.

This module contains the core routing logic that maps an incoming message
string to a handler function and returns the reply (or None). It is used by
both the live bot (:mod:`main`) and the test/debug harness
(:mod:`test_debug`), ensuring identical behaviour in production and testing.

Commands are typed as plain text (``/skill climbing +2``) — no native
Discord slash-command registration is involved.
"""

from __future__ import annotations

from bot.command_utils import matches_any
from bot.commands.attack import handle_attack_command
from bot.commands.create_advantage import handle_create_advantage_command
from bot.commands.defend import handle_defend_command
from bot.commands.dice_roll import handle_dice_command
from bot.commands.help_command import handle_help_command
from bot.commands.overcome import handle_overcome_command
from bot.commands.resource_roll import handle_res_command
from bot.commands.roll_tables import handle_table_command
from bot.commands.skill_roll import handle_skill_command
from bot.domain.table import Table

# Routing table: prefixes (longest first) -> the handler that owns them.
# The short aliases live here rather than in the handlers so that routing and
# the word-boundary rules are stated once. ``/d`` belongs to /dice, which is
# why /defend has no short alias.
_SKILL_PREFIXES = ("/skill", "/s")
_ATTACK_PREFIXES = ("/attack", "/atk", "/att", "/at")
_DEFEND_PREFIXES = ("/defend", "/def")
_OVERCOME_PREFIXES = ("/overcome", "/oc", "/o")
_CA_PREFIXES = ("/create-advantage", "/ca", "/adv")
_DICE_PREFIXES = ("/dice", "/d")
_RESOURCE_PREFIXES = ("/resource", "/r")
_TABLE_PREFIXES = ("/table", "/t")


def dispatch(
    msg: str,
    custom_tables: dict[str, Table],
) -> str | None:
    """Route *msg* to the appropriate command handler.

    Returns the reply string, or *None* if no command matched.

    This is a **pure synchronous function** with no side effects beyond what
    individual handlers do (e. g. saving custom tables). It does NOT import or
    reference discord.py in any way.
    """
    stripped = msg.strip().lower()

    try:
        if matches_any(stripped, ("/help",)):
            return handle_help_command(msg)

        # Skill checks: /skill and short alias /s.
        elif matches_any(stripped, _SKILL_PREFIXES):
            return handle_skill_command(msg)

        # Attack/defend conflict rolls.
        elif matches_any(stripped, _ATTACK_PREFIXES):
            return handle_attack_command(msg)
        elif matches_any(stripped, _DEFEND_PREFIXES):
            return handle_defend_command(msg)

        # Overcome action rolls: /overcome and short aliases /oc, /o.
        elif matches_any(stripped, _OVERCOME_PREFIXES):
            return handle_overcome_command(msg)

        # Create an Advantage rolls: /create-advantage and aliases /ca, /adv.
        elif matches_any(stripped, _CA_PREFIXES):
            return handle_create_advantage_command(msg)

        # Arbitrary dice rolls: /dice and short alias /d.
        elif matches_any(stripped, _DICE_PREFIXES):
            return handle_dice_command(msg)

        # Resource rolls: /resource and short alias /r.
        elif matches_any(stripped, _RESOURCE_PREFIXES):
            return handle_res_command(msg)

        # Roll tables: /table and short alias /t.
        elif matches_any(stripped, _TABLE_PREFIXES):
            return handle_table_command(msg, custom_tables)

    except (ValueError, KeyError, OSError) as e:
        return f"Uhhhh! Internal error: {e!r}"

    return None
