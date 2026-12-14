"""Message delivery helpers — pure text utilities, no Discord imports.

Keeps transport-level formatting out of both ``main.py`` and the command
modules, so the dispatcher wiring stays minimal.
"""

from __future__ import annotations

# Discord hard limit for a single message (characters).
DISCORD_MESSAGE_LIMIT = 2000


def split_message(text: str, limit: int = DISCORD_MESSAGE_LIMIT) -> list[str]:
    """Split *text* into chunks of at most *limit* characters.

    Splits prefer line boundaries (help output is built one line per entry);
    falls back to a hard split when a single line exceeds *limit*. Text that
    already fits is returned as a single-element list.
    """
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    remaining = text
    while len(remaining) > limit:
        cut = remaining.rfind("\n", 0, limit)
        if cut <= 0:
            cut = limit  # No usable line break — hard split.
        chunks.append(remaining[:cut])
        remaining = remaining[cut:].lstrip("\n")
    if remaining:
        chunks.append(remaining)
    return chunks
