"""Check the instant-kill / ailment model in tools/damage.py against the game's own routines in the emulator:
  - status hit chance and roll   COMBAT.BIN 0x0602FE30
  - status application           COMBAT.BIN 0x0603D4D0 (and 0x0603D3FC)
  - HP healing application       COMBAT.BIN 0x06031ECC
Usage:  py check_status.py <folder with extracted COMBAT.BIN and MAGTBL.BIN>
Random fighters, random status words, all status rows. Reads only. Prints the number of mismatches."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sh2
import damage as dm

HUMAN, ENEMY, PARTY = 0x205000, 0x205200, 0x205680


def base(f, i):
    return HUMAN + 84 * i if f == 0 else (PARTY if f == 0x80 else ENEMY) + 68 * i


def sb(v):
    return v - 256 if v & 128 else v


def stat_addr(f, i):
    return base(f, i) + (24 if f == 0 else 20)


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    d = sys.argv[1]
    m = sh2.Mem()
    m.load(0x06020000, open(os.path.join(d, "COMBAT.BIN"), "rb").read())
    m.load(0x209800, open(os.path.join(d, "MAGTBL.BIN"), "rb").read())
    c = sh2.CPU(m)
    c.gbr = 0x06200000
    random.seed(11)
    # 1. hit routine. The resistance lookup (0x0603D1C4) is replaced by a stub that returns a chosen byte, so the
    #    table byte can be varied freely; its own port is checked by check_resist.py.
    bad, N = 0, 6000
    for _ in range(N):
        af = random.choice([0, 0x40, 0x80]); df = random.choice([0, 0x40, 0x80])
        ai = random.randint(0, 3); di = random.randint(0, 3)
        row = random.choice(dm.STATUS_ROWS)
        f = random.choice([0, 4, 10, 10, 10, 11, 12, 20, 30, 63, 0x40, 0x8A, 0xCA, 6])
        m.w16(0x603D1C4, 0xE000 | f); m.w16(0x603D1C6, 0x000B); m.w16(0x603D1C8, 0x0009)
        for fid, i in ((af, ai), (df, di)):
            b = base(fid, i)
            for o in range(0, 84 if fid == 0 else 68):
                m.w8(b + o, random.choice([0, random.randint(0, 60), random.randint(0, 255)]))
            m.w16(stat_addr(fid, i), random.choice([0, 0x4000, random.getrandbits(16)]))
        m.w8(0x60A09F8, row); element = random.choice([7, 6, 8, 10]); m.w8(0x607C33C, element)
        st = random.getrandbits(32); m.w32(c.gbr + 820, st)
        got = c.call(0x602FE30, (af | ai, df | di, random.choice([1, 3]))) & 0xFFFFFFFF
        # NOTE: when the defender is a human the game reads the human slot of the ATTACKER's index (a quirk of the
        # original code that this check reproduces).
        dbase = base(df, ai if df == 0 else di)
        if af == 0:
            a2 = sum(sb(m.r8(base(af, ai) + o)) for o in (49, 55, 61)); a6 = sum(sb(m.r8(base(af, ai) + o)) for o in (53, 59, 65))
        else:
            a2, a6 = sb(m.r8(base(af, ai) + 45)), sb(m.r8(base(af, ai) + 49))
        if df == 0:
            d2 = sum(sb(m.r8(dbase + o)) for o in (49, 55, 61)); d6 = sum(sb(m.r8(dbase + o)) for o in (53, 59, 65))
        else:
            d2, d6 = sb(m.r8(dbase + 45)), sb(m.r8(dbase + 49))
        # sums of three signed bytes are not single bytes: pass them through the 16 bit path directly
        def w(v):
            return v & 0xFFFF
        power = m.r8(0x209801 + 8 * row)
        dstat = m.r16(stat_addr(df, ai if df == 0 else di))
        A = dm._s32(((w(a6) >> 2) + w(a2)) * power)
        D = ((w(d6) >> 2) + w(d2)) & 0xFFFFFFFF
        q = 0 if D == 0 else dm._tdiv(A, D)
        t = dm._s32((f & 63) * q); ch = dm._tdiv(t, 10)
        if f & 192: ch = 0
        ch &= 0xFFFF; ch = ch - 0x10000 if ch >= 0x8000 else ch
        _, v = dm.lcg_next(st)
        hit, _used = dm.status_hit(ch, dstat, element, v)
        if af == 0 and df != 0 and False:
            pass
        # the library function status_chance gives the same value for single-byte demon stats
        if af != 0 and df != 0:
            if dm.status_chance(a2 & 255, a6 & 255, power, d2 & 255, d6 & 255, f) != ch:
                bad += 1
        if got != hit:
            bad += 1
            if bad < 6: print("MISMATCH hit", row, hex(af), hex(df), f, got, hit)
    print("status hit mismatches: %d of %d" % (bad, N))
    # 2. status application and HP-add
    bad2, N2 = 0, 6000
    for _ in range(N2):
        f = random.choice([0, 0x40, 0x80]); i = random.randint(0, 3)
        st = random.choice([0, 0, random.getrandbits(16), random.getrandbits(8), 0x4000, 0x20, 0x10, 0x2000, 0x8000, 0x0100, 0x1000])
        idx = random.randint(0, 15)
        for o in range(84): m.w8(HUMAN + 84 * i + o, random.getrandbits(8))
        for o in range(68): m.w8(ENEMY + 68 * i + o, random.getrandbits(8)); m.w8(PARTY + 68 * i + o, random.getrandbits(8))
        hpa = (HUMAN + 84 * i + 4) if f == 0 else base(f, i)
        m.w16(stat_addr(f, i), st); m.w32(hpa, random.randint(1, 500))
        ok, ns = dm.inflict_status(st, idx)
        got = c.call(0x603D4D0, (f | i, idx)) & 0xFF
        if got != (1 if ok else 0) or m.r16(stat_addr(f, i)) != ns or (ok and idx == 0 and f != 0x80 and m.r32(hpa) != 0):
            bad2 += 1
            if bad2 < 6: print("MISMATCH inflict", hex(f), hex(st), idx)
    print("status application mismatches: %d of %d" % (bad2, N2))
    bad3, N3 = 0, 4000
    for _ in range(N3):
        f = random.choice([0x40, 0x80]); i = random.randint(0, 3)
        for o in range(68): m.w8(base(f, i) + o, random.getrandbits(8))
        mx = random.randint(1, 999); hp = random.randint(0, mx); amt = random.randint(-50, 1200)
        stv = random.choice([0, 0, 0, 0x20, 0x4000, 0x8000])
        m.w32(base(f, i), hp); m.w32(base(f, i) + 4, mx); m.w16(base(f, i) + 20, stv)
        m.w8(base(f, i) + 40, random.choice([0x80, 0xC0]))   # 'fighter present' marker the alive test looks for
        got = c.call(0x6031ECC, (f | i, amt & 0xFFFFFFFF)) & 0xFF
        got = got - 256 if got > 127 else got
        # model: dead (0x8000) -> 0; amount <= 0 -> 1 (no change); status 0x4000 -> -1 (an enemy dies, a party demon is unchanged); full -> 0; else add, cap
        if stv & 0x8000: exp, nh = 0, hp
        elif amt <= 0: exp, nh = 1, hp
        elif stv & 0x4000: exp, nh = -1, (0 if f == 0x40 else hp)   # an enemy with 0x4000 is killed instead
        elif hp >= mx: exp, nh = 0, hp
        else: exp, nh = 1, min(hp + amt, mx)
        if got != exp or m.r32(base(f, i)) != nh:
            bad3 += 1
            if bad3 < 6: print("MISMATCH hp add", hex(f), hp, mx, amt, hex(stv), got, exp)
    print("HP add mismatches: %d of %d" % (bad3, N3))
    bad4, N4 = 0, 4000
    for _ in range(N4):
        f = random.choice([0, 0x40, 0x80]); i = random.randint(0, 3)
        for o in range(68): m.w8(base(f, i) + o, random.getrandbits(8))
        stv = random.choice([0, random.getrandbits(16), random.getrandbits(16) & 0x7FFF, 1 << random.randint(0, 15)])
        m.w16(stat_addr(f, i), stv)
        m.w8((HUMAN + 84 * i + 44) if f == 0 else base(f, i) + 40, 0xC0)
        got = c.call(0x603D7D4, (f | i,)) & 0xFF
        got = got - 256 if got > 127 else got
        if got != dm.can_act(stv):
            bad4 += 1
            if bad4 < 5: print("MISMATCH can_act", hex(f), hex(stv), got)
    print("can-act mismatches: %d of %d" % (bad4, N4))
    sys.exit(1 if (bad or bad2 or bad3 or bad4) else 0)


main()
