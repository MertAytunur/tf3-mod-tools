"""Rule-based strengthening pass over the NPC decks.

  python optimize_decks.py            dry run: stats only
  python optimize_decks.py --apply    write decks/*.txt + changes/<date>_deck_optimization.md

What it does to each deck (theme pieces are protected through card-text links):
  1. legalise against the in-game Forbidden/Limited list
  2. drop junk: tiny life gain / burn, weak unsupported Normal Monsters, cards that name other cards
     the deck does not contain, known weak filler
  3. cap unsupported high-level monsters, trim to 40
  4. fill / swap in the format's staples that are legal and fit the deck type
Decks 000 (player's Starting Deck) and those in SKIP (edited by hand) are never touched.
"""
import sys, os, re, collections, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from deckdb import *
import export_decks

SKIP = {0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11}

def ids(names):
    out = []
    for n in names:
        c = BYNAME.get(n.lower())
        if c is None: raise SystemExit(f'optimizer list: "{n}" is not a card in this game')
        out.append(c)
    return out

STAPLE_ST = ids("""Mirror Force|Torrential Tribute|Heavy Storm|Mystical Space Typhoon|Monster Reborn|Premature Burial|Brain Control|
Bottomless Trap Hole|Solemn Judgment|Smashing Ground|Book of Moon|Dimensional Prison|Fissure|Sakuretsu Armor|Lightning Vortex|
Crush Card Virus|Trap Dustshoot|Dust Tornado|Shrink|Enemy Controller|Giant Trunade|Nobleman of Crossout|Swords of Revealing Light|
Scapegoat|Magic Cylinder|Compulsory Evacuation Device|Phoenix Wing Wind Blast|Dark Bribe|Mind Control|Soul Exchange|Reinforcement of the Army|
Allure of Darkness|Destiny Draw|Foolish Burial|Pot of Avarice|Creature Swap|Widespread Ruin|Raigeki Break|Threatening Roar|Cold Wave|
Royal Oppression|Return from the Different Dimension|Dimension Fusion|Gold Sarcophagus|Limiter Removal|Future Fusion|Card Destruction|
Mind Crush|Gravity Bind|Level Limit - Area B|Messenger of Peace|Royal Decree|Skill Drain|Macro Cosmos|Dimensional Fissure|Solar Recharge|
Emergency Teleport|Trade-In|Burial from a Different Dimension|Book of Life|Card of Safe Return|Polymerization|Miracle Fusion|Power Bond|
Overload Fusion|E - Emergency Call|Terraforming|Advanced Ritual Art|Magical Stone Excavation|Chain Strike|Ojama Trio|Ceasefire|
Ultimate Offering|Wall of Revealing Light|United We Stand|Megamorph|Mage Power""".replace('\n', '').split('|'))
STAPLE_MON = ids("""Sangan|Cyber Dragon|D.D. Warrior Lady|Spirit Reaper|Card Trooper|Snipe Hunter|Exiled Force|Marshmallon|Morphing Jar|
Gorz the Emissary of Darkness|Dark Armed Dragon|Judgment Dragon|Honest|Elemental Hero Stratos|D.D. Crow|Neo-Spacian Grand Mole|
Treeborn Frog|Raiza the Storm Monarch|Caius the Shadow Monarch|Thestalos the Firestorm Monarch|Zaborg the Thunder Monarch|
Mobius the Frost Monarch|Jinzo|Destiny Hero - Malicious|Destiny Hero - Disk Commander|Dark Magician of Chaos|Light and Darkness Dragon|
Plaguespreader Zombie|Krebons|Necro Gardna|Mystic Tomato|D.D. Assailant|Doomcaliber Knight|Thunder King Rai-Oh|Dandylion|
Night Assailant|Twin-Headed Behemoth|Gravekeeper's Spy|Dark Grepher|Armageddon Knight|Zombie Master|Mezuki|Goblin Zombie|Rescue Cat|
Lonefire Blossom|Summoned Skull""".replace('\n', '').split('|'))
STAPLES = set(STAPLE_ST) | set(STAPLE_MON)

# weak filler that only earns its slot inside a deck built around it
JUNK = set(ids("""Red Medicine|Goblin's Secret Remedy|Soul of the Pure|Dian Keto the Cure Master|Sparks|Hinotama|Final Flame|Ookazi|
Tremendous Fire|Mystik Wok|Rain of Mercy|Gift of The Mystical Elf|Emergency Provisions|Solemn Wishes|Poison of the Old Man|Just Desserts|
Secret Barrel|Enchanted Javelin|Fairy Box|Second Coin Toss|Dark Snake Syndrome|The Dark Door|Nightmare's Steelcage|Ordeal of a Traveler|
Forced Back|Mystic Box|Ante|Spell Shield Type-8|Fuh-Rin-Ka-Zan|Crop Circles|Chorus of Sanctuary|Curse of Royal|Bark of Dark Ruler|
Fiend's Sanctuary|Wild Nature's Release|Stray Lambs|Offering to the Snake Deity|Dark Coffin|Curse of Anubis|Zero Gravity|Robbin' Goblin|
Light of Intervention|Ground Collapse|Dark Room of Nightmare|Skull Lair|Statue of the Wicked|Blast with Chain|Double Snare|Begone, Knave!|
Level Modulation|Terrible Deal|Time Stream|Tragedy|Silent Doom|The Spell Absorbing Life|Metalmorph|Fairy Meteor Crush|
Shooting Star Bow - Ceal|Wicked-Breaking Flamberge - Baou|Twin Swords of Flashing Light - Tryce|Gravity Axe - Grarl|
Rod of Silence - Kay'est|Cestus of Dagla|Phalanx Pike|Lucky Iron Axe|Rush Recklessly|Metal Reflect Slime|Dimension Wall|Draining Shield|
Waboku|Negate Attack|Trap Hole|Acid Trap Hole|Adhesion Trap Hole|D.D. Trap Hole|Magic Jammer|Magic Drain|Seven Tools of the Bandit|
Tribute to The Doomed|Soul Release|Dark Core|Ectoplasmer|Mass Hypnosis|Doriado's Blessing|Insect Imitation|Special Hurricane|
Book of Taiyou|Frozen Soul|Card Trader|Good Goblin Housekeeping|Jar of Greed|Accumulated Fortune|Damage Condenser|Rising Energy|
Meteorain|Mist Body|Dark Mirror Force|Radiant Mirror Force|Malevolent Catastrophe|Nobleman of Extermination|Swords of Concealing Light|
Spirit Barrier|Survival Instinct|Arms Hole|Divine Wrath|Michizure|Hammer Shot|Twister|My Body as a Shield|Big Bang Shot|Axe of Despair|
Black Pendant|Gaia Power|Molten Destruction|Rising Air Current|Luminous Spark|Mystic Plasma Zone|Umiiruka|Burden of the Mighty|
Interdimensional Matter Transporter|Deck Devastation Virus|Eradicator Epidemic Virus|Shield Crush|Stamping Destruction|
Final Attack Orders|The A. Forces|Magical Mallet|The Shallow Grave|Birthright|Ancient Rules|Monster Gate|Reasoning|Fires of Doomsday|
Meteor of Destruction|Justi-Break|Recurring Nightmare|Dark Factory of Mass Production|Backup Soldier|Hand Destruction|Upstart Goblin|
Legacy of Yata-Garasu|Reckless Greed|Fusion Recovery|De-Fusion|Re-Fusion|Fusion Guard|Chain Material|No Entry!!|Chthonian Blast|
A Hero Emerges|Hero Signal|Burst Impact|Hero Counterattack|Vicious Claw|Evil Blast""".replace('\n', '').split('|')))
# of those, the ones that are fine whenever a deck already leans on that plan (so only cut when isolated)
SOFT_JUNK = set(ids("""Gaia Power|Molten Destruction|Rising Air Current|Luminous Spark|Mystic Plasma Zone|Umiiruka|Burden of the Mighty|
Deck Devastation Virus|Eradicator Epidemic Virus|Birthright|Ancient Rules|Monster Gate|Reasoning|Fires of Doomsday|Justi-Break|
Recurring Nightmare|Dark Factory of Mass Production|Backup Soldier|The A. Forces|Final Attack Orders|Stamping Destruction|Shield Crush|
Waboku|Negate Attack|Threatening Roar|Magical Mallet|Upstart Goblin|Legacy of Yata-Garasu|Reckless Greed|Jar of Greed|
Good Goblin Housekeeping|Accumulated Fortune|Emergency Provisions|Chain Material|Fusion Recovery|De-Fusion|Hero Signal|A Hero Emerges|
My Body as a Shield|Big Bang Shot|Axe of Despair|Black Pendant|Dimension Wall|Draining Shield|Hammer Shot|Twister|Divine Wrath|
Seven Tools of the Bandit|Magic Jammer|Magic Drain|Michizure|Metal Reflect Slime|Interdimensional Matter Transporter|Rush Recklessly|
The Shallow Grave|Soul Release|Tribute to The Doomed|Dark Core|Nobleman of Extermination|Just Desserts|Secret Barrel|Solemn Wishes|
Nightmare's Steelcage|Dark Room of Nightmare|Ookazi|Tremendous Fire|Poison of the Old Man|Meteor of Destruction|Ectoplasmer|
Radiant Mirror Force|Dark Mirror Force|Trap Hole|D.D. Trap Hole|Skull Lair|Card Trader|Hand Destruction""".replace('\n', '').split('|')))

FILL_ST = ids("""Mirror Force|Torrential Tribute|Heavy Storm|Mystical Space Typhoon|Monster Reborn|Premature Burial|Brain Control|
Smashing Ground|Bottomless Trap Hole|Solemn Judgment|Book of Moon|Dimensional Prison|Fissure|Bottomless Trap Hole|Lightning Vortex|
Sakuretsu Armor|Dimensional Prison|Book of Moon|Shrink|Dust Tornado|Enemy Controller|Sakuretsu Armor|Solemn Judgment|
Bottomless Trap Hole|Dimensional Prison|Shrink|Dust Tornado|Enemy Controller""".replace('\n', '').split('|'))
FILL_MON = ids("""Sangan|Cyber Dragon|D.D. Warrior Lady|Cyber Dragon|Spirit Reaper|Exiled Force|Card Trooper|Snipe Hunter|D.D. Assailant|
Caius the Shadow Monarch|Marshmallon|Gene-Warped Warwolf|D.D. Assailant|Mobius the Frost Monarch|Gene-Warped Warwolf|Exiled Force|
Zaborg the Thunder Monarch|Gene-Warped Warwolf|Thestalos the Firestorm Monarch|Caius the Shadow Monarch|D.D. Assailant""".replace('\n', '').split('|'))
CORE = ids("Mirror Force|Torrential Tribute|Heavy Storm|Mystical Space Typhoon|Monster Reborn|Bottomless Trap Hole".split('|'))
POLY = BYNAME['polymerization']
SYNCHROS = ids("Stardust Dragon|Goyo Guardian|Black Rose Dragon|Thought Ruler Archfiend|Red Dragon Archfiend|Colossal Fighter|Magical Android|Goyo Guardian|Stardust Dragon".split('|'))
N = lambda n: BYNAME[n.lower()]
GY_CARDS = {N('Monster Reborn'), N('Premature Burial')}
BACKROW_WIPE = {N('Heavy Storm'), N('Giant Trunade')}
STALL = set(ids("Gravity Bind|Level Limit - Area B|Messenger of Peace|Nightmare's Steelcage|Wave-Motion Cannon|Final Countdown|Destiny Board|Swords of Revealing Light|Wall of Revealing Light|Exodia the Forbidden One|Marshmallon|Spirit Reaper|Solemn Wishes|Dark Room of Nightmare|Stealth Bird|Des Koala|Lava Golem|Secret Barrel|Just Desserts|Ceasefire|Chain Strike|Ookazi|Tremendous Fire|Poison of the Old Man|Meteor of Destruction|Magic Cylinder|Skull Lair".split('|')))
SPECIAL = set(ids('Exodia the Forbidden One|Destiny Board|Final Countdown|Wave-Motion Cannon|Chain Strike|Accumulated Fortune|Exodius the Ultimate Forbidden Lord|Lava Golem|Cyber Jar|Card Destruction'.split('|'))) - {BYNAME['card destruction'], BYNAME['cyber jar']}
ALIAS = {}
for _c, _t in TEXT.items():
    m = re.search(r'treated as "([^"]+)"', _t)
    if m and m.group(1).lower() in BYNAME: ALIAS[_c] = BYNAME[m.group(1).lower()]

def analyse(deck):
    """Per-deck context: links between cards, deck type flags."""
    allc = deck['main'] + deck['extra'] + deck['side']
    present = set(deck['main'] + deck['extra'])
    present_alias = present | {ALIAS[c] for c in present if c in ALIAS}
    names = {c: C[c] for c in present}
    links = collections.Counter()
    for a in present:
        for b in MENTIONS.get(a, ()):
            if b in present_alias:
                links[a] += 1
                for x in present:
                    if x == b or ALIAS.get(x) == b: links[x] += 1
        for arch in ARCH.get(a, ()):
            key = arch.rstrip('s') if arch.endswith('Tokens') else arch
            hit = [x for x in present if x != a and key in names[x]]
            if hit:
                links[a] += 1
                for x in hit: links[x] += 1
    txt = lambda c: TEXT.get(c, '')
    main = deck['main']
    mons = [c for c in main if is_mon(c)]
    rc = collections.Counter(P[c]['race'] for c in mons).most_common(1); ac = collections.Counter(P[c]['attr'] for c in mons).most_common(1)
    race = rc[0][0] if rc and rc[0][1] >= 0.45 * len(mons) and rc[0][1] >= 6 else None
    attr = ac[0][0] if ac and ac[0][1] >= 0.55 * len(mons) and ac[0][1] >= 7 else None
    ctx = dict(race=race, attr=attr, links=links, present=present, present_alias=present_alias,
               normal_support=sum(1 for c in set(main) if 'Normal Monster' in txt(c)) >= 2,
               no_traps=any(C[c] in ('Royal Decree', 'Jinzo') for c in main),
               stall=sum(1 for c in main if c in STALL) >= 5,
               macro=any(C[c] in ('Macro Cosmos', 'Dimensional Fissure', 'Banisher of the Radiance', 'Banisher of the Light') for c in main),
               continuous=sum(1 for c in main if not is_mon(c) and P[c]['sub'] == 4) >= 3,
               tuners=sum(1 for c in main if is_tuner(c)),
               junk_n=sum(1 for c in main if c in JUNK))
    ctx['special'] = ctx['stall'] or any(c in SPECIAL for c in main)
    return ctx

def weak_normal(c):
    p = P[c]
    if p['kind'] != 0x01: return False
    if p['level'] <= 4: return p['atk'] < 1700 and p['df'] < 1900
    if p['level'] <= 6: return p['atk'] < 2300
    return True

def two_tribute(c):
    return is_mon(c) and P[c]['kind'] not in EXTRA and P[c]['level'] >= 7 and 'Special Summon' not in TEXT.get(c, '')[:400] and 'cannot be Normal Summoned' not in TEXT.get(c, '')

def dead(c, ctx):
    m = {x for x in MENTIONS.get(c, ()) if P[x]['kind'] != TOKEN and x != POLY}
    if not m: return False
    if is_mon(c) and 'cannot be Normal Summoned' not in TEXT.get(c, ''): return False
    if m & ctx['present_alias']: return False
    return ctx['links'][c] == 0

def score(c, deck, ctx):
    s = 5.0
    if c in STAPLES: s += 10
    l = ctx['links'][c]
    if l: s += 3 + min(l, 3)
    if c in JUNK: s -= 4
    if is_mon(c):
        if weak_normal(c) and not ctx['normal_support']: s -= 4
        if two_tribute(c) and not l: s -= 2
        if P[c]['kind'] == 0x01 and P[c]['level'] <= 4 and P[c]['atk'] >= 1800: s += 0.5
        if ctx['race'] and P[c]['race'] == ctx['race']: s += 2
        if ctx['attr'] and P[c]['attr'] == ctx['attr']: s += 1.5
        if 'from your Deck' in TEXT.get(c, ''): s += 2                      # searchers / recruiters
    else:
        if P[c]['kind'] == SPELL and P[c]['sub'] == 3 and not l: s -= 1.5      # stray equip spells
    return s

def optimise(deck):
    d = {k: list(v) for k, v in deck.items()}
    why = collections.defaultdict(list)
    def remove(sec, c, reason, n=1):
        for _ in range(n):
            i = len(d[sec]) - 1 - d[sec][::-1].index(c); d[sec].pop(i)
        why[reason].append(c)
    # 1. legalise
    cnt = collections.Counter(d['main'] + d['extra'] + d['side'])
    for c, k in cnt.items():
        over = k - lim(c)
        for sec in ('side', 'main', 'extra'):
            while over > 0 and c in d[sec]: remove(sec, c, 'banlist'); over -= 1
    ctx = analyse(d)
    # 2. junk / dead / weak normals
    for c in list(dict.fromkeys(d['main'])):
        k = d['main'].count(c); l = ctx['links'][c]
        if c in STAPLES: continue
        if dead(c, ctx): remove('main', c, 'needs cards the deck lacks', k); continue
        if c in JUNK and not l and not ctx['special']:
            if c in STALL and ctx['stall']: continue
            if c in SOFT_JUNK and ctx['junk_n'] <= 2 and len(d['main']) <= 40: continue
            remove('main', c, 'weak filler', k); continue
        if is_mon(c) and weak_normal(c) and not l and not ctx['normal_support']:
            remove('main', c, 'weak Normal Monster', k)
    # 3. cap unsupported two-tribute monsters at 3, tributes (lv5+) at 9
    ctx = analyse(d)
    big = [c for c in d['main'] if two_tribute(c) and not ctx['links'][c] and c not in STAPLES]
    for c in sorted(big, key=lambda c: P[c]['atk'])[:max(0, len(big) - 3)]: remove('main', c, 'too many 2-tribute monsters')
    trib = [c for c in d['main'] if is_mon(c) and P[c]['level'] >= 5 and 'Special Summon' not in TEXT.get(c, '')[:400] and 'cannot be Normal Summoned' not in TEXT.get(c, '')]
    for c in sorted(trib, key=lambda c: (score(c, d, ctx), P[c]['atk']))[:max(0, len(trib) - 9)]: remove('main', c, 'too many tribute monsters')
    # 4. trim to 40
    while len(d['main']) > 40:
        ctx = analyse(d)
        mons = sum(1 for c in d['main'] if is_mon(c))
        def key(c):
            s = score(c, d, ctx) - 0.4 * (d['main'].count(c) - 1)
            if is_mon(c): s += 1.5 if mons <= 16 else -1.0 if mons >= 23 else 0
            else: s += 1.5 if len(d['main']) - mons <= 14 else 0
            return s
        c = min(dict.fromkeys(d['main']), key=key)
        if key(c) >= 14: break
        remove('main', c, 'trim to 40')
    # 5. staples: fill to 40, then swap out the weakest non-theme cards for missing core staples
    ctx = analyse(d)
    def can_add(c):
        if d['main'].count(c) + d['side'].count(c) >= lim(c): return False
        if P[c]['kind'] == TRAP and ctx['no_traps']: return False
        if c in BACKROW_WIPE and (ctx['stall'] or ctx['continuous']): return False
        if c in GY_CARDS and ctx['macro']: return False
        return True
    added = []
    def fill_one():
        mons = sum(1 for c in d['main'] if is_mon(c))
        pools = [FILL_MON, FILL_ST] if (mons < 16 and not ctx['stall']) else [FILL_ST, FILL_MON]
        for pool in pools:
            for c in pool:
                if can_add(c) and (pool is FILL_ST or d['main'].count(c) < pool.count(c)) and (pool is FILL_MON or d['main'].count(c) < pool.count(c)):
                    d['main'].append(c); added.append(c); return True
        return False
    while len(d['main']) < 40 and fill_one(): pass
    swaps = 0
    for c in CORE:
        if swaps >= 6 or ctx['special']: break
        if not can_add(c) or d['main'].count(c) >= CORE.count(c): continue
        ctx2 = analyse(d)
        cand = [x for x in dict.fromkeys(d['main']) if x not in added and not ctx2['links'][x] and
                (x in JUNK or (x in STALL and not ctx2['stall'] and x not in STAPLES) or (is_mon(x) and weak_normal(x) and not ctx2['normal_support']))]
        if not cand: break
        x = min(cand, key=lambda x: (score(x, d, ctx2), -d['main'].count(x)))
        remove('main', x, 'swapped for a staple'); d['main'].append(c); added.append(c); swaps += 1
    # 6. extra deck: generic Synchros when the deck runs Tuners
    if ctx['tuners'] >= 2:
        have = sum(1 for c in d['extra'] if P[c]['kind'] in (0x23, 0x25))
        for c in SYNCHROS:
            if have >= 6 or len(d['extra']) >= 15: break
            if d['extra'].count(c) < SYNCHROS.count(c) and d['extra'].count(c) < lim(c): d['extra'].append(c); added.append(c); have += 1
    return d, why, added

def main():
    apply = '--apply' in sys.argv
    sys.stdout.reconfigure(encoding='utf-8')
    stats = collections.Counter(); rem = collections.defaultdict(collections.Counter); addc = collections.Counter()
    report = []; sizes = collections.Counter(); illegal_after = 0
    only = [int(a) for a in sys.argv[1:] if a.isdigit()]
    for i, name, deck, path in all_decks():
        if i in SKIP or (only and i not in only): continue
        new, why, added = optimise(deck)
        sizes[len(new['main'])] += 1
        cnt = collections.Counter(new['main'] + new['extra'] + new['side'])
        if any(k > lim(c) for c, k in cnt.items()): illegal_after += 1
        if new == deck: stats['unchanged'] += 1; continue
        stats['changed'] += 1
        for r, cs in why.items():
            for c in cs: rem[r][c] += 1
        for c in added: addc[c] += 1
        a, b = collections.Counter(deck['main'] + deck['extra']), collections.Counter(new['main'] + new['extra'])
        line = f'- **{i:03d} {name}** ({len(deck["main"])}/{len(deck["extra"])} → {len(new["main"])}/{len(new["extra"])}): ' + \
               'removed ' + (', '.join(f'{k} {C[c]}' for c, k in (a - b).items()) or 'nothing') + '; added ' + (', '.join(f'{k} {C[c]}' for c, k in (b - a).items()) or 'nothing')
        report.append(line)
        if only: print(line); print('   reasons:', {r: [C[c] for c in cs] for r, cs in why.items()})
        if apply:
            hdr = open(path, encoding='utf-8').readline().lstrip('# ').strip()
            open(path, 'w', encoding='utf-8').write(export_decks.fmt(hdr, new['main'], new['extra'], new['side'], C))
    print(dict(stats), 'main sizes after:', sizes.most_common(6), 'still illegal:', illegal_after)
    if not only:
        for r in rem: print(f'\n[{r}] {sum(rem[r].values())} removals:', '; '.join(f'{C[c]} {n}' for c, n in rem[r].most_common(45)))
        print('\n[added]', '; '.join(f'{C[c]} {n}' for c, n in addc.most_common(60)))
    if apply:
        os.makedirs(os.path.join(ROOT, 'changes'), exist_ok=True)
        fn = os.path.join(ROOT, 'changes', f'{datetime.date.today():%Y-%m-%d}_deck_optimization.md')
        open(fn, 'w', encoding='utf-8').write(f'# Deck optimisation pass – {datetime.date.today()}\n\n{stats["changed"]} decks changed by `tools/optimize_decks.py`.\n\n' + '\n'.join(report) + '\n')
        print('wrote', fn)

if __name__ == '__main__':
    main()
