"""Outcome text for the Fate Core create-an-advantage action.

Contains two separate outcome ladders — one for creating a **new** situation
aspect and one for using an **existing** aspect — used by ``/create-advantage``
to explain what happens when the roll beats (or loses to) its static opposition
value, per the Fate Core SRD.

New aspect:

* **Fail** — don't create it, or someone else gets the free invoke.
* **Tie** — get a boost instead of the aspect.
* **Success** — create the aspect with 1 free invocation.
* **Style** (margin ≥ 3) — create the aspect with 2 free invocations.

Existing aspect:

* **Fail** — give a free invoke on that aspect to your opponent.
* **Tie / Success** — place a free invocation on the aspect.
* **Style** (margin ≥ 3) — place 2 free invocations on the aspect.
"""

from __future__ import annotations

from bot.command_utils import shifts_word as plural_shifts
from bot.definitions.outcomes import MarginText, Outcome, OutcomeText, outcome_line

_CA_NEW_TEXT: dict[Outcome, MarginText | OutcomeText] = {
    Outcome.FAILURE: lambda margin: (
        f":x: **Failure** ({abs(margin)} {plural_shifts(margin)}) — "
        "you don't create the aspect, or you create it but someone else gets "
        "the free invoke (working to their advantage instead)."
    ),
    Outcome.TIE: lambda: (
        ":handshake: **Tie** — you get a :sparkles: **boost** instead of the "
        "situation aspect you were going for."
    ),
    Outcome.SUCCESS: lambda margin: (
        f":white_check_mark: **Success** (+{margin} {plural_shifts(margin)}) — "
        "you create a situation aspect with **1 free invocation**."
    ),
    Outcome.STYLE: lambda margin: (
        f":sparkles: **Success with style** (+{margin} {plural_shifts(margin)}) — "
        "you create a situation aspect with **2 free invocations**."
    ),
}

_CA_EXISTING_TEXT: dict[Outcome, MarginText | OutcomeText] = {
    Outcome.FAILURE: lambda margin: (
        f":x: **Failure** ({abs(margin)} {plural_shifts(margin)}) — "
        "you give a free invoke on that aspect to your opponent (or another "
        "character who could benefit from it) instead."
    ),
    Outcome.TIE: lambda: (
        ":handshake: **Tie** — you place a :sparkles: **free invocation** on the aspect."
    ),
    Outcome.SUCCESS: lambda margin: (
        f":white_check_mark: **Success** (+{margin} {plural_shifts(margin)}) — "
        "you place a :sparkles: **free invocation** on the aspect."
    ),
    Outcome.STYLE: lambda margin: (
        f":sparkles: **Success with style** (+{margin} {plural_shifts(margin)}) — "
        "you place **2 free invocations** on the aspect."
    ),
}


def create_advantage_new_outcome(margin: int) -> str:
    """Outcome line for creating a new situation aspect by *margin* shifts."""
    return outcome_line(_CA_NEW_TEXT, margin)


def create_advantage_existing_outcome(margin: int) -> str:
    """Outcome line for using an existing aspect by *margin* shifts."""
    return outcome_line(_CA_EXISTING_TEXT, margin)
