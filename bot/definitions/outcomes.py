"""Shared outcome-resolution helpers for Fate Core action rolls.

Contains the :data:`STYLE_MARGIN` threshold, the :class:`Outcome` enum that
classifies a victory margin, the text-builder protocols, and the generic
:func:`outcome_line` dispatcher used by every action-specific definitions module
(:mod:`~bot.definitions.combat`, :mod:`~bot.definitions.overcome`,
:mod:`~bot.definitions.create_advantage`).

This module holds *only* shared machinery — no action-specific text lives here.
"""

from __future__ import annotations

from enum import Enum, auto
from typing import Protocol

# Shifts of victory that count as a success *with style* on an opposed roll.
# One consistent threshold across all Fate actions.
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


def outcome_line(text: dict[Outcome, MarginText | OutcomeText], margin: int) -> str:
    """Render the single outcome line matching *margin*.

    The margin is classified once into an :class:`Outcome`, then exactly one
    text builder is looked up and invoked — the other three are never called.
    A tie is the only margin-independent outcome; every other line needs the
    shift count.
    """
    outcome = Outcome.for_margin(margin)
    builder = text[outcome]
    if outcome is Outcome.TIE:
        return builder()  # type: ignore[call-arg]
    return builder(margin)  # type: ignore[call-arg]
