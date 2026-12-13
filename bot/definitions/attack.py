"""Outcome text for the Fate Core attack action.

Used by ``/attack`` to explain what happens when an attack roll beats (or loses
to) its static opposition value, per the Fate Core SRD:

* **Fail** — no harm inflicted; the target's defend succeeded.
* **Tie** — no harm, but you gain a boost.
* **Success** — inflict a hit equal to the shifts of success.
* **Success with style** (margin ≥ 3) — as a success, plus a boost (or trade
  one shift of the hit for it).
"""

from __future__ import annotations

from bot.command_utils import shifts_word as plural_shifts
from bot.definitions.outcomes import MarginText, Outcome, OutcomeText, outcome_line

_ATTACK_TEXT: dict[Outcome, MarginText | OutcomeText] = {
    Outcome.FAILURE: lambda margin: (
        f":x: **Failure** ({abs(margin)} {plural_shifts(margin)}) — "
        "no harm inflicted. The target's defend action succeeded, "
        "which may saddle you with other effects."
    ),
    Outcome.TIE: lambda: (
        ":handshake: **Tie** — no harm inflicted, but you gain a :sparkles: **boost**."
    ),
    Outcome.SUCCESS: lambda margin: (
        f":crossed_swords: **Success** (+{margin} {plural_shifts(margin)}) — "
        f"inflict a **{margin}-shift hit**! The target must buy it off with "
        "stress or consequences, or be taken out of the conflict."
    ),
    Outcome.STYLE: lambda margin: (
        f":sparkles: **Success with style** (+{margin} {plural_shifts(margin)}) — "
        f"inflict a **{margin}-shift hit**, or take a **{margin - 1}-shift hit** "
        "and gain a :sparkles: **boost** instead."
    ),
}


def attack_outcome(margin: int) -> str:
    """Outcome line for an attack that beat its opposition by *margin* shifts."""
    return outcome_line(_ATTACK_TEXT, margin)
