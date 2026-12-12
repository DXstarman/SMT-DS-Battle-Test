"""Checks healing spells in the battle layer against tools/damage.py heal_amount (which tools/check_heal.py
verifies against the game's own routine). The rule for APPLYING the amount is a placeholder (see ds_battle.c).
Usage: python3 test_heal.py <folder>  (run `make` first)"""
import os, random, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import damage as dm

def main():
    folder = sys.argv[1]; exe = os.path.join(HERE, "ds_battle_cli")
    T = dm.Tables(folder); dv = T.devils
    random.seed(8); bad = n = 0
    for trial in range(300):
        seed = random.getrandbits(32); ids = [random.randint(1, 255), random.randint(1, 255)]
        U = []
        for side, did in enumerate(ids):
            r = dv[did*44:(did+1)*44]
            U.append(dict(hp=(r[6] << 8) | r[7], mx=(r[6] << 8) | r[7], mp=(r[10] << 8) | r[11], s=list(r[12:18])))
        # unit 0 is the caster; unit 1 the target. Make the target start damaged or dead sometimes.
        lines = ["add 0 %d" % ids[0], "add 1 %d" % ids[1]]; want = []; rng = seed
        U[1]["hp"] = random.choice([0, U[1]["mx"] // 3, U[1]["mx"] // 2, U[1]["mx"]])
        # reduce target HP with a first fake step is not available, so use damage via a physical hit loop is avoided:
        # instead the CLI is told the starting HP through the 'sethp' command.
        lines.append("sethp 1 %d" % U[1]["hp"])
        for _ in range(8):
            row = random.choice(dm.HEAL_ROWS); cost = T.magtbl[row*8+3]
            lines.append("castrow 0 %d 1" % row)
            if U[0]["hp"] <= 0: break
            if U[1]["hp"] <= 0 and row < 46: want.append("x"); continue
            if cost > U[0]["mp"]:
                want.append("castrow st=4 hit=0 el=0 out=0 dmg=0 heal=0 refl=0 died=0 mp=0 si=-1 sd=0 sc=0 rv=0"); continue
            U[0]["mp"] -= cost
            rng, v = dm.lcg_next(rng)
            dead = U[1]["hp"] <= 0
            amt = dm.heal_amount(row, U[0]["s"][2], U[1]["s"][5], U[1]["s"][1], U[1]["mx"], dead, v)
            healed = rv = 0
            if dead:
                if amt > 0: U[1]["hp"] = min(amt, U[1]["mx"]); healed = U[1]["hp"]; rv = 1
            elif amt > 0:
                healed = min(amt, U[1]["mx"] - U[1]["hp"]); U[1]["hp"] += healed
            want.append("castrow st=0 hit=1 el=0 out=0 dmg=0 heal=%d refl=0 died=0 mp=%d si=-1 sd=0 sc=0 rv=%d" % (healed, cost, rv))
        p = subprocess.run([exe, folder, str(seed)], input="\n".join(lines) + "\n", capture_output=True, text=True)
        got = p.stdout.split("\n")[2:-1]
        for g, w in zip(got, want):
            n += 1
            if g != w:
                bad += 1
                if bad < 6: print("MISMATCH\n  got ", g, "\n  want", w)
    print("healing in the battle layer vs Python model: %d mismatches in %d results" % (bad, n))
    sys.exit(1 if bad else 0)
main()
