# Derived combat numbers (confirmed by emulation)

At the start of a fight, `COMBAT.BIN` routine `0x0603CC84` (original, unpatched file)
fills these fields of a fighter from its level `L` (u16 at +22) and its six
stats `S1..S6` (bytes at +44..+49, copied from DEVILS.BIN bytes 12-17).
Integer division truncates. Result fields are 16-bit.

| Field | Formula | Notes |
|---|---|---|
| +28 | 2 x (S1 + L) | looks like physical attack power (S1 = Strength?) |
| +30 | S5 + (S1 + S6)/4 + floor(1.5 x L) | agility/luck based; role unconfirmed |
| +32 | 2 x (S4 + L) | looks like defense (S4 = Vitality?) |
| +34 | S5 + (S2 + S6)/4 + floor(1.5 x L) | agility/luck based; role unconfirmed |
| +36 | S2/2 + 2 x S3 | looks like magic power (S3 = Magic?) |
| +38 | S2 + (S3 + 2 x S4 + 2 x L)/4 | role unconfirmed |
| +42 (byte) | min(5, floor(2.5 x S2 / isqrt(L + 1))) | uses single-precision float; 0 to 5 |

`isqrt` is the game's integer square root (routine `0x0603DE54`).

## How this was checked
`tools/check_derived_stats.py` runs the game's own routine in an SH-2 emulator
on 5,000 random (level, stats) pairs and compares against the formulas:
0 mismatches on the unpatched `COMBAT.BIN`.

## What is not known yet
The names and exact roles of the six fields. They are read by the damage routine
near `0x06030150` (fighter structs are 84 bytes for enemies and 68 for party
members), which has not been decoded.
