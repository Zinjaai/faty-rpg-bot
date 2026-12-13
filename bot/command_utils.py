"""Shared command-parsing, rolling and formatting helpers.

Small primitives that more than one command module needs, so the logic is
written once instead of being copied into each family:

* **Command prefixes** — :func:`strip_prefix` removes a command name (trying
  the longest alias first, requiring a word boundary). :func:`matches_any`
  answers the same question for the dispatcher's routing table.
* **Dice specs** — :func:`split_modifiers` peels a trailing ``+/-mod`` off a
  token list, :func:`parse_dice_spec` reads ``[x]dy[+/-mod]`` (``d`` or German
  ``w``) and :func:`clamp_dice` applies the shared sanity bounds.
* **Fate rolls** — :func:`roll_fate_dice` rolls 4dF-style dice, :func:`format_fate_roll`
  renders the ``**name**: dice`` / ``=> total [quality]`` pair shared by the
  skill and attack/defend commands.
* **Opposed rolls** — :func:`parse_signed_int` reads ``+3``/``-1``/``3`` and
  :func:`split_trailing_vs` pulls the optional trailing ``vs <value>`` clause
  off a token list.

Deliberately free of Discord imports and of any state, so every command module
can use it without depending on another command module.
"""

from __future__ import annotations

import random
import re
from collections.abc import Iterable
from dataclasses import dataclass

from bot.definitions.fate_dice import DICE_VALUE2IMAGE_STR
from bot.definitions.skill_ladder import SKILL_VALUE2NAME

# Quality label used when a roll total falls outside the skill ladder.
DEFAULT_QUALITY = "Extrem!!"

# Shared sanity bounds for user-supplied dice specs, so no single command can
# ask for an absurd roll.
MAX_DICE = 100
MIN_SIDES = 2
MAX_SIDES = 1000
MAX_MODIFIER = 100


def strip_prefix(msg: str, prefixes: Iterable[str]) -> str | None:
    """Remove a command prefix from *msg*, returning the remainder.

    *prefixes* are tried in the order given — list them longest-first so a
    short alias such as ``/s`` never shadows ``/skill``. A prefix must be
    followed by a word boundary, so ``/rope`` does not match ``/r``. A message
    equal to a prefix yields an empty remainder rather than *None*, letting the
    caller show a usage hint. Returns *None* when no prefix matches.
    """
    stripped = msg.strip()
    lower = stripped.lower()
    for prefix in prefixes:
        if not lower.startswith(prefix):
            continue
        remainder = stripped[len(prefix) :]
        if remainder and remainder[0] != " ":
            continue  # e.g. "/attackmelee" — no word boundary.
        return remainder.strip()
    return None


def matches_any(text: str, prefixes: Iterable[str]) -> bool:
    """Return True if *text* is exactly one of *prefixes* or starts with one
    followed by a space.

    This is the routing-side counterpart to :func:`strip_prefix`: the
    dispatcher uses it to pick a handler without having to parse the message
    itself. ``matches_any("/s climbing", ["/s"])`` is True; ``matches_any(
    "/skating", ["/s"])`` and a bare ``"/sk"`` are False.
    """
    for prefix in prefixes:
        if text == prefix or text.startswith(prefix + " "):
            return True
    return False


def clamp(value: int, low: int, high: int) -> int:
    """Constrain *value* to the inclusive range *low*..*high*."""
    return max(low, min(value, high))


def clamp_dice(count: int, sides: int, modifier: int = 0) -> tuple[int, int, int]:
    """Apply the shared dice bounds to a ``count``/``sides``/``modifier`` triple.

    *modifier* defaults to 0 and is only bounded when non-zero, so callers that
    parse no modifier keep the natural ``(num_dice, sides)`` shape by simply
    ignoring the third element.
    """
    bounded_modifier = clamp(modifier, -MAX_MODIFIER, MAX_MODIFIER) if modifier else 0
    return (
        clamp(count, 1, MAX_DICE),
        clamp(sides, MIN_SIDES, MAX_SIDES),
        bounded_modifier,
    )


# A plain ``[x]dy`` spec (optionally with a trailing ``+/-mod``). ``d`` and the
# German ``w`` are both accepted, case-insensitively.
_DICE_RE = re.compile(r"^(\d*)[dw](\d+)([+-]\d+)?$")


def split_modifiers(tokens: list[str]) -> int:
    """Consume trailing signed-number tokens from *tokens*, returning their sum.

    This is how the 4dF commands read a trailing ``+2``/``-1`` modifier; the
    tokens are removed in place and the parsed total returned (0 when there was
    no modifier). A bare unsigned token is left alone, so it stays part of a
    multi-word skill or attribute name.
    """
    total = 0
    while tokens and tokens[-1][0] in "+-":
        value = parse_signed_int(tokens[-1])
        if value is None:
            break
        total += value
        tokens.pop()
    return total


def parse_dice_spec(spec: str) -> tuple[int, int, int] | None:
    """Parse ``[x]dy[+/-mod]`` into ``(num_dice, sides, modifier)``, German ``w`` ok.

    A missing count defaults to 1 and a missing modifier to 0; the result is
    bounded by :func:`clamp_dice`. Returns *None* when *spec* is not a dice
    spec, so the caller can fall back to a usage hint or a default.
    """
    match = _DICE_RE.fullmatch(spec.strip().lower())
    if match is None:
        return None
    count_str, sides_str, mod_str = match.groups()
    return clamp_dice(
        int(count_str) if count_str else 1,
        int(sides_str),
        int(mod_str) if mod_str else 0,
    )


def parse_signed_int(token: str) -> int | None:
    """Parse a signed integer token (``+3``, ``-1``, ``3``).

    A bare unsigned number counts as positive; a lone sign or a non-number
    yields *None*, so the caller can treat the token as ordinary text.
    """
    text = token.lstrip("+-")
    if not text:
        return None
    try:
        value = int(text)
    except ValueError:
        return None
    return -value if token.startswith("-") else value


@dataclass(frozen=True)
class VsClause:
    """A trailing ``vs <value>`` clause removed from a command's tokens."""

    value: int
    rest: tuple[str, ...]


def split_trailing_vs(tokens: list[str]) -> VsClause | None:
    """Split an optional trailing ``vs <value>`` clause off *tokens*.

    The clause is only recognised when ``vs`` is the second-to-last token and
    is followed by a signed number; everything before it is returned in
    *rest*. Returns *None* when there is no clause, leaving *tokens* untouched —
    callers that want to reject a malformed clause can check for a trailing
    ``vs`` themselves.
    """
    if len(tokens) < 2 or tokens[-2] != "vs":
        return None
    value = parse_signed_int(tokens[-1])
    if value is None:
        return None
    return VsClause(value=value, rest=tuple(tokens[:-2]))


def roll_fate_dice(number_dice: int) -> tuple[str, int]:
    """Roll *number_dice* Fate dice, returning (display_string, total_value).

    Each die is -1, 0 or +1 (classic Fate/Fudge dice); the display string maps
    the faces to Discord emoji via :data:`DICE_VALUE2IMAGE_STR`.
    """
    rolls = [random.randint(-1, 1) for _ in range(number_dice)]
    value = sum(rolls)
    display = " ".join(DICE_VALUE2IMAGE_STR[roll] for roll in rolls)
    return display, value


def format_fate_roll(
    name: str,
    dice_display: str,
    roll_value: int,
    modifier: int,
    *,
    action: str | None = None,
    quality: str | None = None,
) -> str:
    """Render the single-line roll header shared by the 4dF commands.

    Returns ``**Action [name]**: <dice> => +N+M = **total [Quality]**`` when an
    *action* (attack, defend, overcome, create advantage…) is given, or
    ``**name**: <dice> => …`` otherwise. When *quality* is omitted it is looked
    up in the skill ladder.
    """
    total = roll_value + modifier
    label = (
        quality if quality is not None else SKILL_VALUE2NAME.get(total, DEFAULT_QUALITY)
    )
    subject = f"{action} [{name}]" if action is not None else name
    return f"**{subject}**: {dice_display} => {roll_value:+}{modifier:+} = **{total:+} [{label}]**"


def format_opposition_line(value: int) -> str:
    """Render the ``:scales: vs **+N [Quality]**`` opposition line.

    Looks up *value* in the skill ladder so the reader immediately sees what
    difficulty they're facing (e.g. ``vs **+2 [Fair]**``).
    """
    label = SKILL_VALUE2NAME.get(value, DEFAULT_QUALITY)
    return f":scales: vs **{value:+d} [{label}]**"


def shifts_word(count: int) -> str:
    """Return ``"shift"``/``"shifts"`` for *count* (absolute value used)."""
    return "shift" if abs(count) == 1 else "shifts"


__all__ = [
    "DEFAULT_QUALITY",
    "MAX_DICE",
    "MAX_MODIFIER",
    "MAX_SIDES",
    "MIN_SIDES",
    "VsClause",
    "clamp",
    "clamp_dice",
    "format_fate_roll",
    "format_opposition_line",
    "matches_any",
    "parse_dice_spec",
    "parse_signed_int",
    "roll_fate_dice",
    "shifts_word",
    "split_modifiers",
    "split_trailing_vs",
    "strip_prefix",
]
