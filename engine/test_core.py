"""Cross-checks the C core against the Python reference in ../tools.
Usage:  py test_core.py <folder with extracted ORIGINAL files>   (build ds_cli first)
Both sides were verified against the game's own code, so this proves the C port matches."""
import os, random, subprocess, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import damage as dm

def run(exe, folder, lines):
    p = subprocess.run([exe, folder], input="\n".join(lines) + "\n", capture_output=True, text=True)
    return p.stdout.split("\n")[:-1]

def main():
    folder = sys.argv[1]
    exe = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ds_cli")
    T = dm.Tables(folder)
    random.seed(11)
    bad = 0
    # derived stats
    ls, want = [], []
    for _ in range(3000):
        L = random.randint(1, 99); s = [random.randint(1, 60) for _ in range(6)]
        ls.append("derive %d %s" % (L, " ".join(map(str, s))))
        s1, s2, s3, s4, s5, s6 = s
        want.append("%d %d %d %d %d %d %d" % (2*(s1+L), s5+(s1+s6)//4+(3*L)//2, 2*(s4+L),
            s5+(s2+s6)//4+(3*L)//2, s2//2+2*s3, s2+(s3+2*s4+2*L)//4, min(5, int(2.5*s2/math.isqrt(L+1)))))
    got = run(exe, folder, ls); bad += sum(g != w for g, w in zip(got, want)); n = len(ls)
    # damage
    ls, want = [], []
    for _ in range(5000):
        k = random.choice([0, 1, 3, 16]); a = random.randint(1, 500); p = random.randint(0, 150)
        d = random.randint(0, 400); md = random.randint(0, 400); m = random.randint(0, 40)
        af = random.choice([0, 1, 2, 5, 7, 10, 15, 30]); df = random.randint(0, 1)
        ls.append("damage %d %d %d %d %d %d %d %d" % (k, a, p, d, md, m, af, df))
        want.append(str(dm.damage(k, a, p, d, md, m, af, bool(df))))
    got = run(exe, folder, ls); bad += sum(g != w for g, w in zip(got, want)); n += len(ls)
    # hit threshold
    ls, want = [], []
    for _ in range(5000):
        k = random.choice([0, 1, 3]); a = random.randint(-50, 400); s3 = random.randint(-128, 127)
        s2 = random.randint(-128, 127); e = random.randint(-50, 400); st = random.randint(-128, 127)
        ds = random.choice([0, 0, 0x10, 0x36F0, 0x2])
        ls.append("hit %d %d %d %d %d %d %d" % (k, a, s3, s2, e, st, ds))
        t = dm.hit_threshold(k, a, s3, s2, e, st, ds)
        want.append(str(-1 if t is None else t))
    got = run(exe, folder, ls); bad += sum(g != w for g, w in zip(got, want)); n += len(ls)
    # spread
    ls, want = [], []
    for _ in range(5000):
        d = random.randint(0, 9999); m = random.randint(0, 5); st = random.getrandbits(32)
        ls.append("spread %d %d %d" % (d, m, st))
        ns, v = dm.lcg_next(st)
        want.append("%d %d" % (dm.spread(d, m, v), v))
    got = run(exe, folder, ls); bad += sum(g != w for g, w in zip(got, want)); n += len(ls)
    # resistance
    ls, want = [], []
    for _ in range(5000):
        e = random.randint(0, 19); k = random.choice([0, 0x40, 0x80, 0xC0]); did = random.randint(1, 255)
        fl = random.choice([0, 0x400, 0x200, 0x600]); eq = [random.choice([0, random.randint(131, 189)]) for _ in range(4)]
        sw = random.choice([0, 0, random.getrandbits(16)])
        ls.append("resist %d %d %d %d %s %d" % (e, k, did, fl, " ".join(map(str, eq)), sw))
        r = T.resist_lookup(e, k, did, fl, tuple(eq), sw)
        want.append("%d %d %d" % r)
    got = run(exe, folder, ls); bad += sum(g != w for g, w in zip(got, want)); n += len(ls)
    print("C core vs Python reference: %d mismatches in %d checks" % (bad, n))

main()
