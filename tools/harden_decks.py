"""Make every NPC deck harder (owner, 2026-12-12: "lets make the game a lot harder can we add 4 more forbidden cards to
each npc" / "use my custom banlist for it and do once over for the decks to make them harder").
  python harden_decks.py            dry run (prints a sample and totals)
  python harden_decks.py --apply    write decks/*.txt + changes/<date>_harden_pass.md
  add --manual: only the staple step, only on the decks edited in the deck editor (owner, 2026-12-12: "can you do the
                swaps for manually edited decks"); no forbidden cards are added

Limits come from the owner's custom list (custom_banlist.txt), not the built-in one. NPC decks are not checked against
any list in game (binary notes section 4), so forbidden cards work for them.
Per deck (000-011 are the owner's and never touched):
  1. strengthen: up to 4 weak, off-theme cards (filler, weak Normal Monsters, cards needing cards the deck lacks) are
     swapped for staples, within the custom limits. Decks the owner edited in the deck editor skip this step.
  2. forbidden: 4 different custom-forbidden cards that suit the deck and are not in it yet, each replacing the weakest
     off-theme card of the same kind (monster for monster, spell/trap for spell/trap).
Every deck keeps its size (the deck archive in BOOT.BIN has almost no free bytes)."""
import sys, os, re, collections, datetime, hashlib, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from deckdb import *
import export_decks, ygl
import optimize_decks as od
sys.stdout.reconfigure(encoding='utf-8')

N = lambda n: BYNAME[n.lower()]
CUSTOM = dict(ygl.read_txt(ygl.TXT)[1])
clim = lambda c: CUSTOM.get(c, 3)
FORBIDDEN = {c for c, l in CUSTOM.items() if l == 0}
ADDS_PER_DECK = 4
NEVER = {N('Magical Scientist'), N('Cyber-Stein'), N('Makyura the Destructor'), N('Fiber Jar')}      # combo pieces the AI misplays; Fiber Jar "its not fun" (owner, 2026-12-12)
STAPLE_SWAPS = 4

# custom-forbidden cards an AI deck can use well, with a base weight; the rest (Butterfly Dagger, Cathedral of Nobles,
# Illusion Gate, Last Turn, Exchange of the Spirit, Berserker Soul, Metamorphosis ...) only come in through the theme rules
BASE = {'Pot of Greed': 10, 'Graceful Charity': 8, 'Raigeki': 9, "Harpie's Feather Duster": 9, 'Snatch Steal': 9, 'Change of Heart': 9,
        'Dark Hole': 7, 'Confiscation': 5, 'Delinquent Duo': 6, 'The Forceful Sentry': 5, 'Ring of Destruction': 6, 'Painful Choice': 3,
        'Mirage of Nightmare': 3, 'Sinister Serpent': 3, 'Tribe-Infecting Virus': 5, 'Time Seal': 3, 'Sixth Sense': 2, 'Fiber Jar': 3,
        'Witch of the Black Forest': 3, 'Last Will': 2, 'Makyura the Destructor': 2, 'Imperial Order': 3}
R = {'Dragon': 1, 'Zombie': 2, 'Fiend': 3, 'Machine': 7, 'Warrior': 15, 'Fairy': 17, 'Spellcaster': 18}
LIGHT, DARK = 1, 2
TRAPS_NAMED = {'Ring of Destruction', 'Imperial Order', 'Time Seal', 'Sixth Sense', 'Last Turn', 'Exchange of the Spirit'}
GY_NAMED = {'Painful Choice', 'Witch of the Black Forest', 'Last Will', 'Sinister Serpent', 'Chaos Sorcerer',
            'Black Luster Soldier - Envoy of the Beginning', 'Chaos Emperor Dragon - Envoy of the End'}

def weights(d, ctx):
    main = d['main']; mons = [c for c in main if is_mon(c)]; nm = len(mons) or 1
    race = collections.Counter(P[c]['race'] for c in mons); attr = collections.Counter(P[c]['attr'] for c in mons)
    spells = sum(1 for c in main if P[c]['kind'] == SPELL)
    w = collections.Counter(BASE)
    if ctx['stall'] or ctx['special']:
        for n in ('Raigeki', 'Dark Hole', 'Snatch Steal', 'Change of Heart'): w[n] -= 4
        w['Pot of Greed'] += 3; w['Graceful Charity'] += 3; w['Ring of Destruction'] += 3; w['Sixth Sense'] += 2
    if nm >= 18: w['Dark Hole'] -= 3
    if nm <= 13: w['Dark Hole'] += 3
    if spells >= 12: w['Imperial Order'] = 0
    if attr[LIGHT] >= 5 and attr[DARK] >= 5: w['Black Luster Soldier - Envoy of the Beginning'] = 10; w['Chaos Sorcerer'] = 8
    if race[R['Dragon']] >= nm * 0.4 and attr[LIGHT] >= 3 and attr[DARK] >= 3: w['Chaos Emperor Dragon - Envoy of the End'] = 8
    if race[R['Fiend']] >= nm * 0.5 or attr[DARK] >= nm * 0.7: w['Witch of the Black Forest'] += 4; w['Makyura the Destructor'] += 1
    # Magical Scientist / Cyber-Stein: never (owner, 2026-12-12: "replace it all the ai messes it up")
    if any(g in ' '.join(C[c] for c in main) for g in od_grave()) or race[R['Zombie']] >= nm * 0.4: w['Graceful Charity'] += 4; w['Painful Choice'] += 4
    if ctx['no_traps']:
        for n in TRAPS_NAMED: w.pop(n, None)
    if ctx['macro']:
        for n in GY_NAMED: w.pop(n, None)
    return {N(n): k for n, k in w.items() if k > 0 and n.lower() in BYNAME and N(n) in FORBIDDEN and N(n) not in NEVER}

def od_grave():
    return ('Dark World', 'Lightsworn', 'Destiny Hero', 'Zombie', 'Dark Armed', 'Infernity', 'Volcanic', 'Elemental Hero', 'Gravekeeper')

def pick_forbidden(i, d, ctx, k):
    w = {c: n for c, n in weights(d, ctx).items() if c not in d['main'] and c not in d['extra'] and c not in d['side']}
    rng = random.Random(int(hashlib.md5(f'harden{i}'.encode()).hexdigest(), 16))
    out = []
    while w and len(out) < k:
        bag = [c for c, n in sorted(w.items()) for _ in range(n)]
        c = rng.choice(bag); out.append(c); del w[c]
    return out

STOP = set('the of and a an to from with in on for dragon dragons warrior knight beast lady king queen soldier magician monster card trap hole spell '
           'dark light fire water wind earth great giant little black white red blue green gold golden mystic magic magical twin power force '
           'emissary destruction destroyer guardian master lord ultimate ancient cyber burst armor'.split())
def words(name):
    return {w for w in re.findall(r"[a-z][a-z'\-]+", name.lower()) if len(w) >= 4 and w not in STOP} | \
           {'*roid' for w in re.findall(r'[a-z]+', name.lower()) if w.endswith('roid')}

def theme(d, ctx):
    """cards the forbidden step must not cut: archetype members, Tuners of Synchro decks, searchers/recruiters, linked cards"""
    allc = set(d['main']) | set(d['extra'])
    tok = collections.Counter(w for c in allc for w in words(C[c]))
    arche = {w for w, k in tok.items() if k >= 3}
    synchro = any(P[c]['kind'] in (0x23, 0x25) for c in d['extra'])
    prot = set()
    for c in set(d['main']):
        if ctx['links'][c] or words(C[c]) & arche: prot.add(c)
        elif synchro and is_tuner(c): prot.add(c)
        elif is_mon(c) and 'from your Deck' in TEXT.get(c, ''): prot.add(c)
    return prot

def cut_one(d, want_mon, keep, ctx, prot, cut_before):
    """remove and return the weakest off-theme card of the wanted kind (falls back to the other kind, then staples, then theme)"""
    mons = sum(1 for c in d['main'] if is_mon(c))
    def key(c):
        return od.score(c, d, ctx) - 0.6 * (d['main'].count(c) - 1) + (3 if P[c]['kind'] == 0x01 and P[c]['atk'] >= 1900 else 0)
    base = [c for c in dict.fromkeys(d['main']) if c not in keep and c not in FORBIDDEN and c not in cut_before
            and not (ctx['special'] and (c in od.STALL or c in od.SPECIAL))]
    other_ok = mons >= 15 if not want_mon else mons <= 22
    tiers = [lambda c: c not in prot and c not in od.STAPLES and is_mon(c) == want_mon,
             lambda c: c not in prot and c not in od.STAPLES and other_ok,
             lambda c: c not in prot and is_mon(c) == want_mon,
             lambda c: c not in prot,
             lambda c: is_mon(c) == want_mon and d['main'].count(c) >= 2,
             lambda c: True]
    for t in tiers:
        cand = [c for c in base if t(c)]
        if cand:
            c = min(cand, key=lambda c: (key(c), C[c]))
            j = len(d['main']) - 1 - d['main'][::-1].index(c); d['main'].pop(j); return c
    return None

STAPLE_ORDER = [N(x) for x in ['Mirror Force', 'Torrential Tribute', 'Heavy Storm', 'Monster Reborn', 'Brain Control', 'Mystical Space Typhoon',
                               'Bottomless Trap Hole', 'Solemn Judgment', 'Premature Burial', 'Smashing Ground', 'Dimensional Prison',
                               'Book of Moon', 'Crush Card Virus', 'Trap Dustshoot', 'Enemy Controller', 'Lightning Vortex', 'Sakuretsu Armor']]
MON_ORDER = [N(x) for x in ['Sangan', 'Cyber Dragon', 'D.D. Warrior Lady', 'Exiled Force', 'Card Trooper', 'Spirit Reaper', 'Snipe Hunter',
                            'D.D. Assailant', 'Gene-Warped Warwolf']]

def staple_pass(d, ctx, added):
    def can(c):
        if d['main'].count(c) + d['side'].count(c) >= clim(c): return False
        if P[c]['kind'] == TRAP and ctx['no_traps']: return False
        if c in od.BACKROW_WIPE and (ctx['stall'] or ctx['continuous']): return False
        if c in od.GY_CARDS and ctx['macro']: return False
        return True
    swaps = []
    for _ in range(STAPLE_SWAPS):
        ctx = od.analyse(d)
        weak = [x for x in dict.fromkeys(d['main']) if x not in added and x not in FORBIDDEN and not ctx['links'][x] and x not in od.STAPLES and
                (x in od.JUNK or od.dead(x, ctx) or (is_mon(x) and od.weak_normal(x) and not ctx['normal_support']))
                and not (ctx['special'] and (x in od.STALL or x in od.SPECIAL))
                and not (x in od.SOFT_JUNK and ctx['links'][x])]
        if not weak: break
        x = min(weak, key=lambda x: (od.score(x, d, ctx), -d['main'].count(x), C[x]))
        mons = sum(1 for c in d['main'] if is_mon(c)) - is_mon(x)
        pools = [MON_ORDER, STAPLE_ORDER] if mons < 14 and not ctx['stall'] else [STAPLE_ORDER, MON_ORDER]
        new = next((c for pool in pools for c in pool if can(c)), None)
        if new is None: break
        j = len(d['main']) - 1 - d['main'][::-1].index(x); d['main'][j] = new; added.add(new); swaps.append((x, new))
    return swaps

def hand_edited():
    txt = open(os.path.join(ROOT, 'CHANGELOG.md'), encoding='utf-8').read()
    return {int(m) for m in re.findall(r'^- \d\d:\d\d deck (\d{3}) ', txt, re.M)}

def main():
    apply = '--apply' in sys.argv
    manual = hand_edited(); only_manual = '--manual' in sys.argv
    lines = []; addf = collections.Counter(); cutf = collections.Counter(); st_in = collections.Counter(); st_out = collections.Counter(); short = 0
    for i, name, deck, path in all_decks():
        if i <= 11 or (only_manual and i not in manual): continue
        d = {k: list(v) for k, v in deck.items()}; size = len(d['main'])
        added = set(); ctx = od.analyse(d)
        swaps = staple_pass(d, ctx, added) if only_manual or i not in manual else []
        ctx = od.analyse(d)
        picks = [] if only_manual else pick_forbidden(i, d, ctx, ADDS_PER_DECK)
        if len(picks) < ADDS_PER_DECK and not only_manual: short += 1
        cuts = []; prot = theme(d, ctx)
        for c in picks:
            out = cut_one(d, is_mon(c), added | set(picks), ctx, prot, set(cuts))
            if out is None: break
            d['main'].append(c); added.add(c); cuts.append(out); ctx = od.analyse(d)
        assert len(d['main']) == size
        for x, n in swaps: st_out[C[x]] += 1; st_in[C[n]] += 1
        for c in picks[:len(cuts)]: addf[C[c]] += 1
        for c in cuts: cutf[C[c]] += 1
        if any(c in prot for c in cuts): cutf['(theme card, no other choice)'] += 1
        line = f'- {i:03d} {name}:' if only_manual else f'- {i:03d} {name}: forbidden +' + ', +'.join(C[c] for c in picks[:len(cuts)]) + ' (cut ' + ', '.join(C[c] for c in cuts) + ')'
        if swaps: line += '; staples ' + ', '.join(f'{C[x]} -> {C[n]}' for x, n in swaps)
        elif only_manual: line = f'- {i:03d} {name}: no weak off-theme cards to swap'
        elif i in manual: line += '; staple step skipped (edited by hand)'
        lines.append(line)
        if apply:
            hdr = open(path, encoding='utf-8').readline().lstrip('# ').strip()
            m = sorted(d['main'], key=lambda c: (deck['main'].index(c) if c in deck['main'] else 999))
            open(path, 'w', encoding='utf-8').write(export_decks.fmt(hdr, m, d['extra'], d['side'], C))
    print('\n'.join(lines[:25])); print('...')
    print('\nforbidden added:', dict(addf.most_common())); print('\ncut for forbidden:', cutf.most_common(40))
    print('\nstaples in:', dict(st_in.most_common())); print('\nstaples out:', st_out.most_common(40))
    print(f'\n{len(lines)} decks; {sum(addf.values())} forbidden cards added; {sum(st_in.values())} staple swaps; decks with < {ADDS_PER_DECK} picks: {short}; hand-edited (no staple step): {len([i for i in manual if i > 11])}')
    if apply:
        p = os.path.join(ROOT, 'changes', f'{datetime.date.today()}_harden_pass{"_manual" if only_manual else ""}.md')
        if only_manual: open(p, 'w', encoding='utf-8').write('# Staple step on the hand-edited NPC decks\n\n' + '\n'.join(lines) + '\n')
        else: open(p, 'w', encoding='utf-8').write(f'# Harder NPC decks: +{ADDS_PER_DECK} forbidden (custom list) and a staple pass\n\n'
                                             'Forbidden added: ' + ', '.join(f'{k} {n}' for n, k in addf.most_common()) + '\n\n' + '\n'.join(lines) + '\n')
        print('wrote', p)

if __name__ == '__main__': main()
