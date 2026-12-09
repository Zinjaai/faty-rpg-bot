"""Built-in Fate-flavored roll tables.

Inspired by Fate Core / SRD conventions: aspects describe the situation,
complications make scenes interesting, twists change them.

These tables are immutable reference data; user-created tables live in the
persisted JSON file managed by :mod:`bot.commands.roll_tables`.
"""

from __future__ import annotations

# Each entry is (text, weight). Weights are optional in the user-facing table
# syntax but stored explicitly here; default weight is 1.

WEATHER_ENTRIES: list[tuple[str, int]] = [
    ("Clear skies and mild breeze", 4),
    ("Overcast, a light drizzle begins", 3),
    ("Heavy rain soaks everything", 2),
    ("Thick fog rolls in, visibility drops", 2),
    ("A violent thunderstorm breaks out", 1),
    ("Blistering heat, everyone is sweating", 1),
    ("Freezing snowstorm, travel is brutal", 1),
    ("An unnatural calm before something happens", 1),
]

RANDOM_EVENT_ENTRIES: list[tuple[str, int]] = [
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
]

NPC_MOOD_ENTRIES: list[tuple[str, int]] = [
    ("Cheerful and generous", 3),
    ("Suspicious of strangers", 3),
    ("Grieving over a recent loss", 2),
    ("Desperate for money or resources", 2),
    ("In love and distracted", 2),
    ("Angry at someone in the party", 1),
    ("Hiding a terrible secret", 1),
    ("Terrified of something approaching", 1),
]

NPC_MOTIVATION_ENTRIES: list[tuple[str, int]] = [
    ("Protect their family at all costs", 3),
    ("Restore their fallen reputation", 2),
    ("Seek revenge on a specific person", 2),
    ("Find a lost artifact or loved one", 2),
    ("Gain power before someone else does", 2),
    ("Atone for a past mistake", 1),
    ("Escape from their obligations", 1),
    ("Prove themselves worthy of someone", 1),
]

NPC_QUIRK_ENTRIES: list[tuple[str, int]] = [
    ("Never breaks eye contact", 2),
    ("Hums an eerie tune when nervous", 2),
    ("Collects something unusual", 2),
    ("Speaks in riddles or proverbs", 1),
    ("Has a scar with a strange story", 1),
    ("Always arrives exactly on time", 1),
    ("Cannot tell a single lie", 1),
    ("Carries a memento of someone lost", 1),
]

SCENE_COMPLICATION_ENTRIES: list[tuple[str, int]] = [
    ("The ground gives way underfoot", 2),
    ("A crowd blocks the way and slows everyone down", 2),
    ("Something important is stolen or lost mid-scene", 2),
    ("An unexpected witness sees too much", 2),
    ("Equipment fails at the worst moment", 1),
    ("The exit is blocked, forcing another route", 1),
    ("A deadline appears: something happens in X minutes", 1),
    ("An ally betrays or misunderstands the party", 1),
]

STORY_TWIST_ENTRIES: list[tuple[str, int]] = [
    ("The villain was right all along", 2),
    ("An ally is secretly working for the enemy", 2),
    ("The party's greatest victory created a new problem", 1),
    ("A trusted mentor reveals a hidden agenda", 1),
    ("The MacGuffin was a decoy from the start", 1),
    ("A dead NPC returns with new powers", 1),
    ("The party is framed for a crime they didn't commit", 1),
]


def get_builtin_tables() -> dict[str, dict]:
    """Return the built-in tables as plain dicts keyed by table name.

    Returns:
        dict mapping table name -> ``{"name", "description", "entries"}``
        where ``entries`` is a list of ``(text, weight)`` tuples.
    """
    return {
        "weather": {
            "name": "weather",
            "description": "Current weather at the scene (roll once per scene or location change)",
            "entries": WEATHER_ENTRIES,
        },
        "random_event": {
            "name": "random_event",
            "description": "Something unexpected happens while the scene plays out",
            "entries": RANDOM_EVENT_ENTRIES,
        },
        "npc_mood": {
            "name": "npc_mood",
            "description": "How an NPC is feeling right now (an aspect-like mood)",
            "entries": NPC_MOOD_ENTRIES,
        },
        "npc_motivation": {
            "name": "npc_motivation",
            "description": "What an NPC truly wants (use as their motivation aspect)",
            "entries": NPC_MOTIVATION_ENTRIES,
        },
        "npc_quirk": {
            "name": "npc_quirk",
            "description": "A memorable quirk or detail that makes an NPC stand out",
            "entries": NPC_QUIRK_ENTRIES,
        },
        "scene_complication": {
            "name": "scene_complication",
            "description": "A complication that makes the current scene harder (Fate-style)",
            "entries": SCENE_COMPLICATION_ENTRIES,
        },
        "story_twist": {
            "name": "story_twist",
            "description": "A twist to shake up the story between arcs",
            "entries": STORY_TWIST_ENTRIES,
        },
    }
