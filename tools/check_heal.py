"""Check tools/damage.py heal_amount against the game's own routine (COMBAT.BIN 0x060306C0) in the emulator.
Usage:  py check_heal.py <folder with extracted COMBAT.BIN and MAGTBL.BIN>
Random caster/target demons, random status words, all heal rows. Reads only."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sh2
import damage as dm

ENEMY, PARTY = 0x205200, 0x205680


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    d = sys.argv[1]
    mem = sh2.Mem()
    mem.load(0x06020000, open(os.path.join(d, "COMBAT.BIN"), "rb").read())
    mem.load(0x209800, open(os.path.join(d, "MAGTBL.BIN"), "rb").read())
    cpu = sh2.CPU(mem)
    cpu.gbr = 0x06200000
    random.seed(21)
    bad, N = 0, 6000
    for _ in range(N):
        row = random.choice(dm.HEAL_ROWS)
        for i in range(68):
            mem.w8(ENEMY + i, random.getrandbits(8)); mem.w8(PARTY + i, random.getrandbits(8))
        mx = random.randint(1, 999); hp = random.randint(0, mx)
        dead = random.random() < 0.3
        status = (random.getrandbits(16) & 0x7FFF) | (0x8000 if dead else 0)
        mem.w32(PARTY, hp); mem.w32(PARTY + 4, mx); mem.w16(PARTY + 20, status)
        st = random.getrandbits(32); mem.w32(cpu.gbr + 820, st)
        got = cpu.call(0x060306C0, (0x40, 0x80, row)) & 0xFFFF
        got = ((got + 0x8000) & 0xFFFF) - 0x8000
        _, v = dm.lcg_next(st)
        exp = dm.heal_amount(row, mem.r8(ENEMY + 46), mem.r8(PARTY + 49), mem.r8(PARTY + 45), mx, dead, v)
        if got != exp:
            bad += 1
            if bad < 5: print("MISMATCH row", row, got, exp)
    print("heal mismatches: %d of %d" % (bad, N))
    sys.exit(1 if bad else 0)


main()
