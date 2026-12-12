# DEVILS.BIN

320 records of 44 bytes, loaded at `0x206000`. The in-game demon ID is the
record number (record 0 is blank). Multi-byte numbers are big-endian.

| Byte(s) | Meaning | Status |
|---|---|---|
| 0 | level | confirmed |
| 6-7 | HP (u16) | confirmed |
| 10-11 | MP (u16) | confirmed |
| 12-17 | six base stats | confirmed copied to fighter; order inferred (see below) |
| 18 | value 0-255, scales with level; possibly reward | inferred, unproven |
| 19 | small value 0-2 or 14-22 | unknown |
| 21 | icon/race group, 0-15 (battle code adds 108 to pick an icon) | confirmed use; "race" is inferred |
| 22 bits 0-1 | alignment: 1 Law, 2 Neutral, 3 Chaos, 0 none | confirmed |
| 22 bits 2-3 | only ever 0 or 3 | flag, meaning unknown |
| 22 bits 4-7 | value 0-9, copied to the fighter | unknown |
| 23 | moon-phase behaviour type, 0-14 (8 = no moon effect, the most common); see damage.md | confirmed |
| 24 | resistance profile number (10 bytes per profile in DVLMAP.BIN); see damage.md | confirmed |
| 27 | value 0-15 read by a pre-damage step in COMBAT.BIN | unknown |
| 28, 29, 30-31, 32 | read by a different routine, possibly dialogue/recruit | unknown |
| 33-40 | up to eight spell slots, stored as `MAGTBL` **row** numbers | confirmed (35-40); 33-34 inferred |
| 41 | always 0 | confirmed |

## Stat order (inferred)
Statistics across all records: stats 1 and 4 track HP, stats 2 and 3 track MP,
stats 5 and 6 track neither. With named examples this suggests
Strength, Intelligence, Magic, Vitality, Agility, Luck.
Battle code builds two "(stat + level) x 2" values from stats 1 and 4, and uses
stats 5 and 6 as small add-ons. Exact formulas are not yet known.

## Name lookup (confirmed)
`DVLNAME.DAT` holds 8-glyph names. Record N uses name entry N-1.

## Fighter build (confirmed, in COMBAT.BIN)
At battle start a 68-byte party/fighter struct is filled from the record:
level to +22, HP/MP duplicated as current and max, stats to +44..+49,
spells to +50..+58. The party struct stores the demon ID as a u16 at +16.

## Names and spell slots (new)
- English demon names are plain ASCII in the patched `COMBAT.BIN`: 16-byte entries from file offset
  `0x1400`, entry = record number - 1 (255 names; record 159 is Barbatos). `DVLNAME.DAT` only has English
  for records 1-63 (cut to 8 letters, in the game's letter code) and the original Japanese for the rest.
  197 of 254 names match a fan tool exactly; the others are spelling differences ("Amon Ra", "Erzulie").
  The unpatched `COMBAT.BIN` has no readable names there.
- Spell rows are DEVILS bytes **35-39**, not 33-41: bytes 33-34 almost never match any spell, and the
  fan tool's skill lists match 494 of 748 slots in 35-39 (10 of 500 in 33-34). Byte 40 sometimes holds a
  command such as Escape. Roles of bytes 33-34 are unknown (possibly conversation data).
