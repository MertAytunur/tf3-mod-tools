# Brief: hand-refining Tag Force 3 NPC decks

You are refining AI-opponent/partner decks for a personal mod of **Yu-Gi-Oh! GX Tag Force 3 (PSP)**. Each deck is a
text file in `D:\PSP\TF3_mod\decks\`. You have been given a range of deck ids. Go through them **one by one**, grouped
by character, and make each one the strongest, most consistent version of *that deck's own idea*.

## The format
- Card pool: everything up to *Crossroads of Chaos* (2008), Synchros included, ~3,500 cards. Only cards in the game exist.
- Banlist: the in-game list (TCG March 2008 based). The tool enforces it. Notable: Dark Armed Dragon, Solemn Judgment,
  Allure of Darkness, Destiny Draw, Return from the Different Dimension are at 3; Heavy Storm, Mirror Force, Torrential,
  MST, Monster Reborn, Premature Burial, Brain Control, Smashing Ground, Fissure, Sangan, Stratos, Crush Card Virus,
  Dimension Fusion, Future Fusion, Limiter Removal, Gold Sarcophagus at 1; Cyber Dragon, Book of Moon, Reinforcement of
  the Army, Foolish Burial, D-Hero Malicious, Royal Decree at 2. Forbidden: Call of the Haunted, Snatch Steal, Pot of
  Greed, Graceful Charity, Ring of Destruction, Breaker, Metamorphosis, etc. Full list: `D:\PSP\TF3_mod\banlist.json`.

## Tool (run with Git Bash; always `python -I`)
```
python -I D:/PSP/TF3_mod/tools/dk.py show 13 14 15          # compact view; ~ marks cards no other card in the deck refers to
python -I D:/PSP/TF3_mod/tools/dk.py card "Power Bond" "Cyber Dragon"     # stats + full effect text (check before using a card!)
python -I D:/PSP/TF3_mod/tools/dk.py find roid --kind mon   # search names+effect text; also --race Machine --attr EARTH --maxlv 4 --minatk 1800 --kind spell|trap|extra
python -I D:/PSP/TF3_mod/tools/dk.py set 13 --log <YOUR_TAG> --note "one-line rationale" <<'EOF'
Main
3 Card Name
...
Extra
2 Card Name
EOF
```
`set` replaces the whole deck, validates it (cards exist, exactly 40 main, banlist, Fusion/Synchro only in Extra, Extra ≤ 15)
and refuses to save if anything is wrong — read its output and fix. It logs the diff for the changelog; always pass your
`--log` tag and a short `--note`. Do **not** edit any other file, do not run build scripts, do not touch `CHANGELOG.md`.

## What "refined" means (the owner's own edits to Jaden's decks are the model)
1. **Keep the character and the deck's distinct plan.** A character's decks are variants (e.g. Syrus: Stealth Union build,
   Jumbo Drill build, Cyberdark build, UFOroid build, WATER build). Keep them different from each other; do not turn
   everything into the same goodstuff pile or into an unrelated tournament deck. Signature cards stay.
2. **Cut**: weak vanilla monsters, tiny life-gain/burn, win-more and situational cards, cards needing 3+ specific pieces,
   bricks (too many tribute monsters / high-level monsters without a way out), cute anime tech that does nothing.
3. **Add consistency**: 3 copies of the deck's best theme cards, the archetype's real engine (searchers, draw, the good
   support cards — look them up in the pool, many decks are missing their best cards), and enough monsters (usually 16–22).
4. **Staples** where they beat what they replace (respect limits): Mirror Force, Torrential Tribute, Heavy Storm, MST,
   Monster Reborn, Premature Burial, Brain Control, Smashing Ground, Fissure, Bottomless Trap Hole, Solemn Judgment (1–3),
   Book of Moon, Dimensional Prison, Sakuretsu Armor, Lightning Vortex, Shrink, Enemy Controller, Dust Tornado, Sangan,
   Cyber Dragon, D.D. Warrior Lady, Spirit Reaper, Exiled Force, Card Trooper, Gorz, Crush Card Virus (DARK decks), etc.
   Use judgement by deck type: no Heavy Storm/Giant Trunade in decks built on continuous cards (Gravity Bind, Macro Cosmos,
   Skill Drain…); no traps in Royal Decree/Jinzo decks; no graveyard revival in Macro Cosmos decks; stall/burn/Exodia/
   Destiny Board/Final Countdown decks keep their plan and get better stall/draw rather than beatdown cards.
5. **Extra deck**: keep the deck's Fusions; if it runs Tuners give it proper Synchros (Stardust Dragon, Goyo Guardian,
   Black Rose Dragon, Thought Ruler Archfiend, Red Dragon Archfiend, Colossal Fighter, Magical Android, Brionac…); if it
   runs Cyber Dragon add Chimeratech Fortress Dragon. Don't leave Fusions whose materials the deck no longer runs.
6. The AI pilots these decks: prefer cards that are strong when played simply over fragile multi-step combos.
7. A deck that is already tight needs only small changes — don't churn for its own sake. But every deck must be looked at.

A rule-based pass already legalised all decks, trimmed them to 40 and added generic staples; it could not judge
archetype quality. That is your job. Its mechanical fills (lots of Bottomless Trap Hole / Book of Moon / Dimensional
Prison / Smashing Ground) may be replaced by better theme cards where appropriate.

## Research
- For each character/archetype do a quick web search (1–3 searches per character, not per deck) for how the deck is
  built: the character's anime/game deck and 2008-era builds of the archetype. Useful: yugipedia/yugioh fandom wiki
  character deck pages (search snippets), pojo, ygoprodeck, formatlibrary. Then **verify every card with `dk.py card`/
  `find`** — many later cards are not in this game.
- Tournament lists of this era, already checked against the game's pool: `D:\PSP\TF3_mod\research\meta_report.md`
  (grep for an archetype, e.g. "Gladiator Beast", "Zombie", "Six Samurai", "Monarch", "Lightsworn", "Gadget",
  "Macro", "Burn", "DAD"). Use these as the template when a deck is one of those archetypes.
- If the web is unhelpful, rely on the pool search and your own knowledge; don't stall.

## Worked example (deck 012, Syrus – Vehicroid fusion)
Cut Carrierroid, The Earth - Hex-Sealed Fusion, Kiteroid, Astral Barrier, Swords (weak / cute). Went to 3 copies of the
Jumbo Drill materials (Steamroid, Drillroid, Submarineroid), added 2 Cyber Dragon (Machine, enables Chimeratech), Future
Fusion + Power Bond next to 2 Vehicroid Connection Zone, 2 Solemn Judgment, 2 Dimensional Prison; Extra: 2 Stealth Union,
3 Jumbo Drill, 2 Chimeratech Fortress Dragon, 1 Chimeratech Overdragon. 18 monsters / 22 spells+traps.

## When you finish
Reply with a compact report: for each character, one line per deck (`id – archetype – main changes`), anything you
were unsure about, cards you wanted but the game lacks, and the URLs you actually used.
