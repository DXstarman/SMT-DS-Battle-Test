"""
Check damage.hit_threshold / lcg_next / spread against the game's own routines
(COMBAT.BIN 0x0602FBD8, 0x0602A960, 0x06030090).

Usage:  py check_hit.py <folder with extracted ORIGINAL files>
Needs: COMBAT.BIN. Random fighters, stat stages and random-number states.
Prints the number of mismatches. Reads only.
"""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sh2
import damage as dm

HUMAN, ENEMY, PARTY = 0x205000, 0x205200, 0x205680


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def s8(v):
    return v - 256 if v & 0x80 else v


def base(f, i):
    return HUMAN + 84 * i if f == 0 else (PARTY if f == 0x80 else ENEMY) + 68 * i


def predict(m, kind, af, ai, df, di, state):
    ab, db = base(af, ai), base(df, di)
    tbl = lambda b: m.r8(0x602EDE0 + (b - 256 if b > 127 else b))
    if af == 0:
        flags = m.r16(ab + 24)
        if kind == 0:
            acc = s16(m.r16(ab + 30))
        else:
            acc = s16(m.r16(ab + 34))
            if flags & 2:
                acc = (acc + (1 if acc < 0 else 0)) >> 1
        s3, s2 = s8(m.r8(ab + 50)), s8(m.r8(ab + 49))
    else:
        acc, s3, s2 = s16(m.r16(ab + 30)), s8(m.r8(ab + 46)), s8(m.r8(ab + 45))
    if df == 0:
        ev, st, ds = s16(m.r16(db + 38)), s8(m.r8(db + 49)), m.r16(db + 24)
    else:
        ev, st, ds = s16(m.r16(db + 34)), s8(m.r8(db + 45)), m.r16(db + 20)
    sb = 0x607C238 + (0 if af == 0x80 else 1) * 4
    acc = s16(dm.staged_signed(acc, tbl(m.r8(sb + 2))))
    s3 = s16(dm.staged_signed(s3, tbl(m.r8(sb + 3))))
    th = dm.hit_threshold(kind, acc, s3, s2, ev, st, ds)
    if th is None:
        return 1
    if th > 254:
        return 0
    _, v = dm.lcg_next(state)
    return 1 if (v & 0xFF) >= th else 0


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    d = sys.argv[1]
    m = sh2.Mem()
    m.load(0x06020000, open(os.path.join(d, "COMBAT.BIN"), "rb").read())
    c = sh2.CPU(m)
    c.gbr = 0x06200000
    random.seed(5)
    bad, N = 0, 6000
    for _ in range(N):
        af = random.choice([0, 0, 0x40, 0x80]); df = random.choice([0, 0, 0x40, 0x80])
        ai, di = random.randint(0, 5), random.randint(0, 5)
        kind = random.choice([0, 1, 2, 3, 3, 16])
        for f, i in ((af, ai), (df, di)):
            b = base(f, i)
            for o in range(0, 84, 2):
                m.w16(b + o, random.getrandbits(16) if random.random() < .4 else random.randint(0, 400))
            if f == 0:
                m.w16(b + 24, random.choice([0, 2, 0x36F0, random.getrandbits(16) & 0x3FF, random.getrandbits(16)]))
            else:
                m.w16(b + 20, random.choice([0, 0, 0x100, 0x36F0 & random.getrandbits(16), random.getrandbits(16) & 0xC00000]))
        for i in range(8):
            m.w8(0x607C238 + i, random.randint(-4, 7) & 255)
        st = random.getrandbits(32)
        m.w32(c.gbr + 820, st)
        got = c.call(0x602FBD8, (af | ai, df | di, kind)) & 0xFFFFFFFF
        if got != predict(m, kind, af, ai, df, di, st):
            bad += 1
    print("hit check mismatches:", bad, "of", N)
    bad = 0
    for _ in range(3000):
        st = random.getrandbits(32); dmg = random.randint(0, 9999); mult = random.randint(0, 5)
        m.w32(c.gbr + 820, st); m.w8(0x607C228, mult)
        got = c.call(0x6030090, (dmg,)); got = got - (1 << 32) if got & 0x80000000 else got
        _, v = dm.lcg_next(st)
        if got != dm.spread(dmg, mult, v):
            bad += 1
    print("damage spread mismatches:", bad, "of 3000")


if __name__ == "__main__":
    main()
