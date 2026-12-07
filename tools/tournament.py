"""Sunday tournament rotation (version 1 - the build the owner confirmed working):
Slifer Red / Ra Yellow / Obelisk Blue each cycle through three line-ups (A = original, B, C).

The story script has no random or calendar test, so the rotation is a counter kept in two unused script flags per
tournament; it advances every time the tournament is entered. New pairs get their own duel events, 'beaten' flags and
entries in the win handler, exactly like the original pairs. Returns rebuilt story_scr_b.ehp bytes (file grows).
The 8-line-up / mixed-dorm / Championship attempt is kept in tournament_v2_wip.py (Slifer Red gave a black screen)."""
import struct, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ehp
SRC = os.path.join(HERE, '..', 'extracted', 'PSP_GAME', 'USRDIR', 'script', 'story_scr_b.ehp')
G, SUB = 301, 3
TOURN = {   # tournament event n: (name, rotation flags, line-ups B and C as six pairs each)
    2: ('Slifer Red', (9, 10), [[(63, 77), (67, 71), (69, 70), (61, 62), (64, 65), (66, 68)],
                                [(72, 73), (74, 75), (76, 78), (63, 70), (67, 69), (71, 77)]]),
    3: ('Ra Yellow', (11, 12), [[(79, 80), (81, 82), (83, 85), (84, 86), (87, 88), (89, 90)],
                                [(79, 85), (80, 86), (81, 87), (82, 88), (83, 89), (84, 90)]]),
    4: ('Obelisk Blue', (13, 14), [[(93, 96), (97, 98), (99, 100), (101, 102), (103, 107), (108, 109)],
                                   [(112, 91), (92, 94), (95, 104), (105, 106), (110, 113), (111, 114)]]),
}
FIRST_PAIR_FLAG = 136          # script flags 136.. are unused by every script; 36 are needed
FIRST_NEW_EVENT = 43           # 301.3.43..48 line-up events, 301.3.49..84 duel events
CHAR_OPS = {0xc3f8, 0xc3f9, 0xc3fa, 0xc3fb, 0xc3f6, 0xc375, 0xc3c3}

def load():
    b = open(SRC, 'rb').read()
    files = [(n, b[d:d+s]) for n, d, s in ehp.parse(b)]
    fd = dict(files)
    B = fd['EveB.bin']; idx = list(struct.unpack(f'<{len(fd["EveBI.bin"])//4}I', fd['EveBI.bin']))
    recs = [list(struct.unpack_from('<5H', B, i * 10)) for i in range(len(B) // 10)]
    events = [recs[idx[i]:(idx[i + 1] if i + 1 < len(idx) else len(recs))] for i in range(len(idx))]
    return files, events

def build():
    files, events = load()
    pos = {tuple(e[0][1:4]): i for i, e in enumerate(events) if e[0][0] == 1}
    ev = lambda n: events[pos[(G, SUB, n)]]
    new_events = []; next_ev = FIRST_NEW_EVENT; next_flag = FIRST_PAIR_FLAG; handler_add = []; clear_add = []; report = []
    lineup_ev = {}
    for n in TOURN: lineup_ev[n] = [next_ev, next_ev + 1]; next_ev += 2
    for n, (name, (r1, r2), lineups) in TOURN.items():
        orig = [list(r) for r in ev(n)]
        talk = collections.OrderedDict()
        for r in orig:
            if r[0] == 0xc3fb and r[1] != 19: talk.setdefault(r[3], []).append(r[1])
        assert len(talk) == 6 and all(len(v) == 2 for v in talk.values()), (n, talk)
        duel_tpl = ev(list(talk)[0] - 300)                      # e.g. talk 309 -> duel event 301.3.9
        assert [r[0] for r in duel_tpl] == [1, 0xc3aa, 0xc358, 0xc3c8, 0xc3c9, 0xc3ca, 0xc3d1, 0xc3d2, 0xc3d3, 0xc3d4, 0xc3d5, 0]
        report.append(f'{name}: A (original) ' + ', '.join(f'{a}+{b}' for a, b in talk.values()))
        for li, pairs in enumerate(lineups):
            assert len({c for p in pairs for c in p}) == 12
            cmap = {}; tmap = {}
            for (t, (oa, ob)), (na, nb) in zip(talk.items(), pairs):
                cmap[oa] = na; cmap[ob] = nb
                d = [list(r) for r in duel_tpl]
                d[0][3] = next_ev; d[1][1] = next_flag; d[3][1] = na; d[4][1] = nb
                new_events.append(d); tmap[t] = 300 + next_ev
                handler_add += [[0xc367, next_flag, 1, 0, 0], [0xc3aa, next_flag, 2, 0, 0], [0xc3c3, na, 0, 0, 0], [0xc3c3, nb, 0, 0, 0], [0xc388, 0, 0, 0, 0]]
                clear_add.append([0xc3aa, next_flag, 2, 0, 0])
                next_ev += 1; next_flag += 1
            e = [list(r) for r in orig]
            e[0][3] = lineup_ev[n][li]
            for r in e:
                if r[0] in CHAR_OPS and r[1] in cmap: r[1] = cmap[r[1]]
                if r[0] in (0xc3fb, 0xc3f6) and r[3] in tmap: r[3] = tmap[r[3]]
            new_events.append(e)
            report.append(f'{name}: {"BC"[li]} ' + ', '.join(f'{a}+{b}' for a, b in pairs))
        disp = [[0xc367, r1, 1, 0, 0], [0xc3aa, r1, 2, 0, 0], [0xc3aa, r2, 1, 0, 0], [0xc3da, G, SUB, lineup_ev[n][0], 0], [0xc388, 0, 0, 0, 0],
                [0xc367, r2, 1, 0, 0], [0xc3aa, r2, 2, 0, 0], [0xc3da, G, SUB, lineup_ev[n][1], 0], [0xc388, 0, 0, 0, 0],
                [0xc3aa, r1, 1, 0, 0]]
        events[pos[(G, SUB, n)]] = [orig[0]] + disp + orig[1:]
    assert next_ev - 1 <= 99 and next_flag - 1 <= 192
    h = ev(41); assert [r[0] for r in h[-3:]] == [0xc3c0, 0xc3e4, 0]
    events[pos[(G, SUB, 41)]] = h[:-3] + handler_add + h[-3:]
    m = ev(1); k = max(i for i, r in enumerate(m) if r[0] == 0xc3aa and r[2] == 2 and r[1] == 53)
    events[pos[(G, SUB, 1)]] = m[:k + 1] + clear_add + m[k + 1:]
    at = pos[(G, SUB, 42)] + 1
    new_events.sort(key=lambda e: e[0][3])
    events[at:at] = new_events
    assert len({tuple(e[0][1:4]) for e in events}) == len(events)
    out_B = bytearray(); idx = []; n = 0
    for e in events:
        idx.append(n)
        for r in e: out_B += struct.pack('<5H', *r)
        n += len(e)
    new = {'EveB.bin': bytes(out_B), 'EveBI.bin': struct.pack(f'<{len(idx)}I', *idx)}
    packed = ehp.pack([(nm, new.get(nm, data)) for nm, data in files])
    return packed, report, dict(events=len(events), added_events=len(new_events), records=n, last_event=next_ev - 1, last_flag=next_flag - 1)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    packed, report, info = build()
    print(info, '| file', os.path.getsize(SRC), '->', len(packed), 'bytes')
    print('\n'.join(report))
