"""Arbitrary dice rolls for the Fate RPG bot.

Command syntax::

    /dice | /d <xdy>       -> roll x dice with y sides (d or w separator)
    /dice | /d d<y>        -> shorthand for 1dy

Both ``/dice`` and ``/d`` are equivalent aliases.

Examples::

    /dice 2d6         -> two six-sided dice
    /d 1w20           -> one twenty-sided die (German 'w')
    /dice d4          -> single four-sided die
    /d 3d8+2          -> three eight-sided dice plus a +2 modifier

Supports optional numeric modifiers after the dice spec (+N or -N).
"""

from __future__ import annotations

import random

from bot.command_utils import parse_dice_spec, strip_prefix

# Prefixes that trigger this handler, sorted longest-first to avoid collisions.
_DICE_PREFIXES = ("/dice", "/d")


def parse_dice_command(msg: str) -> tuple[int, int, int] | None:
    """Parse ``/dice [x]dy[+/-mod]`` into (num_dice, sides, modifier).

    Accepts both /dice and /d prefixes. Returns *None* when the message does not
    match or isn't a dice command.
    """
    remainder = strip_prefix(msg, _DICE_PREFIXES)
    if remainder is None:
        return None  # Not a dice command.
    if not remainder:
        return None  # No args -> usage hint handled by caller.

    return parse_dice_spec(remainder)


def roll_dice(num_dice: int, sides: int, modifier: int = 0) -> str:
    """Roll *num_dice* dice with *sides* faces and format the result."""
    rolls = [random.randint(1, sides) for _ in range(num_dice)]
    total = sum(rolls) + modifier

    dice_str = ", ".join(str(r) for r in rolls)
    mod_part = f" {modifier:+}" if modifier else ""

    return f":game_die: **{num_dice}d{sides}{mod_part}**:\n=> [{dice_str}]{mod_part} = **{total}**"


def handle_dice_command(msg: str) -> str | None:
    """Entry point for ``/dice`` and ``/d`` commands.

    Returns a reply string or *None* if this isn't a dice-roll command.
    """
    parsed = parse_dice_command(msg)
    if parsed is None:
        # Bad syntax or bare /dice -> show usage.
        return (
            "Usage: `/dice [x]dy[+/-mod]`  (alias: `/d`)\n"
            "Examples:\n"
            "  `/dice 2d6` -> two six-sided dice\n"
            "  `/d d20` -> single twenty-sided die\n"
            "  `/dice 3w8+1` -> three eight-sided dice plus +1 (German 'w')\n"
            "Supports 'd' or 'w' as separator."
        )

    num_dice, sides, modifier = parsed
    return roll_dice(num_dice, sides, modifier)
