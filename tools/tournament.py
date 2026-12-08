"""Sunday tournament rotation, version 3.

Why versions 1 and 2 crashed (see CHANGELOG): an event that contains c3ee (load map) is executed twice - a "map setup"
pass that only runs opcodes 0xC3EE-0xC3FC, then a normal pass - and the event that is re-run is the one that was
*queued*. Both old versions put flag logic and a jump inside the tournament event itself, so the second pass jumped to
another line-up whose placement commands were then never executed; removing characters that were never placed crashed.

Version 3 therefore leaves the tournament events (301.3.2-7) and the win handler (301.3.41) completely untouched and
only edits the tournament MENU (301.3.1, no map load, runs once):

    if flag[k] set:  clear flag[k]; set flag[k+1]; jump to line-up event k      (for each new line-up k)
    set flag[1]; original jump to the original tournament event                 (state 0)

c3da ends the current event at once, so exactly one branch runs. Every new line-up is a stand-alone event with the
same structure as the original (so it gets its own setup pass), six duel events and its own win handler.
State is "one-hot": at most one rotation flag per tournament is set.

build(test=False) -> the line-ups confirmed in play (stable ISO).
build(test=True)  -> those plus generated extra line-ups, which are placed first in the rotation (test ISO)."""
import struct, os, sys, collections, json, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ehp
SRC = os.path.join(HERE, '..', 'extracted', 'PSP_GAME', 'USRDIR', 'script', 'story_scr_b.ehp')
G = 301
# tournament event n: name, rotation flags (one per new line-up), new line-ups (six pairs each, field character ids)
TOURN = collections.OrderedDict([
    (2, ('Slifer Red', [55, 56], [
        [(63, 77), (67, 71), (69, 70), (79, 80), (93, 96), (54, 55)],
        [(61, 62), (64, 65), (72, 73), (85, 86), (97, 98), (116, 117)]])),
    (3, ('Ra Yellow', [57, 58], [
        [(79, 85), (80, 86), (81, 87), (66, 68), (99, 100), (56, 57)],
        [(82, 88), (83, 89), (84, 90), (74, 75), (101, 102), (118, 119)]])),
    (4, ('Obelisk Blue', [59, 61], [
        [(93, 103), (96, 107), (108, 109), (112, 91), (76, 78), (81, 82)],
        [(92, 94), (95, 104), (105, 106), (110, 113), (87, 88), (58, 59)]])),
    (5, ('Championship', [62, 174, 175], [
        [(5, 10), (8, 9), (12, 13), (34, 35), (22, 23), (37, 38)],
        [(15, 18), (20, 7), (21, 31), (32, 33), (25, 36), (39, 42)],
        [(2, 11), (4, 3), (16, 17), (41, 43), (44, 45), (30, 6)]])),
])
# ---- test build: more line-ups, generated with a fixed seed so every build gives the same ones ----
# Test build: 50 line-ups per tournament (original + 49). 49 one-hot flags per tournament do not exist, so the rotation state is a
# 6-bit binary counter (bit 0 first) and the menu tests it with nested ifs (the original script nests c367 too).
ROTATIONS = 50      # default for the command line; build.py passes its own number (memory limit, see CHANGELOG 2026-12-09)
BIT_FLAGS = {2: [55, 56, 172, 173, 176, 177], 3: [57, 58, 178, 179, 180, 181], 4: [59, 61, 182, 183, 184, 185], 5: [62, 174, 175, 186, 187, 188]}
SLIFER, RA, OBELISK = list(range(61, 79)), list(range(79, 91)), list(range(91, 116))
STUDENTS = list(range(54, 127))                                   # 47-53 are the professors
HOME = {2: SLIFER, 3: RA, 4: OBELISK}
MAIN = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20]      # story characters (19 Crowler hosts)
SIDE = [21, 22, 23, 25, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 41, 42, 43, 44, 45, 47, 48, 50, 52, 53]   # side characters + professors
SEED = 20261207

PAIR_FLAGS = [136, 137, 138, 139, 140, 141]     # 'beaten' flags shared by all new line-ups (only one is active at a time)
DUEL_SLOTS = [(3, n) for n in range(43, 100)]   # talk ids are sub*100+n; sub 3 is what the original tournaments use
NEW_DUEL_SLOTS = [(4, n) for n in range(40, 100)] + [(5, n) for n in range(40, 100)] + [(s, n) for s in range(20, 34) for n in range(1, 100)]    # used by the extra line-ups
MISC_SLOTS = [(6, n) for n in range(10, 100)] + [(s, n) for s in range(40, 45) for n in range(1, 100)]   # line-up and win-handler events, reached by explicit jumps
CHAR_OPS = {0xc3f8, 0xc3f9, 0xc3fa, 0xc3fb, 0xc3f6, 0xc375, 0xc3c3}

def extra_lineups(rng, n, count, seen):
    out = []
    while len(out) < count:
        if n in HOME:                                             # 6 home-dorm students + 6 guests, paired at random
            chars = rng.sample(HOME[n], 6) + rng.sample([c for c in STUDENTS if c not in HOME[n]], 6); rng.shuffle(chars)
            pairs = [(chars[i], chars[i + 1]) for i in range(0, 12, 2)]
        else:                                                     # 3 pairs of story characters + 3 pairs of side characters
            a, b = rng.sample(MAIN, 6), rng.sample(SIDE, 6)
            pairs = [(a[0], a[1]), (a[2], a[3]), (a[4], a[5]), (b[0], b[1]), (b[2], b[3]), (b[4], b[5])]; rng.shuffle(pairs)
        key = frozenset(frozenset(p) for p in pairs)
        if any(len(key & k) >= 2 for k in seen): continue         # no two line-ups share more than one pair
        seen.append(key); out.append(pairs)
    return out

def load():
    b = open(SRC, 'rb').read()
    files = [(n, b[d:d+s]) for n, d, s in ehp.parse(b)]
    fd = dict(files)
    B = fd['EveB.bin']; idx = list(struct.unpack(f'<{len(fd["EveBI.bin"])//4}I', fd['EveBI.bin']))
    recs = [list(struct.unpack_from('<5H', B, i * 10)) for i in range(len(B) // 10)]
    events = [recs[idx[i]:(idx[i + 1] if i + 1 < len(idx) else len(recs))] for i in range(len(idx))]
    return files, events

def names():
    try: return {int(k): v['name'] for k, v in json.load(open(os.path.join(HERE, 'char_ids.json'), encoding='utf-8')).items()}
    except Exception: return {}

def build(test=False, rotations=None):
    ROTATIONS = rotations or globals()['ROTATIONS']
    files, events = load(); NM = names(); nm = lambda c: NM.get(c, str(c)); rng = random.Random(SEED)
    pos = {tuple(e[0][1:4]): i for i, e in enumerate(events) if e[0][0] == 1}
    ev = lambda sub, n: [list(r) for r in events[pos[(G, sub, n)]]]
    duel_slots = [s for s in DUEL_SLOTS if (G,) + s not in pos]; misc_slots = [s for s in MISC_SLOTS if (G,) + s not in pos]
    new_duel_slots = [s for s in NEW_DUEL_SLOTS if (G,) + s not in pos]
    header = lambda slot: [1, G, slot[0], slot[1], 0]
    goto = lambda slot: [0xc3da, G, slot[0], slot[1], 0]
    handler = ev(3, 41); k0 = next(i for i, r in enumerate(handler) if r[0] == 0xc367)
    h_head, h_tail = handler[1:k0], handler[-3:]
    assert [r[0] for r in h_tail] == [0xc3c0, 0xc3e4, 0]
    new_events = []; report = []; chains = {}
    for n, (name, flags, lineups) in TOURN.items():
        orig = ev(3, n)
        assert orig[1][0] == 0xc3ee, 'tournament event must start with the map load'
        talk = collections.OrderedDict()
        for r in orig:
            if r[0] == 0xc3fb and r[1] != 19: talk.setdefault(r[3], []).append(r[1])
        assert len(talk) == 6 and all(len(v) == 2 for v in talk.values()), (n, talk)
        duel_tpl = ev(3, list(talk)[0] - 300)
        assert [r[0] for r in duel_tpl] == [1, 0xc3aa, 0xc358, 0xc3c8, 0xc3c9, 0xc3ca, 0xc3d1, 0xc3d2, 0xc3d3, 0xc3d4, 0xc3d5, 0]
        report.append(f'\n### {name}\n- original: ' + ', '.join(f'{nm(a)} + {nm(b)}' for a, b in talk.values()))
        entries = [(p, False) for p in lineups]; flags = list(flags)
        if test:                                                  # extras go first so they come up soonest
            seen = [frozenset(frozenset(p) for p in talk.values())] + [frozenset(frozenset(p) for p in l) for l in lineups]
            extra = extra_lineups(rng, n, ROTATIONS - 1 - len(lineups), seen)
            entries = entries + [(p, True) for p in extra]; flags = BIT_FLAGS[n][:max(1, (ROTATIONS - 1).bit_length())]   # only as many counter bits as needed: the menu tree doubles per bit
        assert test or len(flags) == len(entries)
        chain = []; lslots = []
        for k, (pairs, is_new) in enumerate(entries):
            chars = [c for p in pairs for c in p]; assert len(set(chars)) == 12 and 19 not in chars, (name, k)
            lslot, hslot = misc_slots.pop(0), misc_slots.pop(0); cmap = {}; tmap = {}; hblocks = []
            for (t, (oa, ob)), (na, nb), flag in zip(talk.items(), pairs, PAIR_FLAGS):
                cmap[oa] = na; cmap[ob] = nb
                dslot = (new_duel_slots if is_new else duel_slots).pop(0)
                d = [list(r) for r in duel_tpl]
                d[0] = header(dslot); d[1][1] = flag; d[3][1] = na; d[4][1] = nb
                d[8] = [0xc3d3, G, hslot[0], hslot[1], 0]                 # win -> this line-up's own handler
                new_events.append(d); tmap[t] = dslot[0] * 100 + dslot[1]
                hblocks += [[0xc367, flag, 1, 0, 0], [0xc3aa, flag, 2, 0, 0], [0xc3c3, na, 0, 0, 0], [0xc3c3, nb, 0, 0, 0], [0xc388, 0, 0, 0, 0]]
            new_events.append([header(hslot)] + [list(r) for r in h_head] + hblocks + [list(r) for r in h_tail])
            e = [list(r) for r in orig]; e[0] = header(lslot)             # same structure as the original: header, c3ee, ...
            for r in e:
                if r[0] in CHAR_OPS and r[1] in cmap: r[1] = cmap[r[1]]
                if r[0] in (0xc3fb, 0xc3f6) and r[3] in tmap: r[3] = tmap[r[3]]
            new_events.append(e); lslots.append(lslot)
            report.append(f'- visit {k + 2}: ' + ', '.join(f'{nm(a)} + {nm(b)}' for a, b in pairs))
            if test: continue
            chain += [[0xc367, flags[k], 1, 0, 0], [0xc3aa, flags[k], 2, 0, 0]] + \
                     ([[0xc3aa, flags[k + 1], 1, 0, 0]] if k + 1 < len(flags) else []) + [goto(lslot), [0xc388, 0, 0, 0, 0]]
        if test:
            assert len(lslots) == ROTATIONS - 1
            def leaf(s):                                                  # state s: 0 = original, k = line-up k, anything else acts as 1
                cur = s if s < ROTATIONS else 1; nxt = (cur + 1) % ROTATIONS
                out = [[0xc3aa, f, 1 if nxt >> b & 1 else 2, 0, 0] for b, f in enumerate(flags) if (s ^ nxt) >> b & 1]
                return out + ([goto(lslots[cur - 1])] if cur else [])
            def tree(b, s):                                               # 'set' branch first; a line-up leaf ends the event, and the
                if b < 0: return leaf(s)                                  # state-0 leaf is the very last thing in the tree
                return [[0xc367, flags[b], 1, 0, 0]] + tree(b - 1, s | 1 << b) + [[0xc388, 0, 0, 0, 0]] +                        [[0xc367, flags[b], 2, 0, 0]] + tree(b - 1, s) + [[0xc388, 0, 0, 0, 0]]
            chains[n] = tree(len(flags) - 1, 0)
        else: chains[n] = chain + [[0xc3aa, flags[0], 1, 0, 0]]           # state 0: next visit shows the first new line-up
    # menu: put each tournament's chain in front of its original jump(s)
    m = ev(3, 1); out = []; done = collections.Counter()
    for r in m:
        if r[0] == 0xc3da and r[1] == G and r[2] == 3 and r[3] in (2, 3, 4): out += [list(x) for x in chains[r[3]]]; done[r[3]] += 1
        if r[0] == 0xc375 and r[1] == 7 and r[2] == 1: out += [list(x) for x in chains[5]]; done[5] += 1     # Championship block starts here
        out.append(r)
    assert all(done[n] >= 1 for n in TOURN), done
    k = max(i for i, r in enumerate(out) if r[0] == 0xc3aa and r[2] == 2 and r[1] == 53)
    events[pos[(G, 3, 1)]] = out[:k + 1] + [[0xc3aa, f, 2, 0, 0] for f in PAIR_FLAGS] + out[k + 1:]
    at = pos[(G, 3, 42)] + 1
    new_events.sort(key=lambda e: (e[0][2], e[0][3]))
    events[at:at] = new_events
    keys = [tuple(e[0][1:4]) for e in events]; kset = set(keys); assert len(kset) == len(keys)
    for e in new_events + [events[keys.index((G, 3, 1))]]:
        for r in e:
            if r[0] in (0xc3da, 0xc3d3, 0xc3d4, 0xc3d5): assert (r[1], r[2], r[3]) in kset, r
            if r[0] in (0xc3fb, 0xc3f6): assert (r[2], r[3] // 100, r[3] % 100) in kset, r
        assert e[-1][0] == 0
    pristine = load()[1]
    for n in (2, 3, 4, 5, 6, 7, 41, 42):                                  # originals must be untouched
        assert events[keys.index((G, 3, n))] == pristine[pos[(G, 3, n)]], n
    out_B = bytearray(); idx = []; cnt = 0
    for e in events:
        idx.append(cnt)
        for r in e: out_B += struct.pack('<5H', *r)
        cnt += len(e)
    new = {'EveB.bin': bytes(out_B), 'EveBI.bin': struct.pack(f'<{len(idx)}I', *idx)}
    packed = ehp.pack([(fn, new.get(fn, data)) for fn, data in files])
    return packed, report, dict(events=len(events), added_events=len(new_events), records=cnt, menu_patches=dict(done),
                                duel_slots_left=len(duel_slots), new_duel_slots_left=len(new_duel_slots), misc_slots_left=len(misc_slots))

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    test = '--small' not in sys.argv          # default: the full 50-line-up rotation (both ISOs); --small = old 3-4 line-up one
    packed, report, info = build(test)
    print(info, '| file', os.path.getsize(SRC), '->', len(packed), 'bytes')
    print('\n'.join(report))
    fn = ('2026-12-08_tournament_lineups_50' if test else '2026-12-07_tournament_lineups') + '.md'
    open(os.path.join(HERE, '..', 'changes', fn), 'w', encoding='utf-8').write(
        '# Sunday tournament line-ups (' + ('50 per tournament' if test else 'small rotation') + ')\n\nA tournament shows the original line-up first, '
        'then one of the line-ups below on each later visit, in this order, and then starts again.\n' + '\n'.join(report) + '\n')
