"""Outcome text for the Fate Core overcome action.

Used by ``/overcome`` to explain what happens when an overcome check beats (or
loses to) its static opposition value, per the Fate Core SRD:

* **Fail** — you don't attain your goal, or succeed at a serious cost.
* **Tie** — you attain your goal but at a minor cost.
* **Success** — you attain your goal without any cost.
* **Success with style** (margin ≥ 3 shifts) — goal attained *and* boost gained.
"""

from __future__ import annotations

from bot.command_utils import shifts_word as plural_shifts
from bot.definitions.outcomes import MarginText, Outcome, OutcomeText, outcome_line

_OVERCOME_TEXT: dict[Outcome, MarginText | OutcomeText] = {
    Outcome.FAILURE: lambda margin: (
        f":x: **Failure** ({abs(margin)} {plural_shifts(margin)}) — "
        "you don't attain your goal. Alternatively, you may succeed at a "
        "**serious cost** (the GM's choice: a fate point, stress, a consequence, "
        "or another significant drawback)."
    ),
    Outcome.TIE: lambda: (
        ":handshake: **Tie** — you attain your goal, but at a **minor cost** "
        "(the GM's choice: a small complication, a slight setback, or a minor "
        "concession)."
    ),
    Outcome.SUCCESS: lambda margin: (
        f":white_check_mark: **Success** (+{margin} {plural_shifts(margin)}) — "
        "you attain your goal without any cost."
    ),
    Outcome.STYLE: lambda margin: (
        f":sparkles: **Success with style** (+{margin} {plural_shifts(margin)}) — "
        "you attain your goal *and* gain a :sparkles: **boost**."
    ),
}


def overcome_outcome(margin: int) -> str:
    """Outcome line for an overcome check against opposition by *margin* shifts."""
    return outcome_line(_OVERCOME_TEXT, margin)
