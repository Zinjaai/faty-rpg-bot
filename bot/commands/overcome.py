"""Overcome action rolls for the Fate RPG bot.

Command syntax::

    /overcome <skill> [+/-mod] [vs ±N|vs N]   -> roll 4dF for an overcome check
    /oc <skill> [+/-mod] [vs ±N|vs N]         -> short alias
    /o <skill> [+/-mod] [vs ±N|vs N]          -> shorter alias

The optional ``vs`` clause supplies a **static opposition value** — the target
number to beat, e.g. ``/overcome athletics +2 vs +5`` or ``/oc will vs 3``.
Only the roller rolls dice; the result is compared directly against the static
value, and the outcome explains what happens per the Fate Core rules for the
overcome action:

* **Fail** — you don't attain your goal, or you succeed at a serious cost.
* **Tie** — you attain your goal but at a minor cost.
* **Success** — you attain your goal without any cost.
* **Success with style** (margin ≥ 3 shifts) — you attain your goal *and* gain
  a boost.

The skill name is required; a bare ``/overcome`` returns a usage hint.
Multi-word skill names are supported.
"""

from __future__ import annotations

from bot.command_utils import (
    format_fate_roll,
    format_opposition_line,
    roll_fate_dice,
    split_modifiers,
    split_trailing_vs,
    strip_prefix,
)
from bot.definitions.outcomes import MarginText
from bot.definitions.overcome import overcome_outcome

# Prefixes that trigger this handler, longest first so ``/overcome`` is never
# confused with its short aliases ``/oc`` or ``/o``.
_OVERCOME_PREFIXES = ("/overcome", "/oc", "/o")


def _parse_overcome_command(
    msg: str, prefixes: tuple[str, ...]
) -> tuple[str, int, int | None] | None:
    """Parse ``<prefix> [skill] [+/-mod] [vs ±N]``.

    Returns ``(skill_name, modifier, opposition)`` where *opposition* is *None*
    when no ``vs`` clause was given, or *None* if the message doesn't start with
    one of *prefixes* or is otherwise malformed (no skill name, dangling vs).
    """
    remainder = strip_prefix(msg, prefixes)
    if remainder is None:
        return None

    words = remainder.lower().split()

    # Extract the optional trailing "vs <value>" clause.
    opposition: int | None = None
    clause = split_trailing_vs(words)
    if clause is not None:
        opposition = clause.value
        words = list(clause.rest)
    if words and words[-1] == "vs":
        return None  # Dangling or malformed "vs" -> usage hint.

    # Parse the trailing modifier from what remains.
    modifier = split_modifiers(words)
    if not words:
        return None  # No skill name -> usage hint.

    return " ".join(words), modifier, opposition


def handle_overcome_command(msg: str) -> str | None:
    """Entry point for ``/overcome`` and its aliases ``/oc``, ``/o``.

    Returns a reply string or *None* if this isn't an overcome-roll command.
    """
    parsed = _parse_overcome_command(msg, _OVERCOME_PREFIXES)
    if parsed is None:
        return (
            "Usage: `/overcome <skill> [+/-mod] [vs ±N|vs N]`\n"
            "Examples:\n"
            "  `/overcome athletics +3` — plain overcome roll\n"
            "  `/oc will +2 vs +5` — roll against a static difficulty\n"
            "The skill name is required; a margin of 3+ shifts is a success with style."
        )

    skill_name, modifier, opposition = parsed
    dice_display, roll_value = roll_fate_dice(4)
    total = roll_value + modifier
    line = format_fate_roll(
        skill_name, dice_display, roll_value, modifier, action="Overcome"
    )

    if opposition is None:
        return line

    outcome_fn: MarginText = overcome_outcome
    return f"{line}\n{format_opposition_line(opposition)}\n{outcome_fn(total - opposition)}"
