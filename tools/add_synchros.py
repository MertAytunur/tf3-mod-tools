"""Add a small type-matched Tuner package + generic Synchro Extra deck to beatdown-style decks that have none.
  python add_synchros.py           dry run
  python add_synchros.py --apply   write decks + changes/<date>_synchro_pass.md
Rules: skip decks 000-011 (owner's), decks that already run Tuners, stall/burn/alt-win/lock decks, singleton decks,
decks without a Tuner of their own main monster type, and decks without 2 generic "flex" cards to swap out."""
import sys, os, collections, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from deckdb import *
import export_decks
sys.stdout.reconfigure(encoding='utf-8')
N = lambda n: BYNAME[n.lower()]
R = {'Dragon':1,'Zombie':2,'Fiend':3,'Pyro':4,'Sea Serpent':5,'Rock':6,'Machine':7,'Fish':8,'Dinosaur':9,'Insect':10,'Beast':11,'Beast-Warrior':12,'Plant':13,'Aqua':14,'Warrior':15,'Winged Beast':16,'Fairy':17,'Spellcaster':18,'Thunder':19,'Reptile':20,'Psychic':21}
RN = {v: k for k, v in R.items()}
TUNER = {  # dominant race -> tuner (same type, so the deck's type support still applies)
    R['Zombie']: 'Plaguespreader Zombie', R['Warrior']: 'Tune Warrior', R['Beast']: 'X-Saber Airbellum', R['Beast-Warrior']: 'X-Saber Airbellum',
    R['Fiend']: 'Dark Resonator', R['Dragon']: 'Magna Drago', R['Machine']: 'Genex Controller', R['Winged Beast']: 'Soldier of Mist Valley',
    R['Aqua']: 'Practitioner of the Ice Barrier', R['Sea Serpent']: 'Ice Blast User Rice', R['Plant']: 'Nettles', R['Spellcaster']: 'Flamvell Magical',
    R['Psychic']: 'Krebons', R['Pyro']: 'Flamvell Archer'}
LIGHT_WARRIOR = 'Chaos-End Master'
FLEX = [N(x) for x in ['Sakuretsu Armor', 'Dust Tornado', 'Enemy Controller', 'Shrink', 'Widespread Ruin', 'Magic Cylinder', 'Lightning Vortex',
                       'Nobleman of Crossout', 'Swords of Revealing Light', 'Dimensional Prison', 'Bottomless Trap Hole', 'Fissure', 'Book of Moon', 'Creature Swap']]
KEEP1 = {N('Dimensional Prison'), N('Bottomless Trap Hole'), N('Book of Moon'), N('Fissure')}     # only surplus copies of these are flex
BLOCK = [N(x) for x in ['Gravity Bind', 'Level Limit - Area B', 'Messenger of Peace', 'Final Countdown', 'Destiny Board', 'Exodia the Forbidden One',
                        'Wave-Motion Cannon', 'Chain Strike', 'Nightmare\'s Steelcage', 'Stealth Bird', 'Lava Golem', 'Solemn Wishes', 'Magical Explosion',
                        'Vanity\'s Fiend', 'Royal Oppression', 'Thunder King Rai-Oh', 'Fossil Dyna Pachycephalo', 'Jowgen the Spiritualist', 'Clear World',
                        'Heart of the Underdog', 'Supercharge', 'Skill Drain', 'Huge Revolution', 'Uria, Lord of Searing Flames', 'Hamon, Lord of Striking Thunder', 'Raviel, Lord of Phantasms']
         if x.lower() in BYNAME]
SYN = {5: ['Magical Android', 'Ally of Justice - Catastor'], 6: ['Goyo Guardian', 'Brionac, Dragon of the Ice Barrier', 'Goyo Guardian', 'Gaia Knight, the Force of Earth'],
       7: ['Black Rose Dragon', 'Black Rose Dragon'], 8: ['Stardust Dragon', 'Red Dragon Archfiend', 'Thought Ruler Archfiend', 'Colossal Fighter', 'Stardust Dragon'], 9: ['Mist Wurm']}

def plan(d):
    main = d['main']
    if any(is_tuner(c) for c in main) or any(P[c]['kind'] in (0x23, 0x25) for c in d['extra']): return None, 'already Synchro'
    if any(c in BLOCK for c in main): return None, 'stall/lock/alt-win'
    mons = [c for c in main if is_mon(c)]
    if len(mons) < 15 or len(mons) > 26: return None, 'monster count'
    if max(collections.Counter(main).values()) == 1: return None, 'singleton deck'
    rc = collections.Counter(P[c]['race'] for c in mons).most_common(1)[0]
    if rc[1] < 0.5 * len(mons): return None, 'no dominant type'
    race = rc[0]; tn = TUNER.get(race)
    if race == R['Warrior'] and collections.Counter(P[c]['attr'] for c in mons if P[c]['race'] == race).most_common(1)[0][0] == 1: tn = LIGHT_WARRIOR
    if race == R['Fairy']: return None, 'no Fairy tuner worth running'
    if not tn: return None, f'no {RN.get(race)} tuner'
    t = N(tn); tl = P[t]['level']
    lows = [c for c in mons if P[c]['level'] <= 4]
    if len(lows) < 10: return None, 'too few low-level monsters'
    if t == N('Plaguespreader Zombie') and False: pass
    # two flex cards to swap out
    out = []; cnt = collections.Counter(main)
    for f in FLEX:
        while len(out) < 2 and cnt[f] > (1 if f in KEEP1 else 0): out.append(f); cnt[f] -= 1
    if len(out) < 2: return None, 'no flex slots'
    levels = collections.Counter(P[c]['level'] for c in lows)
    reach = collections.Counter()
    for l, k in levels.items():
        if 5 <= tl + l <= 9: reach[tl + l] += k
        for l2, k2 in levels.items():
            if 5 <= tl + l + l2 <= 9: reach[tl + l + l2] += min(k, k2) / 3
    room = 15 - len(d['extra']); add = []
    if t == N('Plaguespreader Zombie'): add += [N('Doomkaiser Dragon'), N('Revived King Ha Des')]
    order = sorted(reach, key=lambda L: -reach[L])
    i = 0
    while len(add) < min(room, 9) and i < 6:
        for L in order:
            pool = SYN.get(L, [])
            if i < len(pool) and len(add) < min(room, 9):
                c = N(pool[i])
                if add.count(c) + d['extra'].count(c) < 2: add.append(c)
        i += 1
    if len(add) < 3: return None, 'no Extra room'
    return (t, out, add[:room], RN[race]), None

def main():
    apply = '--apply' in sys.argv
    skipped = collections.Counter(); lines = []; done = collections.Counter(); tcount = collections.Counter()
    decks = [x for x in all_decks() if x[0] > 11]
    # at most ONE deck per character: the one with the most low-level monsters of its main type
    best = {}
    for i, name, d, path in decks:
        pl, why = plan(d)
        if not pl: skipped[why.split(' ')[0] + ' ' + ' '.join(why.split(' ')[1:3])] += 1; continue
        if name == 'unnamed': continue
        ch = name.rsplit(' ', 1)[0]
        fit = sum(1 for c in d['main'] if is_mon(c) and P[c]['level'] <= 4 and RN.get(P[c]['race']) == pl[3])
        if ch not in best or fit > best[ch][0]: best[ch] = (fit, i)
    chosen = {v[1] for v in best.values()}
    key = lambda d: (tuple(sorted(d['main'])), tuple(sorted(d['extra'])))
    chosen_lists = {key(d) for i, n, d, p in decks if i in chosen}
    individual = {486, 487, 488, 522, 523, 528, 549, 554, 564, 569, 579, 589, 594, 595, 626, 627, 628}
    for i, name, d, path in decks:
        if not (i in chosen or (name == 'unnamed' and (key(d) in chosen_lists or i in individual))): continue
        pl, why = plan(d)
        if not pl: continue
        t, out, add, race = pl
        new = {'main': list(d['main']), 'extra': d['extra'] + add, 'side': list(d['side'])}
        for c in out: new['main'].remove(c)
        new['main'] += [t, t]
        cnt = collections.Counter(new['main'] + new['extra'] + new['side'])
        assert len(new['main']) == 40 and len(new['extra']) <= 15 and all(k <= lim(c) for c, k in cnt.items()), (i, name)
        done[race] += 1; tcount[C[t]] += 1
        lines.append(f'- **{i:03d} {name}** ({race}) — main: -' + ', -'.join(C[c] for c in out) + f', +2 {C[t]}; extra: +' + ', +'.join(f'{k} {C[c]}' for c, k in collections.Counter(add).items()))
        if apply:
            hdr = open(path, encoding='utf-8').readline().lstrip('# ').strip()
            open(path, 'w', encoding='utf-8').write(export_decks.fmt(hdr, new['main'], new['extra'], new['side'], C))
    print('decks gaining Synchros:', sum(done.values()), dict(done)); print('tuners:', dict(tcount)); print('skipped:', dict(skipped))
    print('\n'.join(lines[:6]))
    if apply:
        fn = os.path.join(ROOT, 'changes', f'{datetime.date.today()}_synchro_pass.md')
        open(fn, 'w', encoding='utf-8').write(f'# Synchro pass – {datetime.date.today()}\n\n{len(lines)} decks received 2 Tuners of their own monster type (replacing 2 generic flex cards) and generic Synchros in the Extra Deck.\n\n' + '\n'.join(lines) + '\n')
        print('wrote', fn)
main()
