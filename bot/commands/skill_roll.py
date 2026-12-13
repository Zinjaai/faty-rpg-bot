"""Fate skill check rolls for the Fate RPG bot.

Command syntax::

    /skill | /s                             -> roll 4dF with no modifier
    /skill <name>                           -> roll 4dF for a named skill
    /skill <multi word name> [+/-mod]       -> multi-word skill names supported
    /skill <name> <+2>                      -> numeric modifier (trailing)

This is a plain skill roll — it does not implement any specific Fate action.
For contested rolls against a fixed difficulty, use :command:`/overcome` or
:command:`/create-advantage` instead.

The modifier must be the last token and start with + or -. All preceding tokens
are joined as the skill name. Each die is -1, 0, or +1 (classic Fate/Fudge dice).
The sum plus the modifier maps to a quality label via :data:`SKILL_VALUE2NAME`.
"""

from __future__ import annotations

from bot.command_utils import (
    format_fate_roll,
    roll_fate_dice,
    split_modifiers,
    split_trailing_vs,
    strip_prefix,
)

# Prefixes that trigger this handler, sorted longest-first to avoid collisions.
_SKILL_PREFIXES = ("/skill", "/s")


def handle_skill_command(msg: str) -> str | None:
    """Entry point for ``/skill`` and its short alias ``/s``.

    Returns a reply string or *None* if this isn't a skill-roll command.
    """
    remainder = strip_prefix(msg, _SKILL_PREFIXES)
    if remainder is None:
        return None

    words = remainder.lower().split()

    # /skill no longer supports opposition rolls — reject a trailing vs clause
    # and point the user at the right command instead.
    clause = split_trailing_vs(words)
    if clause is not None or (words and words[-1] == "vs"):
        return (
            "/skill does not support opposed rolls.\n"
            "Use `/overcome <skill> [+mod] [vs ±N]` for overcome checks,\n"
            "or `/create-advantage [new|existing] <skill> [+mod] [vs ±N]` for advantage attempts."
        )

    modifier = split_modifiers(words)
    skill_name = " ".join(words) if words else "skill"

    dice_display, roll_value = roll_fate_dice(4)
    line = format_fate_roll(
        skill_name, dice_display, roll_value, modifier, action="Skill"
    )
    return line
