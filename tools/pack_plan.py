"""Decide which normal pack + rarity tier each special-only / pack-less card is added to. Writes pack_plan.json and a report."""
import sys, os, json, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import packs
from deckdb import *
sys.stdout.reconfigure(encoding='utf-8')
b = open(os.path.join(ROOT, 'extracted', 'PSP_GAME', 'SYSDIR', 'BOOT.BIN'), 'rb').read()
PK = packs.load(b)
SPECIAL = {33, 34, 44, 45, 46, 47}
SKIP = SPECIAL | {23, 39, 41, 42}          # not used as destinations
dest = [p for p in PK if p['i'] not in SKIP]
inpack = collections.defaultdict(dict)     # card -> {pack: tier}
for p in PK:
    for k, t in enumerate(p['tiers']):
        for c in t['ids']: inpack[c][p['i']] = k
real = [c for c in C if P[c]['kind'] != TOKEN]
todo = [c for c in real if not (set(inpack.get(c, {})) - SPECIAL)]
todo = [c for c in todo if not ({44, 45, 46} & set(inpack.get(c, {})))]      # owner: packs 44/45 (open from the start) and 46 (unchanged) keep their cards to themselves
# profile of each destination pack
prof = {}
for p in dest:
    ids = [c for t in p['tiers'] for c in t['ids']]
    mons = [c for c in ids if is_mon(c)]
    prof[p['i']] = dict(ids=set(ids), n=len(ids), mon=len(mons) / len(ids), spell=sum(P[c]['kind'] == SPELL for c in ids) / len(ids),
                        trap=sum(P[c]['kind'] == TRAP for c in ids) / len(ids),
                        race=collections.Counter(P[c]['race'] for c in mons), attr=collections.Counter(P[c]['attr'] for c in mons), nm=max(1, len(mons)),
                        extra=sum(P[c]['kind'] in EXTRA for c in ids) / len(ids))
def linked(c, ids):
    n = 0
    for x in ids:
        if c in MENTIONS.get(x, ()) or x in MENTIONS.get(c, ()): n += 1
        for a in ARCH.get(x, ()):
            if a in C[c]: n += 1
        for a in ARCH.get(c, ()):
            if a in C[x]: n += 1
    return n
load = collections.Counter(); plan = {}; why = {}
order = sorted(todo, key=lambda c: -sum(linked(c, prof[i]['ids']) for i in prof))     # most theme-bound cards first
modified = set()
for c in order:
    best = None
    src = inpack.get(c, {})
    tier = 3 if not src else max(src[q] for q in src if q != 34) if set(src) - {34} else src[34]   # rarity it had in its special pack; pack-less cards = top tier
    if tier == 0:            # owner: all Common-rarity additions go to the 50 DP vanilla pack (23, Simple is Best)
        plan[c] = (23, 0); load[23] += 1; why[c] = 0; modified.add((23, 0)); continue
    for i, pr in prof.items():
        s = 0.0; l = linked(c, pr['ids'])
        s += min(l, 4) * 6
        k = P[c]['kind']
        if k == SPELL: s += 8 * pr['spell']
        elif k == TRAP: s += 8 * pr['trap']
        else:
            s += 5 * pr['race'][P[c]['race']] / pr['nm'] + 3 * pr['attr'][P[c]['attr']] / pr['nm'] + 2 * pr['mon']
            if k in EXTRA: s += 4 * pr['extra']
        s -= 0.25 * load[i]                                   # spread the additions
        if (i, tier) not in modified: s -= PK[i]['tiers'][tier]['n'] * 0.08      # relocating a big list costs scarce space
        if best is None or s > best[0]: best = (s, i, l)
    _, i, l = best
    plan[c] = (i, tier); load[i] += 1; why[c] = l; modified.add((i, tier))
# ---- owner overrides (2026-12-07) ----
# The Psychic cards were Commons of special pack 44 and no normal pack is Psychic-themed; the Synchro-era pack 39
# "Spice Up Your Deck" is their home. Emergency Teleport goes there as an Ultra Rare (39 only has Common/Ultra lists).
ET = BYNAME['emergency teleport']
for c in list(plan):
    if plan[c][0] != 23: continue
    psychic = (is_mon(c) and P[c]['race'] == 21) or 'Psychic' in TEXT.get(c, '')
    if c == ET: plan[c] = (39, 3)
    elif psychic: plan[c] = (39, 0)
    elif P[c]['kind'] == SPELL: plan[c] = (1, 0)       # remaining spells -> Beginner Spells
    elif P[c]['kind'] == TRAP: plan[c] = (2, 0)        # remaining traps  -> Beginner Traps
load = collections.Counter(i for i, t in plan.values())
json.dump({str(c): v for c, v in plan.items()}, open(os.path.join(HERE, 'pack_plan.json'), 'w'))
by = collections.defaultdict(lambda: collections.defaultdict(list))
for c, (i, t) in plan.items(): by[i][t].append(c)
TN = ['Common', 'Rare', 'Super Rare', 'Ultra Rare']
lines = ['# Pack additions', '', f'{len(plan)} cards that were in no pack, or only in special packs (33, 34, 44–47), are added to normal packs. Nothing is removed from any pack.', '']
for p in PK:
    if p['i'] not in by: continue
    lines.append(f"## Pack {p['i']:02d} – {p['name']} ({p['price']} DP) +{sum(len(v) for v in by[p['i']].values())}")
    for t in range(4):
        if by[p['i']][t]: lines.append(f"- {TN[t]} ({p['tiers'][t]['n']} → {p['tiers'][t]['n'] + len(by[p['i']][t])}): " + ', '.join(sorted(C[c] for c in by[p['i']][t])))
    lines.append('')
open(os.path.join(ROOT, 'changes', '2026-12-07_pack_additions.md'), 'w', encoding='utf-8').write('\n'.join(lines))
tiers_mod = sum(1 for i in by for t in by[i] if by[i][t]); newsize = sum((PK[i]['tiers'][t]['n'] + len(by[i][t]) + 1) // 2 * 4 for i in by for t in by[i] if by[i][t])
free = sum((t['n'] + 1) // 2 * 4 for t in PK[34]['tiers'])
print('cards to place:', len(todo), '| tiers modified:', tiers_mod, '| bytes needed for relocated tiers:', newsize, '| bytes freed by merging Checkered Flag 1 into 2:', free)
print('by tier:', collections.Counter(t for i, t in plan.values()), '| per pack:', sorted(load.items()))
for nm in ['Pot of Greed', 'Monster Reborn', 'Raigeki', 'Il Blud', 'Elemental Hero Air Neos', 'Miracle Contact', 'Toon Kingdom', 'Obelisk the Tormentor', 'Fossil Tusker', 'Dark Hole', 'Toy Emperor', 'Maiden in Love', 'Gradius', 'Load of Darkness', 'Archfiend Matador', 'Change of Heart']:
    c = BYNAME[nm.lower()]
    if c not in plan: continue
    i, t = plan[c]; print(f'  {nm} -> pack {i} {PK[i]["name"]} [{TN[t]}] (links {why[c]})')
