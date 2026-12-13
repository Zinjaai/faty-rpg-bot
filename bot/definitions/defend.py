"""Outcome text for the Fate Core defend action.

Used by ``/defend`` to explain what happens when a defense roll beats (or loses
to) its static opposition value, per the Fate Core SRD:

* **Fail** — the attack lands: suffer a hit of that many shifts.
* **Tie** — you hold the line but grant your opponent a boost.
* **Success** — you avoid the attack / advantage attempt.
* **Success with style** (margin ≥ 3) — avoid the attack *and* gain a boost.
"""

from __future__ import annotations

from bot.command_utils import shifts_word as plural_shifts
from bot.definitions.outcomes import MarginText, Outcome, OutcomeText, outcome_line

_DEFEND_TEXT: dict[Outcome, MarginText | OutcomeText] = {
    Outcome.FAILURE: lambda margin: (
        f":broken_heart: **Failure** ({abs(margin)} {plural_shifts(margin)}) — "
        "the attack lands: suffer a "
        f"**{abs(margin)}-shift hit** (take stress or consequences, or be "
        "taken out of the conflict)."
    ),
    Outcome.TIE: lambda: (
        ":handshake: **Tie** — you hold the line, but you grant your opponent "
        "a :sparkles: **boost**."
    ),
    Outcome.SUCCESS: lambda margin: (
        f":shield: **Success** (+{margin} {plural_shifts(margin)}) — "
        "you avoid the attack (or the attempt to create an advantage on you)."
    ),
    Outcome.STYLE: lambda margin: (
        f":sparkles: **Success with style** (+{margin} {plural_shifts(margin)}) — "
        "you turn the tables: you avoid the attack *and* gain a "
        ":sparkles: **boost**."
    ),
}


def defend_outcome(margin: int) -> str:
    """Outcome line for a defense that beat its attacker by *margin* shifts."""
    return outcome_line(_DEFEND_TEXT, margin)
