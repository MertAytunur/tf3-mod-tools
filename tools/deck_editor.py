"""Tag Force 3 deck editor - local web UI.  Run:  python deck_editor.py   (opens http://127.0.0.1:8733)"""
import sys, os, re, json, glob, struct, subprocess, datetime, collections, webbrowser, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, export_decks, build, ygl
ROOT = os.path.abspath(os.path.join(HERE, '..'))
PORT = 8733
C = cards.load()
BYNAME = {v.lower(): k for k, v in C.items()}
BAN = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'banlist_ids.json'))).items()}
EXTRA_KINDS = {0x05, 0x07, 0x23, 0x25}

def card_texts():
    """Effect text decoded from the game (tools/card_text.json); $mNNNN references become card names."""
    try: raw = json.load(open(os.path.join(HERE, 'card_text.json'), encoding='utf-8'))
    except Exception: return {}
    ref = lambda m: C.get(int(m.group(1)), '?')
    return {k: re.sub(r'\$m(\d+)', ref, v).replace(chr(13) + chr(10), chr(10)).replace(chr(13), chr(10)).strip() for k, v in raw.items()}
TEXTS = card_texts()

def card_table():
    prop = open(os.path.join(cards.D, 'CARD_Prop.bin'), 'rb').read()
    out = []; seen = set()
    for i in range(1, len(prop) // 8):
        a, b = struct.unpack_from('<II', prop, i * 8)
        cid = a & 0x3fff; kind = b & 0x3f
        if kind == 0x15 or cid in seen: continue
        seen.add(cid)
        out.append([cid, C[cid], kind, b >> 6 & 0xf, b >> 17 & 0x1f, b >> 10 & 0xf, (a >> 14 & 0x1ff) * 10, (a >> 23) * 10, b >> 14 & 7, BAN.get(cid, 3)])
    return out
CARDS = card_table()
KIND = {c[0]: c[2] for c in CARDS}

def deck_file(i, sub='decks'):
    g = glob.glob(os.path.join(ROOT, sub, f'{i:03d} *.txt'))
    return g[0] if g else None

def read_deck(i, sub='decks'):
    p = deck_file(i, sub)
    return build.parse_txt(p, C, BYNAME) if p else None

def problems(d):
    out = []
    if not 40 <= len(d['main']) <= 80: out.append(f'main deck has {len(d["main"])} cards (needs 40-80)')
    if len(d['side']) > 15: out.append(f'side deck has {len(d["side"])} cards (max 15)')
    for cid, k in collections.Counter(d['main'] + d['extra'] + d['side']).items():
        lim = BAN.get(cid, 3)
        if 0 < lim < k: out.append(f'{C[cid]}: {k} copies (limit {lim})')   # forbidden cards are not flagged (owner, 2026-12-12)
    for cid in set(d['main'] + d['side']):
        if KIND.get(cid) in EXTRA_KINDS and cid in d['main']: out.append(f'{C[cid]} is a Fusion/Synchro in the main deck')
    for cid in set(d['extra']):
        if KIND.get(cid) not in EXTRA_KINDS: out.append(f'{C[cid]} is not a Fusion/Synchro but is in the extra deck')
    return out

def deck_index():
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'decks', '*.txt'))):
        fn = os.path.basename(p); i = int(fn[:3])
        d = build.parse_txt(p, C, BYNAME); o = read_deck(i, 'decks_original')
        out.append({'id': i, 'name': fn[4:-4], 'main': len(d['main']), 'extra': len(d['extra']), 'side': len(d['side']),
                    'modified': d != o, 'problems': len(problems(d))})
    return out

def log_change(i, name, old, new):
    lines = []
    for sec in ('main', 'extra', 'side'):
        a, b = collections.Counter(old[sec]), collections.Counter(new[sec])
        add = [f'+{k} {C[c]}' for c, k in (b - a).items()]; rem = [f'-{k} {C[c]}' for c, k in (a - b).items()]
        if add or rem: lines.append(f'{sec}: ' + ', '.join(rem + add))
    if not lines: return
    entry = f'- {datetime.datetime.now():%H:%M} deck {i:03d} {name} ({len(new["main"])}/{len(new["extra"])}/{len(new["side"])}) — ' + '; '.join(lines) + '\n'
    p = os.path.join(ROOT, 'CHANGELOG.md'); txt = open(p, encoding='utf-8').read()
    day = f'## {datetime.date.today():%Y-%m-%d}'; head = '### Deck edits (deck editor)'
    if day not in txt:
        k = txt.find('\n## '); k = len(txt) if k < 0 else k + 1
        txt = txt[:k] + f'{day}\n\n{head}\n\n' + txt[k:]
    k = txt.index(day)
    nxt = txt.find('\n## ', k + 1); nxt = len(txt) if nxt < 0 else nxt
    if head not in txt[k:nxt]:
        e = txt.index('\n', k) + 1
        txt = txt[:e] + f'\n{head}\n' + entry + txt[e:]
    else:
        e = txt.index('\n', txt.index(head, k)) + 1
        txt = txt[:e] + entry + txt[e:]
    open(p, 'w', encoding='utf-8').write(txt)

def log_build(out):
    p = os.path.join(ROOT, 'CHANGELOG.md'); txt = open(p, encoding='utf-8').read()
    first = out.strip().splitlines()[0] if out.strip() else ''
    day = f'## {datetime.date.today():%Y-%m-%d}'
    if day not in txt:
        k = txt.find('\n## '); k = len(txt) if k < 0 else k + 1
        txt = txt[:k] + f'{day}\n\n' + txt[k:]
    e = txt.index('\n', txt.index(day)) + 1
    txt = txt[:e] + f'\n- {datetime.datetime.now():%H:%M} rebuilt `TF3_mod_stable.iso` from deck editor: {first}\n' + txt[e:]
    open(p, 'w', encoding='utf-8').write(txt)

def banlist_state():
    try: name, pairs = ygl.read_txt(ygl.TXT)
    except FileNotFoundError: name, pairs = 'Custom', []
    lists = {'2008/03 (built-in)': BAN}
    for p in sorted(glob.glob(os.path.join(ygl.SAVE, 'YGTF*.YGL'))):
        try:
            key, names, prs, _ = ygl.decode(open(p, 'rb').read())
            if key != 0x5446: lists[f'{names[0]} ({os.path.basename(p)})'] = {c: l for c, l in prs}
        except Exception: pass
    return {'name': name, 'limits': {c: l for c, l in pairs}, 'presets': lists, 'save_dir': ygl.SAVE}

def save_banlist(body):
    name = re.sub(r'[\r\n]', ' ', str(body.get('name') or 'Custom')).strip()[:40] or 'Custom'
    new = {int(k): int(v) for k, v in body.get('limits', {}).items() if int(v) in (0, 1, 2)}
    bad = [c for c in new if c not in C]
    if bad: raise ValueError(f'unknown card ids {bad[:5]}')
    try: old = dict(ygl.read_txt(ygl.TXT)[1])
    except FileNotFoundError: old = {}
    ygl.write_txt(name, new); out, _, pairs = ygl.install()
    T = ['forbidden', 'limited', 'semi-limited', 'unlimited']
    diff = [f'{C[c]}: {T[old.get(c, 3)]} -> {T[new.get(c, 3)]}' for c in sorted(set(old) | set(new), key=lambda c: C[c]) if old.get(c, 3) != new.get(c, 3)]
    if diff:
        p = os.path.join(ROOT, 'CHANGELOG.md'); txt = open(p, encoding='utf-8').read(); day = f'## {datetime.date.today():%Y-%m-%d}'
        if day not in txt:
            k = txt.find('\n## '); k = len(txt) if k < 0 else k + 1
            txt = txt[:k] + f'{day}\n\n' + txt[k:]
        e = txt.index('\n', txt.index(day)) + 1
        txt = txt[:e] + f'\n- {datetime.datetime.now():%H:%M} custom banlist "{name}" saved from the banlist editor ({len(pairs)} entries): ' + '; '.join(diff) + '\n' + txt[e:]
        open(p, 'w', encoding='utf-8').write(txt)
    return {'ok': True, 'file': out, 'entries': len(pairs), 'changes': len(diff)}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, obj, code=200, ctype='application/json'):
        body = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(code); self.send_header('Content-Type', ctype + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', 'no-store'); self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        try:
            if self.path == '/': return self.send(open(os.path.join(HERE, 'deck_editor.html'), 'rb').read(), ctype='text/html')
            if self.path == '/banlist': return self.send(open(os.path.join(HERE, 'banlist_editor.html'), 'rb').read(), ctype='text/html')
            if self.path == '/api/banlist': return self.send(banlist_state())
            if self.path == '/api/init': return self.send({'cards': CARDS, 'decks': deck_index(), 'texts': TEXTS})
            m = re.match(r'/art/(\d+)\.png$', self.path)
            if m:
                fp = os.path.join(ROOT, 'card_art', m.group(1) + '.png')
                if not os.path.exists(fp): return self.send({'error': 'no art'}, 404)
                body = open(fp, 'rb').read()
                self.send_response(200); self.send_header('Content-Type', 'image/png'); self.send_header('Content-Length', str(len(body)))
                self.send_header('Cache-Control', 'max-age=86400'); self.end_headers(); self.wfile.write(body); return
            m = re.match(r'/api/deck/(\d+)$', self.path)
            if m:
                i = int(m.group(1)); d = read_deck(i)
                if d is None: return self.send({'error': 'no such deck'}, 404)
                return self.send({'deck': d, 'original': read_deck(i, 'decks_original'), 'problems': problems(d)})
            self.send({'error': 'not found'}, 404)
        except Exception as e: self.send({'error': str(e)}, 500)
    def do_POST(self):
        try:
            if self.headers.get('Origin') not in (None, f'http://127.0.0.1:{PORT}', f'http://localhost:{PORT}'):
                return self.send({'error': 'forbidden'}, 403)
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
            m = re.match(r'/api/deck/(\d+)$', self.path)
            if m:
                i = int(m.group(1)); p = deck_file(i)
                if not p: return self.send({'error': 'no such deck'}, 404)
                new = {s: [int(x) for x in body.get(s, [])] for s in ('main', 'extra', 'side')}
                bad = [x for s in new.values() for x in s if x not in C]
                if bad: return self.send({'error': f'unknown card ids {bad[:5]}'}, 400)
                old = build.parse_txt(p, C, BYNAME)
                hdr = open(p, encoding='utf-8').readline().lstrip('# ').strip()
                open(p, 'w', encoding='utf-8').write(export_decks.fmt(hdr, new['main'], new['extra'], new['side'], C))
                log_change(i, os.path.basename(p)[4:-4], old, new)
                return self.send({'ok': True, 'problems': problems(new), 'modified': new != read_deck(i, 'decks_original')})
            if self.path == '/api/banlist': return self.send(save_banlist(body))
            if self.path == '/api/build':
                r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'build.py')], capture_output=True, text=True)
                out = (r.stdout + r.stderr).strip()
                if r.returncode == 0: log_build(out)
                return self.send({'ok': r.returncode == 0, 'output': out})
            self.send({'error': 'not found'}, 404)
        except Exception as e: self.send({'error': str(e)}, 500)

if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    url = f'http://127.0.0.1:{PORT}'
    print('Tag Force 3 deck editor running at', url, '(Ctrl+C to stop)')
    if '--no-browser' not in sys.argv: threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
