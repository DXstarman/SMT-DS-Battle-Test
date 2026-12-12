"""
Check the documented derived-stat formulas against the game's own code.

Usage:  py check_derived_stats.py <path to COMBAT.BIN from your own disc>

It loads COMBAT.BIN into a small SH-2 emulator (sh2.py), runs the game's routine
at 0x0603CC84 on thousands of random fighters, and compares the results with
the formulas in docs/derived-stats.md. Use the ORIGINAL (unpatched) COMBAT.BIN.
Reads only; nothing is modified.
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sh2

ROUTINE = 0x0603CC84
FIGHTER = 0x00300000


def model(L, S):
    s1, s2, s3, s4, s5, s6 = S
    return [
        2 * (s1 + L),
        s5 + (s1 + s6) // 4 + (3 * L) // 2,
        2 * (s4 + L),
        s5 + (s2 + s6) // 4 + (3 * L) // 2,
        s2 // 2 + 2 * s3,
        s2 + (s3 + 2 * s4 + 2 * L) // 4,
        min(5, int(2.5 * s2 / math.isqrt(L + 1))),
    ]


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    mem = sh2.Mem()
    mem.load(0x06020000, open(sys.argv[1], "rb").read())
    cpu = sh2.CPU(mem)
    random.seed(7)
    bad = 0
    n = 5000
    for _ in range(n):
        L = random.randint(1, 99)
        S = [random.randint(0, 99) for _ in range(6)]
        for i in range(80):
            mem.w8(FIGHTER + i, 0)
        mem.w16(FIGHTER + 22, L)
        for i, s in enumerate(S):
            mem.w8(FIGHTER + 44 + i, s)
        cpu.call(ROUTINE, (FIGHTER,))
        got = [mem.r16(FIGHTER + o) for o in (28, 30, 32, 34, 36, 38)] + [mem.r8(FIGHTER + 42)]
        if got != model(L, S):
            bad += 1
    print("mismatches: %d of %d" % (bad, n))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
