"""Checks stat-stage handling in the battle layer against an independent Python model:
stage spells (rows 42-45, 67-71) and the effect of stage counters on hit chance and damage.
The counter RULES come from the game's executor (see ds_battle.c); the use of the counters in damage
and hit checks is checked against the game's own routines by tools/check_damage.py and check_hit.py.
Usage: python3 test_stages.py <folder>  (run `make` first)"""
import os, random, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import damage as dm

def derive(L, s):
    s1, s2, s3, s4, s5, s6 = s
    return dict(atk=2*(s1+L), acc=s5+(s1+s6)//4+(3*L)//2, eva=s5+(s2+s6)//4+(3*L)//2,
                df=2*(s4+L), mag=s2//2+2*s3, mdef=s2+(s3+2*s4+2*L)//4)
def s8(v): return v - 256 if v > 127 else v
def s16(v): return ((v + 0x8000) & 0xFFFF) - 0x8000

def main():
    folder = sys.argv[1]; exe = os.path.join(HERE, "ds_battle_cli")
    T = dm.Tables(folder); devils = T.devils
    random.seed(11); bad = n = 0
    STAGE_ROWS = [42, 43, 44, 45, 67, 68, 69, 70, 71]
    ATTACK = [r for r in range(1, 160) if T.magtbl[r*8+4] == 1 and 0x21 <= T.magtbl[r*8] <= 0x29]
    for trial in range(300):
        seed = random.getrandbits(32); ids = [random.randint(1, 255), random.randint(1, 255)]
        rng = seed; st = [[0]*4, [0]*4]
        U = []
        for side, did in enumerate(ids):
            r = devils[did*44:(did+1)*44]
            u = dict(side=side, id=did, L=r[0], s=list(r[12:18]), hp=(r[6] << 8) | r[7], mp=(r[10] << 8) | r[11]); u["max"] = u["hp"]
            u["dv"] = derive(u["L"], u["s"]); U.append(u)
        lines = ["add 0 %d" % ids[0], "add 1 %d" % ids[1]]; want = []
        def roll():
            nonlocal rng
            rng, v = dm.lcg_next(rng); return v
        for _ in range(20):
            ai = random.randint(0, 1); a, t = U[ai], U[1 - ai]
            if a["hp"] <= 0 or t["hp"] <= 0: break
            if random.random() < 0.55:
                row = random.choice(STAGE_ROWS)
                lines += ["castrow %d %d %d" % (ai, row, 1 - ai), "stages"]
                cost = T.magtbl[row*8+3]
                if cost > a["mp"]:                                 # engine rejects before any effect
                    want.append("castrow st=4 hit=0 el=0 out=0 dmg=0 heal=0 refl=0 died=0 mp=0 si=-1 sd=0 sc=0 rv=0"); want.append(None); continue
                # NOTE engine checks MP first; if cost fits, apply
                a["mp"] -= cost; si = -1; sd = sc = 0
                if row <= 44:
                    c = st[1-ai][row-42]; si = row-42
                    if c > -4: st[1-ai][row-42] = c-1; sd = -1
                elif row == 45:
                    for i in range(4):
                        if st[1-ai][i] > 0: st[1-ai][i] = 0; sc += 1
                elif row <= 70:
                    c = st[ai][row-67]; si = row-67
                    if c <= 6: st[ai][row-67] = c+1; sd = 1
                else:
                    for i in range(4):
                        if st[ai][i] < 0: st[ai][i] = 0; sc += 1
                want.append("castrow st=0 hit=1 el=0 out=0 dmg=0 heal=0 refl=0 died=0 mp=%d si=%d sd=%d sc=%d rv=0" % (cost, si, sd, sc))
                want.append("stages " + " ".join(str(x) for x in st[0] + st[1]))
            else:
                row = random.choice(ATTACK); m = T.magtbl[row*8:row*8+8]
                power, cost, elem = m[1], m[3], m[0] - 0x20
                lines += ["castrow %d %d %d" % (ai, row, 1 - ai), "stages"]
                if cost > a["mp"]:
                    want.append("castrow st=4 hit=0 el=0 out=0 dmg=0 heal=0 refl=0 died=0 mp=0 si=-1 sd=0 sc=0 rv=0"); want.append(None); continue
                a["mp"] -= cost
                A, D = a["dv"], t["dv"]
                acc = s16(dm.staged_signed(A["acc"], T.stage[st[a["side"]][2]]))
                s3 = s16(dm.staged_signed(a["s"][2], T.stage[st[a["side"]][3]]))
                thr = dm.hit_threshold(3, acc, s3, a["s"][1], D["eva"], s8(t["s"][1]), 0)
                hit = 1
                if thr is not None:
                    v = roll()
                    if thr > 254 or (v & 0xFF) < thr: hit = 0
                dmg = 0; out = 0; died = 0; heal = refl = 0
                if hit:
                    tb, out, _ = T.resist_lookup(elem, 0x80 if t["side"] == 0 else 0x40, t["id"], 0, (0, 0, 0, 0), 0)
                    atk = dm.staged(A["mag"], st[a["side"]][3], T); dfn = dm.staged(D["df"], st[t["side"]][1], T)
                    dmg = dm.spread(dm.damage(3, atk, power, dfn, D["mdef"], 16, tb & 0x3F, False), 1, roll())
                    if out == 0x40: dmg = 0
                    elif out == 0xC0:
                        heal = min(dmg, t["max"] - t["hp"]); t["hp"] += heal; dmg = 0
                    elif out == 0x80:
                        a["hp"] -= dmg; refl = dmg; dmg = 0
                        if a["hp"] <= 0: a["hp"] = 0
                    if dmg > 0:
                        t["hp"] -= dmg
                        if t["hp"] <= 0: t["hp"] = 0; died = 1
                want.append("castrow st=0 hit=%d el=%d out=%d dmg=%d heal=%d refl=%d died=%d mp=%d si=-1 sd=0 sc=0 rv=0" % (hit, elem if hit else (elem), out, dmg, heal, refl, died, cost))
                want.append("stages " + " ".join(str(x) for x in st[0] + st[1]))
        p = subprocess.run([exe, folder, str(seed)], input="\n".join(lines) + "\n", capture_output=True, text=True)
        got = p.stdout.split("\n")[2:-1]
        for g, w in zip(got, want):
            if w is None: continue
            n += 1
            if g != w:
                bad += 1
                if bad < 6: print("MISMATCH\n  got ", g, "\n  want", w)
    print("stage spells and staged combat vs Python model: %d mismatches in %d results" % (bad, n))
    sys.exit(1 if bad else 0)
main()
