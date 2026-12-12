"""
Check tools/damage.py against the game's own damage routine.

Usage:  py check_damage.py <folder with extracted ORIGINAL files>
Needs in that folder: COMBAT.BIN, DEVILS.BIN, DVLMAP.BIN, MAGTBL.BIN

Runs the routine at 0x06030150 in the SH-2 emulator (sh2.py) on thousands of
random demon-vs-demon situations (random stats, stat stages, moon phase, element,
defending) and compares with damage.py. Prints the number of mismatches.
Reads only. Do not commit anything this produces.
"""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sh2
import damage as dm

ENEMY, PARTY = 0x205200, 0x205680
ROUTINE = 0x06030150
DERIVED = 0x0603CC84


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    d = sys.argv[1]
    T = dm.Tables(d)
    mem = sh2.Mem()
    mem.load(0x06020000, open(os.path.join(d, "COMBAT.BIN"), "rb").read())
    mem.load(0x209800, T.magtbl)
    mem.load(0x206000, T.devils)
    mem.load(0x20B000, T.dvlmap)
    cpu = sh2.CPU(mem)
    mem.w32(0x6063BE0, 0x00300500)          # pointer to the moon-phase byte
    rows = [r for r in range(1, 235) if T.spell_power(r) > 0]
    random.seed(99)
    bad, N = 0, 3000
    for _ in range(N):
        party_attacks = random.random() < 0.5
        af, ab = (0x80, PARTY) if party_attacks else (0x40, ENEMY)
        df, db = (0x40, ENEMY) if party_attacks else (0x80, PARTY)
        for i in range(68):
            mem.w8(ab + i, 0); mem.w8(db + i, 0)
        tab = [random.randint(-4, 7) for _ in range(8)]
        for i, v in enumerate(tab):
            mem.w8(0x607C238 + i, v & 255)
        raw = random.randint(0, 16)
        mem.w8(0x300500, raw)
        phase = raw if raw <= 8 else 16 - raw
        elem = random.randint(0, 19)
        mem.w8(0x607C33C, elem)
        defending = random.random() < 0.3
        mem.w8(0x609F9CA, 0); mem.w8(0x609F9BE, 0)
        mem.w8(0x609F9CA if df == 0x80 else 0x609F9BE, 1 if defending else 0)
        aid, did = random.randint(1, 255), random.randint(1, 255)
        kind, row = random.choice([0, 1, 2, 3, 16]), random.choice(rows)
        A, M = random.randint(1, 500), random.randint(1, 500)
        D, D2 = random.randint(1, 400), random.randint(1, 400)
        mem.w16(ab + 16, aid); mem.w16(ab + 28, A); mem.w16(ab + 36, M)
        mem.w16(db + 16, did); mem.w16(db + 32, D); mem.w16(db + 38, D2)
        got = cpu.call(ROUTINE, (af, df, kind, row))
        a_side = 0 if af == 0x80 else 1
        d_side = 1 - a_side
        magic = kind in (3, 16)
        a = dm.staged(M if magic else A, tab[a_side * 4 + (3 if magic else 0)], T)
        d = dm.staged(D, tab[d_side * 4 + 1], T)
        mt = T.moon_type(aid)
        mm = T.moon[mt if mt <= 14 else 0][phase]
        exp = dm.damage(kind, a, T.spell_power(row), d, D2, mm,
                        T.affinity_tenths(did, elem), defending)
        if got != exp:
            bad += 1
    print("mismatches: %d of %d" % (bad, N))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
