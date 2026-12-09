"""Minimal Discord bot entry point.

This module only handles bot setup and command dispatching via :func:`command_dispatch.dispatch`.
All command logic lives in dedicated modules (``skill_roll``, ``resource_roll``,
``roll_tables``, ``help_command``, ``dice_roll``).
"""

import logging
import os

import discord
from discord.ext import commands

from bot.command_dispatch import dispatch
from bot.commands.roll_tables import RollTable, load_custom_tables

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
CUSTOM_TABLES: dict[str, RollTable] = load_custom_tables()


@bot.event
async def on_ready():
    if bot.user:
        print(f"Super Fate Bot started: {bot.user.name}")


@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    reply = dispatch(message.content, CUSTOM_TABLES)
    if reply:
        await message.reply(reply)


def main():
    # Log file location is configurable so containerized deployments can put
    # it on the persistent data volume (see compose.yml).
    log_file = os.getenv("BOT_LOG_FILE", "discord.log")
    log_handler = logging.FileHandler(filename=log_file, encoding="utf-8", mode="w")
    bot.run(DISCORD_BOT_TOKEN, log_handler=log_handler, log_level=logging.DEBUG)


if __name__ == "__main__":
    main()
