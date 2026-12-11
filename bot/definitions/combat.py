"""Shared static data for Fate Core attack/defend (conflict) rolls.

Contains the outcome ladder used by ``/attack`` and ``/defend`` plus the
style margin, so the rules text lives with the other shared Fate data in
``bot/definitions`` instead of inline in a command module.

Outcome resolution (see the Fate Core SRD):

* **Fail** — the roll loses to the opposition. An attack inflicts no harm
  (and the defender's defend action succeeded, which may saddle the attacker
  with other effects); a defense suffers the consequences of whatever it was
  meant to prevent, as a hit.
* **Tie** — an attack gains a boost without harming the target; a defense
  grants the attacker a boost.
* **Success** — an attack inflicts a hit equal to the shifts of success
  (the target must buy it off with stress or consequences, or be taken out);
  a defense avoids the attack / advantage attempt.
* **Success with style** — as a success, plus a boost. For an attack the
  attacker may instead reduce the hit by one shift to take the boost.
"""

from __future__ import annotations

from enum import Enum, auto
from typing import Protocol

from bot.command_utils import shifts_word as plural_shifts

# Shifts of victory that count as a success *with style* on an opposed roll.
# Matches the margin used by the /skill contested rolls, so the bot applies
# one consistent threshold everywhere.
STYLE_MARGIN = 3


class Outcome(Enum):
    """The four possible results of an opposed roll, best to worst."""

    STYLE = auto()
    SUCCESS = auto()
    TIE = auto()
    FAILURE = auto()

    @classmethod
    def for_margin(cls, margin: int) -> Outcome:
        """Classify a signed victory *margin* (in shifts)."""
        if margin >= STYLE_MARGIN:
            return cls.STYLE
        if margin > 0:
            return cls.SUCCESS
        if margin == 0:
            return cls.TIE
        return cls.FAILURE


class OutcomeText(Protocol):
    """An outcome text that does not depend on the margin (e.g. a tie)."""

    def __call__(self) -> str: ...


class MarginText(Protocol):
    """An outcome text that depends on the victory margin (in shifts)."""

    def __call__(self, margin: int) -> str: ...


# Outcome text builders, keyed by outcome. Each entry is invoked at most once —
# only the one matching the roll's margin is ever called.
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


def _outcome_line(text: dict[Outcome, MarginText | OutcomeText], margin: int) -> str:
    """Render the single outcome line matching *margin*.

    The margin is classified once into an :class:`Outcome`, then exactly one
    text builder is looked up and invoked — the other three are never called.
    """
    outcome = Outcome.for_margin(margin)
    builder = text[outcome]
    # A tie is the only margin-independent outcome; every other line needs
    # the shift count.
    if outcome is Outcome.TIE:
        return builder()  # type: ignore[call-arg]
    return builder(margin)  # type: ignore[call-arg]


def attack_outcome(margin: int) -> str:
    """Outcome line for an attack that beat its opposition by *margin* shifts."""
    return _outcome_line(_ATTACK_TEXT, margin)


def defend_outcome(margin: int) -> str:
    """Outcome line for a defense that beat its attacker by *margin* shifts."""
    return _outcome_line(_DEFEND_TEXT, margin)
