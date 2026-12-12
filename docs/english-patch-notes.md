# Notes on the English fan patch (v0.10.0 checked)

These are observations for people comparing a patched and unpatched disc.
They are not a complaint about the patch, which is a separate project and
documents that real-hardware testing is still pending.

- `DEVILS.BIN` is byte-identical between patched and unpatched discs.
- `DVLNAME.DAT`: entries 0-5 are replaced by English human names, and entries
  256-318 hold English demon names (index 256+i is the English name of
  original entry i, only the first 63 exist). 69 entries differ in total.
- `MAGTBL.BIN`: 16 bytes are overwritten with filler text every 0x60 bytes
  starting at 0x24. 271 bytes differ, all inside those stamps, damaging about
  60 of 234 spell rows. Whether this affects gameplay is **untested**.
- The patch keeps an eight-character limit for battle and menu names, so short
  forms like "Megidoon" or "NekoShgn" are intentional.

Anyone using this repository to inspect a patched disc should read the numeric
tables from an unpatched copy.

## TITLE.BIN: suspected bad hook (title screen hangs on Start)
Observed: with the patched disc the title screen stays stuck and Start does nothing; the unpatched disc works
(same emulator, same controls).
TITLE.BIN differs in 94 small spots. New code (a glyph routine at 0x900/0x960) and English font (0xC00) are
added to empty space, but two spots overwrite existing code/data:
- file offset 0x9990, 12 bytes. Original `22 11 63 23 73 02 91 82 23 11 63 23` (stores of table values at
  0x0602FAE0) replaced by `4f 22 48 0b 73 02 4f 26 09 57 68 03` (`jsr @r8` with r8 never set here).
- file offset 0x9A24, 3 bytes. Original `31 ac 5c` replaced by `06 02 01`, making a stored address 0x06020118,
  where this file contains only zeros (the new code is at 0x0602 0900).
Same patch routine is in 11 modules; this hook sequence appears only in TITLE.BIN. Cause not proven
(possibly a hook written for a different revision). Candidate fix: restore the 15 original bytes.

## Two builds of the patch (important)
A first patched disc and a re-patched disc differ: re-patched MAGTBL.BIN and ITEMTBL.BIN are byte-identical to the
original Japanese tables (the first build had 60 spell rows and 21 item rows altered), the re-patched TITLE.BIN
keeps the original bytes at 0x9990 and 0x9A24 (the first build hangs at the title screen), and COMBAT.BIN differs in
13,408 bytes (font/hook/text). DEVILS.BIN and DVLMAP.BIN are identical in both. The COMBAT.BIN routines used for
damage, hit check, spread and resistance are identical in the original and both builds, so the verified damage
work is unaffected. Use the re-patched files for anything run on the 3DS.
