"""Test and debug harness for the Fate RPG bot.

Provides tools to simulate Discord commands without a live connection:

* **simulate_command(cmd)** — run a single command string through the same
  dispatch logic used in production, returning the reply (or None).
* **Interactive REPL** — type commands at a prompt and see replies instantly.
* **Built-in smoke tests** — verify all commands route and format correctly,
  including the text of the static-opposition outcome lines.

Usage::

    # Single command from CLI:
    python test_debug.py "/skill climbing +2"

    # Interactive REPL:
    python test_debug.py --repl

    # Run built-in smoke tests:
    python test_debug.py --test
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running as a plain script (``python tests/test_debug.py``) by putting
# the project root on the import path so the ``bot`` package is importable.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bot import command_utils  # noqa: E402
from bot.command_dispatch import dispatch  # noqa: E402
from bot.commands import (  # noqa: E402
    attack,
    create_advantage,
    defend,
    overcome,
    skill_roll,
)
from bot.domain.table import load_tables  # noqa: E402


def simulate_command(cmd: str) -> str | None:
    """Simulate sending *cmd* as if it were a Discord message.

    Returns the bot's reply string, or *None* if no command matched.
    Uses fresh custom tables loaded from disk (same as production startup).
    """
    custom_tables = load_tables()
    return dispatch(cmd, custom_tables)


# ---------------------------------------------------------------------------
# Built-in smoke tests
# ---------------------------------------------------------------------------


def run_smoke_tests() -> bool:
    """Run the built-in suite. Returns True if all tests pass.

    Routing is asserted by whether a message produced a reply at all; the
    outcome lines that depend on the roll are asserted separately with a
    deterministic stub (see :func:`run_outcome_tests`), since the real dice are
    random.
    """
    test_cases: list[tuple[str, bool]] = [
        # (command, expected_to_not_be_none)
        ("/help", True),
        ("/skill", True),
        ("/s climbing", True),
        ("/s acrobatics +2 vs +5", True),
        ("/skill multi word name +3", True),
        ("/attack", True),
        ("/at fight +2", True),
        ("/atk", True),
        ("/att", True),
        ("/attack fight +2", True),
        ("/attack fight +2 vs -1", True),
        ("/attack fighting +1", True),
        ("/defend fight +3", True),
        ("/defend athletics +2 vs +5", True),
        ("/def fight +3", True),
        # Overcome action rolls
        ("/overcome", True),
        ("/oc athletics +2", True),
        ("/o will vs +5", True),
        ("/overcome athletics +2 vs -1", True),
        # Create advantage rolls
        ("/create-advantage", True),
        ("/ca athletics +3", True),
        ("/adv existing will +2 vs +5", True),
        ("/ca n investigation vs -1", True),
        ("/create-advantage ex athletics +1", True),
        ("/dice 2d6", True),
        ("/d d20", True),
        ("/dice 3w8+1", True),
        ("/resource wood", True),
        ("/r food d8", True),
        # Malformed "vs" clauses and junk arguments fall back to a usage hint:
        ("/attack fight vs", True),
        ("/attack fight vs xyz", True),
        ("/attack +2", True),
        ("/resource wood banana", True),
        # Removed legacy aliases must no longer respond:
        ("/sk climbing", False),
        ("/roll shooting -1", False),
        ("/res wood", False),
        ("/rs supplies 3w6", False),
        ("/attacking +2", False),
        ("/defending +2", False),
        # /a is no longer an alias for attack
        ("/a fight +2", False),
        # /d belongs to /dice — it must keep working alongside the /a alias.
        ("/d 2d6", True),
        ("/table list", True),
        ("/t list", True),
        ("/table weather", True),
        ("/t weather 2", True),
        # Removed: /tables listing moved to /table list
        ("/tables", False),
        # Non-commands should return None
        ("hello world", False),
        ("/nonexistent", False),
        ("", False),
    ]

    passed = 0
    failed = 0

    for cmd, expect_reply in test_cases:
        result = simulate_command(cmd)
        got_reply = result is not None

        if got_reply == expect_reply:
            status = "PASS"
            passed += 1
        else:
            status = f"FAIL (expected reply={expect_reply}, got reply={got_reply})"
            failed += 1

        # Truncate long results for display
        preview = ""
        if result:
            first_line = result.splitlines()[0]
            preview = (
                f" -> {first_line[:60]}..."
                if len(first_line) > 60
                else f" -> {first_line}"
            )

        print(f"  [{status}] {cmd!r}{preview}")

    print(f"\n{passed} passed, {failed} failed out of {len(test_cases)} tests.")
    return failed == 0


# ---------------------------------------------------------------------------
# Outcome tests — deterministic, so the rendered text can be asserted
# ---------------------------------------------------------------------------

# (command, forced roll sequence, substrings the reply must contain)
# Each entry is one Fate die, so the sum of the listed faces is the roll value;
# ``1`` is +1, ``-1`` is -1 and ``0`` is blank.
OUTCOME_CASES: list[tuple[str, list[int], tuple[str, ...]]] = [
    # Attack vs static opposition — every rung of the outcome ladder, with the
    # exact margin rendered in each line.
    (
        "/attack fight +1 vs -3",
        [1, 1, 0, 0],
        ("**Success with style** (+5 shifts)", "**5-shift hit**"),
    ),
    (
        "/attack fight +1 vs -2",
        [0, 0, 0, 0],
        ("**Success with style** (+3 shifts)", "**3-shift hit**"),
    ),
    (
        "/attack fight +1 vs -1",
        [0, 0, 0, 0],
        ("**Success** (+2 shifts)", "**2-shift hit**"),
    ),
    # Singular/plural agreement on a 1-shift win.
    (
        "/attack fight +1 vs 0",
        [0, 0, 0, 0],
        ("**Success** (+1 shift) — inflict a **1-shift hit**",),
    ),
    # A tie hands the attacker a boost instead of inflicting harm.
    (
        "/attack fight +1 vs +1",
        [0, 0, 0, 0],
        ("**Tie**", "gain a :sparkles: **boost**"),
    ),
    (
        "/attack fight +1 vs +3",
        [-1, -1, 0, 0],
        ("**Failure** (3 shifts)", "no harm inflicted"),
    ),
    # Defend flips the meaning of the same margins around.
    (
        "/defend fight +1 vs -2",
        [1, 1, 0, 0],
        ("**Success with style** (+4 shifts)", "gain a :sparkles: **boost**"),
    ),
    ("/defend fight +1 vs +1", [0, 0, 0, 0], ("**Tie**", "grant your opponent")),
    (
        "/defend fight +1 vs +3",
        [1, 1, 0, 0],
        ("**Failure** (1 shift)", "**1-shift hit**"),
    ),
    (
        "/defend fight +1 vs +5",
        [1, 1, 1, 1],
        ("**Failure** (3 shifts)", "the attack lands"),
    ),
    # The /skill command is now a plain roll — no opposition support.
    # Overcome outcome ladder:
    (
        "/oc athletics +1 vs -3",
        [0, 0, 0, 0],
        ("**Success with style** (+4 shifts)", "gain a :sparkles: **boost**"),
    ),
    (
        "/o will +2 vs +1",
        [0, 0, 0, 0],
        ("**Success** (+1 shift)", "without any cost"),
    ),
    (
        "/overcome crafts +3 vs +3",
        [0, 0, 0, 0],
        ("**Tie**", "minor cost"),
    ),
    (
        "/oc investigation +3 vs +5",
        [-1, -1, 0, 0],
        ("**Failure** (3 shifts)", "serious cost"),
    ),
    # Create advantage — new aspect (default mode):
    (
        "/ca athletics +1 vs -3",
        [0, 0, 0, 0],
        ("**Success with style** (+4 shifts)", "2 free invocations"),
    ),
    (
        "/adv n will +2 vs +1",
        [0, 0, 0, 0],
        ("**New Advantage [will]**", "1 free invocation"),
    ),
    (
        "/ca ex investigation +1 vs +3",
        [-1, -1, 0, 0],
        ("**Existing Advantage [investigation]**", "your opponent"),
    ),
    # Create advantage — existing aspect tie/success share the same text:
    (
        "/ca e athletics +2 vs +1",
        [0, 0, 0, 0],
        ("**Existing Advantage [athletics]**", "free invocation"),
    ),
    # Headers carry the Fate action label.
    ("/attack fight +1 vs -3", [0, 0, 0, 0], ("**Attack [fight]**",)),
    ("/defend athletics +2", [0, 0, 0, 0], ("**Defend [athletics]**",)),
    ("/s climbing +2", [0, 0, 0, 0], ("**Skill [climbing]**",)),
]


def run_outcome_tests() -> bool:
    """Assert outcome text with :data:`OUTCOME_CASES`, stubbing the 4dF roll.

    Returns True if all cases pass.
    """
    real_roll_fate_dice = command_utils.roll_fate_dice
    passed = 0
    failed = 0

    try:
        for cmd, dice_sequence, expected_fragments in OUTCOME_CASES:
            values = iter(dice_sequence)
            stub = lambda n: (  # noqa: E731 — one-shot deterministic roll
                " ".join("?" for _ in range(n)),
                next(values),
            )
            # Each module imports roll_fate_dice by name, so patch it there.
            attack.roll_fate_dice = stub
            defend.roll_fate_dice = stub
            skill_roll.roll_fate_dice = stub
            overcome.roll_fate_dice = stub
            create_advantage.roll_fate_dice = stub

            reply = simulate_command(cmd)
            failures = [
                fragment
                for fragment in expected_fragments
                if reply is None or fragment not in reply
            ]

            if failures:
                status = f"FAIL (missing {failures}; got {reply!r})"
                failed += 1
            else:
                status = "PASS"
                passed += 1

            print(f"  [{status}] {cmd!r}")
    finally:
        # Restore the real dice so later tests (or the REPL) are unaffected.
        attack.roll_fate_dice = real_roll_fate_dice
        defend.roll_fate_dice = real_roll_fate_dice
        skill_roll.roll_fate_dice = real_roll_fate_dice
        overcome.roll_fate_dice = real_roll_fate_dice
        create_advantage.roll_fate_dice = real_roll_fate_dice

    print(
        f"\n{passed} passed, {failed} failed out of {len(OUTCOME_CASES)} outcome tests."
    )
    return failed == 0


# ---------------------------------------------------------------------------
# Interactive REPL
# ---------------------------------------------------------------------------


def _run_command(cmd: str) -> None:
    """Dispatch *cmd* and print its reply, or a note when nothing matched."""
    reply = simulate_command(cmd)
    print(reply if reply else "(no response — command not recognized)")


def interactive_repl() -> None:
    """Start an interactive command prompt for testing."""
    print("Fate RPG Bot — Debug REPL")
    print("Type a command (e.g. '/skill climbing +2') or 'quit' to exit.")
    print("-" * 50)

    while True:
        try:
            cmd = input("\n> ").strip()
        except EOFError, KeyboardInterrupt:
            print("\nBye!")
            break

        if not cmd:
            continue
        if cmd.lower() in ("quit", "exit", "q"):
            print("Bye!")
            break

        _run_command(cmd)


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------


def main() -> None:
    args = sys.argv[1:]

    if not args:
        print("Usage:")
        print('  python test_debug.py "<command>"     Run a single command')
        print("  python test_debug.py --repl          Start interactive REPL")
        print("  python test_debug.py --test          Run the built-in test suite")
        sys.exit(0)

    if args[0] == "--repl":
        interactive_repl()
    elif args[0] == "--test":
        print("Routing:")
        routing_ok = run_smoke_tests()
        print("\nOutcome text (deterministic rolls):")
        outcome_ok = run_outcome_tests()
        sys.exit(0 if (routing_ok and outcome_ok) else 1)
    else:
        # Treat all args as a single command string
        _run_command(" ".join(args))


if __name__ == "__main__":
    main()
