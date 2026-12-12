"""Checks ds_fuse against an independent Python implementation of the community tool's rule,
for every pair of demon records, and against the one result seen in the real game
(Pixie x Ba = Stolas).  Usage: python3 test_fusion.py <folder> <path to megaten-fusion-tool> <dsum_map.json>"""
import json, subprocess, sys, os
folder, tool, mp = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__))
D = tool + "/src/app/dsum/data/"
rec = json.load(open(mp)); rec['Barbatos'] = 159
dd = json.load(open(D + 'demon-data.json')); sp = json.load(open(D + 'special-recipes.json'))
def load(fn):
    c = json.load(open(D + fn)); rs = c['races']; T = {}
    for r, row in enumerate(c['table']):
        if isinstance(row, str): continue
        for k, v in enumerate(row):
            if v != '-': T[(rs[r], rs[k])] = v; T[(rs[k], rs[r])] = v
    return T
chart = load('norm-chart.json'); chart.update(load('dark-chart.json'))
specials = {}
for n, s in sp.items():
    for p in s.get('pairs') or []:
        a, b = p.split(' x '); specials[frozenset((a, b))] = n
res = {}
for n, d in dd.items():
    if sp.get(n, {}).get('fusion', 'normal') == 'normal' and d['race'] not in ('Element', 'Mitama') and d['lvl'] < 100:
        res.setdefault(d['race'], []).append((d['lvl'], n))
for v in res.values(): v.sort()
def ref(a, b):
    A, B = dd[a], dd[b]
    if a == b: return None
    if frozenset((a, b)) in specials: return specials[frozenset((a, b))]
    if A['race'] == B['race'] or (A['race'], B['race']) not in chart: return None
    L = res.get(chart[(A['race'], B['race'])], [])
    if not L: return None
    s = A['lvl'] + B['lvl']
    for l, n in L:
        if 2 * l - 5 >= s: return n
    return L[-1][1]
chart3 = load('norm-triple-chart.json'); chart3.update(load('dark-triple-chart.json'))
ORDER = json.load(open(D + 'comp-config.json'))['races']
def ref3(x, y, z):
    ds = [x, y, z]
    if len(set(ds)) < 3: return None
    key = lambda n: (-dd[n]['lvl'], ORDER.index(dd[n]['race']))
    ds.sort(key=key)
    if key(ds[0]) == key(ds[1]): return None
    T, N1, N2 = ds
    rn = (dd[N1]['race'], dd[N2]['race'])
    if rn[0] == rn[1] or rn not in chart: return None
    k = (dd[T]['race'], chart[rn])
    if k not in chart3: return None
    L = res.get(chart3[k], [])
    s = sum(dd[n]['lvl'] for n in ds)
    for i, (l, n) in enumerate(L):
        if 3 * l - 9.75 >= s:
            if n in ds: return L[i + 1][1] if i + 1 < len(L) else None
            return n
    return None
names = [n for n in dd if n in rec and dd[n]['race'] not in ('Element', 'Mitama')]
pairs = [(a, b) for a in names for b in names if a < b]
inp = "\n".join("%d %d" % (rec[a], rec[b]) for a, b in pairs) + "\n"
out = subprocess.run([os.path.join(HERE, "ds_fusion_cli"), folder], input=inp, capture_output=True, text=True).stdout.split()
inv = {v: k for k, v in rec.items()}
bad = 0
for (a, b), o in zip(pairs, out):
    e = ref(a, b); g = inv.get(int(o)) if int(o) else None
    if e != g:
        bad += 1
        if bad < 6: print("MISMATCH", a, b, e, g)
import random
random.seed(5); trip = [tuple(random.sample(names, 3)) for _ in range(30000)]
out3 = subprocess.run([os.path.join(HERE, "ds_fusion_cli"), folder], input="".join("%d %d %d\n" % tuple(rec[n] for n in tr) for tr in trip), capture_output=True, text=True).stdout.split()
bad3 = 0; found = 0
for tr, o in zip(trip, out3):
    e = ref3(*tr); g = inv.get(int(o)) if int(o) else None
    found += g is not None
    if e != g:
        bad3 += 1
        if bad3 < 6: print("MISMATCH3", tr, e, g)
print("three-demon C vs Python rule: %d mismatches in %d triples (%d with a result)" % (bad3, len(trip), found))
bad += bad3
print("fusion C vs Python rule: %d mismatches in %d pairs" % (bad, len(pairs)))
g = subprocess.run([os.path.join(HERE, "ds_fusion_cli"), folder], input="122 106\n", capture_output=True, text=True).stdout.split()
print("Pixie x Ba ->", g, "(game showed Stolas = record 164)")
sys.exit(1 if bad or g != ['164'] else 0)
