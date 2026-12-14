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

    name: str  # e.g. "/resource"
    usage: str  # e.g. "/resource <resource_name> [x]dy"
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
    """Return detailed help for a single command, or None if unknown.

    Accepts the registered name with or without the leading slash, so both
    ``/help skill`` and ``/help /skill`` resolve to the same entry.
    """
    key = name.lower().lstrip("/")
    cmd = _REGISTRY.get(f"/{key}")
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

    # /skill and short alias /s — plain Fate skill rolls (no opposition)
    register_command(
        CommandInfo(
            name="/skill",
            usage="/skill [name] [+modifier]  (short alias: /s)",
            description=(
                "Roll 4dF (Fate dice) for a plain skill check. "
                "For contested rolls against a difficulty, use /overcome or /create-advantage instead."
            ),
            examples=[
                "/skill",
                "/s climbing",
                "/skill athletics +2",
            ],
        )
    )

    # /attack, /defend — Fate Core attack/defend conflict rolls
    register_command(
        CommandInfo(
            name="/attack",
            usage="/attack <attribute> [+modifier] [vs ±N|vs N]  (aliases: /atk, /att, /at)",
            description=(
                "Roll 4dF for an attack action against an attribute. "
                "Add 'vs ±N' (or 'vs N') to roll against a static opposition value: "
                "beating it by 1-2 shifts inflicts a hit of that many shifts, "
                "3+ shifts is a success with style (optionally trade one shift for a boost), "
                "a tie gains a boost, and a failure inflicts no harm."
            ),
            examples=[
                "/attack fight +3",
                "/at fight +2 vs -1",
                "/atk shooting +1 vs +4",
            ],
        )
    )

    register_command(
        CommandInfo(
            name="/defend",
            usage="/defend <attribute> [+modifier] [vs ±N|vs N]  (short alias: /def)",
            description=(
                "Roll 4dF for a defend action against an attribute. "
                "Add 'vs ±N' (or 'vs N') to roll against a static attack value: "
                "beating it avoids the attack, 3+ shifts is a success with style "
                "(avoid it *and* gain a boost), a tie grants the attacker a boost, "
                "and a failure means you suffer a hit of that many shifts."
            ),
            examples=[
                "/defend fight +3",
                "/def athletics +2 vs +5",
                "/defend will +1 vs -2",
            ],
        )
    )

    # /overcome — Fate Core overcome action rolls
    register_command(
        CommandInfo(
            name="/overcome",
            usage="/overcome <skill> [+modifier] [vs ±N|vs N]  (aliases: /oc, /o)",
            description=(
                "Roll 4dF for an overcome action. "
                "Add 'vs ±N' (or 'vs N') to roll against a static opposition value: "
                "beating it attains your goal without cost, 3+ shifts is a success with style "
                "(goal + boost), a tie attains the goal at minor cost, "
                "and a failure means you don't attain it or succeed at a serious cost."
            ),
            examples=[
                "/overcome athletics +3",
                "/oc will +2 vs +5",
                "/o crafts vs -1",
            ],
        )
    )

    # /create-advantage — Fate Core create an advantage action rolls
    register_command(
        CommandInfo(
            name="/create-advantage",
            usage="/create-advantage [new|existing] <skill> [+modifier] [vs ±N|vs N]  (aliases: /ca, /adv)",
            description=(
                "Roll 4dF for a create-an-advantage action. "
                "Optionally specify 'new' (default) or 'existing' before the skill name. "
                "Add 'vs ±N' (or 'vs N') to roll against a static opposition value: "
                "for new aspects — success creates it with 1 free invoke, style gives 2, "
                "tie gives a boost instead, failure may give the free invoke away; "
                "for existing aspects — success/tie places a free invoke, style places 2, "
                "failure gives one to someone else."
            ),
            examples=[
                "/ca athletics +3",
                "/adv existing will +2 vs +5",
                "/create-advantage n investigation vs -1",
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

    # /resource and short alias /r — Resource usage rolls
    register_command(
        CommandInfo(
            name="/resource",
            usage="/resource <resource_name> [x]dy  (short alias: /r)",
            description=(
                "Roll x dice with y sides for resource usage. "
                "Defaults to 1d6 if no dice spec given. "
                "Supports 'd' or 'w' as separator (German). "
                "Rolling a **1** downgrades the resource; rolling the **max** is a greater success (with style) but may downgrade."
            ),
            examples=[
                "/resource wood",
                "/r food d8",
                "/resource supplies 3w6",
            ],
        )
    )

    # /t, /table — Roll tables family
    register_command(
        CommandInfo(
            name="/table list",
            usage="/table list  (aliases: /t)",
            description="List all available roll tables (built-in and custom).",
            examples=["/table list", "/t list"],
        )
    )

    register_command(
        CommandInfo(
            name="/table",
            usage="/table <name> [times]  (short alias: /t)",
            description="Roll weighted random entries from a named table.",
            examples=["/table weather", "/t random_event 3"],
        )
    )

    # /table show
    register_command(
        CommandInfo(
            name="/table show",
            usage="/table show <name>  (short alias: /t)",
            description="Show all entries and weights of a roll table.",
            examples=["/table show npc_mood", "/t show weather"],
        )
    )

    # /table new
    register_command(
        CommandInfo(
            name="/table new",
            usage="/table new <name> :: entry1~w | entry2 | ...  (short alias: /t)",
            description="Create or replace a custom roll table. Weights optional (default 1).",
            examples=["/t new my_loot :: sword~3 | shield~2 | potion"],
        )
    )

    # /table add
    register_command(
        CommandInfo(
            name="/table add",
            usage="/table add <parent[/sub...]> <name[~w]> :: entry1 | entry2~w  (short alias: /t)",
            description="Add a subtable to a custom table; it is picked like an entry (weight optional).",
            examples=["/t add my_loot gems~2 :: ruby | opal~3"],
        )
    )

    # /table delete
    register_command(
        CommandInfo(
            name="/table delete",
            usage="/table delete <name[/sub...]>  (short alias: /t)",
            description="Delete a custom roll table or subtable (built-ins are protected).",
            examples=["/t delete my_loot", "/t delete my_loot/gems"],
        )
    )


_register_all()
