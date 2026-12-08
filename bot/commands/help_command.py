"""Help command for the Fate RPG bot.

Provides a dynamically built help message listing all available commands.
New roll/command modules should register themselves via :func:`register_command`
so they automatically appear in ``/help`` output without editing this file.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CommandInfo:
    """Metadata for a single bot command."""

    name: str  # e.g. "/res"
    usage: str  # e.g. "/res <resource_name> [x]dy"
    description: str  # one-line summary
    examples: list[str] = field(default_factory=list)


# Registry populated by command modules at import time.
_REGISTRY: dict[str, CommandInfo] = {}


def register_command(info: CommandInfo) -> None:
    """Register a command so it appears in /help output."""
    _REGISTRY[info.name.lower()] = info


def get_help_text() -> str:
    """Build the full help message from all registered commands."""
    lines = [":book: **Fate RPG Bot — Available Commands**", ""]

    for name in sorted(_REGISTRY):
        cmd = _REGISTRY[name]
        lines.append(f"**{cmd.usage}**")
        lines.append(f"  {cmd.description}")
        if cmd.examples:
            for ex in cmd.examples:
                lines.append(f"  `{ex}`")
        lines.append("")

    lines.append("Use `/help <command>` for detailed info on a specific command.")
    return "\n".join(lines)


def get_command_detail(name: str) -> str | None:
    """Return detailed help for a single command, or None if unknown."""
    cmd = _REGISTRY.get(name.lower())
    if not cmd:
        return None

    lines = [f"**{cmd.usage}**", "", cmd.description, ""]
    if cmd.examples:
        lines.append("**Examples:**")
        for ex in cmd.examples:
            lines.append(f"  `{ex}`")
    return "\n".join(lines)


def handle_help_command(msg: str) -> str | None:
    """Entry point for ``/help`` and ``/help <command>``.

    Returns a reply string or *None* if the message isn't a help request.
    """
    stripped = msg.strip().lower()
    if not (stripped == "/help" or stripped.startswith("/help ")):
        return None

    parts = msg.strip().split(None, 1)
    if len(parts) > 1:
        detail = get_command_detail(parts[1])
        if detail:
            return detail
        # Unknown subcommand — fall through to full help with a hint.
        known = ", ".join(sorted(_REGISTRY.keys()))
        return (
            f"No detailed help for `{parts[1]}`.\n"
            f"Known commands: {known}\n\n{get_help_text()}"
        )

    return get_help_text()


# ---------------------------------------------------------------------------
# Auto-register all known commands here. When adding a new command module,
# add its registration below (or call register_command from that module).
# ---------------------------------------------------------------------------


def _register_all() -> None:
    """Register every built-in command. Called once at import time."""
    # /help — This help system
    register_command(
        CommandInfo(
            name="/help",
            usage="/help [command]",
            description="Show this help message, or detailed info for a specific command.",
            examples=["/help", "/help skill", "/help dice"],
        )
    )

    # /skill, /sk, /s — Fate skill checks (/roll kept as legacy alias; /r is resource-only)
    register_command(
        CommandInfo(
            name="/skill",
            usage="/skill [name] [+modifier] [vs +N|vs N]  (aliases: /sk, /s, /roll)",
            description=(
                "Roll 4dF (Fate dice) for a skill check. "
                "Add 'vs +N' or 'vs N' to roll against a fixed difficulty (overcome only): "
                "the result must exceed the target; a margin of 3+ shifts is a success with style."
            ),
            examples=[
                "/skill",
                "/s climbing",
                "/sk acrobatics +2",
                "/skill athletics +2 vs +5",
            ],
        )
    )

    # /dice, /d — Arbitrary dice rolls
    register_command(
        CommandInfo(
            name="/dice",
            usage="/dice [x]dy[+/-mod]  (alias: /d)",
            description=(
                "Roll arbitrary dice. Supports 'd' or 'w' as separator and optional +/- modifier."
            ),
            examples=["/dice 2d6", "/d d20", "/dice 3w8+1"],
        )
    )

    # /r, /rs, /res, /resource — Resource usage rolls (all aliases)
    register_command(
        CommandInfo(
            name="/res",
            usage="/res <resource_name> [x]dy  (aliases: /r, /rs, /resource)",
            description=(
                "Roll x dice with y sides for resource usage. "
                "Defaults to 1d6 if no dice spec given. "
                "Supports 'd' or 'w' as separator (German). "
                "Rolling a **1** downgrades the resource; rolling the **max** means success with style."
            ),
            examples=[
                "/res wood",
                "/r food d8",
                "/resource supplies 3w6",
                "/rs gold 2d20",
            ],
        )
    )

    # /tables — List all tables
    register_command(
        CommandInfo(
            name="/tables",
            usage="/tables",
            description="List all available roll tables (built-in and custom).",
            examples=["/tables"],
        )
    )

    # /table — Roll on a table
    register_command(
        CommandInfo(
            name="/table",
            usage="/table <name> [times]",
            description="Roll weighted random entries from a named table.",
            examples=["/table weather", "/table random_event 3"],
        )
    )

    # /table show
    register_command(
        CommandInfo(
            name="/table show",
            usage="/table show <name>",
            description="Show all entries and weights of a roll table.",
            examples=["/table show npc_mood"],
        )
    )

    # /table new
    register_command(
        CommandInfo(
            name="/table new",
            usage="/table new <name> :: entry1~w | entry2 | ...",
            description="Create or replace a custom roll table. Weights optional (default 1).",
            examples=["/table new my_loot :: sword~3 | shield~2 | potion"],
        )
    )

    # /table delete
    register_command(
        CommandInfo(
            name="/table delete",
            usage="/table delete <name>",
            description="Delete a custom roll table (built-ins are protected).",
            examples=["/table delete my_loot"],
        )
    )


_register_all()
