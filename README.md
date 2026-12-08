# tf3-mod-tools

Tools, deck lists and reverse-engineering notes for a personal mod of **Yu-Gi-Oh! GX Tag Force 3** (PSP, Europe,
ULES01183), played in PPSSPP.

## Disclaimer

- This is an unofficial, non-commercial fan project. It is not affiliated with, endorsed by or supported by Konami.
- Yu-Gi-Oh!, Tag Force and all related names, characters, card names, card text and story text are the property of
  Konami and the respective rights holders.
- **No game is included.** There is no ISO, no executable, no artwork and no audio in this repository. The tools work
  on a copy of the game that you must own and dump yourself.
- `tools/card_text.json` and `tools/story_lines_e.json` contain text decoded from the game (card effects and English
  story lines). They are here only as reference data for the tools and remain the property of their owners. They will
  be removed on request from a rights holder.
- Everything else (scripts, deck lists, notes) is provided as is, with no warranty. Patching a game can break saves;
  keep backups.

## What the mod does

- Rebuilt, stronger decks for all 661 NPC deck slots, each with one forbidden card.
- Every card obtainable from packs; packs stay on sale once unlocked; pack prices halved.
- Rotating line-ups in the Sunday tournaments.
- Double DP from duels.
- One forbidden card allowed in the player's deck after finishing one story instead of six.
- Custom Forbidden/Limited lists as download-style list files, with an editor.

## Layout

| Path | Contents |
|---|---|
| `tools/build.py` | Builds the modded ISOs from the original (`--test` for the test build) |
| `tools/deck_editor.py` | Local web UI for decks (`Deck Editor.bat`) and the custom banlist (`Banlist Editor.bat`) |
| `tools/` | EHP archives, deck format, card data, pack tables, story script, MIPS disassembler, list-file encoder |
| `decks/`, `decks_original/` | Editable NPC decks and the game's originals, as text |
| `research/binary_notes.md` | What is where in the game's code and data |
| `CHANGELOG.md` | Every change and finding, newest first |
| `changes/` | Per-pass detail (deck refinements, pack additions, tournament line-ups) |

The build expects the original ISO next to this folder and the extracted game files in `extracted/` (not in the repo).
