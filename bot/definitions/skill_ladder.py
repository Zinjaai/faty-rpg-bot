"""Skill ladder: maps a Fate skill total to its quality label.

Based on the Fate Core/Fate Accelerated skill ladder. Totals outside the
range defined here are handled by the caller (see ``handle_skill_command``
which falls back to a default label).
"""

from __future__ import annotations

SKILL_VALUE2NAME: dict[int, str] = {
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
