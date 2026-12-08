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
# Built-in tables (inspired by Fate Core / SRD conventions: aspects describe
# the situation, complications make scenes interesting, twists change them)
# ---------------------------------------------------------------------------

BUILTIN_TABLES: dict[str, RollTable] = {
    "weather": RollTable(
        name="weather",
        description="Current weather at the scene (roll once per scene or location change)",
        entries=[
            ("Clear skies and mild breeze", 4),
            ("Overcast, a light drizzle begins", 3),
            ("Heavy rain soaks everything", 2),
            ("Thick fog rolls in, visibility drops", 2),
            ("A violent thunderstorm breaks out", 1),
            ("Blistering heat, everyone is sweating", 1),
            ("Freezing snowstorm, travel is brutal", 1),
            ("An unnatural calm before something happens", 1),
        ],
    ),
    "random_event": RollTable(
        name="random_event",
        description="Something unexpected happens while the scene plays out",
        entries=[
            ("A stranger watches the party from afar", 3),
            ("An old ally shows up and asks for help", 2),
            ("A rival appears with the same goal", 2),
            ("The party finds a useful but cursed item", 2),
            ("Rumors of a nearby danger spread through town", 2),
            ("A minor authority figure causes trouble", 2),
            ("An animal or creature interferes", 2),
            ("Something the party did earlier comes back to haunt them", 1),
            ("A mysterious letter/message arrives", 1),
            ("The weather turns against the party", 1),
        ],
    ),
    "npc_mood": RollTable(
        name="npc_mood",
        description="How an NPC is feeling right now (an aspect-like mood)",
        entries=[
            ("Cheerful and generous", 3),
            ("Suspicious of strangers", 3),
            ("Grieving over a recent loss", 2),
            ("Desperate for money or resources", 2),
            ("In love and distracted", 2),
            ("Angry at someone in the party", 1),
            ("Hiding a terrible secret", 1),
            ("Terrified of something approaching", 1),
        ],
    ),
    "npc_motivation": RollTable(
        name="npc_motivation",
        description="What an NPC truly wants (use as their motivation aspect)",
        entries=[
            ("Protect their family at all costs", 3),
            ("Restore their fallen reputation", 2),
            ("Seek revenge on a specific person", 2),
            ("Find a lost artifact or loved one", 2),
            ("Gain power before someone else does", 2),
            ("Atone for a past mistake", 1),
            ("Escape from their obligations", 1),
            ("Prove themselves worthy of someone", 1),
        ],
    ),
    "npc_quirk": RollTable(
        name="npc_quirk",
        description="A memorable quirk or detail that makes an NPC stand out",
        entries=[
            ("Never breaks eye contact", 2),
            ("Hums an eerie tune when nervous", 2),
            ("Collects something unusual", 2),
            ("Speaks in riddles or proverbs", 1),
            ("Has a scar with a strange story", 1),
            ("Always arrives exactly on time", 1),
            ("Cannot tell a single lie", 1),
            ("Carries a memento of someone lost", 1),
        ],
    ),
    "scene_complication": RollTable(
        name="scene_complication",
        description="A complication that makes the current scene harder (Fate-style)",
        entries=[
            ("The ground gives way underfoot", 2),
            ("A crowd blocks the way and slows everyone down", 2),
            ("Something important is stolen or lost mid-scene", 2),
            ("An unexpected witness sees too much", 2),
            ("Equipment fails at the worst moment", 1),
            ("The exit is blocked, forcing another route", 1),
            ("A deadline appears: something happens in X minutes", 1),
            ("An ally betrays or misunderstands the party", 1),
        ],
    ),
    "story_twist": RollTable(
        name="story_twist",
        description="A twist to shake up the story between arcs",
        entries=[
            ("The villain was right all along", 2),
            ("An ally is secretly working for the enemy", 2),
            ("The party's greatest victory created a new problem", 1),
            ("A trusted mentor reveals a hidden agenda", 1),
            ("The MacGuffin was a decoy from the start", 1),
            ("A dead NPC returns with new powers", 1),
            ("The party is framed for a crime they didn't commit", 1),
        ],
    ),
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
