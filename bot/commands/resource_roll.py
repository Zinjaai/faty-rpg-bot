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

from bot.command_utils import parse_dice_spec, strip_prefix

# All recognized command prefixes for resource rolls, sorted longest-first
# so that /resource is matched before /r.
_RES_PREFIXES = ("/resource", "/r")


def parse_res_command(msg: str) -> tuple[str, int, int] | None:
    """Parse ``/resource <name> [x]dy`` into (resource_name, num_dice, sides).

    Accepts /resource and its short alias /r as equivalent prefixes.
    Returns *None* when the message does not match the expected syntax.
    """
    remainder = strip_prefix(msg, _RES_PREFIXES)
    if remainder is None:
        return None

    # Bare command with no arguments -> usage hint handled by caller.
    parts = remainder.split(None, 2)
    if not parts:
        return None

    resource_name = parts[0].lower()

    # A bare dice spec as the first token (e.g. "/r 5d5") is invalid —
    # /resource requires a resource name.
    if parse_dice_spec(resource_name) is not None:
        return None

    # No dice spec given -> default to 1d6. With a second token it must be a
    # valid dice spec, otherwise the syntax is wrong -> usage hint.
    if len(parts) < 2:
        return resource_name, 1, 6

    # parse_dice_spec enforces the shared bounds; a trailing modifier is
    # accepted and ignored, since a resource roll has no modifier.
    parsed = parse_dice_spec(parts[1])
    if parsed is None:
        return None
    num_dice, sides, _ = parsed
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
