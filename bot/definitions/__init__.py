"""Shared definitions for the Fate RPG bot.

This package holds static data used across command modules:
* :mod:`bot.definitions.fate_dice` — Fate/Fudge dice emoji display mapping
* :mod:`bot.definitions.skill_ladder` — skill total -> quality label ladder
* :mod:`bot.definitions.builtin_tables` — built-in Fate-flavored roll tables
"""

from bot.definitions.builtin_tables import get_builtin_tables
from bot.definitions.fate_dice import DICE_VALUE2IMAGE_STR
from bot.definitions.skill_ladder import SKILL_VALUE2NAME

__all__ = ["DICE_VALUE2IMAGE_STR", "SKILL_VALUE2NAME", "get_builtin_tables"]
