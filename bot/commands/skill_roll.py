"""Fate skill check rolls for the Fate RPG bot.

Command syntax::

    /skill | /sk | /s                       -> roll 4dF with no modifier
    /skill <name>                           -> roll 4dF for a named skill
    /skill <multi word name> [+/-mod]       -> multi-word skill names supported
    /skill <name> <+2>                      -> numeric modifier (trailing)

The modifier must be the last token and start with + or -. All preceding
tokens are joined as the skill name. Legacy alias ``/roll`` is also accepted.
Note: ``/r`` is reserved for resource rolls only. Each die is -1, 0, or +1
(classic Fate/Fudge dice). The sum plus the modifier maps to a quality label
via :data:`SKILL_VALUE2NAME`.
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


def parse_skill_command(user_input: str) -> tuple[str, int]:
    """Parse ``/skill [multi-word name] [+/-modifier]`` into (skill_name, modifier).

    Accepts /skill, /sk, /s and legacy /roll prefixes.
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

    # Check for trailing modifier (+N or -N).
    modifier = 0
    last_word = words[-1]
    if last_word.startswith(("+", "-")) and len(last_word) > 1:
        try:
            modifier = int(last_word)
            words = words[:-1]  # Remove modifier from skill name tokens.
        except ValueError:
            pass  # Not a valid number, treat as part of skill name.

    if not words:
        return "skill", modifier

    skill_name = " ".join(words)
    return skill_name, modifier


# Keep old name as alias for backward compatibility during transition.
parse_roll_command = parse_skill_command


def handle_skill_command(msg: str) -> str | None:
    """Entry point for ``/skill``, ``/sk``, ``/s`` (and legacy ``/roll``).

    Note: ``/r`` is reserved for resource rolls and is not handled here.
    Returns a reply string or *None* if this isn't a skill-roll command.
    """
    if _strip_skill_prefix(msg) is None:
        return None

    skill_name, modifier = parse_skill_command(msg)
    dice_display, roll_value = roll_fate_dice(4)
    total = roll_value + modifier

    quality = SKILL_VALUE2NAME.get(total, "Extrem!!")

    return (
        f"**{skill_name}**: {dice_display}\n"
        f"=> {roll_value:+}{modifier:+} = **{total:+} [{quality}]**"
    )


# Legacy alias so existing imports keep working.
handle_roll_command = handle_skill_command
