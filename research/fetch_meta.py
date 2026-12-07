import json, subprocess, urllib.parse, os, sys, time
sys.stdout.reconfigure(encoding='utf-8')
fmts = ['trooper', 'zombie', 'perfect-circle', 'dad-return', 'gladiator', 'teledad']
def get(url, out):
    if not os.path.exists(out) or os.path.getsize(out) < 50:
        subprocess.run(['curl', '-s', '-m', '60', '-A', 'Mozilla/5.0', url, '-o', out]); time.sleep(0.3)
    try: return json.load(open(out, encoding='utf-8'))
    except Exception: return None
res = {}
for slug in fmts:
    g = get(f'https://www.formatlibrary.com/api/decks/gallery/{slug}', f'gallery_{slug}.json')
    for d in (g or {}).get('deckTypes', []):
        nm = d['name']; key = nm.lower().replace(' ', '-')
        s = get(f'https://www.formatlibrary.com/api/deckTypes/summary?id={urllib.parse.quote(key)}&format={slug}', f'summary_{slug}__{key}.json')
        if not s or 'mainMonsters' not in s: print('FAIL', slug, nm, str(s)[:100]); continue
        res[(slug, nm)] = s
        print(slug, '|', nm, '|', s.get('percent'), '%', s.get('deckCategory'), '| analyzed', s.get('analyzed'), [k for k in s.keys()][:14])
