# Tag Force 3 mod – changelog

All changes to the mod (tools, decks, game files) are recorded here, newest first.
Original ISO is never modified; output is `TF3_mod.iso`.

## 2026-12-08

### Cyber-Stein removed from NPC decks
- Owner: "cyberstein is tough lets not use it". Rule dropped from `tools/add_forbidden.py`; the four decks that had it got another forbidden card instead: 012 Syrus Truesdale 02 -> Raigeki, 029 Zane Truesdale 01 -> Change of Heart, 156 The Gambler 03 -> Pot of Greed, 168 Paradox Brothers  Para 02 -> Harpie's Feather Duster. Both ISOs rebuilt.

### One forbidden card in every NPC deck
- New `tools/add_forbidden.py` (dry run by default, `--apply` writes): gives each NPC deck 012-660 exactly one forbidden card chosen
  to suit the deck, replacing one generic flex card (mostly a spare Dimensional Prison / Bottomless Trap Hole / Sakuretsu Armor).
  Decks 000-011 (owner's) are not touched; decks that already hold a forbidden card are skipped. The banlist only binds the player.
- Choice rules: stall/burn/alt-win decks get draw (Pot of Greed, Graceful Charity) or Ring of Destruction; LIGHT+DARK decks get
  Black Luster Soldier - Envoy of the Beginning / Chaos Sorcerer; Spellcaster decks Breaker; DARK/Fiend decks may get Witch of the
  Black Forest; graveyard decks lean to Graceful Charity / Painful Choice; tribute-heavy decks to Snatch Steal / Change of Heart /
  Call of the Haunted; Machine decks with a 4000+ ATK Fusion get Cyber-Stein; no traps in Jinzo/Royal Decree decks; no graveyard
  cards in Macro Cosmos decks. A character's decks avoid repeating the same card.
- 649 decks changed: 99 Graceful Charity, 99 Pot of Greed, 84 Snatch Steal, 79 Change of Heart, 63 Call of the Haunted, 63 Raigeki,
  46 Harpie's Feather Duster, 38 Ring of Destruction, 20 Witch of the Black Forest, 14 Chaos Sorcerer, 14 BLS Envoy, 8 Breaker,
  7 Painful Choice, 4 Cyber-Stein, 4 Chaos Emperor Dragon, 3 Magician of Faith, 2 Confiscation, 1 Forceful Sentry, 1 Delinquent Duo.
  Per-deck list: `changes/2026-12-08_forbidden_pass.md`.
- Both ISOs rebuilt (deck archive still fits its slot). Not yet play-tested.

- 00:24 rebuilt `TF3_mod_stable.iso` from deck editor: 660 deck(s) changed; archive uses 161904/162032 bytes

### Deck edits (deck editor)
- 00:23 deck 003 Jaden Yuki 03 (40/3/0) — main: -1 Wrath of Neos, +1 Delinquent Duo
- 00:23 deck 002 Jaden Yuki 02 (40/3/0) — main: -1 Neo-Spacian Grand Mole, +1 Snatch Steal
- 00:22 deck 001 Jaden Yuki 01 (40/15/0) — main: -1 Miracle Fusion, +1 Raigeki

## 2026-12-07

- 16:40 rebuilt `TF3_mod.iso` from deck editor: 660 deck(s) changed; archive uses 161904/162032 bytes

- 16:24 rebuilt `TF3_mod.iso` from deck editor: 660 deck(s) changed; archive uses 161888/162032 bytes

- 14:19 rebuilt `TF3_mod.iso` from deck editor: 626 deck(s) changed; archive uses 159024/162032 bytes

- 14:16 rebuilt `TF3_mod.iso` from deck editor: 626 deck(s) changed; archive uses 159024/162032 bytes

### Tournament rotation promoted to stable; test ISO gets 8 line-ups per tournament
- Owner played version 3 in the test ISO: "yes it worked", and asked for both next steps.
- **Stable ISO** now includes the rotation (`ENABLE_TOURNAMENT = True`): Slifer / Ra / Obelisk cycle through 3
  line-ups, the Championship through 4. List: `changes/2026-12-07_tournament_lineups.md`. The story script in the
  stable ISO is therefore now the rebuilt one (441,952 bytes, relocated to sector 875488).
- **Test ISO** (`TEST_FEATURES = {'tournament_extra'}`): every tournament has 8 line-ups. The 5 extra dorm line-ups
  (4 for the Championship) are generated from a fixed seed - 6 home-dorm students + 6 guests from any dorm for the
  dorm tournaments, 3 story pairs + 3 side-character/professor pairs for the Championship, no two line-ups sharing
  more than one pair - and are placed **first** in the rotation so they come up on the next visits.
  List: `changes/2026-12-07_tournament_lineups_test.md`.
- What the extras test: their duel events live in 301.4.40-99 and 301.5.40-99 (talk ids 4xx / 5xx), an area the
  original game never uses for talk references; the proven line-ups stay in 301.3.43-99. Extra rotation flags
  172, 173, 176-192. `story_scr_b.ehp` in the test ISO: 486,480 bytes, 224 events added.
- `tools/tournament.py`: `build(test=False|True)`; `python tools/tournament.py [--test]` prints the line-ups.
- Both ISOs boot. The extras have not been played. Shared-save note: the test ISO sets flags the stable ISO never
  reads, which is harmless.

### Tournament rotation, version 3 (first tested in the test ISO; confirmed working by the owner)
- **Why versions 1 and 2 crashed.** Not the file size. An event that contains `c3ee` (load map) is executed twice: a
  "map setup" pass in which only opcodes 0xC3EE-0xC3FC run (it stops at the first other opcode), then the event is
  queued again and run normally with the setup flag already set. Both old versions put flag changes and a `c3da`
  jump inside the tournament event (301.3.2...). In version 1 the first pass set the rotation flag and built the
  original line-up; the second pass then saw the flag, jumped to the next line-up's event, whose placement commands
  were skipped because setup was already done, and its `c3c3` (remove character) commands hit characters that were
  never placed -> memory fault. Version 2 failed the same way through its dispatcher chain (black screen).
  The enlarged, relocated script itself loaded and ran fine in both (the menu was reached), so growth is not a problem.
- **Version 3** (`tools/tournament.py`, rewritten; `tournament_v2_wip.py` deleted, history is in git):
  tournament events 301.3.2-7 and the win handler 301.3.41 are left byte-identical. Only the tournament **menu**
  (301.3.1, no map load, runs once) is edited: before each tournament's original jump there is a chain
  `if flag[k]: clear flag[k]; set flag[k+1]; jump to line-up k` and finally `set flag[1]` + the original jump.
  `c3da` ends the event immediately, so exactly one branch runs. Each new line-up is a stand-alone event with the
  original's structure (header, `c3ee`, placements, partner exclusions), six duel events and its own win-handler event.
- Line-ups this round (names from `tools/char_ids.json`; list in `changes/2026-12-07_tournament_lineups.md`):
  Slifer, Ra and Obelisk get 2 new line-ups each (3 in rotation) mixing in students from the other dorms; the
  Championship gets 3 new ones (4 in rotation) with story and side characters. Kept small on purpose so every duel
  event fits in 301.3.43-99, the only event range whose talk references are proven; more can be added once this works.
- Flags: rotation (one-hot) 55, 56 / 57, 58 / 59, 61 / 62, 174, 175; shared 'beaten' flags 136-141, cleared in the menu.
  72 events added; `story_scr_b.ehp` 441,952 bytes, relocated to sector 875488 in the test ISO only.
- Correction to an earlier note: character ids 47-53 (Wade, Georg, Hose, Dean, Lioside, Gillian, KENYoU) are the
  **professors** - their script lines say so - not students. The original Championship pairs Bonaparte with Wade
  and Dean with Georg.
- Enabled through `TEST_FEATURES = {'tournament'}`: in `TF3_mod_test.iso` only. Stable ISO unchanged (original
  script). Test ISO boots; a tournament has not been entered yet.

### Half-price packs promoted to the stable ISO
- Owner: "keep half price and move it to stable". The halving is now unconditional in `build.py` (no longer a test
  feature); `TEST_FEATURES` is empty again, so the stable and test ISOs currently have identical game content.
- Both ISOs rebuilt; prices verified halved and identical in all three copies of the pack table
  (25 / 50 / 62 / 75 / 100 / 125 / 150 / 286 DP). Not checked in the in-game shop by me.

### `maxdeck` removed from the test ISO (owner changed their mind)
- Owner: "do not make them go with only one deck please revert all of those changes". `maxdeck` is out of
  `TEST_FEATURES`; the test ISO was rebuilt and both deck functions (rel_story 0x3178, BOOT 0x58C80) were verified
  byte-identical to the original game. Duelists use the game's normal deck levels again in both ISOs.
- The patch code stays in `build.py`, switched off. `halfprice` is still in the test ISO.

### Test ISO: duelist deck level forced to maximum (`maxdeck`, new implementation)
- Owner clarified: the value shown as "Lv. x" on duelists, which follows the player's Duelist Level.
- Found it: each field character has a runtime record (140 records x 92 bytes in `rel_story.prx`, looked up by
  0x2B94); **+36 is the deck level** (0-based), set by the big field-setup function 0x3940 from the player's progress.
  `rel_story.prx` 0x3178 `deckLevel(char)` returns it (or a script override at +66 when an event forces one), and
  every duel start passes it to BOOT's `recipe(char, level)`.
- `maxdeck` now patches 0x3178 (11 instructions) to return `deckCount(char) - 1`, i.e. every duelist is always at
  their own top level (Jaden/Syrus/Bastion 10 decks, most named characters 4-5, students 3). The two `jal` slots in
  the function are kept as `jal` because the module loader relocates those words. The earlier BOOT-side patch of
  `recipe()` was removed.
- Consequences to check in play: scripted story duels that force a particular deck level now also use the top
  deck; the "Lv. x" label may still show the game's own number if it is drawn from the record rather than through
  this function.
- New tool `tools/prxlink.py`: resolves a module's import stubs to the BOOT.BIN functions they call (via the PSP
  export/import tables), which is how the callers of the deck functions were traced.
- Test ISO boots; not checked in play. Stable ISO unchanged.

### `maxdeck` switched off again in the test ISO
- Owner: "no i was talking about deck level" - the top-deck patch was not what they meant. `maxdeck` is removed from
  `TEST_FEATURES` (code kept in `build.py`); the test ISO now differs from stable only by half-price packs.
- A search of the whole ISO found no text containing "Deck Level" / "Deck Lv" in the English data, so the in-game
  "deck level" is not yet located; waiting for the owner to say where it is shown.

### Test ISO only: everyone uses their top deck; pack prices halved
- Owner asked for every character's deck level set to the maximum and all pack DP costs halved. Both are new and
  unplayed, so they are `TEST_FEATURES` (`maxdeck`, `halfprice`) and only in `TF3_mod_test.iso`; the stable ISO is
  unchanged. Move them out of `TEST_FEATURES` in `build.py` to promote them once confirmed.
- `halfprice`: the `u16` price of all 48 packs is halved (rounded down) in all three copies of the pack table
  (50 -> 25, 100 -> 50, 125 -> 62, 150 -> 75, 200 -> 100, 250 -> 125, 300 -> 150, 573 -> 286).
- `maxdeck`: found the character deck table in `BOOT.BIN` at file 0x111F7C - 126 entries of
  `u32 character id, first recipe, deck count, 0`, sorted by id - and its two accessors: 0x58C3C (deck count) and
  0x58C80 `recipe(char, index)` = first + index, or -1 when the index is out of range. 0x58C80 is patched (8
  instructions at 0x58CCC) to return first + count - 1 for every valid index, so whichever deck the game asks for,
  it gets that character's last deck. The out-of-range -1 is kept in case callers probe for it.
  This also covers the story-partner deck choice (0x58D2C, a 67-entry character/stage table) since it goes through
  the same function. Assumption: "deck level" means a character's deck number (Jaden 01-10, most characters 01-04,
  students 01-03) and the last one is the top level.
- Side result: the deck table gives the **character id -> name mapping** that was missing for the tournament work
  (2 Jaden, 3 Syrus, 4 Chazz, 5 Zane, 6 Blair, 7 Alexis, 8 Bastion, 9 Hassleberry, 10 Aster, 11 Jesse, ... 19 Crowler,
  ... 46 Mimicry, 47 Wade ... 126 Sironos). Saved as `tools/char_ids.json`. Note that ids 47-53, which the earlier
  tournament notes took for professors, are students (Wade, Georg, Hose, Dean, Lioside, Gillian, KENYoU).
- Test ISO boots in PPSSPP; neither change has been checked in play.

### Two ISOs: stable (black-and-white icon) and test (purple/amber icon)
- Owner asked for two ISOs that are easy to tell apart by their picture.
- `python tools/build.py` -> `TF3_mod_stable.iso` (the former `TF3_mod.iso`, renamed): only changes confirmed working
  in play. `python tools/build.py --test` -> `TF3_mod_test.iso`: the stable changes plus whatever experiments are
  listed in `TEST_FEATURES` in `build.py` (currently none - the tournament script edits stay off until the crash is
  understood, so today both ISOs have identical game content).
- Game icon `ICON0.PNG` and background `PIC1.PNG` are recoloured inside each ISO by the new `tools/isoicon.py`
  (pure-Python PNG codec): greyscale for stable, a deep-purple-to-amber duotone for test. The new files are smaller
  than the originals and written in place (`isopatch.replace_in_place`, directory record size updated).
- Both ISOs keep game ID ULES01183, so PPSSPP shares save data and save states between them.
- The deck editor's "Build ISO" button builds the stable ISO. Both ISOs boot in PPSSPP.

### All tournament / story-script edits removed (ISO rebuilt)
- Owner reported that the first rotation version crashed in play as well, and asked to go back to the state before
  any event editing.
- `build.py`: new switch `ENABLE_TOURNAMENT = False`. With it off the build no longer touches the story script and
  `isopatch.restore()` puts the file's original directory record and the original volume size back and cuts the image
  to its original length (the original script data was never overwritten).
- Verified against the original ISO: same size (1,792,999,424 bytes), `story_scr_b.ehp` record and contents
  identical to the original; the only differing sectors are the executable (EBOOT.BIN / BOOT.BIN) and
  `rel_shop.prx` / `rel_story.prx` (deck, pack and shop edits). Decks edited since the backup are kept.
- Rather than copying the backup ISO, the current state was rebuilt without the tournament step, so nothing else
  was rolled back. `tools/tournament.py` (v1) and `tools/tournament_v2_wip.py` stay in the repo, unused.
- Save games that visited a modded tournament keep a few unused script flags set (9-20, 136-171); the original
  scripts never read them.
- Owner's report on the first version's crash: "this time memory issue" (the 8-line-up version showed a black
  screen instead). A memory fault points at the enlarged script not fitting where the game loads it (the file grew
  from 420,912 to 434,224 / 485,840 bytes), rather than at the rotation logic.
- Open question for a later attempt: both versions failed in play, so the cause is probably common to both - the
  relocated/enlarged script file, the added events, or the jump out of 301.3.2 - not the 8-line-up logic.

### Reverted to the first tournament rotation; project put under git
- Owner tested the 8-line-up build: **Slifer Red gave a black screen**. At the owner's request the ISO was rebuilt with
  the first rotation version (3 line-ups for Slifer / Ra / Obelisk, Championship original), which they had confirmed
  working. Rebuilt image is byte-size identical to that build (story script 434,224 bytes, ISO 1,793,435,648 bytes).
- `tools/tournament.py` is version 1 again; the 8-line-up attempt is kept as `tools/tournament_v2_wip.py`
  (not used by the build). The entry below describes that attempt and is NOT in the current ISO.
- What was learned while debugging (for the next attempt):
  - `c3da` (jump) stores one pending target and **ends the current event immediately**; the jump happens when the
    event ends. Handler 0xE9D4, dispatcher case 0xC288 exits the run loop.
  - An event containing `c3ee` runs twice: first in "map setup" mode, where only opcodes 0xC3EE-0xC3FC are executed
    and the pass stops at the first other opcode, then the same event is queued again and run normally. So anything
    placed before `c3ee` executes twice, and it must be safe to repeat.
  - Event lookup (0xA67C) is a linear scan on (group, sub, n), so events in any sub are found.
  - Opcode handlers: jump table at rel_story.prx vaddr 0x19240, index = opcode - 0xC351 (`tools/script_handlers.json`).
  - Cause of the black screen not yet identified; untested suspects are the chained jumps through dispatcher events
    and events placed in sub 6.
- Git repository initialised in `D:\PSP\TF3_mod` (tools, decks, changes, research, changelog). The ISO, extracted
  game files, card art, build output and deck backups are ignored.

### Sunday tournaments: 8 line-ups each, mixed dorms, side characters in the Championship (attempt; reverted, not in the current ISO)
- Owner confirmed the first rotation worked in play and asked for more: other dorms' students in each dorm
  tournament, fewer repeats, side characters in the Championship.
- `tools/tournament.py` rewritten. All four tournaments now cycle through **8 line-ups** (1 = original, 2-8 new),
  advancing each time the tournament is entered. **Line-ups: `changes/2026-12-07_tournament_lineups.md`.**
  - Dorm tournaments: every new line-up is 6 students of the home dorm + 6 guests from the other dorms / other
    students (ids 54-60, 116-120), paired at random, so cross-dorm pairs occur.
  - Championship: every new line-up is 3 pairs of story characters (ids 2-18, 20) + 3 pairs of side characters and
    professors (21-53, only ids the game's own scripts already use as duel opponents). Line-up 1 keeps the original
    partner-dependent choice between events 301.3.5 / .6 / .7.
  - Line-ups come from a fixed random seed (same result every build); no two line-ups of a tournament share more than
    one pair.
- Implementation: 3-bit counter per tournament in script flags 9-20, dispatched by a tree of small events
  (`c367 bit,1 -> c3da`); 301.3.2/3/4 are now only dispatchers and the menu's Championship branch jumps to its
  dispatcher. Each new line-up has six duel events and its own win-handler event; the six 'beaten' flags 136-141 are
  shared by all new line-ups (cleared in the tournament menu). 253 events added: duel events in 301.3.43-99,
  301.4.40-99, 301.5.40-99 (talk ids = sub*100+n, a mapping the original uses for subs 2 and 3); line-up, handler
  and dispatcher events in 301.6.10-94. Flags 142-171 from the previous scheme are no longer used.
- `story_scr_b.ehp` is now 485,840 bytes (relocated to sector 875488 as before); ISO 875,726 sectors.
- Verified: all jump / talk / duel-result references resolve, every event is well-formed, file readable through the
  ISO directory, boots in PPSSPP. Not tested in play. New assumptions to check: talk references into subs 4 and 5,
  per-line-up win handlers, story/side characters as tournament opponents, the Championship dispatcher.
- Note: a save that used the previous rotation keeps flags 9-14 set, so each counter simply starts mid-cycle.

### Sunday tournaments: rotating line-ups (first version; superseded by the entry above; confirmed working in play by the owner)
- Full backup taken first: `D:\PSP\TF3_mod_backup_2026-12-07_before_tournament\` (ISO, decks, tools, changes, changelog).
- Finding: the story script language has 25 conditional opcodes (0xC35E–0xC37E, each closed by opcode +0x21) but
  none tests a random number or the calendar. It does have persistent script flags (`c3aa flag,1|2` set/clear,
  `c367 flag,1|2` test; valid ids 1–64 and 129–192) and an immediate jump (`c3da group,sub,n`), which is enough for a
  counter. Script flags are a separate namespace from the flags the game code sets.
- Change (`tools/tournament.py`, run by `build.py`): Slifer Red, Ra Yellow and Obelisk Blue each cycle
  A → B → C → A every time the tournament is entered. A is the original line-up.
  - Slifer B 63+77, 67+71, 69+70, 61+62, 64+65, 66+68; C 72+73, 74+75, 76+78, 63+70, 67+69, 71+77
  - Ra B 79+80, 81+82, 83+85, 84+86, 87+88, 89+90; C 79+85, 80+86, 81+87, 82+88, 83+89, 84+90
  - Obelisk B 93+96, 97+98, 99+100, 101+102, 103+107, 108+109; C 112+91, 92+94, 95+104, 105+106, 110+113, 111+114
  (numbers are field character ids; B/C bring in the students who never appeared: 63, 67, 69, 70, 71, 77 and
  93, 96–103, 107–109, 112). The Championship is unchanged.
- Implementation: 42 new script events (6 line-up events 301.3.43–48, 36 duel events 301.3.49–84), rotation flags
  9–14, new 'beaten' flags 136–171 (cleared in the tournament menu with the original ones), 36 new blocks in the win
  handler 301.3.41, and a 10-record dispatcher at the top of 301.3.2/3/4. Positions, facing, partner-exclusion
  logic and duel settings are copied from the original line-up.
- `script/story_scr_b.ehp` grows from 420,912 to 434,224 bytes, so it is written just past the end of the original
  image (sector 875488) and its ISO directory record and the volume size are updated (`tools/isopatch.py`).
  The game looks the file up by name. ISO is now 1,793,435,648 bytes.
- Verified: archive repacks byte-identically when unmodified; new file readable through the ISO directory; boots in
  PPSSPP. Untested: entering a tournament (needs a Sunday in a save). Risks to check: unused student ids as duel
  opponents, the jump opcode behaving as assumed, and the relocated file loading in-game.

### Sunday tournaments reverse-engineered (research only, no game changes)
- Tournaments are scripted in `script/story_scr_b.ehp` (`EveB.bin`: 10-byte records `u16 op, a, b, c, d`;
  `EveBI.bin`: first record of each of 7,468 events; text lines in `story_scr_e.ehp` `EveLe.bin`/`EveIe.bin`).
  Viewer: `tools/evt.py`; decoded English lines: `tools/story_lines_e.json`.
- Event 301.3.1 = tournament menu; 301.3.2 Slifer Red, 301.3.3 Ra Yellow, 301.3.4 Obelisk Blue, 301.3.5 / .6 / .7
  Championship (three variants chosen by who the player's partner is). Each places host character 19 and six fixed
  pairs in the arena: `c3f8 char,x,y` (position), `c3fb`/`c3f6 char,301,N` (talk event), then
  `c375 A,1 / c3c3 B` blocks that remove a pair's member when the other is the player's partner.
- Each pair's duel is its own 12-record event 301.3.9 … 301.3.40: `c3c8 charA`, `c3c9 charB`, then the tag duel.
- Fixed rosters (field character ids): Slifer 61+78, 76+62, 75+64, 65+74, 73+66, 72+68; Ra 79+90, 80+89, 81+88,
  82+87, 83+84, 85+86; Obelisk 94+95, 92+104, 91+105, 110+111, 113+115, 106+114; Championship 2+17, 16+7, 11+4,
  3+6, 14+47, 50+48 (variants swap in 10+9, 11+30, 15+8, 16+6 / 11+17, 16+20, 2+15, 6+30).
  Ids 61–78 / 79–90 / 91–115 are the Slifer / Ra / Obelisk students; several are never used in a tournament.
- Not yet known: the table mapping field character ids to names, and whether the script language has a
  random or date-based branch (needed for rosters that change week to week).

### Deck editor: card effect text
- The hover preview now shows each card's effect text (decoded from the game: `tools/card_text.json`, with card
  references expanded to names), next to the artwork, type line, level, ATK/DEF and limit status.
- New checkbox "also search effect text" under the card search box: the search then matches effect text as well as
  card names (e.g. "draw 2 cards").
- Server sends the texts with `/api/init`. No game files changed.

### Packs: every card obtainable from normal packs + unlocked packs stay on sale (ISO rebuilt)
- Owner's decisions: do not touch unlock conditions; put the missing cards into themed normal packs; and make a
  pack that has been unlocked never become unavailable again.
- **Pack contents** (`tools/pack_plan.py` -> `tools/pack_plan.json`, applied by `tools/packmod.py` during
  `build.py`): 323 cards were added to normal packs — the 24 that were in no pack (as Ultra Rares) and the 299 that
  existed only in special packs 33/34/44/45/46/47 (at the rarity they had there). Destination chosen per card by
  theme: cards named in / naming the pack's cards, then monster type and attribute, or spell/trap share.
  Nothing was removed from any pack; special packs are unchanged. **Full list per pack:**
  `changes/2026-12-07_pack_additions.md`. All 3,501 real cards are now in at least one normal pack.
- How it fits without resizing files: Checkered Flag 1's four lists are subsets of Checkered Flag 2's, so pack 47's
  lists were reordered (Flag 1 cards first) and pack 34 now points into them; the 4.5 KB this frees holds the 69
  grown lists (1,584 bytes still free). Same edit applied to all three copies of the pack data (`BOOT.BIN`/`EBOOT.BIN`,
  `gmodule/rel_shop.prx`, `gmodule/rel_story.prx`); verified identical inside the built ISO.
- **Always on sale**: the shop (`rel_shop.prx` 0xB15C) re-evaluates every pack each visit and marks an already
  unlocked pack as state 1 (not on sale) when its rotating condition is not met — e.g. packs 9–14 are each sold on
  one weekday only. Patch at `rel_shop.prx` 0xA59C (6 instructions): when the shop loads, any pack whose saved state
  is non-zero is treated as state 2 (on sale). Packs never unlocked (state 0) stay hidden, so progression is intact.
- `build.py` now also patches `rel_shop.prx` and `rel_story.prx` inside the ISO (same size, in place).
- Follow-up (owner: "move the weak old cards to the vanilla 50 DP pack"): all 145 Common-rarity additions now go to
  pack 23 "Simple is Best" (Common tier 362 → 507) instead of being spread over other packs' Common tiers. The 178
  Rare / Super Rare / Ultra Rare additions keep their themed packs. ISO rebuilt; 2,312 bytes of list space left.
- Follow-up 2 (owner: Emergency Teleport to the Psychic pack at higher rarity; spells to Beginner Spells; traps to
  Beginner Traps): no normal pack was Psychic-themed — the whole Psychic archetype (17 cards incl. Thought Ruler
  Archfiend, Magical Android, Krebons) had been Commons of special pack 44 and had landed in the vanilla pack. They now
  go to pack 39 "Spice Up Your Deck" (the Synchro-era pack): 16 as Commons, Emergency Teleport as Ultra Rare (pack 39
  only has Common and Ultra lists). The 10 remaining spells (old Ritual Spells) moved to Beginner Spells (Common).
  The only two traps were Psychic Overload / Psychic Rejuvenation; they were kept with the Psychic cards in pack 39
  rather than Beginner Traps. Pack 23 now adds 118 monsters only. ISO rebuilt; 2,048 bytes of list space left.
- Owner tested the build in play: shop, packs and duels reported OK.
- Follow-up 3 (owner: Midday Constellation stays as is, move its contents back; make the other two UMD packs
  available from the start):
  - The 40 cards exclusive to pack 46 "Midday Constellation" are no longer copied into normal packs (283 additions
    remain instead of 323). Pack 46 and its unlock condition are untouched.
  - Packs 44 "Crush On You" and 45 "Champion's Pack" are the UMD-recognition packs: the shop's unlock routine sets
    them on sale only if `0x18E5C()` / `0x18E6C()` return non-zero. The two `beq v0, zero` branches at
    `rel_shop.prx` 0xBDA8 and 0xBDC4 are replaced with `nop`, so both packs are put on sale every time the shop opens.
  - Their exclusive cards are still also present in normal packs (not reverted; only Midday's were).
  - ISO rebuilt; 2,328 bytes of list space left. This follow-up has not been tested in the shop yet.
- Follow-up 4 (owner: remove the normal-pack copies for those two packs as well): the 91 cards exclusive to packs 44
  "Crush On You" and 45 "Champion's Pack" are no longer copied into normal packs (this includes the whole Psychic
  set and Emergency Teleport, which return to being pack-44 cards; pack 39 is back to its original contents).
  Final state of the additions: 192 cards — the 24 formerly pack-less cards and the 43 forbidden cards of pack 33 as
  Ultra Rares in themed normal packs, 115 old Checkered-Flag-2-only monsters as Commons in pack 23 "Simple is Best"
  and 10 old Ritual Spells as Commons in "Beginner Spells". Reachability: 3,370 cards in normal packs, 91 via packs
  44/45 (on sale from the start), 40 via Midday Constellation, 0 unobtainable. ISO rebuilt; 3,052 bytes of list
  space left. Not shop-tested yet.
- Earlier note: boot-tested in PPSSPP; not shop-tested by me (needs a save with the shop reachable).

### Pack system reverse-engineered (research only, no game changes)
- Pack data: 48 packs x 12 bytes (`u8 cardsPerPack<<2 | state`, `u8 completion%`, `u16 0`, `u16 price`,
  `u16 shopkeeper-voice type`, `u32 ptr`) -> 4 rarity tiers of `(u32 list ptr, u32 count)` -> `u16` card ids.
  Three identical copies must be kept in sync: `BOOT.BIN` master @0xA269C (used for "which pack has this card"),
  `gmodule/rel_shop.prx` master @0x2031C (the actual shop) and `gmodule/rel_story.prx` master @0x1F77C.
  Pointers are virtual addresses = file offset - 0x54. Reader: `tools/packs.py`; small MIPS disassembler: `tools/mips.py`.
- The "type" field (0-4) only selects the shopkeeper's voice line; it is not an unlock condition.
- Unlock state is not in the pack table: `rel_shop.prx` 0xA564 reads a 2-bit state per pack from the save data
  (0 = hidden, 1 = new, 2 = available) through an imported function; the game's story/field code sets it.
  Pack opening (0xA978) rolls 20-slot rarity tables; packs 15 and 47 prefer cards the player does not own.
- Obtainability: 3,501 real cards. 24 are in no pack at all (Pot of Greed, Monster Reborn, Raigeki, the three
  Egyptian Gods, Toon Kingdom, Il Blud, Fossil Tusker, Elemental Hero Air Neos, Miracle Contact, ...).
  299 more exist only in special packs: 33 "Don't Stop!" (43 forbidden cards), 44 "Crush On You" (48 exclusive),
  45 "Champion's Pack" (43), 46 "Midday Constellation" (40), 47 "Checkered Flag 2" (125 exclusive).
  Lists: `tools/pack_analysis.json`.

### Synchro pass (75 decks, ISO rebuilt)
- Owner asked for "a little bit more Synchros". `tools/add_synchros.py --apply` gave 75 more decks a Synchro plan:
  2 Tuners of the deck's own main monster type replace 2 generic flex cards (Sakuretsu Armor, Dust Tornado, surplus
  Dimensional Prison / Bottomless, …), and the Extra Deck gets generic Synchros at the levels the deck can reach
  (Goyo Guardian, Brionac, Black Rose Dragon, Stardust Dragon, Red Dragon Archfiend, Magical Android, Mist Wurm …;
  Doomkaiser Dragon / Revived King Ha Des with Plaguespreader). Per-deck list: `changes/2026-12-07_synchro_pass.md`.
- Tuners used: Dark Resonator (Fiend), Tune Warrior / Chaos-End Master (Warrior), Flamvell Magical (Spellcaster),
  Genex Controller (Machine), Magna Drago (Dragon), X-Saber Airbellum (Beast), Plaguespreader Zombie (Zombie),
  Soldier of Mist Valley (Winged Beast), Flamvell Archer (Pyro), Practitioner of the Ice Barrier (Aqua).
- Limits: at most one deck per character (the best fit); unnamed mirror decks follow their named deck; never decks
  000–011, decks that already had Tuners, stall/burn/lock/alt-win decks, Skill Drain / Supercharge decks, singleton
  decks, or types with no Tuner of their own (Fairy, Rock, Dinosaur, Insect, Reptile, Fish).
- Follow-up check (owner: "if they have a Tuner but no Synchros, add Synchros"): every NPC deck with a Tuner already
  has ≥5 Synchros. Only 000 Starting Deck (player's deck, 1 X-Saber Passiul, empty Extra) matches; left unmodified
  pending the owner's decision. No deck changed, no rebuild needed.
- Decks able to Synchro: 39 → 113 of 661. All decks still 40 main and legal (except owner's 004/008).

### Decks 463–660 (198 unnamed decks, ISO rebuilt)
- Structure found: the unnamed block repeats "3 decks mirroring a named student + 2 placeholder decks".
  Details per deck: `changes/2026-12-07_refinement_463-660.md`; mapping used: `tools/unnamed_map.json`.
- 111 mirror decks (original shared ≥30 main-deck cards with a named deck) now carry that named deck's refined list.
- 58 identical vanilla-pile placeholders: one list rebuilt by hand (deck 464: Normal beatdown with Gene-Warped
  Warwolf, Vorse Raider, Gemini Elf, Mechanicalchaser, Summoned Skull, Cyber Dragon + staples, Chimeratech Fortress
  Dragon in Extra) and applied to all 58.
- 12 identical joke placeholders (Skull Servant / Ojama / Petit Moth): given deck 259's refined King of the Skull
  Servants list.
- 17 decks that only loosely resembled a named deck were refined individually as their own variants
  (486–488, 522, 523, 528, 549, 554, 564, 569, 579, 589, 594, 595, 626–628).
- Every deck in the game (000–660) has now been through the mod. All 661 are exactly 40 main; 659 are legal —
  004 and 008 (owner's edits) still break the list. Deck 000 (Starting Deck) is unmodified.
- `TF3_mod.iso` rebuilt (deck archive 160,672 / 162,032 bytes) and boot-tested in PPSSPP. Not duel-tested.

### Hand refinement of decks 221–462 (242 decks, ISO rebuilt)
- Second refinement batch: the 81 generic student duelists (Wade 02 … Sironos 03) plus unnamed deck 462, same brief
  and method as 012–220 (eleven parallel workers). **Per-deck rationale and exact card changes:**
  `changes/2026-12-07_refinement_221-462.md`.
- No character web research for this batch (generic duelists have no anime decks); themes were read from each deck's
  contents and rebuilt from the card pool and the 2008 tournament templates in `research/meta_report.md`.
- Where a duelist's decks were identical or near-identical, they were split into distinct variants of the same theme
  (e.g. 221/222 Wade, 230/231 Dean, 273 Zanny, 318 Faty, 324 Pipin, 327 Deron, 372 Rock, 375 Dante, 381 Brown,
  386 Seydina, 398 Syun, 399–401 Anca).
- Recurring removals to be aware of: the per-attribute "Guardian + equip" and level-7 "Soul" template cards
  (370–386), Toon Goblin Attack Force (358–360), Fusions/Rituals whose materials a deck never ran, Heavy Storm /
  Giant Trunade in decks built on their own field or continuous cards.
- Deliberately unusual shapes kept: Zanny 272/273 (all traps, 3–5 monsters), Sanzyudai Yuki 453–455 (34–35 monsters,
  no traps), Simon 364–366 and Gillian 235 (one copy of each card), Tryston 285 (no spells).
- Fix: side deck of 292 Aite 01 (10 cards) restored after being dropped during refinement.
- All decks 012–462 validated: exactly 40 main, legal, Extra ≤ 15. `TF3_mod.iso` rebuilt (deck archive
  159,536 / 162,032 bytes) and boot-tested in PPSSPP. Not duel-tested.
- Not yet hand-refined: 463–660 (198 unnamed decks; rule-based pass only). Still illegal: 004, 008 (owner's edits).

### Hand refinement of decks 012–220 (209 decks, ISO rebuilt)
- Every deck from Syrus 02 (012) to Wade 01 (220) was reviewed individually and rebuilt as the strongest consistent
  version of its own strategy (45 characters). Jaden 001–010 and Syrus 011 (owner's edits) untouched.
  **Per-deck rationale and exact card changes:** `changes/2026-12-07_refinement_012-220.md`.
- Method: deck 012 done by hand as the reference; the rest by ten parallel workers following
  `research/refine_brief.md` (keep the character's plan and keep a character's decks distinct; cut weak/situational
  cards and bricks; 3-of the best theme cards and the archetype's real engine; legal staples; proper Extra decks).
  Tournament templates came from `research/meta_report.md`; web searches for character decks returned little usable.
- All 209 decks validated: exactly 40 main, legal under the in-game list, Fusions/Synchros only in Extra (≤15).
- Notable identity changes to review: 022 Chazz (Ojama half dropped from VWXYZ), 074 Jesse (stall Hamon → Crystal
  Beast Hamon), 106 Crowler (Ancient Gear swarm → Geartown/Gadjiltron), 110 Atticus (Royal Decree → Skill Drain),
  138 Dorothy (one-of-every-Tuner → working Synchro deck), 140 Dorothy (joke "bad cards" deck → Macro build),
  196 Kagemaru (Macro shell → trap-monster/continuous-spell Sacred Beasts), 203 Chumley (Master of Oz removed),
  045/049 Alexis (Cyber Blader and White Night packages moved to sibling decks).
- Tool fixes: `tools/dk.py` added (show / card / find / set with validation and change logging); card names
  containing `#` (Sasuke Samurai #4, Flying Kamakiri #1, Morphing Jar #2) are now parsed correctly in `dk.py` and
  `build.py`.
- `TF3_mod.iso` rebuilt (deck archive 159,328 / 162,032 bytes), boot-tested in PPSSPP. Not duel-tested.
- Still illegal (owner's own decks, not edited): 004 and 008.

### Deck optimisation pass (616 decks changed, ISO rebuilt)
- Ran `tools/optimize_decks.py --apply` over decks 006 and 012–660. Decks 000 (player's Starting Deck) and the
  hand-edited 001–005, 007–011 were left untouched. **Per-deck removed/added lists:**
  `changes/2026-12-07_deck_optimization.md`. Pre-pass copy of all decks: `decks_backup_before_optimization/`.
- What the pass does: (1) makes every deck legal under the in-game list (768 card copies removed, e.g. Call of the
  Haunted, Snatch Steal, Ring of Destruction, Pot of Greed); (2) removes weak filler that the deck does not build
  around (tiny life gain/burn, weak equips, Waboku/Trap Hole-class traps, …); (3) removes weak Normal Monsters no
  other card in the deck refers to (523 copies); (4) removes cards that name other cards the deck lacks; (5) caps
  unsupported 2-tribute monsters at 3 and tributes at 9; (6) trims every main deck to 40; (7) fills the freed slots
  with legal staples (Mirror Force, Torrential Tribute, Heavy Storm, MST, Monster Reborn, Premature Burial, Brain
  Control, Smashing Ground, Bottomless Trap Hole, Solemn Judgment, Book of Moon, Dimensional Prison, …; generic
  monsters when a deck drops under 16); (8) adds generic Synchros to decks that run Tuners.
- Theme protection: cards linked by effect text (named cards, quoted archetypes, "treated as" aliases), the deck's
  dominant type/attribute, searchers, and Normal-Monster support are kept. Exodia / Destiny Board / Final Countdown /
  Wave-Motion Cannon / chain-burn / stall decks are only legalised and trimmed. No backrow wipes are added to
  continuous-card decks, no traps to Royal Decree/Jinzo decks, no graveyard revival to Macro Cosmos decks.
- All 661 decks are now exactly 40 cards main. 659 are legal; decks 004 and 008 (hand-edited) still contain
  Philosopher's Stone - Sabatier (forbidden), and 008 also 2 Elemental Hero Stratos and 2 Future Fusion (limit 1).
- `TF3_mod.iso` rebuilt (deck archive 159,024 / 162,032 bytes) and boot-tested in PPSSPP. Not yet duel-tested.
- New: `tools/cardtext.py` (card effect text decoder: Huffman + dictionary, `$mNNNN` card references),
  `tools/card_text.json`, `tools/deckdb.py` (shared card/links database), `tools/optimize_decks.py`.

### Deck edits (deck editor)
- 16:38 deck 132 Jinzo 03 (40/2/0) — main: -1 Spirit Reaper, -1 Allure of Darkness, -2 Enemy Controller, +1 Future Fusion, +1 Overload Fusion, +2 Cyber Dragon; extra: +1 Chimeratech Overdragon, +1 Chimeratech Fortress Dragon
- 16:36 deck 092 Jim Crocodile Cook 01 (40/12/0) — main: -2 Rock Bombardment, +1 Megarock Dragon, +1 Guardian Sphinx
- 16:36 deck 093 Jim Crocodile Cook 02 (40/12/0) — main: -2 Rock Bombardment, +1 Gigantes, +1 Bottomless Trap Hole
- 16:36 deck 094 Jim Crocodile Cook 03 (40/12/0) — main: -2 Rock Bombardment, +1 Bottomless Trap Hole, +1 Dimensional Prison
- 16:36 deck 095 Jim Crocodile Cook 04 (40/12/0) — main: -3 Rock Bombardment, +1 Medusa Worm, +1 Dimensional Prison, +1 Bottomless Trap Hole
- 16:35 deck 062 Bastion Misawa 10 (40/15/0) — main: -1 Book of Moon, +1 Ultimate Offering
- 16:32 deck 035 Zane Truesdale 07 (40/8/0) — main: -1 De-Fusion, +1 Overload Fusion
- 16:32 deck 035 Zane Truesdale 07 (40/8/0) — main: -2 Evolution Burst, +1 Honest, +1 Dimensional Prison
- 16:32 deck 034 Zane Truesdale 06 (40/15/0) — main: -2 Cyber Laser Dragon, -1 Cyber Barrier Dragon, -2 Photon Generator Unit, -1 Evolution Burst, -1 Attack Reflector Unit, -1 Solemn Judgment, -2 Genex Controller, +2 Dimensional Prison, +3 Ally of Justice - Cyclone Creator, +3 Mind Control, +1 Sangan, +1 Dandylion
- 16:30 deck 031 Zane Truesdale 03 (40/15/0) — main: +1 The Light - Hex-Sealed Fusion, +1 Pot of Avarice, +3 Ally of Justice - Cyclone Creator; extra: -2 Chimeratech Overdragon, -2 Chimeratech Fortress Dragon, -2 Cyber Twin Dragon, -1 Cyber End Dragon, +1 Black Rose Dragon, +1 Brionac, Dragon of the Ice Barrier, +1 Dark End Dragon, +1 Goyo Guardian, +1 Mist Wurm, +1 Stardust Dragon, +1 Thought Ruler Archfiend, +1 Flamvell Urquizas, +2 Ally of Justice - Catastor, +1 Red Dragon Archfiend
- 16:28 deck 031 Zane Truesdale 03 (35/11/0) — main: -2 Armored Cybern, -3 Cyber Phoenix, -2 Mechanicalchaser, -2 Evolution Burst, -2 Dimensional Prison, +1 Jinzo, +2 The Light - Hex-Sealed Fusion, +2 Bottomless Trap Hole, +1 Dimension Fusion
- 16:26 deck 030 Zane Truesdale 02 (40/5/0) — main: -1 Exploder Dragon, -1 Cyberdark Impact!, +2 Dark Armed Dragon
- 16:26 deck 004 Jaden Yuki 04 (40/3/0) — main: -1 Philosopher's Stone - Sabatier, +1 Birthright
- 16:25 deck 008 Jaden Yuki 08 (40/15/0) — main: -1 Elemental Hero Stratos, -1 Philosopher's Stone - Sabatier, -1 Future Fusion, +1 Elemental Hero Clayman, +1 Elemental Hero Ocean, +1 The A. Forces
- 16:23 deck 021 Chazz Princeton 01 (40/12/0) — main: -1 King of the Swamp, -1 Polymerization, +2 The Light - Hex-Sealed Fusion; extra: +2 Cyber Twin Dragon, +2 Cyber End Dragon
- 16:21 deck 017 Syrus Truesdale 07 (40/9/0) — extra: +1 Chimeratech Fortress Dragon, +1 Chimeratech Overdragon
- 16:21 deck 016 Syrus Truesdale 06 (40/14/0) — main: -3 Vehicroid Connection Zone, +1 Dimensional Prison, +1 Genex Controller, +1 Overload Fusion; extra: -1 Super Vehicroid - Stealth Union, +1 Chimeratech Fortress Dragon, +1 Chimeratech Overdragon
- 16:20 deck 015 Syrus Truesdale 05 (40/8/0) — main: -1 Polymerization, -1 Vehicroid Connection Zone, +1 Dimensional Prison, +1 Sakuretsu Armor
- 16:20 deck 014 Syrus Truesdale 04 (40/14/0) — main: -1 Polymerization, -2 Vehicroid Connection Zone, +2 The Light - Hex-Sealed Fusion, +1 Machine Duplication; extra: +3 Cyber End Dragon, +3 Cyber Twin Dragon
- 16:19 deck 012 Syrus Truesdale 02 (40/13/0) — main: -2 Vehicroid Connection Zone, +1 Dimensional Prison, +1 Overload Fusion; extra: +3 Cyber End Dragon, +2 Cyber Twin Dragon
- 16:18 deck 011 Syrus Truesdale 01 (40/12/0) — main: -2 Shrink, -2 Rush Recklessly, +2 Raigeki Break, +2 Cyber Dragon; extra: +2 Chimeratech Fortress Dragon, +2 Chimeratech Overdragon
- 14:15 deck 086 Vice Chancellor Bonaparte 03 (40/0/0) — main: -2 Toy Magician, +2 Dimensional Prison
- 14:15 deck 083 Sarina 04 (40/0/0) — main: -3 Dimensional Fissure, -3 Macro Cosmos, +1 D.D. Survivor, +1 Chiron the Mage, +2 Exiled Force, +1 D.D. Scout Plane, +1 Treeborn Frog
- 14:14 deck 082 Sarina 03 (40/0/0) — main: -1 Dark Illusion, +1 Treeborn Frog
- 14:14 deck 081 Sarina 02 (40/0/0) — main: -1 Copycat, +1 Treeborn Frog
- 14:13 deck 070 Aster Phoenix 04 (40/0/0) — main: -1 Divine Sword - Phoenix Blade, +1 Destiny Draw
- 14:12 deck 068 Aster Phoenix 02 (40/0/0) — main: -1 D - Counter, +1 Destiny Draw
- 14:12 deck 067 Aster Phoenix 01 (40/3/0) — main: -1 Destiny Mind, +1 Destiny Draw
- 14:11 deck 040 Blair Flannigan 04 (40/0/0) — main: -1 Elemental Hero Stratos, +1 Garoth, Lightsworn Warrior
- 14:10 deck 037 Blair Flannigan 01 (40/0/0) — main: -2 Lightsworn Sabre, -1 Glorious Illusion, -1 Light Spiral, -2 Lightsworn Barrier, +2 Judgment Dragon, +1 Celestia, Lightsworn Angel, +1 Wulf, Lightsworn Beast, +1 Solar Recharge, +1 Foolish Burial
- 13:54 deck 011 Syrus Truesdale 01 (40/8/0) — main: -3 Vehicroid Connection Zone, -2 Emergency Provisions, -2 Chain Material, +1 Submarineroid, +1 Stealthroid, +1 Future Fusion, +1 Overload Fusion, +3 Solemn Judgment; extra: +1 Chimeratech Fortress Dragon, +1 Chimeratech Overdragon
- 13:53 deck 010 Jaden Yuki 10 (40/9/0) — main: -2 Metal Reflect Slime
- 13:53 deck 009 Jaden Yuki 09 (40/15/0) — main: -1 Vicious Claw, -1 Evil Blast
- 13:53 deck 008 Jaden Yuki 08 (40/15/0) — main: -1 Fusion Recovery, -1 De-Fusion
- 13:52 deck 007 Jaden Yuki 07 (40/15/0) — main: -1 Burst Impact, -2 Hero Counterattack
- 13:52 deck 005 Jaden Yuki 05 (40/15/0) — main: -1 Burst Impact, -1 De-Fusion
- 13:51 deck 004 Jaden Yuki 04 (40/3/0) — main: -1 Elemental Hero Stratos, -1 Neo-Spacian Grand Mole
- 13:51 deck 003 Jaden Yuki 03 (40/3/0) — main: -2 Skyscraper 2 - Hero City
- 13:51 deck 002 Jaden Yuki 02 (40/3/0) — main: -2 Neos Wiseman, -1 Super Polymerization, +1 Miracle Fusion
- 13:50 deck 001 Jaden Yuki 01 (40/15/0) — main: +1 Torrential Tribute
- 13:49 deck 001 Jaden Yuki 01 (39/15/0) — main: -2 Neo Space Pathfinder, -2 Neo-Spacian Aqua Dolphin, -1 Neo-Spacian Glow Moss, -1 Neo-Spacian Dark Panther, -2 Neo-Spacian Flare Scarab, -1 Cross Porter, -1 Morphing Jar, -1 Instant Neo Space, -1 Convert Contact, -2 Neo Space, -2 Miracle Contact, -1 Wrath of Neos, -1 A Hero Emerges, -1 Hero Blast, +1 Elemental Hero Neos, +2 Elemental Hero Neos Alius, +1 Elemental Hero Prisma, +1 Honest, +1 E - Emergency Call, +1 O - Oversoul, +2 Foolish Burial, +2 Bottomless Trap Hole, +2 Solemn Judgment, +1 Future Fusion, +1 Giant Trunade, +1 Fissure

### Game files
- `TF3_mod.iso` created as a copy of the original ISO. Only difference so far: `PSP_GAME/SYSDIR/EBOOT.BIN`
  (sectors 144–773) replaced with the plain, unencrypted `BOOT.BIN` ELF, zero padded, so that edits to the
  executable take effect. Boot-tested to the main menu in PPSSPP v1.17.1.
- No deck has been changed yet.

### Tools (`tools/`)
- `isols.py`, `isoextract.py` – list / extract files from the ISO.
- `ehp.py` – list / unpack / pack Konami EHP archives (byte-identical round trip verified).
- `cards.py` – card id ↔ name table from `duelsys/cardinfo_eng.ehp`.
- `tfdeck.py` – `.ydc` deck parser/builder and string-table reader.
- `export_decks.py` – exports the 661 NPC decks embedded in `BOOT.BIN` (EHP at 0xD3834) to `decks/*.txt`,
  plus `deck_index.tsv` and `card_list.tsv`.
- `build.py` – rebuilds decks from `decks/*.txt` into `BOOT.BIN` and patches `TF3_mod.iso`.
  Validates card ids/names, 40–80 main, ≤15 side; warns on >3 copies.
  If the deck archive outgrows its slot it blanks `recipe_name_j.bin` (Japanese deck names) to free ~8 KB.

### Card artwork
- Decoded the card image archives (`card/*.cip`: sector index keyed by card id, GIM images; `card8_a.cip` holds
  the 128x128 8-bit artwork). Added `tools/gim.py` and `tools/extract_art.py`; extracted all 3,553 artworks to
  `card_art/<card id>.png` (56 MB, read-only from the original ISO).
- Deck editor now shows artwork: thumbnails in the deck and card pool, a hover preview card
  (art, type line, level, ATK/DEF, limit status) and a Gallery view toggle for the open deck.

### Deck editor
- Added `tools/deck_editor.py` + `tools/deck_editor.html` and launcher `Deck Editor.bat`: local web UI
  (http://127.0.0.1:8733) to browse the 661 decks, search/filter the card pool, edit main/extra/side,
  import/copy text lists, see banlist violations live, and build the ISO. Every save and build made from
  the editor is logged here automatically under "Deck edits (deck editor)".
- Decoded `CARD_Prop.bin` (ATK/DEF, level, attribute, monster type, card kind, spell/trap subtype) for the editor's filters.
- `build.py` can now be imported (main guarded) so the editor reuses its deck parser.

### Research (no game changes)
- In-game forbidden/limited list decoded from `BOOT.BIN` @0x74D0C (id,limit pairs): 43 forbidden, 59 limited,
  12 semi-limited → `banlist.json`, `tools/banlist_ids.json`. It is the TCG March 2008 list plus a few
  anime/game-only cards. Dark Armed Dragon, Solemn Judgment, Allure, Destiny Draw, Return from the D.D. are at 3.
- Card pool confirmed through Crossroads of Chaos, including Synchro monsters (3,553 cards).
- 251 of the 661 stock NPC decks break the game's own banlist.
- Tournament data pulled from formatlibrary.com's API for six TCG formats (Trooper, Zombie, Perfect Circle,
  DAD Return, Gladiator, TeleDAD): 88 archetype breakdowns → `research/formatlibrary/*.json`,
  `research/meta_decks.json`, readable `research/meta_report.md` (each card flagged for TF3 availability/limit).
  Only 8 tournament cards are missing from the game.
- Scripts: `research/fetch_meta.py`, `research/analyze_meta.py`.

### Findings
- NPC decks: `RCP000.ydc`–`RCP660.ydc` inside `BOOT.BIN`; 462 named after characters, 199 unnamed.
- Deck format: 8-byte header, then u16 count + u16 card ids for main, extra (fusion), side.
