"""Fate skill check rolls for the Fate RPG bot.

Command syntax::

    /skill | /s                             -> roll 4dF with no modifier
    /skill <name>                           -> roll 4dF for a named skill
    /skill <multi word name> [+/-mod]       -> multi-word skill names supported
    /skill <name> <+2>                      -> numeric modifier (trailing)

Contested rolls against a fixed difficulty are supported by appending
``vs +N`` or ``vs N``::

    /skill athletics +2 vs +5               -> overcome check against a +5 target
    /s athletics vs 3                       -> no attacker modifier; target is +3

The contested comparison implements the Fate Core rules for Opposed Rolls with
a fixed difficulty: only the roller rolls 4dF, and the result is compared
directly to the target value. The margin (in shifts) determines the outcome —
the roll must exceed the target to succeed, and a shift difference of at least
3 is a "success with style".

Note: contested rolls are only meaningful for *overcome*-style checks; they do
not represent attack/defend rolls and have no effect on attack resolution.

The modifier must be the last token (or directly precede ``vs``) and start with
+ or -. All preceding tokens are joined as the skill name.
Each die is -1, 0, or +1 (classic Fate/Fudge dice). The sum plus the modifier
maps to a quality label via :data:`SKILL_VALUE2NAME`.
"""

from __future__ import annotations

from bot.command_utils import (
    format_fate_roll,
    roll_fate_dice,
    shifts_word,
    split_modifiers,
    split_trailing_vs,
    strip_prefix,
)
from bot.definitions.combat import STYLE_MARGIN

# Prefixes that trigger this handler, sorted longest-first to avoid collisions.
_SKILL_PREFIXES = ("/skill", "/s")


def parse_contested_skill_command(user_input: str) -> tuple[str, int, int | None]:
    """Parse ``/skill [name] [+/-mod] [vs +N|vs N]`` into (skill_name, modifier, target).

    The contested clause is optional. If present it must be the final tokens
    ``vs <value>`` where value is signed (+N/-N) or a bare unsigned number
    (treated as +N). Everything before the clause forms the skill name and
    may carry its own trailing modifier.

    Returns ``(skill_name, modifier, target)``; *target* is *None* when no
    contested clause was given, and an unrecognized prefix likewise falls back
    to a generic "skill" roll. Invalid ``vs`` clauses are ignored (the tokens
    become part of the skill name).
    """
    remainder = strip_prefix(user_input, _SKILL_PREFIXES)
    if remainder is None:
        return "skill", 0, None
    words = remainder.lower().split()

    # Split off the contested clause, if present. An unparseable clause is
    # ignored here, leaving its tokens as part of the skill name.
    target_value: int | None = None
    clause = split_trailing_vs(words)
    if clause is not None:
        target_value = clause.value
        words = list(clause.rest)

    # Parse the roller's trailing modifier from what remains.
    modifier = split_modifiers(words)

    skill_name = " ".join(words) if words else "skill"
    return skill_name, modifier, target_value


def _format_contested_result(result: int, target: int) -> tuple[str, bool]:
    """Format a Fate Core overcome check against a fixed difficulty.

    The result must strictly exceed *target* to succeed (ties go to the
    obstacle/defense). Returns a human-readable outcome and whether it
    succeeded with style (a margin of at least :data:`STYLE_MARGIN` shifts).
    """
    difference = result - target

    if difference >= STYLE_MARGIN:
        outcome = (
            f"Succeeded with **style**! ({difference:+} {shifts_word(difference)})"
        )
        styled = True
    elif difference > 0:
        outcome = f"Success! ({difference:+} {shifts_word(difference)})"
        styled = False
    elif difference == 0:
        outcome = "Failure (tie — defender holds)"
        styled = False
    else:
        outcome = f"Failure ({abs(difference)} {shifts_word(difference)})"
        styled = False
    return outcome, styled


def handle_skill_command(msg: str) -> str | None:
    """Entry point for ``/skill`` and its short alias ``/s``.

    Returns a reply string or *None* if this isn't a skill-roll command.
    """
    if strip_prefix(msg, _SKILL_PREFIXES) is None:
        return None

    skill_name, modifier, target = parse_contested_skill_command(msg)
    dice_display, roll_value = roll_fate_dice(4)
    header, result_line = format_fate_roll(
        skill_name, dice_display, roll_value, modifier
    )

    if target is None:
        return f"{header}\n{result_line}"

    # Contested roll: compare against a fixed difficulty (no second dice roll).
    outcome, styled = _format_contested_result(roll_value + modifier, target)

    return (
        f"{header}\n"
        f"{result_line}\n"
        f":scales: vs **{target:+d}** (fixed difficulty)\n"
        f"{':sparkles:' if styled else ''} {outcome}"
    )
