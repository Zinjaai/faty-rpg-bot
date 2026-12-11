"""Attack and defend rolls for the Fate RPG bot.

Command syntax::

    /attack <attribute> [+/-mod] [vs ±N|vs N]   -> roll 4dF for an attack action
    /defend <attribute> [+/-mod] [vs ±N|vs N]   -> roll 4dF for a defend action

``/a`` is a short alias for ``/attack``. ``/d`` is *not* available for defend —
it belongs to the dice command.

Both commands roll 4dF (classic Fate/Fudge dice) for the named attribute and
add an optional trailing ``+/-mod`` modifier, exactly like :mod:`skill_roll`.

The optional ``vs`` clause supplies a **static opposition value** — the
attacker's (or defender's) target number to beat, e.g. ``/attack melee +2 vs -1``
or ``/defend athletics +3 vs +5``. Only the roller rolls dice; the result is
compared directly against the static value, and the outcome explains what the
roll causes per the Fate Core rules for the attack and defend actions:

* **Fail** — attack: no harm inflicted (the defender's defend succeeded, which
  may saddle the attacker with other effects). Defend: the attack lands as a hit.
* **Tie** — attack: no harm, but the attacker gains a boost. Defend: the
  defender grants the attacker a boost.
* **Success** — attack: inflict a hit equal to the shifts of victory (the target
  must buy it off with stress or consequences, or be taken out). Defend: the
  attack (or advantage attempt) is avoided.
* **Success with style** (a margin of at least 3 shifts, matching the
  :data:`STYLE_MARGIN` used by the /skill contested rolls) — as a success, plus
  a boost. For an attack the attacker may instead reduce the hit by one shift
  to gain the boost.

The attribute name must not be empty; a bare ``/attack`` or ``/defend`` returns
a usage hint instead of rolling. Multi-word attribute names are supported.
"""

from __future__ import annotations

from bot.command_utils import (
    format_fate_roll,
    roll_fate_dice,
    split_modifiers,
    split_trailing_vs,
    strip_prefix,
)
from bot.definitions.combat import MarginText, attack_outcome, defend_outcome

# Prefixes that trigger these handlers, longest first so that ``/attack`` is
# never confused with its short alias ``/a``. ``/d`` deliberately has no
# alias of its own: it is already taken by the dice command.
_ATTACK_PREFIXES = ("/attack", "/a")
_DEFEND_PREFIXES = ("/defend",)


def _parse_action_command(
    msg: str, prefixes: tuple[str, ...]
) -> tuple[str, int, int | None] | None:
    """Parse ``<prefix> [attribute] [+/-mod] [vs ±N]``.

    Returns ``(attribute, modifier, opposition)`` where *opposition* is *None*
    when no ``vs`` clause was given, or *None* if the message doesn't start
    with one of *prefixes* or is otherwise malformed.

    The ``vs`` clause (a ``vs`` token followed by a numeric value) must be the
    final tokens and is parsed case-insensitively; a malformed clause makes the
    whole command invalid so the caller can show a usage hint. Everything
    before the clause forms the attribute name and may carry its own trailing
    ``+/-mod`` modifier.
    """
    remainder = strip_prefix(msg, prefixes)
    if remainder is None:
        return None

    words = remainder.lower().split()

    # Extract the optional trailing "vs <value>" clause. ``split_trailing_vs``
    # only recognises a *well-formed* clause, so a trailing ``vs`` that it
    # leaves behind is a malformed one -> usage hint.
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
        return None  # No attribute name -> usage hint.

    return " ".join(words), modifier, opposition


def _render(
    attribute: str,
    modifier: int,
    opposition: int | None,
    outcome_fn: MarginText,
) -> str:
    """Roll 4dF for *attribute* and render the result.

    When *opposition* is given, compare the total against it and append the
    outcome explanation produced by the single *outcome_fn* call — the caller
    passes the attack or defend builder, so only the relevant rules text is
    ever built.
    """
    dice_display, roll_value = roll_fate_dice(4)
    total = roll_value + modifier
    header, result_line = format_fate_roll(
        attribute, dice_display, roll_value, modifier
    )
    lines = [header, result_line]

    if opposition is None:
        return "\n".join(lines)

    lines.append(f":scales: vs **{opposition:+d}** (static opposition)")
    lines.append(outcome_fn(total - opposition))
    return "\n".join(lines)


def handle_attack_command(msg: str) -> str | None:
    """Entry point for ``/attack``.

    Returns a reply string or *None* if this isn't an attack-roll command.
    """
    parsed = _parse_action_command(msg, _ATTACK_PREFIXES)
    if parsed is None:
        return (
            "Usage: `/attack <attribute> [+/-mod] [vs ±N|vs N]`\n"
            "Examples:\n"
            "  `/attack fight +3` — plain attack roll\n"
            "  `/attack fight +2 vs -1` — roll against a static defend value\n"
            "The attribute name is required; a margin of 3+ shifts is a success with style."
        )

    attribute, modifier, opposition = parsed
    return _render(attribute, modifier, opposition, attack_outcome)


def handle_defend_command(msg: str) -> str | None:
    """Entry point for ``/defend``.

    Returns a reply string or *None* if this isn't a defend-roll command.
    """
    parsed = _parse_action_command(msg, _DEFEND_PREFIXES)
    if parsed is None:
        return (
            "Usage: `/defend <attribute> [+/-mod] [vs ±N|vs N]`\n"
            "Examples:\n"
            "  `/defend fight +3` — plain defend roll\n"
            "  `/defend fight +2 vs +5` — roll against a static attack value\n"
            "The attribute name is required; a margin of 3+ shifts is a success with style."
        )

    attribute, modifier, opposition = parsed
    return _render(attribute, modifier, opposition, defend_outcome)
