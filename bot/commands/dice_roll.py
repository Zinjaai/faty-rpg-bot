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

# Prefixes that trigger this handler, sorted longest-first to avoid collisions.
_DICE_PREFIXES = ("/dice", "/d")

import random
import re

# Matches: count (optional, default 1), d/w separator, sides, optional +/-mod.
_DICE_RE = re.compile(r"^(\d*)[dDwW](\d+)([+-]\d+)?$")


def _strip_dice_prefix(msg: str) -> str | None:
    """Strip /dice or /d prefix, returning the remainder.

    Returns *None* if neither prefix matches. Prefixes are checked
    longest-first so /dice is matched before /d.
    """
    stripped = msg.strip()
    lower = stripped.lower()
    for prefix in _DICE_PREFIXES:
        # Require a word boundary: "/dice" matches, but "/deuce" must not.
        remainder = stripped[len(prefix) :]
        if lower.startswith(prefix) and (not remainder or remainder[0] == " "):
            return remainder.strip()
    return None


def parse_dice_command(msg: str) -> tuple[int, int, int] | None:
    """Parse ``/dice [x]dy[+/-mod]`` into (num_dice, sides, modifier).

    Accepts both /dice and /d prefixes.
    Returns *None* when the message does not match or isn't a dice command.
    """
    remainder = _strip_dice_prefix(msg)
    if remainder is None:
        return None
    if not remainder:
        return None  # No args -> usage hint handled by caller.

    match = _DICE_RE.match(remainder.lower())
    if not match:
        return None

    count_str, sides_str, mod_str = match.groups()
    num_dice = int(count_str) if count_str else 1
    sides = int(sides_str)
    modifier = int(mod_str) if mod_str else 0

    # Sanity bounds.
    num_dice = max(1, min(num_dice, 100))
    sides = max(2, min(sides, 1000))
    modifier = max(-100, min(modifier, 100))

    return num_dice, sides, modifier


def roll_dice(num_dice: int, sides: int, modifier: int = 0) -> str:
    """Roll *num_dice* dice with *sides* faces and format the result."""
    rolls = [random.randint(1, sides) for _ in range(num_dice)]
    total = sum(rolls) + modifier

    dice_str = " ".join(str(r) for r in rolls)
    mod_part = f" {modifier:+}" if modifier else ""

    return f":game_die: **{num_dice}d{sides}{mod_part}**: [{dice_str}] => **{total}**"


def handle_dice_command(msg: str) -> str | None:
    """Entry point for ``/dice`` and ``/d`` commands.

    Returns a reply string or *None* if this isn't a dice-roll command.
    """
    if _strip_dice_prefix(msg) is None:
        return None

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
