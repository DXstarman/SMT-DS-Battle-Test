"""Minimal SH-2 interpreter (big-endian) for running game routines as a test oracle.
Original code. Used only to execute routines from a disc the user owns."""
import struct

M32 = 0xFFFFFFFF


def s32(x):
    x &= M32
    return x - (1 << 32) if x & 0x80000000 else x


def s8(x):
    x &= 0xFF
    return x - 256 if x & 0x80 else x


def s16(x):
    x &= 0xFFFF
    return x - 65536 if x & 0x8000 else x


class Mem:
    def __init__(self):
        self.pages = {}

    def _p(self, a):
        k = (a & M32) >> 12
        p = self.pages.get(k)
        if p is None:
            p = self.pages[k] = bytearray(4096)
        return p

    def load(self, addr, data):
        for i, b in enumerate(data):
            self._p(addr + i)[(addr + i) & 0xFFF] = b

    def r8(self, a):
        return self._p(a)[a & 0xFFF]

    def r16(self, a):
        return (self.r8(a) << 8) | self.r8(a + 1)

    def r32(self, a):
        return (self.r16(a) << 16) | self.r16(a + 2)

    def w8(self, a, v):
        self._p(a)[a & 0xFFF] = v & 0xFF

    def w16(self, a, v):
        self.w8(a, v >> 8)
        self.w8(a + 1, v)

    def w32(self, a, v):
        self.w16(a, v >> 16)
        self.w16(a + 2, v)

    def read(self, a, n):
        return bytes(self.r8(a + i) for i in range(n))


class Halt(Exception):
    pass


class CPU:
    RETADDR = 0xDEAD0000

    def __init__(self, mem):
        self.m = mem
        self.r = [0] * 16
        self.pc = 0
        self.pr = 0
        self.T = 0
        self.S = 0
        self.M = 0
        self.Q = 0
        self.gbr = 0
        self.mach = 0
        self.macl = 0
        self.steps = 0

    def call(self, addr, args=(), sp=0x06100000, maxsteps=5_000_000):
        self.r = [0] * 16
        for i, a in enumerate(args):
            self.r[4 + i] = a & M32
        self.r[15] = sp
        self.pr = self.RETADDR
        self.pc = addr
        self.steps = 0
        while self.pc != self.RETADDR:
            self.step()
            self.steps += 1
            if self.steps > maxsteps:
                raise Halt("step limit")
        return self.r[0]

    # ------------------------------------------------------------------
    def step(self):
        m = self.m
        pc = self.pc
        op = m.r16(pc)
        self.pc = pc + 2
        self.exec(op, pc, False)

    def delay(self, target, pc):
        """run delay slot at pc+2 then jump"""
        dpc = pc + 2
        op = self.m.r16(dpc)
        self.pc = dpc + 2
        self.exec(op, dpc, True)
        self.pc = target & M32

    def exec(self, op, pc, in_delay):
        r = self.r
        m = self.m
        n = (op >> 8) & 15
        mm = (op >> 4) & 15
        hi = op >> 12
        lo = op & 15
        d8 = op & 0xFF
        if hi == 0:
            if lo == 2:
                if mm == 0:
                    r[n] = (self.T | (self.S << 1) | (self.Q << 8) | (self.M << 9)) & M32
                elif mm == 1:
                    r[n] = self.gbr
                else:
                    raise Halt("stc %04x" % op)
            elif lo == 3:
                if mm == 0:  # bsrf
                    self.pr = (pc + 4) & M32
                    self.delay(pc + 4 + r[n], pc)
                elif mm == 2:  # braf
                    self.delay(pc + 4 + r[n], pc)
                else:
                    raise Halt("op %04x" % op)
            elif lo == 4:
                m.w8((r[0] + r[n]) & M32, r[mm])
            elif lo == 5:
                m.w16((r[0] + r[n]) & M32, r[mm])
            elif lo == 6:
                m.w32((r[0] + r[n]) & M32, r[mm])
            elif lo == 7:
                p = s32(r[n]) * s32(r[mm])
                self.macl = p & M32
            elif lo == 8:
                if op == 0x0008:
                    self.T = 0
                elif op == 0x0018:
                    self.T = 1
                elif op == 0x0028:
                    self.mach = self.macl = 0
                else:
                    raise Halt("op %04x" % op)
            elif lo == 9:
                if op == 0x0009:
                    pass
                elif op == 0x0019:
                    self.M = self.Q = self.T = 0
                elif mm == 2:
                    r[n] = self.T
                else:
                    raise Halt("op %04x" % op)
            elif lo == 0xA:
                if mm == 0:
                    r[n] = self.mach
                elif mm == 1:
                    r[n] = self.macl
                elif mm == 2:
                    r[n] = self.pr
                else:
                    raise Halt("op %04x" % op)
            elif lo == 0xB:
                if op == 0x000B:  # rts
                    self.delay(self.pr, pc)
                else:
                    raise Halt("op %04x" % op)
            elif lo == 0xC:
                r[n] = s8(m.r8((r[0] + r[mm]) & M32)) & M32
            elif lo == 0xD:
                r[n] = s16(m.r16((r[0] + r[mm]) & M32)) & M32
            elif lo == 0xE:
                r[n] = m.r32((r[0] + r[mm]) & M32)
            else:
                raise Halt("op %04x" % op)
        elif hi == 1:
            m.w32((r[n] + lo * 4) & M32, r[mm])
        elif hi == 2:
            if lo == 0:
                m.w8(r[n], r[mm])
            elif lo == 1:
                m.w16(r[n], r[mm])
            elif lo == 2:
                m.w32(r[n], r[mm])
            elif lo == 4:
                r[n] = (r[n] - 1) & M32
                m.w8(r[n], r[mm])
            elif lo == 5:
                r[n] = (r[n] - 2) & M32
                m.w16(r[n], r[mm])
            elif lo == 6:
                r[n] = (r[n] - 4) & M32
                m.w32(r[n], r[mm])
            elif lo == 7:  # div0s
                self.Q = (r[n] >> 31) & 1
                self.M = (r[mm] >> 31) & 1
                self.T = self.Q ^ self.M
            elif lo == 8:
                self.T = 1 if (r[n] & r[mm]) == 0 else 0
            elif lo == 9:
                r[n] &= r[mm]
            elif lo == 0xA:
                r[n] ^= r[mm]
            elif lo == 0xB:
                r[n] |= r[mm]
            elif lo == 0xC:
                a, b = r[n], r[mm]
                self.T = int(any(((a >> s) & 0xFF) == ((b >> s) & 0xFF) for s in (0, 8, 16, 24)))
            elif lo == 0xD:
                r[n] = ((r[mm] << 16) | (r[n] >> 16)) & M32
            elif lo == 0xE:
                self.macl = ((r[n] & 0xFFFF) * (r[mm] & 0xFFFF)) & M32
            elif lo == 0xF:
                self.macl = (s16(r[n]) * s16(r[mm])) & M32
            else:
                raise Halt("op %04x" % op)
        elif hi == 3:
            a, b = r[n], r[mm]
            if lo == 0:
                self.T = int(a == b)
            elif lo == 2:
                self.T = int(a >= b)
            elif lo == 3:
                self.T = int(s32(a) >= s32(b))
            elif lo == 4:  # div1
                self.div1(n, mm)
            elif lo == 5:  # dmulu.l
                p = a * b
                self.mach, self.macl = (p >> 32) & M32, p & M32
            elif lo == 6:
                self.T = int(a > b)
            elif lo == 7:
                self.T = int(s32(a) > s32(b))
            elif lo == 8:
                r[n] = (a - b) & M32
            elif lo == 0xA:  # subc
                t = a - b - self.T
                self.T = int(t < 0)
                r[n] = t & M32
            elif lo == 0xB:  # subv
                t = s32(a) - s32(b)
                self.T = int(t < -(1 << 31) or t > (1 << 31) - 1)
                r[n] = t & M32
            elif lo == 0xC:
                r[n] = (a + b) & M32
            elif lo == 0xD:  # dmuls.l
                p = s32(a) * s32(b)
                p &= (1 << 64) - 1
                self.mach, self.macl = (p >> 32) & M32, p & M32
            elif lo == 0xE:  # addc
                t = a + b + self.T
                self.T = int(t > M32)
                r[n] = t & M32
            elif lo == 0xF:
                t = s32(a) + s32(b)
                self.T = int(t < -(1 << 31) or t > (1 << 31) - 1)
                r[n] = t & M32
            else:
                raise Halt("op %04x" % op)
        elif hi == 4:
            self.op4(op, n, mm, lo, pc)
        elif hi == 5:
            r[n] = m.r32((r[mm] + lo * 4) & M32)
        elif hi == 6:
            a = r[mm]
            if lo == 0:
                r[n] = s8(m.r8(a)) & M32
            elif lo == 1:
                r[n] = s16(m.r16(a)) & M32
            elif lo == 2:
                r[n] = m.r32(a)
            elif lo == 3:
                r[n] = a
            elif lo == 4:
                v = s8(m.r8(a)) & M32
                if n != mm:
                    r[mm] = (a + 1) & M32
                r[n] = v
            elif lo == 5:
                v = s16(m.r16(a)) & M32
                if n != mm:
                    r[mm] = (a + 2) & M32
                r[n] = v
            elif lo == 6:
                v = m.r32(a)
                if n != mm:
                    r[mm] = (a + 4) & M32
                r[n] = v
            elif lo == 7:
                r[n] = (~a) & M32
            elif lo == 8:
                r[n] = (a & 0xFFFF0000) | ((a & 0xFF) << 8) | ((a >> 8) & 0xFF)
            elif lo == 9:
                r[n] = ((a << 16) | (a >> 16)) & M32
            elif lo == 0xA:  # negc
                t = 0 - a - self.T
                self.T = int(t < 0)
                r[n] = t & M32
            elif lo == 0xB:
                r[n] = (-a) & M32
            elif lo == 0xC:
                r[n] = a & 0xFF
            elif lo == 0xD:
                r[n] = a & 0xFFFF
            elif lo == 0xE:
                r[n] = s8(a) & M32
            elif lo == 0xF:
                r[n] = s16(a) & M32
        elif hi == 7:
            r[n] = (r[n] + s8(d8)) & M32
        elif hi == 8:
            sub = n
            if sub == 0:
                m.w8((r[mm] + lo) & M32, r[0])
            elif sub == 1:
                m.w16((r[mm] + lo * 2) & M32, r[0])
            elif sub == 4:
                r[0] = s8(m.r8((r[mm] + lo) & M32)) & M32
            elif sub == 5:
                r[0] = s16(m.r16((r[mm] + lo * 2) & M32)) & M32
            elif sub == 8:
                self.T = int(s32(r[0]) == s8(d8))
            elif sub == 9:
                if self.T:
                    self.pc = (pc + 4 + s8(d8) * 2) & M32
            elif sub == 0xB:
                if not self.T:
                    self.pc = (pc + 4 + s8(d8) * 2) & M32
            elif sub == 0xD:
                if self.T:
                    self.delay(pc + 4 + s8(d8) * 2, pc)
                else:
                    self.pc = (pc + 2) & M32
                    # delay slot executes anyway
                    self.exec_delay_notaken(pc)
            elif sub == 0xF:
                if not self.T:
                    self.delay(pc + 4 + s8(d8) * 2, pc)
                else:
                    self.exec_delay_notaken(pc)
            else:
                raise Halt("op %04x" % op)
        elif hi == 9:
            r[n] = s16(m.r16(pc + 4 + d8 * 2)) & M32
        elif hi == 0xA:
            disp = op & 0xFFF
            if disp & 0x800:
                disp -= 0x1000
            self.delay(pc + 4 + disp * 2, pc)
        elif hi == 0xB:
            disp = op & 0xFFF
            if disp & 0x800:
                disp -= 0x1000
            self.pr = (pc + 4) & M32
            self.delay(pc + 4 + disp * 2, pc)
        elif hi == 0xC:
            sub = n
            if sub == 0:
                m.w8((self.gbr + d8) & M32, r[0])
            elif sub == 1:
                m.w16((self.gbr + d8 * 2) & M32, r[0])
            elif sub == 2:
                m.w32((self.gbr + d8 * 4) & M32, r[0])
            elif sub == 4:
                r[0] = s8(m.r8((self.gbr + d8) & M32)) & M32
            elif sub == 5:
                r[0] = s16(m.r16((self.gbr + d8 * 2) & M32)) & M32
            elif sub == 6:
                r[0] = m.r32((self.gbr + d8 * 4) & M32)
            elif sub == 7:
                r[0] = ((pc + 4) & ~3) + d8 * 4
            elif sub == 8:
                self.T = int((r[0] & d8) == 0)
            elif sub == 9:
                r[0] &= d8
            elif sub == 0xA:
                r[0] ^= d8
            elif sub == 0xB:
                r[0] |= d8
            elif sub == 0xC:
                self.T = int((m.r8((self.gbr + r[0]) & M32) & d8) == 0)
            elif sub == 0xD:
                a = (self.gbr + r[0]) & M32
                m.w8(a, m.r8(a) & d8)
            elif sub == 0xE:
                a = (self.gbr + r[0]) & M32
                m.w8(a, m.r8(a) ^ d8)
            elif sub == 0xF:
                a = (self.gbr + r[0]) & M32
                m.w8(a, m.r8(a) | d8)
            else:
                raise Halt("trapa/op %04x at %08x" % (op, pc))
        elif hi == 0xD:
            r[n] = m.r32(((pc + 4) & ~3) + d8 * 4)
        elif hi == 0xE:
            r[n] = s8(d8) & M32
        else:
            raise Halt("op %04x at %08x" % (op, pc))

    def exec_delay_notaken(self, pc):
        """conditional delayed branch not taken: SH-2 still runs the slot"""
        dpc = pc + 2
        op = self.m.r16(dpc)
        self.pc = dpc + 2
        self.exec(op, dpc, True)

    def div1(self, n, mm):
        r = self.r
        old_q = self.Q
        self.Q = (r[n] >> 31) & 1
        r[n] = ((r[n] << 1) | self.T) & M32
        tmp0 = r[n]
        b = r[mm]
        if old_q == 0:
            if self.M == 0:
                r[n] = (r[n] - b) & M32
                t1 = int(r[n] > tmp0)
                self.Q = t1 if self.Q == 0 else int(t1 == 0)
            else:
                r[n] = (r[n] + b) & M32
                t1 = int(r[n] < tmp0)
                self.Q = int(t1 == 0) if self.Q == 0 else t1
        else:
            if self.M == 0:
                r[n] = (r[n] + b) & M32
                t1 = int(r[n] < tmp0)
                self.Q = t1 if self.Q == 0 else int(t1 == 0)
            else:
                r[n] = (r[n] - b) & M32
                t1 = int(r[n] > tmp0)
                self.Q = int(t1 == 0) if self.Q == 0 else t1
        self.T = int(self.Q == self.M)

    def op4(self, op, n, mm, lo, pc):
        r = self.r
        m = self.m
        low = op & 0xFF
        if lo == 0xF:  # mac.w
            raise Halt("mac.w")
        if low == 0x00:
            self.T = (r[n] >> 31) & 1
            r[n] = (r[n] << 1) & M32
        elif low == 0x01:
            self.T = r[n] & 1
            r[n] >>= 1
        elif low == 0x02:
            r[n] = (r[n] - 4) & M32
            m.w32(r[n], self.mach)
        elif low == 0x04:
            t = (r[n] >> 31) & 1
            r[n] = ((r[n] << 1) | t) & M32
            self.T = t
        elif low == 0x05:
            t = r[n] & 1
            r[n] = (r[n] >> 1) | (t << 31)
            self.T = t
        elif low == 0x06:
            self.mach = m.r32(r[n])
            r[n] = (r[n] + 4) & M32
        elif low == 0x08:
            r[n] = (r[n] << 2) & M32
        elif low == 0x09:
            r[n] >>= 2
        elif low == 0x0A:
            self.mach = r[n]
        elif low == 0x0B:  # jsr
            self.pr = (pc + 4) & M32
            self.delay(r[n], pc)
        elif low == 0x10:
            r[n] = (r[n] - 1) & M32
            self.T = int(r[n] == 0)
        elif low == 0x11:
            self.T = int(s32(r[n]) >= 0)
        elif low == 0x12:
            r[n] = (r[n] - 4) & M32
            m.w32(r[n], self.macl)
        elif low == 0x15:
            self.T = int(s32(r[n]) > 0)
        elif low == 0x16:
            self.macl = m.r32(r[n])
            r[n] = (r[n] + 4) & M32
        elif low == 0x18:
            r[n] = (r[n] << 8) & M32
        elif low == 0x19:
            r[n] >>= 8
        elif low == 0x1A:
            self.macl = r[n]
        elif low == 0x1E:
            self.gbr = r[n]
        elif low == 0x20:
            self.T = (r[n] >> 31) & 1
            r[n] = (r[n] << 1) & M32
        elif low == 0x21:
            self.T = r[n] & 1
            r[n] = (s32(r[n]) >> 1) & M32
        elif low == 0x22:
            r[n] = (r[n] - 4) & M32
            m.w32(r[n], self.pr)
        elif low == 0x24:  # rotcl
            t = (r[n] >> 31) & 1
            r[n] = ((r[n] << 1) | self.T) & M32
            self.T = t
        elif low == 0x25:  # rotcr
            t = r[n] & 1
            r[n] = (r[n] >> 1) | (self.T << 31)
            self.T = t
        elif low == 0x26:
            self.pr = m.r32(r[n])
            r[n] = (r[n] + 4) & M32
        elif low == 0x28:
            r[n] = (r[n] << 16) & M32
        elif low == 0x29:
            r[n] >>= 16
        elif low == 0x2A:
            self.pr = r[n]
        elif low == 0x2B:  # jmp
            self.delay(r[n], pc)
        else:
            raise Halt("op %04x at %08x" % (op, pc))
