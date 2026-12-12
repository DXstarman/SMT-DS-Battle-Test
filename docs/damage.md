# Damage calculation (verified against the game's own code)

The damage routine is in `COMBAT.BIN` at `0x06030150` (original file). It takes the
attacker, the defender, an attack kind, and a spell/skill row. This page describes
what it does, as reproduced in `tools/damage.py`. `tools/check_damage.py` runs the
game's routine in an emulator against `damage.py` on thousands of random
situations: **0 mismatches** (demon vs demon, both directions).

## Who is who
The attacker and defender arguments are `side_flag | index`:

| Flag | Fighter | Where in work RAM |
|---|---|---|
| 0x00 | human (84-byte records) | 0x205000 |
| 0x80 | demon on the player's side (68-byte records) | 0x205680 |
| 0x40 / 0xC0 | enemy demon (68-byte records) | 0x205200 |

Fighter fields used (demon records, see derived-stats.md): +16 demon id, +22 level,
+28 physical attack, +32 defense, +36 magic power, +38 magic defense.
Humans differ: +28 melee attack, +32 gun attack, +40 magic power, +36 defense,
+42 magic defense.

## Attack kinds
- kind 3 or 16: magic
- kind 1: physical skill with a power value
- anything else (0, 2, ...): plain physical

## The formula
With `a` = attacker power for the kind (after stage change), `d` = defender defense
(after stage change), `m` = defender magic defense, `P` = power byte of the spell row
(`MAGTBL.BIN` byte 1):

1. plain physical: `base = a * (a/4 + 4) / d`
2. physical skill: `base = base + base * P / 100`
3. magic: `base = (a * P) / m` using whole-number division
4. multiply by the moon factor `/16`
5. multiply by the resistance factor `/10`
6. if the defender is "defending" (a per-fighter status byte is non-zero), divide by 2
7. drop the fraction; anything above 9998 becomes 9999; if `d` is 0 the result is 0

The game does steps 1-6 in software floating point (some in single precision), and
`damage.py` copies that rounding.

## Stat stages
A table of 8 bytes in COMBAT.BIN (`0x0602EDE0`) holds multipliers in eighths for
stage numbers 0-7. Each side keeps 4 stage bytes at `0x0607C238`:
byte 0 attack stage, byte 1 defense stage, byte 3 magic stage (byte 2 not seen used).
The attacker uses entry 0 if it is a player-side demon (flag 0x80), entry 1 otherwise;
the defender uses the other entry. (Humans and enemies therefore share one entry;
this looks odd but is what the code does.)

## Moon phase
A byte reached through the pointer at `0x06063BE0` runs 0-16; values above 8 fold to
`16 - value`. The attacker's `DEVILS.BIN` byte 23 (0-14) picks a row of a 15 x 9 table
at `0x0602EEC1` (sixteenths). Row 8 is flat. Humans use row 8.

## Resistance
`resist_lookup()` in `tools/damage.py` ports the routine at `0x0603D1C4`
(`tools/check_resist.py`: 0 mismatches in 6000 random cases).

1. Pick a profile number.
   - Demon: `DEVILS.BIN` byte 24. If the fighter's status word (+20) has bit 0x400
     the profile becomes 32; if it has bit 0x200 it becomes 33 (0x200 wins).
   - Human: if the human's status word (+24) has 0x400 / 0x200, profile 32 / 33.
     Otherwise each worn item (four bytes at +69..+72) gives a profile: byte 3 of its
     `ITEMTBL.BIN` row (the stored byte is item number - 20; row = byte - 1). The lowest
     code of the four wins. With nothing that gives a profile the code is 10 (normal),
     or 6 (no damage) for element 7.
   - Defender flag 0xC0 uses profile 0.
2. The profile is a 10-byte entry in `DVLMAP.BIN` at offset `0x3F00`; the attack element
   (byte at `0x0607C33C`, 0-19) selects a 4-bit code (even element = high nibble).
3. Status overrides, using the side's barrier word at `0x0609FA54 + 2*side`:
   elements 1 and 2 check bits 0x100 and 0x200, element 5 bit 0x400, elements 7 and 8
   bit 0x1000. If the bit is set the code becomes 6 (no damage) and the bit is
   marked used at `0x06085EB4`. Then, for elements above 11 bit 0x80, otherwise bit
   0x40, forces code 4.
4. The code indexes the 13-entry byte table at `0x0602EEB4`: low 6 bits are the factor
   in tenths. The top two bits are the outcome the caller acts on, stored at
   `0x060A07E8`: 0x00 normal damage, 0x40 no damage, 0x80 repel, 0xC0 drain.
   In code numbers: 0-2 drain (full, half, one fifth), 3-5 repel (same), 6 null,
   7 / 8 / 9 resist (one tenth, half, seven tenths), 10 normal, 11 weak (1.5x),
   12 very weak (3x). `damage.RESIST_CODES` has the same table.

### Cross-check with the game's own text
The event module `EVENT.BIN` holds, at file offset `0x54BEE`, one 34-byte text record per
profile number starting at profile 32 (so record k describes profile 32+k), and a list of
race names just after it. I decoded every profile and compared it with its record. They agree
in every case I looked at, which confirms the profile layout, the code table (including which
of the two top-bit patterns is drain and which is repel) and the element numbering:
1 Fire, 2 Ice, 3 Elec, 4 Force, 5 Psy, 6 Mind, 7 Expel, 8 Death, 9 Magic, 11 Nerve, 15 Gun,
16 Demon attack, 17 Rush, 18 Skill, 19 Sword; 12-19 together are the physical group.
Profiles 0-31 are for human equipment, 32 and 33 are the two human status profiles,
34-96 are the ones demons use. I did not copy the game's text into this repository.

## Hit check
`hit_threshold()` ports `0x0602FBD8` (`tools/check_hit.py`: 0 mismatches in 6000).
Auto-hit if the defender's status word has any bit of 0x36F0. Otherwise, for spells
(kind 3) `threshold = 2 * (2*defender_stat - (att_stat3/4 + att_stat2) + 40)`; for
everything else `diff = defender_evasion - attacker_accuracy + 16` (the derived numbers
at +34 and +30; humans using a non-melee attack use +34 and halve it with status
bit 2) and `threshold = diff*diff/32`, with a negative `diff` meaning auto-hit. The
attack hits if `(random & 0xFF) >= threshold`; a threshold above 254 always misses.
Stat stages for accuracy (byte 2) and the spell stat (byte 3) apply first.

## Random numbers and spread
`lcg_next()`: state * 0x41C64E6D + 0x3039 (32-bit), value = high 16 bits plus bit 15.
`spread()` (`0x06030090`) multiplies damage by the byte at `0x0607C228` (above 3 counts
as 1) and then subtracts up to 12.5 percent, uniformly, from the result
(`check_hit.py`, 0 mismatches). The final damage the player sees is therefore
`spread(damage(...))`.

## Not covered yet
- A second hit-check variant (`0x0602FE30`), used when the battle flag byte at
  `0x06080820` has bit 0x40 set. It looks items up and calls the resistance routine.
- What sets the multiplier byte at `0x0607C228` (callers at `0x060303FA`, `0x06035012`).
- Human attackers' weapon values (the routine reads them but they did not change the
  damage result in the cases tested).
