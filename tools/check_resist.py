"""
Check damage.Tables.resist_lookup against the game's own routine (COMBAT.BIN 0x0603D1C4).

Usage:  py check_resist.py <folder with extracted ORIGINAL files>
Needs: COMBAT.BIN, DEVILS.BIN, DVLMAP.BIN, MAGTBL.BIN, ITEMTBL.BIN
Random defenders (humans with random worn items, demons on either side, status
overrides, barrier bits), random elements 0-19. Prints the number of mismatches.
Reads only.
"""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sh2
import damage as dm

ROUTINE = 0x0603D1C4
HUMAN, ENEMY, PARTY = 0x205000, 0x205200, 0x205680


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    d = sys.argv[1]
    T = dm.Tables(d)
    mem = sh2.Mem()
    mem.load(0x06020000, open(os.path.join(d, "COMBAT.BIN"), "rb").read())
    mem.load(0x206000, T.devils)
    mem.load(0x20A800, T.itemtbl)
    mem.load(0x20B000, T.dvlmap)
    cpu = sh2.CPU(mem)
    random.seed(7)
    bad, N = 0, 6000
    for n in range(N):
        kind = random.choice([0, 0, 0x40, 0x80, 0xC0])
        idx = random.randint(0, 5)
        elem = random.randint(0, 19)
        side = 0 if kind & 0x80 else 1
        sw = random.choice([0, 0, random.getrandbits(16)])
        mem.w16(0x609FA54 + 2 * side, sw)
        mem.w16(0x6085EB4 + 2 * side, 0)
        mem.w8(0x60A07E8, 0xEE)
        flags = random.choice([0, 0, 0, 0x400, 0x200, 0x600, random.getrandbits(16)])
        equip = tuple(random.choice([0, 0, random.randint(131, 189)]) for _ in range(4))
        did = random.randint(1, 255)
        if kind == 0:
            base = HUMAN + 84 * idx
            for i in range(84):
                mem.w8(base + i, 0)
            mem.w16(base + 24, flags)
            for i, b in enumerate(equip):
                mem.w8(base + 69 + i, b)
        elif kind in (0x40, 0x80):
            base = (ENEMY if kind == 0x40 else PARTY) + 68 * idx
            for i in range(68):
                mem.w8(base + i, 0)
            mem.w16(base + 16, did)
            mem.w16(base + 20, flags)
        got = cpu.call(ROUTINE, (elem, kind | idx)) & 0xFF
        goto = mem.r8(0x60A07E8)
        used = mem.r16(0x6085EB4 + 2 * side)
        want = T.resist_lookup(elem, kind, did, flags, equip, sw)
        if (got, goto, used) != (want[0], want[1], want[2]):
            bad += 1
            if bad <= 5:
                print("MISMATCH", kind, idx, elem, hex(flags), equip, hex(sw),
                      (got, goto, used), want)
    print("mismatches:", bad, "of", N)


if __name__ == "__main__":
    main()
