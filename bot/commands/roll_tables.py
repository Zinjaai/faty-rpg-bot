"""Roll tables for the Fate RPG bot.

Provides built-in Fate-flavored tables plus user-created tables persisted to a
JSON file (see :mod:`bot.domain.table`). Tables are composite: an entry is
either a text leaf or an owned subtable.

Table syntax used by the Discord commands:

    /t | /table                  -> alias pair for the same command family
    /t list                      -> list all available tables
    /t <name> [n]                -> roll on a table (weighted), n times
    /t show <name>               -> show the entry tree with weights
    /table new <name> :: e1~w | e2 | e3~5   -> create/replace a table
    /table add <parent[/sub...]> <sub[~w]> :: e1 | e2~3  -> add a subtable
    /table delete <name[/sub...]>  -> remove a custom table or subtable

Entries are separated by ``|``; an optional ``~weight`` (default 1) makes the
selection weighted, just like drawing cards from a bag.
"""

from __future__ import annotations

from bot.definitions.builtin_tables import get_builtin_tables
from bot.domain.table import (
    MAX_DEPTH,
    NAME_RE,
    RollResult,
    Table,
    save_tables,
)

BUILTIN_TABLES: dict[str, Table] = get_builtin_tables()


def all_tables(custom: dict[str, Table]) -> dict[str, Table]:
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
        text, sep, weight_str = part.rpartition("~")
        if not sep:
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


def _build_table(
    name: str, definition: str, weight: int = 1
) -> tuple[Table | None, str | None]:
    """Build a flat table from the ``e1~w | e2`` syntax; returns (table, error)."""
    entries, error = parse_table_definition(definition)
    if error:
        return None, error
    try:
        table = Table.from_entries(name, entries)
    except ValueError as e:
        return None, str(e)
    table.weight = weight
    return table, None


def _pct(weight: int, total: int) -> int:
    return round(100 * weight / total)


def format_table_list(tables: dict[str, Table]) -> str:
    lines = []
    for name, table in sorted(tables.items()):
        marker = "" if name in BUILTIN_TABLES else " *(custom)*"
        subs = len(table.subtables())
        extra = f", {subs} subtables" if subs else ""
        lines.append(f"**{name}**{marker} — {len(table.entries)} entries{extra}")
    return "\n".join(lines)


def _show_lines(table: Table, indent: int) -> list[str]:
    total = table.total_weight()
    pad = "  " * indent
    lines = []
    for key, entry in table.entries.items():
        stats = f"~{entry.weight}, {_pct(entry.weight, total)}%"
        if isinstance(entry, Table):
            lines.append(f"{pad}- **{key}** ({stats}) — subtable")
            lines.extend(_show_lines(entry, indent + 1))
        else:
            lines.append(f"{pad}- {key} ({stats})")
    return lines


def format_table_show(table: Table) -> str:
    lines = [f"**{table.text}** ({table.total_weight()} total weight)"]
    if table.description:
        lines.append(f"_{table.description}_")
    lines.extend(_show_lines(table, 0))
    return "\n".join(lines)


def format_roll_results(table_name: str, results: list[RollResult]) -> str:
    def label(r: RollResult) -> str:
        return " > ".join((table_name, *r.path))

    if len(results) == 1:
        return f":game_die: **{label(results[0])}**: {results[0].text}"
    listing = "\n".join(
        f"{i}. {' > '.join(r.path) + ': ' if r.path else ''}{r.text}"
        for i, r in enumerate(results, start=1)
    )
    return f":game_die: **{table_name}** ({len(results)} rolls):\n{listing}"


def _no_table(name: str) -> str:
    return f"No table named '{name}'. Use `/table list` to see all tables."


def _handle_new_table(args: list[str], custom_tables: dict[str, Table]) -> str | None:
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
    table, error = _build_table(name, definition)
    if error or table is None:
        return error
    custom_tables[name] = table
    save_tables(custom_tables)
    return (
        f"Created table **{name}** with {len(table.entries)} entries. "
        f"Try `/table {name}`!"
    )


def _handle_add_subtable(
    args: list[str], custom_tables: dict[str, Table]
) -> str | None:
    """Handle `/table add <parent[/sub...]> <sub[~weight]> :: entries`."""
    usage = (
        "Usage: `/table add <parent[/sub...]> <name[~weight]> :: entry1 | entry2~3`"
    )
    if len(args) < 3 or "::" not in args[2]:
        return usage
    head, _, definition = args[2].partition("::")
    tokens = head.split()
    if len(tokens) != 2:
        return usage

    path = tokens[0].lower().split("/")
    sub_name, sep, weight_str = tokens[1].lower().partition("~")
    try:
        weight = int(weight_str) if sep else 1
    except ValueError:
        return f"Invalid weight '{weight_str}'."
    if not NAME_RE.match(sub_name):
        return (
            f"Invalid subtable name '{sub_name}'. "
            "Use 2-32 chars: letters, digits, `-`, `_`."
        )

    root = custom_tables.get(path[0])
    if root is None:
        if path[0] in BUILTIN_TABLES:
            return f"'{path[0]}' is a built-in table and cannot be modified."
        return _no_table(path[0])
    parent = root.find(path[1:])
    if parent is None:
        return f"No subtable '{'/'.join(path)}'."
    if len(path) + 1 > MAX_DEPTH:
        return f"Tables can be nested at most {MAX_DEPTH} levels deep."

    sub, error = _build_table(sub_name, definition, weight)
    if error or sub is None:
        return error
    try:
        parent.add_entry(sub)
    except ValueError as e:
        return str(e)
    save_tables(custom_tables)
    return (
        f"Added subtable **{sub_name}** ({len(sub.entries)} entries) "
        f"to **{'/'.join(path)}**."
    )


def _handle_delete_table(
    args: list[str], custom_tables: dict[str, Table]
) -> str | None:
    """Handle `/table delete <name[/sub...]>`."""
    path = args[2].strip().lower().split("/") if len(args) > 2 else [""]
    if path[0] in BUILTIN_TABLES and path[0] not in custom_tables:
        return f"'{path[0]}' is a built-in table and cannot be deleted."
    root = custom_tables.get(path[0])
    if root is None:
        return _no_table(path[0])

    if len(path) == 1:
        del custom_tables[path[0]]
    else:
        parent = root.find(path[1:-1])
        if parent is None or not isinstance(parent.entries.get(path[-1]), Table):
            return f"No subtable '{'/'.join(path)}'."
        if len(parent.entries) == 1:
            return (
                f"'{'/'.join(path[:-1])}' would be left empty; "
                "delete the parent instead."
            )
        del parent.entries[path[-1]]
    save_tables(custom_tables)
    return f"Deleted table **{'/'.join(path)}**."


def _handle_show_table(args: list[str], tables: dict[str, Table]) -> str | None:
    """Handle `/table show <name>`."""
    name = args[2].strip().lower() if len(args) > 2 else ""
    table = tables.get(name)
    if not table:
        return _no_table(name)
    return format_table_show(table)


def _handle_roll_table(msg: str, tables: dict[str, Table]) -> str | None:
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
        return _no_table(name)
    return format_roll_results(table.text, [table.roll() for _ in range(times)])


def handle_table_command(msg: str, custom_tables: dict[str, Table]) -> str | None:
    """Handle `/t` and `/table ...` commands. Returns a reply string or None.

    *custom_tables* is the mutable user-table store; it is updated in place
    when tables are created, extended or deleted and persisted via
    :func:`bot.domain.table.save_tables`.
    """
    args = msg.strip().split(None, 2)
    subcommand = args[1].lower() if len(args) > 1 else "roll"

    if subcommand == "list":
        return format_table_list(all_tables(custom_tables))
    if subcommand == "new":
        return _handle_new_table(args, custom_tables)
    if subcommand == "add":
        return _handle_add_subtable(args, custom_tables)
    if subcommand == "delete":
        return _handle_delete_table(args, custom_tables)
    if subcommand == "show":
        return _handle_show_table(args, all_tables(custom_tables))

    # Default: roll on a table -> /t|/table <name> [times]
    return _handle_roll_table(msg, all_tables(custom_tables))
