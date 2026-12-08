"""Test and debug harness for the Fate RPG bot.

Provides tools to simulate Discord commands without a live connection:

* **simulate_command(cmd)** — run a single command string through the same
  dispatch logic used in production, returning the reply (or None).
* **Interactive REPL** — type commands at a prompt and see replies instantly.
* **Built-in smoke tests** — verify all commands parse and respond correctly.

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

from bot.command_dispatch import dispatch  # noqa: E402
from bot.commands.roll_tables import load_custom_tables  # noqa: E402


def simulate_command(cmd: str) -> str | None:
    """Simulate sending *cmd* as if it were a Discord message.

    Returns the bot's reply string, or *None* if no command matched.
    Uses fresh custom tables loaded from disk (same as production startup).
    """
    custom_tables = load_custom_tables()
    return dispatch(cmd, custom_tables)


# ---------------------------------------------------------------------------
# Built-in smoke tests
# ---------------------------------------------------------------------------


def run_smoke_tests() -> bool:
    """Run a suite of basic command tests. Returns True if all pass."""
    test_cases: list[tuple[str, bool]] = [
        # (command, expected_to_not_be_none)
        ("/help", True),
        ("/skill", True),
        ("/s climbing", True),
        ("/s acrobatics +2 vs +5", True),
        ("/skill multi word name +3", True),
        ("/dice 2d6", True),
        ("/d d20", True),
        ("/dice 3w8+1", True),
        ("/resource wood", True),
        ("/r food d8", True),
        # Removed legacy aliases must no longer respond:
        ("/sk climbing", False),
        ("/roll shooting -1", False),
        ("/res wood", False),
        ("/rs supplies 3w6", False),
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
# Interactive REPL
# ---------------------------------------------------------------------------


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

        reply = simulate_command(cmd)
        if reply:
            print(reply)
        else:
            print("(no response — command not recognized)")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------


def main() -> None:
    args = sys.argv[1:]

    if not args:
        print("Usage:")
        print('  python test_debug.py "<command>"     Run a single command')
        print("  python test_debug.py --repl          Start interactive REPL")
        print("  python test_debug.py --test          Run built-in smoke tests")
        sys.exit(0)

    if args[0] == "--repl":
        interactive_repl()
    elif args[0] == "--test":
        success = run_smoke_tests()
        sys.exit(0 if success else 1)
    else:
        # Treat all args as a single command string
        cmd = " ".join(args)
        reply = simulate_command(cmd)
        if reply:
            print(reply)
        else:
            print("(no response — command not recognized)")


if __name__ == "__main__":
    main()
