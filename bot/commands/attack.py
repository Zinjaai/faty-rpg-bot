"""Attack action rolls for the Fate RPG bot.

Command syntax::

    /attack <attribute> [+/-mod] [vs ±N|vs N]   -> roll 4dF for an attack action
    /atk <attribute> [+/-mod] [vs ±N|vs N]      -> short alias
    /att <attribute> [+/-mod] [vs ±N|vs N]      -> short alias
    /at <attribute> [+/-mod] [vs ±N|vs N]       -> shortest alias

Rolls 4dF (classic Fate/Fudge dice) for the named attribute and adds an optional
trailing ``+/-mod`` modifier. The optional ``vs`` clause supplies a **static
opposition value** — the defender's target number to beat, e.g. ``/attack melee
+2 vs -1``. Only the attacker rolls dice; the result is compared directly against
the static value, and the outcome explains what the roll causes per the Fate Core
rules for the attack action:

* **Fail** — no harm inflicted (the defender's defend succeeded, which may saddle
  the attacker with other effects).
* **Tie** — no harm, but the attacker gains a boost.
* **Success** — inflict a hit equal to the shifts of victory (the target must buy
  it off with stress or consequences, or be taken out).
* **Success with style** (margin ≥ 3 shifts) — as a success, plus a boost. The
  attacker may instead reduce the hit by one shift to gain the boost.

The attribute name must not be empty; a bare ``/attack`` returns a usage hint.
Multi-word attribute names are supported.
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
from bot.definitions.attack import attack_outcome
from bot.definitions.outcomes import MarginText

# Prefixes that trigger this handler, longest first so ``/attack`` is never
# confused with its short aliases.
_ATTACK_PREFIXES = ("/attack", "/atk", "/att", "/at")


def _parse_attack_command(msg: str) -> tuple[str, int, int | None] | None:
    """Parse ``/attack [attribute] [+/-mod] [vs ±N]``.

    Returns ``(attribute, modifier, opposition)`` where *opposition* is *None*
    when no ``vs`` clause was given, or *None* if the message doesn't start with
    one of the attack prefixes or is otherwise malformed (no attribute, dangling
    vs).
    """
    remainder = strip_prefix(msg, _ATTACK_PREFIXES)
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


def handle_attack_command(msg: str) -> str | None:
    """Entry point for ``/attack`` and its aliases.

    Returns a reply string or *None* if this isn't an attack-roll command.
    """
    parsed = _parse_attack_command(msg)
    if parsed is None:
        return (
            "Usage: `/attack <attribute> [+/-mod] [vs ±N|vs N]`\n"
            "Aliases: `/atk`, `/att`, `/at`\n"
            "Examples:\n"
            "  `/attack fight +3` — plain attack roll\n"
            "  `/at fight +2 vs -1` — roll against a static defend value\n"
            "The attribute name is required; a margin of 3+ shifts is a success with style."
        )

    attribute, modifier, opposition = parsed
    dice_display, roll_value = roll_fate_dice(4)
    total = roll_value + modifier
    line = format_fate_roll(
        attribute, dice_display, roll_value, modifier, action="Attack"
    )

    if opposition is None:
        return line

    outcome_fn: MarginText = attack_outcome
    return f"{line}\n{format_opposition_line(opposition)}\n{outcome_fn(total - opposition)}"
