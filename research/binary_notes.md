# Tag Force 3 (ULES01183) – binary notes

Reference for everything reverse-engineered so far. `CHANGELOG.md` says *when and why* something was found or changed;
this file says *what is where*. **Rule: every new finding about the game's code or data goes in here in the same
session it is made** (see `CLAUDE.md`).

Status words: **confirmed** = seen working in play by the owner or byte-verified; **read** = taken from disassembly,
not exercised; **guess** = inferred.

## 1. Conventions

| Thing | Value |
|---|---|
| Game | Yu-Gi-Oh! GX Tag Force 3, Europe, ULES01183, played in PPSSPP |
| Main executable | `PSP_GAME/SYSDIR/BOOT.BIN` (plain ELF, 1,288,140 bytes). `EBOOT.BIN` is the encrypted copy the game boots |
| ISO positions | `EBOOT.BIN` sectors 144–773, `BOOT.BIN` LBA 54048. The build writes the plain `BOOT.BIN` over `EBOOT.BIN`, zero padded (confirmed) |
| Addresses | "vaddr" = file offset − 0x54, for `BOOT.BIN` and every `rel_*.prx`. All code addresses below are vaddr unless marked "file" |
| Load address | `BOOT.BIN` vaddr 0 is at 0x08804000 in PSP memory (from a PPSSPP crash screen: 0x0883E16C = BOOT 0x3A16C) |
| Modules | `USRDIR/gmodule/rel_*.prx` are relocatable. When patching: keep `jal` slots as `jal`, do not create new absolute pointers |
| Imports | Every module imports the whole `libehsys_rel` table from BOOT (1,530 functions); `tools/prxlink.py` maps a module's stub address to the BOOT function. To find who uses a BOOT function, scan for `jal <stub>`, not the import table |
| Archives | EHP: `'EHP\x03'`, u32 size, `'NOT '`, u32 count, (name ptr, data ptr) pairs, then name\0 + u32 size, data aligned 16 (`tools/ehp.py`, byte-identical round trip) |
| Tools | `tools/mips.py` (disassembler, `func_bounds`, `listing`), `tools/prxlink.py`, `tools/evt.py` (script viewer) |

## 2. Memory limits (important)

- The story script `script/story_scr_b.ehp` is held in RAM while the story runs. The game heap has little slack.
- **Confirmed 2026-12-09:** growing the script made the game crash when saving after the final duel of a character's
  story (ordinary duels still saved). Original 420,912 bytes. +21 KB saves fine; +263 KB and +481 KB crash.
  The limit is somewhere between; +67 KB (test build) is untested on a story-ending duel.
- Mechanism (read): BOOT 0x3D150–0x3D194 allocates the save buffers with the heap allocator 0x22450
  (heap handle at 0x2D0000−26112; pointers at −26100 and −26108). If an allocation fails, 0x3A3B4 frees and zeroes them
  and the caller carries on; 0x3A78C (savedata GETSIZE request, mode 22) then does `strcpy(buf+60, "ULES01183")`
  through 0x3A14C with buf = 0. Crash signature: thread `ehscript`, stack 0883E16C / 0883E7D0 / 08840354 / 088412E8.
- Consequence: anything that makes a RAM-resident file bigger must be tested on a story-ending duel before it goes
  into the stable build. PPSSPP save states keep the old file contents in RAM, so test from an in-game load.
- Allocator: 0x22450 `alloc(heap, size)`, 0x225AC `free(heap, ptr)`. Another heap handle is at `[0x5B0000−540]` (used
  by the download-file readers).

## 3. Save data and player state

- 0x31DC4 returns the save base. 0x50C6C = base + 0x10F10; 0x50D2C = that + 1172.
- **DP**: `base + 0x10000 − 516` (s32). Lifetime DP earned at `− 512`.
- 0x50BA0 `addDP(delta)`: adds, clamps to 0..999,999,999; positive deltas also go to the lifetime total. It is the only
  writer of DP. The getter sits just before it (0x50B8x). Callers (by `jal` to the stub): shop (purchase, negative),
  the minigames, `rel_duel_mgr` 0x89E0 (duel reward), `rel_field` 0x16D4C (script "give DP" animation, handler 0x9A60).
- Per-card save record (0x520E4 returns it): byte 0 bits 4–6 = a 3-bit field (setter 0x5257C); **byte 2 bits 0–1 =
  the card's current limit** (setter 0x526A4, getter 0x52704).
- **Unlock flag byte** at `base + 0x20000 − 16151`: bit 0 = "one forbidden card allowed in the player's deck"
  (setter 0x51A70, getter 0x51AB4), bit 1 = another unlock (setter 0x51AE0), bit 4 = "at least one story finished"
  (setter 0x51C3C, getter 0x51C80), bit 6 read by 0x51A40.
- Active limit-list name: 63 chars at `base + 0x16582` (0x5260C sets, 0x52674 gets).
- Save folder (PPSSPP): `Documents/PPSSPP/PSP/SAVEDATA/ULES011830001/` – `DATA0` (131,088 bytes), `PARAM.SFO`, plus
  download files `YGTFnnn.YGL` (limit lists), `.YGC`, `.YGR`.

## 4. NPC decks and characters

- **Deck archive**: EHP at BOOT file 0xD3834, slot 162,032 bytes: `RCP000.ydc`–`RCP660.ydc` and `recipe_name_*.bin`.
  If the rebuilt archive is too big the build blanks `recipe_name_j.bin` (frees ~8 KB).
- `.ydc`: 8-byte header, then u16 count + u16 card ids for main, extra, side. NPC decks are not checked against the
  limit list (confirmed: forbidden cards in NPC decks work).
- **Character deck table**: BOOT file 0x111F7C, 126 × (u32 char id, first recipe, deck count, 0), sorted by id.
  0x58C3C `deckCount(char)`, 0x58C80 `recipe(char, index)` (−1 if out of range), 0x58D2C story-partner deck choice
  (67-entry character/stage table).
- **Deck level** ("Lv. x" on duelists): `rel_story` keeps 140 field-character records × 92 bytes (lookup 0x2B94); +36 is
  the 0-based deck level, set by the field-setup function 0x3940 from player progress; +66 is a script override.
  `rel_story` 0x3178 `deckLevel(char)` returns it and every duel passes it to `recipe()`.
- Character ids: 2 Jaden, 3 Syrus, 4 Chazz, 5 Zane, 6 Blair, 7 Alexis, 8 Bastion, 9 Hassleberry, 10 Aster, 11 Jesse …
  19 Crowler … 47–53 professors, 54–126 students (Slifer 61–78, Ra 79–90, Obelisk 91–115). Full list: `tools/char_ids.json`.

## 5. Cards

- `duelsys/cardinfo_eng.ehp`: `CARD_Prop.bin`, 8 bytes per card. First u32: id (14 bits), ATK/10 (9 bits), DEF/10 (9 bits).
  Second u32: kind bits 0–5, attribute 6–9, level 10–13, spell/trap subtype 14–16, race 17–21.
  Kinds: 1 Normal, 3 Effect, 5/7 Fusion, 9/11 Ritual, 13 Toon, 15 Spirit, 17 Union, 19 Gemini, 0x15 Token, 27 Spell,
  29 Trap, 31/33 Tuner, 35/37 Synchro. Card ids run 3720–7993.
- Effect text: Huffman + dictionary (`$dNNN`), card references `$mNNNN` (`tools/cardtext.py` → `card_text.json`).
- Art: `card/card8_a.cip`, sector index keyed by card id (high bit = redirect), GIM 128×128 8-bit (`tools/gim.py`).
- 0x2EB80 `cardExists(id)` (used by the download parsers).

## 6. Forbidden / Limited lists

- **Built-in list ("2008/03")**: BOOT file 0x74D0C, 114 × (u16 card id, u16 limit). 43 forbidden, 59 limited, 12 semi.
- 0x31DF4 `resetLimits()`: every card 3720..7993 → 3, apply the table with 0x526A4, set the name from text 5.
  0x31E70 `builtinLimit(card)`. The active list lives in the save (section 3), so it can be anything.
- `rel_limitlist` 0x1E28 `applyList(n)`: 0 = built-in, n ≥ 1 = entry n of a heap table (pointer at module vaddr 0xAB2C;
  264 bytes per entry: name, u16 count at +256, pointer to pairs at +260). The table is filled from the download files
  by BOOT 0x48A30 (count) and 0x48BBC (contents). In game: Forbidden/Limited menu, Triangle picks the list (confirmed).
- **`.YGL` download file** (confirmed: our file is listed and selectable). Parser 0x494D8, verifier 0x496A8, names
  0x49000, scrambler 0x49850, PRNG 0x498F4 / seed 0x4993C. File names come from the strings at BOOT file 0x9D818
  (`YuGiTF3`, `YGTF`, `.YGL`, `.YGR`, `.YGC`); files are numbered `YGTF000`, `YGTF001`, …
  - `"YGTF"`, u16 key, u16 type (2 = limit list; the recipe parser 0x491BC uses type 1), u32 H = header size
  - 6 names, one per language: u16 n, then n UTF-16 chars including the terminating 0 (name buffer 63 chars)
  - u16 at H−2 = 18004 + sum of bytes [0, H−2)
  - payload [H, size−2): u16 count (max 3600), count × (u16 id, u16 limit), u16 check = 22599 + Σ(byte[i] >> (i & 3)).
    The payload is scrambled: LCG `x = x·0x41C64E6D + 12345` seeded with the key, output bits 16–30; first output & 0x1FF
    = number of swaps, each swap exchanges payload[r1 % n] and payload[r2 % n]. Unscrambling runs the same swaps in the
    same order, so to write a file apply them in reverse.
  - u16 at size−2: t = 14160; for every earlier byte t = ~(t + byte) & 0xFFFF
  - Tool: `tools/ygl.py` (show / make / install). Our files use key 0x5446 so they can be told from the game's.

- **Forbidden-card allowance** (confirmed in play 2026-12-09, patches in both builds): the deck checks call 0x51AB4 and allow that many
  (0 or 1) cards whose limit is 0 – BOOT 0x58660 (recipe validity: `s6 = flag; s6 -= copies; bgez`), `rel_deck` 0x3394 /
  0x7408 / 0x7778, `rel_decktutorial`, `rel_limitlist` 0x31A0. The flag is set by `rel_story` in the function around
  0xFEC–0x1094: it loops characters 2..142 and their stories (count from stub 0x1645C; tests 0x16544 and 0x15E4C),
  counting finished ones in s0; `slti v0, s0, 6` at 0x1080 skips the `jal` to the setter (0x108C) below six. With at
  least one finished story it also sets bit 4 (0x1060–0x1068). Mod patch: 0x1080 `0x2A020006` → `0x2A020001`.
  **That function (`rel_story` 0xFD4) only runs when a story is cleared**: its caller 0x8138 is the story-clear routine
  (marks the story cleared with 0x15E3C → BOOT, hands out the partner's recipes, then calls 0xFD4). So the first patch alone
  does nothing for a save that already has finished stories (owner, 3 finished: no effect). Second patch: BOOT getter
  0x51AB4 rewritten to return `(byte & 0x11) != 0`, i.e. bit 0 or bit 4 (ra kept in t9, `jal` left in its slot).
  Story-cleared test: BOOT 0x51378 `(char, story)` = bit 2 of the story record (0x51178); 0x570B0 = stories per character.

## 7. Packs and shop

- Pack table: 48 packs × 12 bytes (`u8 cardsPerPack<<2 | state`, `u8 completion %`, `u16 0`, `u16 price`,
  `u16 shopkeeper voice type`, `u32 ptr`) → 4 rarity tiers of (u32 list ptr, u32 count) → u16 card ids.
  **Three copies must stay identical**: BOOT file 0xA269C, `rel_shop.prx` file 0x2031C, `rel_story.prx` file 0x1F77C.
- `rel_shop`: 0xA564 reads the 2-bit saved state per pack (0 hidden, 1 not on sale, 2 on sale); 0xB15C re-evaluates
  every pack on each visit; 0x190AC `(pack, state)` setter; 0xA978 opens a pack (20-slot rarity tables; packs 15 and 47
  prefer cards the player lacks); 0x120D4 is the purchase `addDP(−price)`.
- Patches in the build (confirmed): 0xA59C (6 instructions) treats any non-zero saved state as "on sale";
  `beq` → `nop` at 0xBDA8 and 0xBDC4 puts the UMD-recognition packs 44/45 on sale (their checks are 0x18E5C / 0x18E6C).
- Free space trick: pack 34 "Checkered Flag 1" points into pack 47's reordered lists, which frees ~4.5 KB for longer lists.

## 8. Story script

- `script/story_scr_b.ehp`: `EveB.bin` = 10-byte records `u16 op, a, b, c, d`; `EveBI.bin` = start index of each of the
  7,468 events. Text is in `story_scr_<lang>.ehp`. An event starts with a header record (op 1, group, sub, n) and ends
  with op 0. Talk references are `sub*100 + n`. Original maxima: sub 121, n 51; group 301 uses subs 1–11.
- `rel_story`: opcode handlers via the jump table at 0x19240 (index = op − 0xC351, `tools/script_handlers.json`);
  event lookup 0xA67C is a linear scan on (group, sub, n).
- Opcodes known:
  - `c3da g,s,n` jump: stores one pending target and **ends the event at once** (handler 0xE9D4).
  - `c3ee` load map. **An event containing it runs twice**: a setup pass that executes only 0xC3EE–0xC3FC and stops at
    the first other opcode, then the normal pass. Never put flag logic or jumps in such an event (cause of the first
    two tournament crashes).
  - If-opcodes 0xC35E–0xC37E, each closed by op + 0x21; they nest (original depth up to 3). `c367 flag,1` = if set,
    `c367 flag,2` = if clear (closed by `c388`). `c375 char,1` = if char is the partner.
  - `c3aa flag,1|2` set / clear a script flag. Valid ids 1–64 and 129–192; separate from the flags the game code uses.
    Used by the original script: 1–8, 21–54, 60, 63, 64, 129–135. Used by the mod: 55–59, 61, 62, 136–141, 172–188.
  - `c3f8 char,x,y` place, `c3fb` / `c3f6 char,group,talk` talk event, `c3c3 char` remove, `c3c8` / `c3c9 char` duel
    opponents, `c3d3 g,s,n` on-win event (`c3d4`, `c3d5` the other outcomes), `c358` text.
  - No opcode tests a random number or the calendar.
- Sunday tournaments: menu 301.3.1; Slifer 301.3.2, Ra 301.3.3, Obelisk 301.3.4, Championship 301.3.5/.6/.7 (by
  partner); pair duel events 301.3.9–40 (12 records each); win handler 301.3.41; lose 301.3.42; host is char 19.
  The mod only edits the menu and adds stand-alone copies (`tools/tournament.py`). Cost ≈ 2.5 KB per added line-up.
- `rel_field` has its own command handlers; 0x9A60 is "give DP" (calls 0x16CE0, which animates and calls `addDP`).

## 9. Duel result and DP reward

- `rel_duel_mgr` 0x852C builds the result (called from 0x35CC). Result struct pointer at module `0x20000 + 148`;
  +8..+20 are four category totals; +96 points at the duel engine's result block (BOOT 0x32718 + 60), where
  `+196 + 4*i` holds the DP of bonus i (83 bonuses; tables of text ids at module 0x1E79C, 0x1E738, 0x1E844 with bit 0
  = enabled). The result screen caps each line at 999 (0xBBAC).
- Total: s5 = sum of the four categories; minus 20 % (when s2 > 0) and minus 70 % (when local 0xF314 returns 0) → s4;
  both paths end in `move a0, s4` + `jal addDP` (0x894C in a `beql` delay slot, and 0x89DC).
- Patch in the build (confirmed in play): both `move a0, s4` (0x02802021) → `sll a0, s4, DP_SHIFT` (0x00142000 | n<<6).
  The result screen keeps showing the unmultiplied figure.

## 10. Other

- Language index: 0x53B80. Text lookup by id: 0x32AEC. `memset` 0xA264, `strcpy` 0xD3C0, bounded copy 0x5427C / 0xD5E4.
- Game icon and background: `PSP_GAME/ICON0.PNG`, `PIC1.PNG` (recoloured per build by `tools/isoicon.py`).
- A file that grows is moved to the end of the ISO and its directory record is repointed (`tools/isopatch.py`);
  the story script sits at sector 875488 in the modded images.

## 11. Open questions

- How much the story script can grow before the story-ending save fails (between +21 KB and +263 KB).
- Where the 83 bonus DP values are computed (in the duel engine); needed if the result screen should show boosted DP.
- How the game enumerates `YGTFnnn` files (it found index 001 next to 000; gaps untested).
- `.YGC` / `.YGR` payload layouts (recipe parser 0x491BC read only in part).
- What the four result categories at +8..+20 are, and what conditions 0x18BD4 (BOOT 0x31A7C) and 0xF314 test.
