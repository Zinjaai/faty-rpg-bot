"""Composite roll tables: a table's entries are leaves or owned subtables.

Also contains the JSON repository (:func:`load_tables` / :func:`save_tables`).
No Discord imports.
"""

from __future__ import annotations

import json
import os
import random
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,31}$")

# Depth counts the top-level table as 1; bounds recursion and JSON nesting.
MAX_DEPTH = 5

# Persisted at the project root so tables survive restarts.
# Override with ROLL_TABLES_FILE for containerized deployments (e.g. mount a
# volume and point it at /data/roll_tables.json).
TABLES_FILE = Path(
    os.environ.get("ROLL_TABLES_FILE")
    or Path(__file__).resolve().parents[2] / "roll_tables.json"
)


class RollResult(NamedTuple):
    path: tuple[str, ...]  # subtable names descended through, outermost first
    text: str


@dataclass
class LeafTableEntry:
    text: str
    weight: int = 1

    def roll(self) -> RollResult:
        return RollResult((), self.text)

    def to_dict(self) -> dict:
        return {"text": self.text, "weight": self.weight}


@dataclass
class Table:
    """A weighted table. ``weight`` does not matter for root tables.

    ``entries`` is keyed by the leaf's text or the subtable's name, so the key
    is the lookup name used by commands.
    """

    text: str
    entries: dict[str, TableEntry] = field(default_factory=dict)
    weight: int = 1
    description: str = ""

    @classmethod
    def from_entries(
        cls, text: str, entries: list[tuple[str, int]], description: str = ""
    ) -> Table:
        table = cls(text=text, description=description)
        for text, weight in entries:
            table.add_entry(LeafTableEntry(text, weight))
        return table

    # -- structure ---------------------------------------------------------

    def add_entry(self, entry: TableEntry) -> None:
        key = entry.text
        if not key.strip():
            raise ValueError("Entry text cannot be empty.")
        if entry.weight < 1:
            raise ValueError(f"Weight must be at least 1 (got {entry.weight}).")
        if key in self.entries:
            raise ValueError(f"Duplicate entry '{key}'.")
        self.entries[key] = entry

    def subtables(self) -> list[Table]:
        return [e for e in self.entries.values() if isinstance(e, Table)]

    def find(self, path: list[str]) -> Table | None:
        """Resolve subtable names below this table (empty path = self)."""
        table = self
        for name in path:
            child = table.entries.get(name)
            if not isinstance(child, Table):
                return None
            table = child
        return table

    def depth(self) -> int:
        return 1 + max((t.depth() for t in self.subtables()), default=0)

    def total_weight(self) -> int:
        return sum(e.weight for e in self.entries.values())

    # -- rolling -----------------------------------------------------------

    def roll(self) -> RollResult:
        """Weighted pick, descending into subtables. Raises ValueError if empty."""
        if not self.entries:
            raise ValueError(f"Table '{self.text}' is empty")
        entries = list(self.entries.values())
        picked = random.choices(entries, weights=[e.weight for e in entries], k=1)[0]
        inner = picked.roll()
        if isinstance(picked, Table):
            return RollResult((picked.text, *inner.path), inner.text)
        return inner

    # -- serialization -----------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "name": self.text,
            "description": self.description,
            "weight": self.weight,
            "entries": [e.to_dict() for e in self.entries.values()],
        }

    @classmethod
    def from_dict(cls, data: dict, _depth: int = 1) -> Table:
        """Rebuild a table; raises ValueError/KeyError/TypeError on bad data."""
        if _depth > MAX_DEPTH:
            raise ValueError(f"Tables can be nested at most {MAX_DEPTH} levels deep.")
        name = str(data["name"])
        if not NAME_RE.match(name):
            raise ValueError(f"Invalid table name '{name}'.")
        table = cls(
            text=name,
            weight=int(data.get("weight", 1)),
            description=str(data.get("description", "")),
        )
        for raw in data["entries"]:
            if "entries" in raw:
                table.add_entry(cls.from_dict(raw, _depth + 1))
            else:
                weight = int(raw.get("weight", 1))
                table.add_entry(LeafTableEntry(str(raw["text"]), weight))
        if not table.entries:
            raise ValueError(f"Table '{name}' has no entries.")
        return table


type TableEntry = LeafTableEntry | Table


# ---------------------------------------------------------------------------
# Repository
# ---------------------------------------------------------------------------


def load_tables(path: Path = TABLES_FILE) -> dict[str, Table]:
    """Load tables from the JSON file; unreadable files/entries are skipped."""
    if not path.exists():
        return {}
    try:
        raw_tables = json.loads(path.read_text(encoding="utf-8")).get("tables", [])
    except (json.JSONDecodeError, OSError, AttributeError):
        return {}

    tables: dict[str, Table] = {}
    for raw in raw_tables:
        try:
            table = Table.from_dict(raw)
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        tables[table.text] = table
    return tables


def save_tables(tables: dict[str, Table], path: Path = TABLES_FILE) -> None:
    """Persist the given tables to the JSON file."""
    payload = {"tables": [t.to_dict() for t in tables.values()]}
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
