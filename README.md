Discord bot für Fate
--------------------

Du möchtest den Bot einem Discord Server hinzufügen? Zum Beispiel für Tests?
* https://discord.com/oauth2/authorize?client_id=1535572945194319982

### Commands

| Command | Description |
|---|---|
| `/help` | Show all available commands (or `/help <command>` for details) |
| `/skill`, `/sk`, `/s` `[name] [+mod]` | Roll 4dF Fate dice for a skill check (legacy: `/roll`) |
| `/dice`, `/d` `[x]dy[+/-mod]` | Arbitrary dice roll (supports 'd' or 'w', optional modifier) |
| `/r`, `/rs`, `/res`, `/resource` `<name> [x]dy` | Resource usage roll (all aliases) — rolling a **1** downgrades, max = success with style |
| `/tables` | List all available roll tables |
| `/table <name> [times]` | Roll weighted random entries from a table |
| `/table show <name>` | Show entries and weights of a table |
| `/table new <name> :: e1~w \| e2 \| ...` | Create a custom table |
| `/table delete <name>` | Delete a custom table |

### Roll Tables (Wetter, Ereignisse, NPC-Aspekte, ...)

* `/tables` — alle verfügbaren Tabellen auflisten
* `/table <name>` — gewichtet auf einer Tabelle würfeln (z. B. `/table weather`)
* `/table <name> 5` — 5-mals würfeln
* `/table show <name>` — Einträge und Wahrscheinlichkeiten anzeigen
* `/table new <name> :: Eintrag1~4 | Eintrag2 | Eintrag3~2` — eigene Tabelle erstellen (Gewicht optional, Standard 1)
* `/table delete <name>` — eigene Tabelle löschen (Built-in-Tabellen sind geschützt)

Eigene Tabellen werden in `roll_tables.json` gespeichert und überleben Neustarts.

In Docker-Deployments wird die Datei über ein generisches Named Volume unter `/data`
persistiert (siehe `compose.yml`). Pfade sind per Umgebungsvariablen konfigurierbar:
`ROLL_TABLES_FILE` (Standard: `roll_tables.json` im Projektroot) und `BOT_LOG_FILE`
(Standard: `discord.log`; in Docker: `/data/discord.log`).

Vorhandene Built-in-Tabellen: `weather`, `random_event`, `npc_mood`, `npc_motivation`,
`npc_quirk`, `scene_complication`, `story_twist`.

### Resource Rolls (`/r`, `/rs`, `/res`, `/resource`)

All four prefixes are aliases for the same command.

* `/res wood` → 1d6 (Standard)
* `/r food d8` → 1d8
* `/resource supplies 3w6` → 3 Würfel mit 6 Seiten (deutsches 'w')
* Rolling a **1** = Resource downgrade
* Rolling the **max** = Success with style (still a downgrade, but narratively brilliant)

### For AI Agents / Contributors

See [.AGENTS.md](.AGENTS.md) for guidelines on adding new commands and maintaining the help system.
