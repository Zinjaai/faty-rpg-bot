import sys
from pathlib import Path

# Allow running as a plain script (``python tests/test_composite_tables.py``).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bot.command_dispatch import dispatch  # noqa: E402


def run_composite_table_tests() -> bool:
    """Exercise nested tables and persistence against a temporary file."""
    import tempfile

    from bot.commands import roll_tables
    from bot.domain import table as table_module

    def check(label: str, cond: bool) -> bool:
        print(f"  [{'PASS' if cond else 'FAIL'}] {label}")
        return cond

    results: list[bool] = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "tables.json"
        orig_save = roll_tables.save_tables
        roll_tables.save_tables = lambda t: table_module.save_tables(t, path)
        try:
            store: dict = {}
            run = lambda m: dispatch(m, store) or ""  # noqa: E731
            results.append(
                check("new", "Created" in run("/t new loot :: sword~3 | shield"))
            )
            results.append(
                check("add sub", "Added" in run("/t add loot gems~2 :: ruby | opal~3"))
            )
            results.append(
                check("add nested", "Added" in run("/t add loot/gems rare :: diamond"))
            )
            results.append(
                check("dup sub rejected", "Duplicate" in run("/t add loot gems :: x"))
            )
            results.append(
                check("dup leaf rejected", "Duplicate" in run("/t new bad :: a | a"))
            )
            results.append(
                check("builtin immutable", "built-in" in run("/t add weather x1 :: a"))
            )
            results.append(
                check(
                    "missing parent", "No subtable" in run("/t add loot/nope abc :: a")
                )
            )
            results.append(check("show tree", "diamond" in run("/t show loot")))
            reply = run("/t loot 20")
            results.append(
                check("roll shows path", "gems" in reply or "sword" in reply)
            )
            reloaded = table_module.load_tables(path)
            results.append(
                check(
                    "roundtrip",
                    reloaded["loot"].to_dict() == store["loot"].to_dict(),
                )
            )
            results.append(
                check("delete sub", "Deleted" in run("/t delete loot/gems/rare"))
            )
            results.append(check("delete top", "Deleted" in run("/t delete loot")))
        finally:
            roll_tables.save_tables = orig_save
    ok = all(results)
    print(f"\nComposite tables: {'ok' if ok else 'FAILED'}")
    return ok


if __name__ == "__main__":
    import sys

    if not run_composite_table_tests():
        sys.exit(1)
