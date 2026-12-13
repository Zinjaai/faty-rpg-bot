"""Create an Advantage action rolls for the Fate RPG bot.

Command syntax::

    /create-advantage [mode] <skill> [+/-mod] [vs ±N|vs N]
    /ca [mode] <skill> [+/-mod] [vs ±N|vs N]
    /adv [mode] <skill> [+/-mod] [vs ±N|vs N]

The optional *mode* keyword selects whether you're creating a **new** situation
aspect or using an **existing** one. It must come before the skill name and is
one of:

* ``new`` / ``n`` — create a new aspect (the default when omitted)
* ``existing`` / ``ex`` / ``e`` / ``use`` — use an existing aspect

The optional ``vs`` clause supplies a **static opposition value** — the target
number to beat. Only the roller rolls dice; the result is compared directly
against the static value, and the outcome explains what happens per the Fate
Core rules for the create-an-advantage action.

The skill name is required; a bare ``/create-advantage`` returns a usage hint.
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
from bot.definitions.create_advantage import (
    create_advantage_existing_outcome,
    create_advantage_new_outcome,
)
from bot.definitions.outcomes import MarginText

# Prefixes that trigger this handler, longest first.
_CA_PREFIXES = ("/create-advantage", "/ca", "/adv")

# Mode keywords recognised before the skill name. Maps each keyword to its
# canonical mode string used for header labelling and outcome selection.
_MODE_KEYWORDS: dict[str, str] = {
    "new": "new",
    "n": "new",
    "existing": "existing",
    "ex": "existing",
    "e": "existing",
    "use": "existing",
}

# Header action labels per mode.
_MODE_LABELS: dict[str, str] = {
    "new": "New Advantage",
    "existing": "Existing Advantage",
}


def _parse_ca_command(
    msg: str, prefixes: tuple[str, ...]
) -> tuple[str, str, int, int | None] | None:
    """Parse ``<prefix> [mode] <skill> [+/-mod] [vs ±N]``.

    Returns ``(mode, skill_name, modifier, opposition)`` where *mode* is
    ``"new"`` or ``"existing"``, *opposition* is *None* when no ``vs`` clause
    was given, or *None* if the message doesn't start with one of *prefixes*
    or is otherwise malformed (no skill name, dangling vs).
    """
    remainder = strip_prefix(msg, prefixes)
    if remainder is None:
        return None

    words = remainder.lower().split()

    # Consume an optional mode keyword before the skill name.
    mode = "new"  # default
    if words and words[0] in _MODE_KEYWORDS:
        mode = _MODE_KEYWORDS[words.pop(0)]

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

    return mode, " ".join(words), modifier, opposition


def handle_create_advantage_command(msg: str) -> str | None:
    """Entry point for ``/create-advantage`` and its aliases ``/ca``, ``/adv``.

    Returns a reply string or *None* if this isn't a create-advantage command.
    """
    parsed = _parse_ca_command(msg, _CA_PREFIXES)
    if parsed is None:
        return (
            "Usage: `/create-advantage [new|existing] <skill> [+/-mod] [vs ±N|vs N]`\n"
            "Aliases: `/ca`, `/adv`\n"
            "Examples:\n"
            "  `/ca athletics +3` — create a new aspect (default)\n"
            "  `/ca existing will +2 vs +5` — use an existing aspect\n"
            "  `/adv investigation n vs -1` — explicitly create a new aspect\n"
            "The skill name is required; a margin of 3+ shifts is a success with style."
        )

    mode, skill_name, modifier, opposition = parsed
    dice_display, roll_value = roll_fate_dice(4)
    total = roll_value + modifier
    line = format_fate_roll(
        skill_name, dice_display, roll_value, modifier, action=_MODE_LABELS[mode]
    )

    if opposition is None:
        return line

    outcome_fn: MarginText = (
        create_advantage_existing_outcome
        if mode == "existing"
        else create_advantage_new_outcome
    )
    return f"{line}\n{format_opposition_line(opposition)}\n{outcome_fn(total - opposition)}"
