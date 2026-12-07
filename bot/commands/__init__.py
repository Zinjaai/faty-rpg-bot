"""Command modules for the Fate RPG bot.

Each module owns one command family (parsing, rolling logic, formatting) and
exposes a ``handle_<name>_command(msg) -> str | None`` entry point. Commands
are registered in :mod:`bot.commands.help_command` so they appear in ``/help``.
"""
