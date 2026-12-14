"""Minimal Discord bot entry point.

This module only handles bot setup and command dispatching. Plain-text messages
(``/skill ...``) are routed via :func:`bot.command_dispatch.dispatch`. All
command logic lives in dedicated modules (``skill_roll``, ``attack_defend``,
``resource_roll``, ``roll_tables``, ``help_command``, ``dice_roll``).
"""

import logging
import os

import discord
from discord.ext import commands

from bot.command_dispatch import dispatch
from bot.domain.table import Table, load_tables

DISCORD_BOT_TOKEN = os.getenv("DISCORD_TOKEN")
if not DISCORD_BOT_TOKEN:
    raise ValueError(
        "Environment variable DISCORD_TOKEN not set! Set it before starting the bot."
    )

BotIntents = discord.Intents.default()
BotIntents.message_content = True
BotIntents.members = True

bot = commands.Bot(command_prefix="!", intents=BotIntents)

# User-created tables, loaded from disk at startup and persisted on changes.
CUSTOM_TABLES: dict[str, Table] = load_tables()


@bot.event
async def on_ready():
    if bot.user:
        print(f"Super Fate Bot started: {bot.user.name}")


@bot.event
async def on_message(message):
    # Skip our own messages. Plain-text "/command ..." messages are routed
    # through the same dispatch path used by the test harness.
    if message.author == bot.user:
        return

    reply = dispatch(message.content, CUSTOM_TABLES)
    if reply:
        if len(reply) > 2000:
            # Discord rejects single messages over 2000 characters — split on
            # line boundaries (the help text is built from one line per entry).
            chunks: list[str] = []
            remaining = reply
            while len(remaining) > 2000:
                cut = remaining.rfind("\n", 0, 2000)
                if cut <= 0:
                    cut = 2000  # No line break available — hard split.
                chunks.append(remaining[:cut])
                remaining = remaining[cut:].lstrip("\n")
            if remaining:
                chunks.append(remaining)
            for chunk in chunks:
                await message.reply(chunk)
        else:
            await message.reply(reply)


def main():
    # Log file location is configurable so containerized deployments can put
    # it on the persistent data volume (see compose.yml).
    log_file = os.getenv("BOT_LOG_FILE", "discord.log")
    log_handler = logging.FileHandler(filename=log_file, encoding="utf-8", mode="w")
    bot.run(DISCORD_BOT_TOKEN, log_handler=log_handler, log_level=logging.DEBUG)


if __name__ == "__main__":
    main()
