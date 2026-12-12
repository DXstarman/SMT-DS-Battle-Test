"""Checks the battle layer (ds_battle.c) against an independent Python recomposition of the
verified pieces in ../tools/damage.py, over random single moves, plus a few behaviour checks.
Usage:  python3 test_battle.py <folder with COMBAT/DEVILS/DVLMAP/MAGTBL/ITEMTBL>  (run `make` first)
NOTE: this proves the battle layer wires the verified pieces together as written. It does not
prove the placeholder rules (turn order, repel/drain consequences, moon, spread multiplier)."""
import os, random, subprocess, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import damage as dm

def derive(L, s):
    s1, s2, s3, s4, s5, s6 = s
    return dict(atk=2*(s1+L), acc=s5+(s1+s6)//4+(3*L)//2, df=2*(s4+L), eva=s5+(s2+s6)//4+(3*L)//2,
                mag=s2//2+2*s3, mdef=s2+(s3+2*s4+2*L)//4)

def s8(v): return v - 256 if v > 127 else v

class Ref:
    def __init__(self, folder, seed):
        self.T = dm.Tables(folder); self.d = open(os.path.join(folder, "DEVILS.BIN"), "rb").read()
        self.m = open(os.path.join(folder, "MAGTBL.BIN"), "rb").read(); self.rng = seed; self.u = []; self.st = [[0]*4, [0]*4]
    def add(self, side, did):
        r = self.d[did*44:(did+1)*44]
        u = dict(side=side, id=did, L=r[0], s=list(r[12:18]), hp=(r[6] << 8) | r[7], mp=(r[10] << 8) | r[11],
                 sp=list(r[35:40])+[0,0,0,0])
        u["max"] = u["hp"]; u["dv"] = derive(u["L"], u["s"]); self.u.append(u)
    def roll(self):
        self.rng, v = dm.lcg_next(self.rng); return v
    def resolve(self, a, d, kind, power, element, cost):
        a["mp"] -= cost; A, D = a["dv"], d["dv"]
        sa = self.st[a["side"]]
        acc = dm.staged_signed(A["acc"], self.T.stage[sa[2]]); s3 = dm.staged_signed(a["s"][2], self.T.stage[sa[3]])
        acc = ((acc + 0x8000) & 0xFFFF) - 0x8000; s3 = ((s3 + 0x8000) & 0xFFFF) - 0x8000
        thr = dm.hit_threshold(3 if kind == 3 else 0, acc, s3, a["s"][1], D["eva"], s8(d["s"][1]), 0)
        if thr is not None:
            roll = self.roll()
            if thr > 254 or (roll & 0xFF) < thr: return (1, 0, element, 0, 0, 0, 0, 0)
        tb, out, _ = self.T.resist_lookup(element, 0x80 if d["side"] == 0 else 0x40, d["id"], 0, (0, 0, 0, 0), 0)
        aff = tb & 0x3F
        attack = dm.staged(A["mag"] if kind == 3 else A["atk"], sa[3 if kind == 3 else 0], self.T)
        dfn = dm.staged(D["df"], self.st[d["side"]][1], self.T)
        dmg = dm.damage(kind, attack, power, dfn, D["mdef"], 16, aff, False)
        dmg = dm.spread(dmg, 1, self.roll())
        heal = refl = died = 0
        if out == 0x40: dmg = 0
        elif out == 0xC0:
            heal = min(dmg, d["max"] - d["hp"]); d["hp"] += heal; dmg = 0
        elif out == 0x80:
            a["hp"] -= dmg; refl = dmg; dmg = 0
            if a["hp"] <= 0: a["hp"] = 0
        if dmg > 0:
            d["hp"] -= dmg
            if d["hp"] <= 0: d["hp"] = 0; died = 1
        return (0, 1, element, out, dmg, heal, refl, died)

def run(exe, folder, seed, lines):
    p = subprocess.run([exe, folder, str(seed)], input="\n".join(lines) + "\n", capture_output=True, text=True)
    return p.stdout.split("\n")[:-1]

def main():
    folder = sys.argv[1]; exe = os.path.join(HERE, "ds_battle_cli")
    d = open(os.path.join(folder, "DEVILS.BIN"), "rb").read(); mt = open(os.path.join(folder, "MAGTBL.BIN"), "rb").read()
    random.seed(5); bad = n = 0; supported = 0
    for trial in range(400):
        seed = random.getrandbits(32)
        ids = [random.randint(1, 255) for _ in range(2)]
        ref = Ref(folder, seed); ref.add(0, ids[0]); ref.add(1, ids[1])
        lines = ["add 0 %d" % ids[0], "add 1 %d" % ids[1]]; want = ["add 0", "add 1"]
        for _ in range(12):
            ai = random.randint(0, 1); ti = 1 - ai; a, t = ref.u[ai], ref.u[ti]
            if a["hp"] <= 0 or t["hp"] <= 0: break
            if random.random() < 0.4:
                lines.append("attack %d %d" % (ai, ti))
                res = ref.resolve(a, t, 0, 0, 16, 0)
                want.append("attack st=0 hit=%d el=%d out=%d dmg=%d heal=%d refl=%d died=%d" % (res[1], res[2], res[3], res[4], res[5], res[6], res[7]))
            else:
                slot = random.randint(0, 5); lines.append("cast %d %d %d" % (ai, slot, ti))
                row = a["sp"][slot]; kind = elem = None
                if row == 0: want.append("cast st=3 hit=0 el=0 out=0 dmg=0 heal=0 refl=0 died=0 mp=0"); continue
                if row in dm.STATUS_ROWS: lines.pop(); continue   # ailment / kill spells have their own test (test_status.py)
                m = mt[row*8:row*8+8]; typ, power, grp, cost = m[0], m[1], m[4], m[3]
                kind = elem = None
                if grp == 1 and 0x21 <= typ <= 0x29: kind, elem = 3, typ - 0x20
                elif grp == 2 and 0x31 <= typ <= 0x33: kind, elem = 1, typ - 0x20
                mpc = cost if row < 160 else 0
                if mpc > a["mp"]: want.append("cast st=4 hit=0 el=0 out=0 dmg=0 heal=0 refl=0 died=0 mp=0"); continue
                if row in (42, 43, 44, 45, 67, 68, 69, 70, 71) and mpc <= a["mp"]:
                    a["mp"] -= mpc; si = -1; sd = sc = 0; st = ref.st
                    if row <= 44:
                        si = row - 42
                        if st[t["side"]][si] > -4: st[t["side"]][si] -= 1; sd = -1
                    elif row == 45:
                        for i in range(4):
                            if st[t["side"]][i] > 0: st[t["side"]][i] = 0
                    elif row <= 70:
                        si = row - 67
                        if st[a["side"]][si] <= 6: st[a["side"]][si] += 1; sd = 1
                    else:
                        for i in range(4):
                            if st[a["side"]][i] < 0: st[a["side"]][i] = 0
                    supported += 1
                    want.append("cast st=0 hit=1 el=0 out=0 dmg=0 heal=0 refl=0 died=0 mp=%d" % mpc); continue
                if row in dm.HEAL_ROWS and mpc <= a["mp"]:
                    a["mp"] -= mpc; v = ref.roll()
                    amt = dm.heal_amount(row, a["s"][2], t["s"][5], t["s"][1], t["max"], t["hp"] <= 0, v)
                    healed = 0
                    if amt > 0: healed = min(amt, t["max"] - t["hp"]); t["hp"] += healed
                    supported += 1
                    want.append("cast st=0 hit=1 el=0 out=0 dmg=0 heal=%d refl=0 died=0 mp=%d" % (healed, mpc)); continue
                if kind is None: want.append("cast st=5 hit=0 el=0 out=0 dmg=0 heal=0 refl=0 died=0 mp=0"); continue
                if row >= 160:
                    c = a["max"] * cost // 100
                    if c >= a["hp"]: c = a["hp"] - 1
                    a["hp"] -= c
                res = ref.resolve(a, t, kind, power, elem, mpc); supported += 1
                want.append("cast st=0 hit=%d el=%d out=%d dmg=%d heal=%d refl=%d died=%d mp=%d" % (res[1], res[2], res[3], res[4], res[5], res[6], res[7], mpc))
        got = run(exe, folder, seed, lines)
        for g, w in zip(got, want):
            n += 1
            if g != w: bad += 1; print("MISMATCH", g, "|", w) if bad < 6 else None
        if len(got) != len(want): bad += 1
    print("battle layer vs Python recomposition: %d mismatches in %d results (%d supported spell casts)" % (bad, n, supported))
    # behaviour checks
    out = run(exe, folder, 1, ["add 0 3", "add 1 255", "order", "winner"] + ["attack 0 1"] * 30 + ["winner", "show"])
    print("\n".join(out[:3])); print(out[-3:])
main()
