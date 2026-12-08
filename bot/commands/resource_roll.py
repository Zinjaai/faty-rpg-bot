"""Resource usage rolls for the Fate RPG bot.

Command syntax::

    /resource | /r <name> [x]dy      -> roll x dice with y sides (d or w)
    /resource | /r <name>            -> defaults to 1d6

``/r`` is a short alias for ``/resource``.

Examples::

    /resource wood                  -> 1d6
    /r food d8                      -> 1d8
    /resource supplies 3w6          -> 3 dice with 6 sides (German 'w')

Special outcomes:
* Any die showing **1** -> resource downgrades (cost paid, no great success).
* Any die showing the **maximum** value -> greater success: you succeed *with
  style*, but there is a cost — the resource may downgrade. It is narratively
  brilliant but comes at a price.
"""

from __future__ import annotations

import random
import re

# Matches: optional count, then d/w separator, then sides.
# Examples accepted: "d6", "2d8", "3w20", "10W4"
_DICE_RE = re.compile(r"^(\d*)[dDwW](\d+)$")

# All recognized command prefixes for resource rolls, sorted longest-first
# so that /resource is matched before /r.
_RES_PREFIXES = ("/resource", "/r")


def _strip_res_prefix(msg: str) -> str | None:
    """Strip the command prefix from *msg*, returning the remainder.

    Returns *None* if no recognized resource-roll prefix is found.
    Prefixes are checked longest-first so /resource matches before /r,
    and a word boundary is required (``/rope`` must not match ``/r``).
    """
    stripped = msg.strip()
    lower = stripped.lower()
    for prefix in _RES_PREFIXES:
        remainder = stripped[len(prefix) :]
        if lower.startswith(prefix) and (not remainder or remainder[0] == " "):
            return remainder.strip()
    return None


def parse_res_command(msg: str) -> tuple[str, int, int] | None:
    """Parse ``/resource <name> [x]dy`` into (resource_name, num_dice, sides).

    Accepts /resource and its short alias /r as equivalent prefixes.
    Returns *None* when the message does not match the expected syntax.
    """
    remainder = _strip_res_prefix(msg)
    if remainder is None:
        return None

    parts = remainder.split(None, 2) if remainder else []
    if len(parts) < 1:
        # Bare command with no arguments -> usage hint handled by caller.
        return None

    first_token = parts[0].lower()

    # A bare dice spec as the first token (e.g. "/r 5d5") is invalid —
    # /res requires a resource name. Return None to trigger usage hint.
    if _DICE_RE.match(first_token):
        return None

    resource_name = first_token
    dice_spec = parts[1] if len(parts) > 1 else ""

    if not dice_spec:
        # No dice spec given -> default to 1d6.
        return resource_name, 1, 6

    match = _DICE_RE.match(dice_spec)
    if not match:
        return None

    count_str, sides_str = match.groups()
    num_dice = int(count_str) if count_str else 1
    sides = int(sides_str)

    # Sanity bounds to avoid abuse / silly values.
    num_dice = max(1, min(num_dice, 100))
    sides = max(2, min(sides, 1000))

    return resource_name, num_dice, sides


def roll_resource(resource_name: str, num_dice: int, sides: int) -> str:
    """Roll *num_dice* dice with *sides* faces and format the result.

    Applies the special rules documented in the module docstring.
    """
    rolls = [random.randint(1, sides) for _ in range(num_dice)]
    total = sum(rolls)
    max_val = sides

    has_one = any(r == 1 for r in rolls)
    has_max = any(r == max_val for r in rolls)

    dice_str = " ".join(str(r) for r in rolls)
    header = f":game_die: **{resource_name}** ({num_dice}d{sides}): [{dice_str}] => **{total}**"

    if has_one and has_max:
        outcome = (
            "\n:warning: **Costly success!** A 1 *and* a max were rolled — "
            "a greater success (with style), but the resource downgrades."
        )
    elif has_one:
        outcome = "\n:arrow_down: **Resource downgrades** (rolled a 1)."
    elif has_max:
        outcome = (
            f"\n:sparkles: **Greater success — succeeded with style!** Rolled a max ({max_val}), "
            "but there's a cost: the resource may downgrade."
        )
    else:
        outcome = "\n:white_check_mark: Roll complete."

    return header + outcome


def handle_res_command(msg: str) -> str | None:
    """Entry point for ``/resource`` and its short alias ``/r``.

    Returns a reply string or *None* if this isn't a resource-roll command.
    """
    # Only handle if it looks like one of our prefixes.
    if _strip_res_prefix(msg) is None:
        return None

    parsed = parse_res_command(msg)
    if parsed is None:
        return (
            "Usage: `/resource <resource_name> [x]dy`\n"
            "Short alias: `/r`\n"
            "Examples:\n"
            "  `/resource wood` -> 1d6\n"
            "  `/r food d8` -> 1d8\n"
            "  `/resource supplies 3w6` -> 3 dice, 6 sides (German 'w')\n"
            "Rolling a **1** downgrades the resource.\n"
            "Rolling the **max** = greater success (with style), but the resource may downgrade."
        )

    resource_name, num_dice, sides = parsed
    return roll_resource(resource_name, num_dice, sides)
