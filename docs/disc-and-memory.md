# Disc layout and memory map

## Disc image (confirmed)
- Track 1 is raw Mode 1 CD data: 2352-byte sectors, user data at byte 16 of each,
  2048 bytes per sector. ISO 9660 primary volume descriptor is at sector 16.
- 1,981 files in the Rev B image.

## Program (confirmed)
- `A.BIN` is the resident program, loaded at `0x06004000`. CPU is SH-2, big-endian.
- `MODTBL.BIN` lists 24 overlay modules, each loaded at `0x06020000`:
  SNDTEST, ATL_LOGO, DCDISP, TITLE, MAP2D, MAZE, EVENT, AUTOMAPC, OPENING,
  TEST3D, DA_3D, COMBAT, CFG_SET, GAMEOVER, SAVE, NORMCOM, NAME, END_ROLL,
  LOAD, CINEPACK, LEVEL_UP, BITSET, DUMP, HOSI.
- `load_file(name, dest)` is at `0x0600E934`.
- Reverse engineering approach: import a module as a Raw Binary in Ghidra
  (SuperH SH-2, big-endian, 32-bit) at base `0x06020000`.

## Where data tables sit in work RAM (confirmed from loader code)
Addresses are in the 0x002xxxxx work-RAM region as used by the game's loaders.

| Address | File |
|---|---|
| 0x204000 | PARTY.DAT |
| 0x2043A0 | MGCTBL.DAT |
| 0x205000 | HUMAN.DAT |
| 0x205200 | DEVIL.DAT |
| 0x206000 | DEVILS.BIN (320 x 44 bytes) |
| 0x209800 | MAGTBL.BIN |
| 0x20A800 | ITEMTBL.BIN |
| 0x20B000 | DVLMAP.BIN |
| 0x21A000 | FONT16.FON |
| 0x228C00 | ITEMNAME.DAT |
| 0x22F7A0 | MAGNAME.DAT |
| 0x23F5D0 | DVLNAME.DAT |

## Text encoding (confirmed)
Names are lists of glyph codes, not ASCII. Capital A-Z = 0x0B-0x24,
lowercase a-z = 0x25-0x3E. Other codes (including katakana) are glyph indexes
into `FONT16.FON` (16x16, 1 bit per pixel, 32 bytes per glyph).
