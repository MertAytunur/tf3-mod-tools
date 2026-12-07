import json, glob, os, re, sys, collections
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'D:/PSP/TF3_mod/tools')
import cards
C = cards.load()
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
G = {norm(v): k for k, v in C.items()}
ban = {int(k): v for k, v in json.load(open(r'D:/PSP/TF3_mod/tools/banlist_ids.json')).items()}
missing = collections.Counter()
def lookup(name):
    n = norm(name)
    if n in G: return G[n]
    for a, b in (('disc', 'disk'), ('hero', 'hero'),):
        if n.replace(a, b) in G: return G[n.replace(a, b)]
    return None
def avg(e):
    return (e.get('oneCopyPercent', 0) + 2 * e.get('twoCopyPercent', 0) + 3 * e.get('threeCopyPercent', 0)) / 100
out = {}; lines = []
order = ['teledad', 'gladiator', 'dad-return', 'perfect-circle', 'zombie', 'trooper']
staples = collections.defaultdict(float); tot = collections.defaultdict(float)
for fmt in order:
    for p in sorted(glob.glob(f'formatlibrary/summary_{fmt}__*.json')):
        s = json.load(open(p, encoding='utf-8'))
        if 'mainMonsters' not in s: continue
        pct = s.get('percent'); pctv = float(str(pct).replace('<', '') or 0) if pct is not None else 0
        deck = {'format': fmt, 'type': s['deckType'], 'percent': pct, 'category': s.get('deckCategory'), 'main': [], 'extra': []}
        for sec, keys in (('main', ['mainMonsters', 'mainSpells', 'mainTraps']), ('extra', ['extraMonsters'])):
            for k in keys:
                for e in s.get(k) or []:
                    a = avg(e); cid = lookup(e['cardName'])
                    if cid is None: missing[e['cardName']] += 1
                    deck[sec].append({'name': e['cardName'], 'avg': round(a, 2), 'id': cid, 'limit': ban.get(cid, 3) if cid else None, 'kind': k})
                    if sec == 'main' and k != 'mainMonsters' or (sec == 'main' and a > 0):
                        pass
        out[f'{fmt}/{s["deckType"]}'] = deck
        for e in deck['main']:
            staples[e['name']] += pctv * min(e['avg'], 3); 
        tot[fmt] += pctv
json.dump(out, open('meta_decks.json', 'w', encoding='utf-8'), indent=1)
# report
with open('meta_report.md', 'w', encoding='utf-8') as f:
    f.write('# Tournament archetype breakdowns (formatlibrary.com) vs Tag Force 3 pool/banlist\n\nLegend: `x2.4` = average copies in tournament lists; **[NOT IN GAME]**; (F)=forbidden in TF3, (L1)/(L2)=limited/semi in TF3.\n')
    for key, d in out.items():
        f.write(f'\n## {d["format"]} — {d["type"]} ({d["percent"]}% of format, {d["category"]})\n')
        for sec in ('main', 'extra'):
            ents = sorted([e for e in d[sec] if e['avg'] >= 0.3], key=lambda e: (e['kind'], -e['avg']))
            f.write(f'**{sec}:** ' + '; '.join(f"{e['name']} x{e['avg']:.1f}" + ('' if e['id'] else ' **[NOT IN GAME]**') + ({0: ' (F)', 1: ' (L1)', 2: ' (L2)'}.get(e['limit'], '') if e['id'] else '') for e in ents) + '\n\n')
print('archetype breakdowns:', len(out))
print('cards in tournament lists but NOT in game:', len(missing))
print(sorted(missing.items(), key=lambda x: -x[1])[:70])
