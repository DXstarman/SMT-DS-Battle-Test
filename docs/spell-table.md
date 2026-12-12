# MAGTBL.BIN

2,048 bytes of 8-byte rows, loaded at `0x209800`.
**Row = spell slot - 20.** Slots 21-254 are rows 1-234. Row 0 is empty.

| Byte | Meaning | Status |
|---|---|---|
| 0 | type/element (21 fire, 22 ice, 23 electric, 24 force, 25 psychic, 27 expel, 28 death, 31-33 physical) | partly confirmed |
| 1 | power | confirmed |
| 2 | targeting bits | unknown |
| 3 | cost: MP for table rows 1-159, percent of the caster's max HP for rows 160 and up (physical skills) | confirmed in COMBAT.BIN |
| 4 | effect group (01 attack magic, 02 physical, 05 ailment, 81-8B heal/buff, 0E enemy only, FF none) | inferred |
| 6-7 | ailment bits: byte 7 = 80 freeze, 40 shock, 20 sleep, 10 bind, 08 panic, 04 happy, 02 poison, 01 close; byte 6 = 20 stone, 10 paralyze, 04 mirror, 02 card, 01 charm (80 death/expel?) | inferred |

Names are in `MAGNAME.DAT` (glyph codes, see disc-and-memory.md).
Demon records point at spells by **row**, not slot.

## Names and element numbers (new)
- English spell names are plain ASCII in the patched `COMBAT.BIN`: 16-byte entries from `0x39D0`,
  entry = MAGTBL row (row 1 = Agi, row 9 = Zio, row 46 = Dia, row 223 = Escape).
- Byte 0 is hexadecimal; `byte0 - 0x20` is the element number used by the resistance table
  (0x21 fire = 1 ... 0x29 = 9; physical skills 0x31-0x33 give 17-19, plausible but not traced yet).

## Effect groups (byte 4 of each 8-byte row), read from the table plus the English names

Rows are 8 bytes (256 rows); names are 16-byte entries in COMBAT.BIN, one per row.
This is a classification from the table contents only. The game's handling code for the
groups other than 1 and 2 has NOT been decoded yet.

| byte 4 | what the rows are | examples |
|---|---|---|
| 0x01 | attack magic (power in byte 1, element = byte 0 - 0x20) | Agi, Bufu, Zio, Zan, Psi, Megido, monster breaths |
| 0x02 | physical skills (power in byte 1) | Spinning Slash, Vulcan Kick, Bite |
| 0x03 | instant-kill light/dark | Hama, Hanma, Hamaon, Mudo, Mudora, Mudoon |
| 0x04-0x09 | stat debuffs/negations | Makajam, Tarunda, Rakunda, Sukunda, Dekaja |
| 0x05 | status ailments; byte 6 holds the ailment bit (0x01 sleep-like ... 0x20 etc., unconfirmed) | Dormina, Marin, Shibaboo, Shuff, Kyou, Petrify |
| 0x0E | special/boss and enemy skills | Life Drain, Vampire, Genocide Blade |
| 0x81 | healing and cures (heal amount is NOT in the row) | Dia, Diarama, Diarahan, Media, Recarm, Patra |
| 0x82-0x8B | barriers and buffs | Tetrakarn, Makarakarn, Tarukaja, Rakukaja, Sukukaja |
| 0xFF | field/utility and unused "Reserve" rows | Traesto, Estoma, Escape |

Byte 3 is the MP cost for rows below 160 (heal rows included: Dia 2, Diarama 4, Diarahan 12).


## Decoded effect rules (this section is checked against the game's code)

How the game's own routines treat the rows, found by reading COMBAT.BIN and running the routines in the
emulator (tools/check_heal.py, check_damage.py, check_hit.py):

**Stat stages.** Each SIDE (party / foes) has four counters, range -4 to +7: attack, defense, accuracy, magic.
Multipliers in eighths for -4..+7 are 4,5,6,7,8,10,11,12,13,14,15,16 (table at 0x0602EDDC), so -4 is half strength and +7 is double.
They feed the damage and hit routines (verified in the emulator). The spells (executor 0x0602E166, jump table keyed by row):
- rows 42, 43, 44 (Tarunda, Rakunda, Sukunda): counter 0/1/2 of the target's side goes down by 1, unless it is already -4.
- row 45 (Dekaja): the target side's positive counters are reset to 0.
- rows 67-70 (Tarukaja, Rakukaja, Sukukaja, Makakaja): counter 0-3 of the caster's side goes up by 1, unless it is above 6.
- row 71 (Dekunda): the caster side's negative counters are reset to 0.
Not yet decoded: whether any hit roll or resist check comes first.

**Healing** (routine 0x060306C0; the game then applies the amount elsewhere). With caster stat s3 (third of the six stats),
target stats s6 and s2 (sixth and second), all signed bytes, and r = one random number & 15:
- base = 2*s3(caster) + s6(target) + s2(target) + r
- Dia, Media, Nurse, Saint's (rows 46, 49, 102, 103): base. Diarama, Mediarama, Warm Embrace (47, 50, 104): 4 x base.
- Diarahan, Mediarahan, Recarmdra (48, 51, 63): the target's max HP.
- Dead target: all of the above give 0, except Recarm (61) = max HP / 4 (rounded down) and Samarecarm (62) = max HP.
  On a living target 61 and 62 give 0.
Humans use sums of equipment-based stats and are not covered. How the amount is applied (cap, revive HP, negative values) is a placeholder.

**Healing, applying the amount** (COMBAT.BIN 0x06031ECC, checked in the emulator by tools/check_status.py). On a living
target: nothing if the amount is 0 or less or HP is already full; otherwise HP + amount, capped at max HP. A target whose status
word has bit 0x4000 is not healed (an enemy demon in that state is killed instead). A dead target is not healed by this routine;
how a revive spell sets the HP of the revived demon is still a placeholder (the cure routine 0x06031F98 sets HP to 1 if it was
0 and clears the cured bits, but the order of cure and heal amount was not traced).

**Instant kill and ailment spells.** Rows whose byte 2 has bit 0x40 (21-26 Hama..Mudoon, 30-41 Dormina..Makajam,
90-101 Bind Voice..Petrify, 112 Evil Eye, plus enemy skills in group 0x0E that this engine does not cover) use their own
hit routine, COMBAT.BIN 0x0602FE30. All of the following is checked in the emulator (tools/check_status.py, 0 mismatches):
- chance = trunc( (resist byte & 63) * trunc( A / D ) / 10 ), where A = (stat6(attacker)/4 + stat2(attacker)) * power and
  D = stat2(target) + stat6(target)/4 (stat2 and stat6 are the second and sixth stat, i.e. fighter bytes +45 and +49; the
  game widens each signed byte to 16 bits without sign extension, so a "negative" stat becomes a huge number; D = 0 gives 0).
  The result is a signed 16-bit value. power = MAGTBL byte 1.
- The resist byte is what the resistance lookup returns for the spell's element (type - 0x20: Hama = 7 Expel, Mudo = 8 Death,
  Dormina/Shipani/Lullaby/Panic... = 6 Mind, etc.). If its top two bits are set (null, repel, drain) the chance is 0.
- The spell hits when chance > (random number & 63). One random number is used, except when the target's status word has bit
  0x4000 and the element is 7 (Hama family): that is an automatic hit without a random number.
- On a hit, every set bit of the row's 16-bit status word (MAGTBL bytes 6-7) is applied one at a time from 0x8000 downward, by
  the routine at 0x0603D4D0. Bit index idx = 0 is 0x8000 (dead), 1 = 0x4000, 2 = 0x2000 (Petrify), 3 = 0x1000 (Paralyze Eye,
  Arachno, Death), 4 = 0x0800, 5 = 0x0400 (Kyou family), 6 = 0x0200 (Shuff family), 7 = 0x0100 (Marin, Insanity Eye,
  Sexy Dance), 8 = 0x0080, 9 = 0x0040, 10 = 0x0020 (Dormina, Lullaby), 11 = 0x0010 (Shibaboo, Bind Voice, Magne),
  12 = 0x0008 (Shipani, Panic), 13 = 0x0004 (Happirma, Happy), 14 = 0x0002 (Venom), 15 = 0x0001 (Makajam, Yakushi).
- A status is refused if the target already has that bit, if the target's word is exactly 0x4000 and the new bit is 0x2000
  or lower, or - when the target already has an equal or higher word - unless the new bit is one of the "0x3C group" (0x20, 0x10,
  0x08, 0x04) and beats the group bit already there, or is 0x0002/0x0001 and the target's word is 0xFF or less.
- Applying: bits above 0x00FF (idx 0-7) REPLACE the whole word. 0x0080 and 0x0040 keep the low byte and drop the upper byte.
  0x0020 / 0x0010 / 0x0008 / 0x0004 are mutually exclusive (a stronger one replaces a weaker one, a weaker or equal one is
  ignored); they keep 0xC3 and drop the upper byte. 0x0002 and 0x0001 are simply added.
- Death (bit 0x8000) sets the word to 0x8000; for human and enemy fighters it also sets HP to 0. A party demon keeps its HP
  number but is dead through the 0x8000 flag (the engine sets HP to 0 for it, which behaves the same).
- A miss does nothing else. Humans as targets: the original routine reads the stats of the human slot with the ATTACKER's
  index (a quirk of the original code, only visible with more than one human).
**Who can act** (COMBAT.BIN 0x0603D7D4, verified): a fighter can take its turn only if it is alive and its status word has none of the bits 0x36F0 (0x2000, 0x1000, 0x0400, 0x0200, 0x0080, 0x0040, 0x0020, 0x0010). Those same bits make an attack against the fighter hit automatically. Bits 0x0100 (Marin family), 0x0008, 0x0004, 0x0002, 0x0001 do not stop a turn by this test; what they do instead is not decoded. The engine's turn order now skips fighters that cannot act.

The names above come from the spell names in MAGTBL.BIN; what each ailment DOES in battle (skipped turns, poison damage, charm,
bind, ...) lives in the turn loop and is **not decoded yet**, nor are barriers and field spells.
