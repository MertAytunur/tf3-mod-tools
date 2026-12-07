"""Give every NPC deck exactly ONE forbidden card that suits it (the banlist only binds the player).
  python add_forbidden.py           dry run
  python add_forbidden.py --apply   write decks + changes/<date>_forbidden_pass.md
Skips decks 000-011 (owner's) and decks that already hold a forbidden card. The card replaces one generic "flex" card."""
import sys, os, collections, datetime, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from deckdb import *
import export_decks
sys.stdout.reconfigure(encoding='utf-8')
N = lambda n: BYNAME[n.lower()]
has = lambda n: n.lower() in BYNAME
R = {'Dragon':1,'Zombie':2,'Fiend':3,'Machine':7,'Warrior':15,'Fairy':17,'Spellcaster':18}
LIGHT, DARK = 1, 2
FLEX = [N(x) for x in ['Sakuretsu Armor', 'Dust Tornado', 'Widespread Ruin', 'Magic Cylinder', 'Nobleman of Crossout', 'Swords of Revealing Light',
                       'Shrink', 'Enemy Controller', 'Lightning Vortex', 'Creature Swap', 'Dimensional Prison', 'Bottomless Trap Hole',
                       'Smashing Ground', 'Fissure', 'Book of Moon', 'Compulsory Evacuation Device', 'Rush Recklessly', 'Hammer Shot',
                       'Threatening Roar', 'Waboku', 'Scapegoat', 'Solemn Judgment', 'Trap Hole', 'Draining Shield', 'Negate Attack'] if has(x)]
LOCK = {N(x) for x in ['Gravity Bind', 'Level Limit - Area B', 'Messenger of Peace', 'Final Countdown', 'Destiny Board', 'Exodia the Forbidden One',
                       'Wave-Motion Cannon', 'Chain Strike', "Nightmare's Steelcage", 'Stealth Bird', 'Lava Golem', 'Solemn Wishes', 'Magical Explosion',
                       'Heart of the Underdog', 'Clear World'] if has(x)}
BURN = {N(x) for x in ['Wave-Motion Cannon', 'Chain Strike', 'Stealth Bird', 'Lava Golem', 'Ojama Trio', 'Just Desserts', 'Secret Barrel', 'Ceasefire',
                       'Magic Cylinder', 'Dimension Wall', 'Tremendous Fire', 'Meteor of Destruction', 'Poison of the Old Man', 'Solar Flare Dragon'] if has(x)}
NOTRAP = {N(x) for x in ['Royal Decree', 'Jinzo'] if has(x)}
BANISH = {N(x) for x in ['Macro Cosmos', 'Dimensional Fissure', 'Banisher of the Radiance', 'Banisher of the Light'] if has(x)}
GRAVE_WORDS = ('Dark World', 'Lightsworn', 'Destiny Hero', 'Zombie', 'Dark Armed', 'Infernity', 'Volcanic', 'Elemental Hero')
TRAPS = {'Call of the Haunted', 'Ring of Destruction', 'Imperial Order', 'Time Seal'}

def pool(d):
    """ordered list of (weight, name) suitable for this deck"""
    main = d['main']; mons = [c for c in main if is_mon(c)]; nm = len(mons) or 1
    race = collections.Counter(P[c]['race'] for c in mons); attr = collections.Counter(P[c]['attr'] for c in mons)
    names = ' '.join(C[c] for c in main)
    lock = any(c in LOCK for c in main); burn = sum(c in BURN for c in main) >= 3
    big = sum(1 for c in mons if P[c]['level'] >= 5); bigfus = max([P[c]['atk'] for c in d['extra'] if P[c]['kind'] in (5, 7)] or [0])
    w = collections.Counter()
    w['Pot of Greed'] = 3; w['Graceful Charity'] = 2
    if lock or burn:
        if burn: w['Ring of Destruction'] = 5
        w['Pot of Greed'] = 5; w['Graceful Charity'] = 4
    else:
        for n, k in (('Raigeki', 3), ('Snatch Steal', 3), ('Change of Heart', 3), ("Harpie's Feather Duster", 3), ('Call of the Haunted', 2),
                     ('Ring of Destruction', 2), ('Confiscation', 1), ('Delinquent Duo', 1), ('The Forceful Sentry', 1)): w[n] = k
        if len(mons) <= 15: w['Dark Hole'] = 3
        if big >= 5: w['Snatch Steal'] += 3; w['Change of Heart'] += 3; w['Call of the Haunted'] += 3
        if attr[LIGHT] >= 5 and attr[DARK] >= 5: w['Black Luster Soldier - Envoy of the Beginning'] = 9; w['Chaos Sorcerer'] = 7
        if race[R['Spellcaster']] >= nm * 0.5: w['Breaker the Magical Warrior'] = 8; w['Magician of Faith'] = 3
        if race[R['Fiend']] >= nm * 0.5 or attr[DARK] >= nm * 0.7: w['Witch of the Black Forest'] = 4
        if race[R['Dragon']] >= nm * 0.5 and attr[LIGHT] >= 3 and attr[DARK] >= 3: w['Chaos Emperor Dragon - Envoy of the End'] = 6
    if any(g in names for g in GRAVE_WORDS) or race[R['Zombie']] >= nm * 0.4: w['Graceful Charity'] += 5; w['Painful Choice'] = 3
    if any(c in NOTRAP for c in main):
        for n in TRAPS: w.pop(n, None)
    if any(c in BANISH for c in main):
        for n in ('Call of the Haunted', 'Witch of the Black Forest', 'Painful Choice', 'Chaos Sorcerer', 'Black Luster Soldier - Envoy of the Beginning'): w.pop(n, None)
    return {n: k for n, k in w.items() if has(n) and k > 0}

def pick(i, w, used):
    """weighted, deterministic per deck; a character's decks avoid repeating a card while alternatives remain"""
    fresh = {n: k for n, k in w.items() if n not in used} or w
    top = max(fresh.values()); cand = sorted((n, k) for n, k in fresh.items() if k >= max(2, top - 3) or k == top)
    bag = [n for n, k in cand for _ in range(k)]
    return bag[int(hashlib.md5(f'forbidden{i}'.encode()).hexdigest(), 16) % len(bag)]

OVERRIDE = {37: 'Beckoning Light', 38: 'Beckoning Light', 40: 'Card Destruction', 68: 'Terraforming', 70: 'Upstart Goblin', 71: 'Crystal Abundance',
            72: 'Crystal Abundance', 74: 'Wave-Motion Cannon', 88: 'Rain Storm', 170: 'Giant Trunade', 183: 'Mass Driver', 206: 'Staunch Defender'}
def slot(d, add, i=0):
    cnt = collections.Counter(d['main'])
    for need in (2, 1):                       # surplus copies first, then singles
        for f in FLEX:
            if cnt[f] > need - 1 and not (P[add]['kind'] == TRAP and False): return f
    if i in OVERRIDE: return N(OVERRIDE[i])
    mons = sorted((c for c in cnt if is_mon(c) and lim(c) == 3), key=lambda c: (P[c]['atk'] + P[c]['df'] // 2, C[c]))   # monster-only decks: weakest body
    return mons[0] if mons else None

def main():
    apply = '--apply' in sys.argv
    lines = []; tally = collections.Counter(); skipped = collections.Counter(); used = collections.defaultdict(set)
    for i, name, d, path in all_decks():
        if i <= 11: skipped['owner'] += 1; continue
        if any(lim(c) == 0 for c in d['main'] + d['extra'] + d['side']): skipped['already has one'] += 1; continue
        who = name.rsplit(' ', 1)[0]
        nm = pick(i, pool(d), used[who]); add = N(nm); out = slot(d, add, i)
        if out is None: skipped['no slot'] += 1; lines.append(f'- {i:03d} {name}: SKIPPED, no card to swap out'); continue
        used[who].add(nm); tally[nm] += 1
        lines.append(f'- {i:03d} {name}: +{nm}, -{C[out]}')
        if apply:
            m = list(d['main']); m[len(m) - 1 - m[::-1].index(out)] = add
            hdr = open(path, encoding='utf-8').readline().lstrip('# ').strip()
            open(path, 'w', encoding='utf-8').write(export_decks.fmt(hdr, m, d['extra'], d['side'], C))
    print('\n'.join(lines[:40])); print('...')
    print('cards:', dict(tally.most_common())); print('cut:', collections.Counter(l.split(', -')[1] for l in lines if ', -' in l).most_common(40)); print('skipped:', dict(skipped))
    if apply:
        p = os.path.join(ROOT, 'changes', f'{datetime.date.today()}_forbidden_pass.md')
        open(p, 'w', encoding='utf-8').write('# One forbidden card per NPC deck\n\n' + ', '.join(f'{k} {n}' for n, k in tally.most_common()) + '\n\n' + '\n'.join(lines) + '\n')
        print('wrote', p)

if __name__ == '__main__': main()
