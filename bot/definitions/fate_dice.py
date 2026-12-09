"""Fate/Fudge dice display mapping.

Each Fudge/Fate die face (-1, 0, +1) maps to a Discord emoji used when
displaying roll results.
"""

from __future__ import annotations

DICE_VALUE2IMAGE_STR: dict[int, str] = {
    -1: ":brown_square: ",
    0: ":white_large_square: ",
    1: ":green_square: ",
}
