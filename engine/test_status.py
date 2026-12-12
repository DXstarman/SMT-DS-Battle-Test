"""Checks instant-kill / ailment spells in the battle layer against an independent Python model built from
tools/damage.py (whose status_chance / status_hit / inflict_status are verified against the game's own routines by
tools/check_status.py). The wiring (resistance byte -> chance -> roll -> status bits -> death) is what is tested here.
Usage: python3 test_status.py <folder>  (run `make` first)"""
import os, random, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import damage as dm

def main():
    folder = sys.argv[1]; exe = os.path.join(HERE, "ds_battle_cli")
    T = dm.Tables(folder); dv = T.devils; mt = T.magtbl
    random.seed(13); bad = n = hits = kills = 0
    for trial in range(400):
        seed = random.getrandbits(32); ids = [random.randint(1, 255), random.randint(1, 255)]
        U = []
        for side, did in enumerate(ids):
            r = dv[did*44:(did+1)*44]
            U.append(dict(hp=(r[6] << 8) | r[7], mp=(r[10] << 8) | r[11], s=list(r[12:18]), st=0, id=did))
        lines = ["add 0 %d" % ids[0], "add 1 %d" % ids[1]]; want = []; rng = seed
        for _ in range(10):
            if random.random() < 0.25:
                w = random.choice([0, 0x4000, 0x20, 0x10, 0x2000, 0x0100, 0x1000, 0x0008])
                lines.append("setstatus 1 %d" % w); U[1]["st"] = w; want.append(None)
            row = random.choice(dm.STATUS_ROWS)
            lines.append("castst 0 %d 1" % row)
            cost = mt[row*8+3]
            if U[1]["hp"] <= 0:
                want.append("castst st=2 hit=0 ch=0 before=0 after=0 died=0 mp=0"); continue
            if cost > U[0]["mp"]:
                want.append("castst st=4 hit=0 ch=0 before=0 after=0 died=0 mp=0"); continue
            U[0]["mp"] -= cost
            el = mt[row*8] - 0x20; power = mt[row*8+1]; sw = (mt[row*8+6] << 8) | mt[row*8+7]
            t = U[1]; before = t["st"]
            tb, out, _ = T.resist_lookup(el, 0x40, t["id"], before, (0, 0, 0, 0), 0)
            ch = dm.status_chance(U[0]["s"][1], U[0]["s"][5], power, t["s"][1], t["s"][5], tb & 255)
            v = 0
            if not ((before & 0x4000) and el == 7): rng, v = dm.lcg_next(rng)
            hit, _ = dm.status_hit(ch, before, el, v); died = 0
            if hit:
                hits += 1
                for idx in range(16):
                    if sw & (0x8000 >> idx):
                        ok, t["st"] = dm.inflict_status(t["st"], idx)
                        if ok and idx == 0: t["hp"] = 0; died = 1; kills += 1
            want.append("castst st=0 hit=%d ch=%d before=%d after=%d died=%d mp=%d" % (hit, ch, before, t["st"], died, cost))
        p = subprocess.run([exe, folder, str(seed)], input="\n".join(lines) + "\n", capture_output=True, text=True)
        got = [l for l in p.stdout.split("\n")[2:-1]]
        want = [w for w in want if w is not None]
        for g, w in zip(got, want):
            n += 1
            if g != w:
                bad += 1
                if bad < 6: print("MISMATCH\n  got ", g, "\n  want", w)
        if len(got) != len(want): bad += 1; print("length mismatch", len(got), len(want))
    print("status spells in the battle layer vs Python model: %d mismatches in %d results (%d hits, %d kills)" % (bad, n, hits, kills))
    sys.exit(1 if bad else 0)
main()
