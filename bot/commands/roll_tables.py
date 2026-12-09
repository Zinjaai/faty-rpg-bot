"""Roll tables for the Fate RPG bot.

Provides built-in Fate-flavored tables (weather, random events, NPC aspects,
scene complications, story twists) plus support for user-created tables that
are persisted to a JSON file so they survive restarts.

Table syntax used by the Discord commands:

    /t | /table                  -> alias pair for the same command family
    /t list                      -> list all available tables
    /t <name> [n]                -> roll on a table (weighted), n times
    /t show <name>               -> show entries and weights of a table
    /table new <name> :: e1~w | e2 | e3~5   -> create/replace a table
    /table delete <name>         -> remove a custom table

Entries are separated by ``|``; an optional ``~weight`` (default 1) makes the
selection weighted, just like drawing cards from a bag.
"""

from __future__ import annotations

import json
import os
import random
import re
from dataclasses import dataclass, field
from pathlib import Path

from bot.definitions.builtin_tables import get_builtin_tables

# Persisted at the project root (two levels up from this module) so user
# tables survive restarts regardless of where the code lives.
# Override with ROLL_TABLES_FILE for containerized deployments (e.g. mount a
# volume and point it at /data/roll_tables.json).
TABLES_FILE = Path(
    os.environ.get("ROLL_TABLES_FILE")
    or Path(__file__).resolve().parents[2] / "roll_tables.json"
)

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,31}$")


@dataclass
class RollTable:
    name: str
    description: str = ""
    entries: list[tuple[str, int]] = field(default_factory=list)

    def is_valid(self) -> bool:
        return bool(self.entries) and all(text.strip() for text, _ in self.entries)

    def total_weight(self) -> int:
        return sum(weight for _, weight in self.entries)

    def roll_once(self) -> str:
        """Weighted random pick. Raises ValueError on an empty table."""
        if not self.entries:
            raise ValueError(f"Table '{self.name}' is empty")
        texts = [text for text, _ in self.entries]
        weights = [weight for _, weight in self.entries]
        return random.choices(texts, weights=weights, k=1)[0]

    def roll(self, times: int = 1) -> list[str]:
        return [self.roll_once() for _ in range(max(1, times))]

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "entries": [
                {"text": text, "weight": weight} for text, weight in self.entries
            ],
        }

    @classmethod
    def from_dict(cls, data: dict) -> RollTable:
        entries = [
            (str(e["text"]), max(1, int(e.get("weight", 1))))
            for e in data.get("entries", [])
        ]
        return cls(
            name=str(data.get("name", "")),
            description=str(data.get("description", "")),
            entries=entries,
        )


# ---------------------------------------------------------------------------
# Built-in tables (defined in bot/definitions/builtin_tables.py; loaded here
# as RollTable objects for the shared helper functions below).
# ---------------------------------------------------------------------------

BUILTIN_TABLES: dict[str, RollTable] = {
    name: RollTable.from_dict(
        {
            "name": d["name"],
            "description": d["description"],
            "entries": [{"text": t, "weight": w} for t, w in d["entries"]],
        }
    )
    for name, d in get_builtin_tables().items()
}


# ---------------------------------------------------------------------------
# Persistence & parsing helpers
# ---------------------------------------------------------------------------


def load_custom_tables(path: Path = TABLES_FILE) -> dict[str, RollTable]:
    """Load user-created tables from the JSON file (if it exists)."""
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError, OSError:
        return {}

    tables: dict[str, RollTable] = {}
    for entry in data.get("tables", []):
        try:
            table = RollTable.from_dict(entry)
        except KeyError, TypeError, ValueError:
            continue
        if NAME_RE.match(table.name) and table.is_valid():
            tables[table.name] = table
    return tables


def save_custom_tables(tables: dict[str, RollTable], path: Path = TABLES_FILE) -> None:
    """Persist all non-builtin tables to the JSON file."""
    custom = {name: t for name, t in tables.items() if name not in BUILTIN_TABLES}
    payload = {"tables": [t.to_dict() for t in custom.values()]}
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def all_tables(custom: dict[str, RollTable]) -> dict[str, RollTable]:
    """Merged view: built-ins first, custom tables override same-named ones."""
    merged = dict(BUILTIN_TABLES)
    merged.update(custom)
    return merged


def parse_table_definition(raw: str) -> tuple[list[tuple[str, int]], str | None]:
    """Parse ``entry~weight | entry2 | entry3~5`` into (entries, error).

    Returns an error message instead of raising so the caller can reply to the
    user with a helpful hint.
    """
    parts = [p.strip() for p in raw.split("|") if p.strip()]
    if not parts:
        return [], "No entries found. Use `entry | entry2~3` syntax."

    entries: list[tuple[str, int]] = []
    for part in parts:
        text, _, weight_str = part.rpartition("~")
        if not _:  # no '~' present
            text, weight_str = part, "1"
        else:
            text = text.strip()

        try:
            weight = int(weight_str)
        except ValueError:
            return [], f"Invalid weight '{weight_str}' in entry '{part}'."
        if weight < 1:
            return [], f"Weight must be at least 1 (got {weight})."
        if not text:
            return [], "Entry text cannot be empty."
        entries.append((text, weight))

    return entries, None


def format_table_list(tables: dict[str, RollTable]) -> str:
    lines = []
    for name, table in sorted(tables.items()):
        marker = "" if name in BUILTIN_TABLES else " *(custom)*"
        lines.append(f"**{name}**{marker} — {len(table.entries)} entries")
    return "\n".join(lines)


def format_table_show(table: RollTable) -> str:
    total = table.total_weight()
    lines = [f"**{table.name}** ({total} total weight)"]
    if table.description:
        lines.append(f"_{table.description}_")
    for text, weight in table.entries:
        pct = round(100 * weight / total)
        lines.append(f"- {text} (~{weight}, {pct}%)")
    return "\n".join(lines)


def format_roll_results(table_name: str, results: list[str]) -> str:
    if len(results) == 1:
        return f":game_die: **{table_name}**: {results[0]}"
    listing = "\n".join(f"{i}. {r}" for i, r in enumerate(results, start=1))
    return f":game_die: **{table_name}** ({len(results)} rolls):\n{listing}"


def _handle_new_table(
    args: list[str], custom_tables: dict[str, RollTable]
) -> str | None:
    """Handle `/table new <name> :: entry~weight | entry2 | ...`."""
    if len(args) < 3:
        return (
            "Usage: `/table new <name> :: entry1~4 | entry2 | entry3~2`\n"
            "Weights are optional (default 1). Name: letters, digits, `-`, `_`."
        )
    name_part, _, definition = args[2].partition("::")
    name = name_part.strip().lower()
    if not NAME_RE.match(name):
        return (
            f"Invalid table name '{name}'. Use 2-32 chars: letters, digits, `-`, `_`."
        )
    entries, error = parse_table_definition(definition)
    if error:
        return error
    custom_tables[name] = RollTable(name=name, entries=entries)
    save_custom_tables(custom_tables)
    return f"Created table **{name}** with {len(entries)} entries. Try `/table {name}`!"


def _handle_delete_table(
    args: list[str], custom_tables: dict[str, RollTable]
) -> str | None:
    """Handle `/table delete <name>`."""
    name = args[2].strip().lower() if len(args) > 2 else ""
    if name in BUILTIN_TABLES:
        return f"'{name}' is a built-in table and cannot be deleted."
    if name not in custom_tables:
        return f"No table named '{name}'. Use `/table list` to see all tables."
    del custom_tables[name]
    save_custom_tables(custom_tables)
    return f"Deleted table **{name}**."


def _handle_show_table(args: list[str], tables: dict[str, RollTable]) -> str | None:
    """Handle `/table show <name>`."""
    name = args[2].strip().lower() if len(args) > 2 else ""
    table = tables.get(name)
    if not table:
        return f"No table named '{name}'. Use `/table list` to see all tables."
    return format_table_show(table)


def _handle_roll_table(msg: str, tables: dict[str, RollTable]) -> str | None:
    """Handle the default roll form: `/t|/table <name> [times]`."""
    name_parts = msg.strip().split()[1:]
    if not name_parts or name_parts[0].lower() == "list":
        return (
            "Usage: `/table <name> [times]` — see `/table list` for available tables."
        )
    name = name_parts[0].lower()
    times = 1
    if len(name_parts) > 1:
        try:
            times = max(1, min(20, int(name_parts[1])))
        except ValueError:
            return f"'{name_parts[1]}' is not a valid number of rolls."

    table = tables.get(name)
    if not table:
        return f"No table named '{name}'. Use `/table list` to see all tables."
    return format_roll_results(table.name, table.roll(times))


def handle_table_command(msg: str, custom_tables: dict[str, RollTable]) -> str | None:
    """Handle `/t` and `/table ...` commands. Returns a reply string or None.

    *custom_tables* is the mutable user-table store; it is updated in place
    when tables are created or deleted and persisted via :func:`save_custom_tables`.
    """
    args = msg.strip().split(None, 2)
    subcommand = args[1].lower() if len(args) > 1 else "roll"

    if subcommand == "list":
        return format_table_list(all_tables(custom_tables))
    if subcommand == "new":
        return _handle_new_table(args, custom_tables)
    if subcommand == "delete":
        return _handle_delete_table(args, custom_tables)
    if subcommand == "show":
        return _handle_show_table(args, all_tables(custom_tables))

    # Default: roll on a table -> /t|/table <name> [times]
    return _handle_roll_table(msg, all_tables(custom_tables))
