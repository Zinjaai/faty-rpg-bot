"""Fate skill check rolls for the Fate RPG bot.

Command syntax::

    /skill | /sk | /s                       -> roll 4dF with no modifier
    /skill <name>                           -> roll 4dF for a named skill
    /skill <multi word name> [+/-mod]       -> multi-word skill names supported
    /skill <name> <+2>                      -> numeric modifier (trailing)

Contested rolls against a fixed difficulty are supported by appending
``vs +N`` or ``vs N``::

    /skill athletics +2 vs +5               -> overcome check against a +5 target
    /sk athletics vs 3                      -> no attacker modifier; target is +3

The contested comparison implements the Fate Core rules for Opposed Rolls with
a fixed difficulty: only the roller rolls 4dF, and the result is compared
directly to the target value. The margin (in shifts) determines the outcome —
the roll must exceed the target to succeed, and a shift difference of at least
3 is a "success with style".

Note: contested rolls are only meaningful for *overcome*-style checks; they do
not represent attack/defend rolls and have no effect on attack resolution.

The modifier must be the last token (or directly precede ``vs``) and start with
+ or -. All preceding tokens are joined as the skill name. Legacy alias
``/roll`` is also accepted. Note: ``/r`` is reserved for resource rolls only.
Each die is -1, 0, or +1 (classic Fate/Fudge dice). The sum plus the modifier
maps to a quality label via :data:`SKILL_VALUE2NAME`.
"""

from __future__ import annotations

# Prefixes that trigger this handler, sorted longest-first to avoid collisions.
# Note: /r is NOT included here — it belongs to resource_roll only.
_SKILL_PREFIXES = ("/skill", "/sk", "/s", "/roll")

import random

DICE_VALUE2IMAGE_STR = {
    -1: ":brown_square: ",
    0: ":white_large_square: ",
    1: ":green_square: ",
}

SKILL_VALUE2NAME = {
    12: "Legendary+++",
    11: "Legendary+++",
    10: "Legendary++",
    9: "Legendary+",
    8: "Legendary",
    7: "Epic",
    6: "Fantastic",
    5: "Superb",
    4: "Great",
    3: "Good",
    2: "Fair",
    1: "Average",
    0: "Mediocre",
    -1: "Poor",
    -2: "Terrible",
    -3: "Terrible+",
    -4: "Terrible++",
    -5: "Terrible+++",
    -6: "Terrible++++",
}

# Number of shifts beyond a tie that counts as a success with style.
_STYLE_THRESHOLD = 3


def roll_fate_dice(number_dice: int) -> tuple[str, int]:
    """Roll *number_dice* Fate dice and return (display_string, total_value)."""
    rolls = [random.randint(-1, 1) for _ in range(number_dice)]
    value = sum(rolls)
    display = " ".join(DICE_VALUE2IMAGE_STR[v] for v in rolls)
    return display, value


def _strip_skill_prefix(msg: str) -> str | None:
    """Strip a skill-roll prefix from *msg*, returning the remainder.

    Recognizes /skill, /sk, /s (primary) and /roll (legacy).
    Note: /r is reserved for resource rolls and is NOT matched here.
    Prefixes are checked longest-first so /skill matches before /s.
    Returns *None* if no recognized prefix is found.
    """
    stripped = msg.strip()
    lower = stripped.lower()
    for prefix in _SKILL_PREFIXES:
        if lower.startswith(prefix):
            return stripped[len(prefix) :].strip()
    # Bare short prefixes with nothing after them (/r excluded — resource only)
    if lower == "/s":
        return ""
    return None


def _parse_vs_value(token: str, word_index: int, words: list[str]) -> int | None:
    """Parse the contested target value from a ``vs`` clause.

    Accepts the signed forms ``+N`` / ``-N``, or a bare unsigned number
    (e.g. ``vs 4`` means +4). Returns *None* if the token is not a valid
    number, so it can be treated as part of the skill name.
    """
    text = token.lstrip("+-")
    if not text:
        return None
    try:
        value = int(text)
    except ValueError:
        return None
    # Preserve an explicit negative sign if present (e.g. "vs -2").
    return -value if token.startswith("-") else value


def parse_skill_command(user_input: str) -> tuple[str, int]:
    """Parse ``/skill [multi-word name] [+/-modifier]`` into (skill_name, modifier).

    Accepts /skill, /sk, /s and legacy /roll prefixes. A contested clause
    (``vs +N`` or ``vs N``) is ignored by this function — use
    :func:`parse_contested_skill_command` to handle both parts.
    The modifier must be the last token and start with + or -.
    All preceding tokens are joined as the skill name.
    Returns ("skill", 0) when no arguments are given.
    """
    remainder = _strip_skill_prefix(user_input)
    if remainder is None:
        return "skill", 0
    text = remainder.lower()
    words = text.split()

    if len(words) == 0:
        return "skill", 0

    # Check for trailing modifier (+N or -N), skipping a contested clause.
    modifier = 0
    last_index = len(words) - 1
    if words[last_index] == "vs" and last_index >= 2:
        last_index -= 2
    last_word = words[last_index]
    if last_word.startswith(("+", "-")) and len(last_word) > 1:
        try:
            modifier = int(last_word)
            del words[last_index]  # Remove modifier from skill name tokens.
        except ValueError:
            pass  # Not a valid number, treat as part of skill name.

    if not words:
        return "skill", modifier

    skill_name = " ".join(words)
    return skill_name, modifier


def parse_contested_skill_command(user_input: str) -> tuple[str, int, int | None]:
    """Parse ``/skill [name] [+/-mod] [vs +N|vs N]`` into (skill_name, modifier, target).

    The contested clause is optional. If present it must be the final tokens
    ``vs <value>`` where value is signed (+N/-N) or a bare unsigned number
    (treated as +N). Everything before the clause forms the skill name and
    may carry its own trailing modifier.

    Returns ``(skill_name, modifier, target)``; *target* is *None* when no
    contested clause was given. Invalid ``vs`` clauses are ignored (the tokens
    become part of the skill name).
    """
    remainder = _strip_skill_prefix(user_input)
    if remainder is None:
        return "skill", 0, None
    words = remainder.lower().split()

    # Find the contested clause: a "vs" token followed by a numeric value.
    target_index: int | None = None
    target_value: int | None = None
    for i in range(len(words) - 1):
        if words[i] == "vs":
            value = _parse_vs_value(words[i + 1], i + 1, words)
            if value is not None and (i + 2 >= len(words)):
                target_index = i
                target_value = value

    if target_index is not None:
        del words[target_index : target_index + 2]

    # Parse the attacker's trailing modifier from what remains.
    modifier = 0
    if words and words[-1].startswith(("+", "-")) and len(words[-1]) > 1:
        try:
            modifier = int(words[-1])
            words.pop()
        except ValueError:
            pass

    skill_name = " ".join(words) if words else "skill"
    return skill_name, modifier, target_value


# Keep old name as alias for backward compatibility during transition.
parse_roll_command = parse_skill_command


def _format_contested_result(result: int, target: int) -> tuple[str, bool]:
    """Format a Fate Core overcome check against a fixed difficulty.

    The result must strictly exceed *target* to succeed (ties go to the
    obstacle/defense). Returns a human-readable outcome and whether it
    succeeded with style (a margin of at least 3 shifts above the target).
    """
    difference = result - target

    if difference >= _STYLE_THRESHOLD:
        outcome = f"Succeeded with **style**! ({difference:+} shifts)"
        styled = True
    elif difference > 0:
        outcome = f"Success! ({difference:+} shift{'s' if difference != 1 else ''})"
        styled = False
    elif difference == 0:
        outcome = "Failure (tie — defender holds)"
        styled = False
    else:
        outcome = f"Failure ({abs(difference)} shifts)"
        styled = False
    return outcome, styled


def handle_skill_command(msg: str) -> str | None:
    """Entry point for ``/skill``, ``/sk``, ``/s`` (and legacy ``/roll``).

    Note: ``/r`` is reserved for resource rolls and is not handled here.
    Returns a reply string or *None* if this isn't a skill-roll command.
    """
    if _strip_skill_prefix(msg) is None:
        return None

    skill_name, modifier, target = parse_contested_skill_command(msg)
    dice_display, roll_value = roll_fate_dice(4)
    total = roll_value + modifier

    quality = SKILL_VALUE2NAME.get(total, "Extrem!!")
    result_line = f"=> {roll_value:+}{modifier:+} = **{total:+} [{quality}]**"

    if target is None:
        return f"**{skill_name}**: {dice_display}\n{result_line}"

    # Contested roll: compare against a fixed difficulty (no second dice roll).
    outcome, styled = _format_contested_result(total, target)

    return (
        f"**{skill_name}**: {dice_display}\n"
        f"{result_line}\n"
        f":scales: vs **{target:+d}** (fixed difficulty)\n"
        f"{':sparkles:' if styled else ''} {outcome}"
    )


# Legacy alias so existing imports keep working.
handle_roll_command = handle_skill_command
