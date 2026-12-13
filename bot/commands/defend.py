"""Defend action rolls for the Fate RPG bot.

Command syntax::

    /defend <attribute> [+/-mod] [vs ±N|vs N]   -> roll 4dF for a defend action
    /def <attribute> [+/-mod] [vs ±N|vs N]      -> short alias

Rolls 4dF (classic Fate/Fudge dice) for the named attribute and adds an optional
trailing ``+/-mod`` modifier. The optional ``vs`` clause supplies a **static
opposition value** — the attacker's target number to beat, e.g. ``/defend
athletics +3 vs +5``. Only the defender rolls dice; the result is compared
directly against the static value, and the outcome explains what happens per the
Fate Core rules for the defend action:

* **Fail** — the attack lands: suffer a hit of that many shifts (take stress or
  consequences, or be taken out of the conflict).
* **Tie** — you hold the line but grant your opponent a boost.
* **Success** — you avoid the attack (or the attempt to create an advantage on
  you).
* **Success with style** (margin ≥ 3 shifts) — avoid the attack *and* gain a
  boost.

The attribute name must not be empty; a bare ``/defend`` returns a usage hint.
Multi-word attribute names are supported.

Note: ``/d`` is *not* available for defend — it belongs to the dice command.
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
from bot.definitions.defend import defend_outcome
from bot.definitions.outcomes import MarginText

# Prefixes that trigger this handler, longest first.
_DEFEND_PREFIXES = ("/defend", "/def")


def _parse_defend_command(msg: str) -> tuple[str, int, int | None] | None:
    """Parse ``/defend [attribute] [+/-mod] [vs ±N]``.

    Returns ``(attribute, modifier, opposition)`` where *opposition* is *None*
    when no ``vs`` clause was given, or *None* if the message doesn't start with
    one of the defend prefixes or is otherwise malformed (no attribute, dangling
    vs).
    """
    remainder = strip_prefix(msg, _DEFEND_PREFIXES)
    if remainder is None:
        return None

    words = remainder.lower().split()

    opposition: int | None = None
    clause = split_trailing_vs(words)
    if clause is not None:
        opposition = clause.value
        words = list(clause.rest)
    if words and words[-1] == "vs":
        return None  # Dangling or malformed "vs" -> usage hint.

    modifier = split_modifiers(words)
    if not words:
        return None  # No attribute name -> usage hint.

    return " ".join(words), modifier, opposition


def handle_defend_command(msg: str) -> str | None:
    """Entry point for ``/defend`` and its alias ``/def``.

    Returns a reply string or *None* if this isn't a defend-roll command.
    """
    parsed = _parse_defend_command(msg)
    if parsed is None:
        return (
            "Usage: `/defend <attribute> [+/-mod] [vs ±N|vs N]`\n"
            "Short alias: `/def`\n"
            "Examples:\n"
            "  `/defend fight +3` — plain defend roll\n"
            "  `/def athletics +2 vs +5` — roll against a static attack value\n"
            "The attribute name is required; a margin of 3+ shifts is a success with style."
        )

    attribute, modifier, opposition = parsed
    dice_display, roll_value = roll_fate_dice(4)
    total = roll_value + modifier
    line = format_fate_roll(
        attribute, dice_display, roll_value, modifier, action="Defend"
    )

    if opposition is None:
        return line

    outcome_fn: MarginText = defend_outcome
    return f"{line}\n{format_opposition_line(opposition)}\n{outcome_fn(total - opposition)}"
