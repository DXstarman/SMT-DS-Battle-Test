# ITEMTBL.BIN and ITEMNAME.DAT

## ITEMTBL.BIN (2,028 bytes, loaded at 0x20A800)
8-byte rows. **Row = item number - 21.**

| Byte | Meaning | Status |
|---|---|---|
| 0 | flag bits (values seen: 0x00, 0x40, 0x80, 0xC0, 0xE0, 0x20) | unknown |
| 1 | attack (weapons, guns) or defense (armor) | confirmed for items 21-228 |
| 2 | hit (weapons) or evasion (armor) | confirmed for items 21-228 |
| 3 | for worn protectors: resistance profile number (a profile in `DVLMAP.BIN`, see `damage.md`); confirmed by the resistance routine reading this byte | read from code, matches `check_resist.py` |
| 4-7 | extra data (ailment/special-use codes) | unknown |

Check: for items 21-228, byte 1 equals the "ATK n" or "DEF n" in the item text
in 208 of 208 cases when read from an **unpatched** table. Rows after 228
(consumables and key items) did not follow the same layout and are not decoded;
the end of the file also holds what looks like colour data.

## ITEMNAME.DAT (27,552 bytes = 287 records of 96 bytes)
Record = item number. Name is 8 letter codes at +0x24. Text lines start at +0x2C.

## English patch note
The patch writes short filler text over 16-byte stretches of ITEMTBL.BIN at
0x44, 0xA4, ... every 0x60 bytes (82 bytes differ in 9 places in the copy checked).
Read numbers from an unpatched ITEMTBL.BIN.
