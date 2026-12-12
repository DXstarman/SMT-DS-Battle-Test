# Devil Summoner (Saturn) research notes

Research tools and format notes for the 1995 Sega Saturn game
*Shin Megami Tensei: Devil Summoner* (Kyouji Kuzunoha, T-14403G).
The goal is a future from-scratch Nintendo 3DS engine that can read the game's
data from a disc image **you own**.

**This repository is research only. There is no playable port yet.**

## Rules of this repository
- Original code and written notes only.
- No game data: no disc images, extracted files, names, text, graphics, sound
  or tables derived from them. `.gitignore` blocks the common file types.
- No bundled fan patches. The English fan patch is a separate project:
  <https://github.com/Janos42us/SMT-DS-Saturn-EN-Patch>
- Your extracted files and any CSVs you generate stay on your computer.

## Tools (Python 3, no extra packages)
| Tool | Purpose |
|---|---|
| `tools/extract_disc.py` (+ `RUN_EXTRACT.bat` on Windows) | Copies all files off Track 1 of your disc image. Read-only. |
| `tools/dump_tables.py` | Turns `DEVILS.BIN` and `MAGTBL.BIN` into numeric CSVs. |
| `tools/sh2.py` | Small SH-2 emulator for running the game's own routines as a test oracle. |
| `tools/damage.py` | Damage formula, reading its tables from your own extracted files. |
| `tools/check_damage.py` | Checks `damage.py` against the game's routine in the emulator. |
| `tools/check_resist.py` | Same, for the resistance lookup (humans, status overrides). |
| `tools/check_hit.py` | Same, for the hit check, random numbers and damage spread. |
| `tools/check_derived_stats.py` | Checks the documented combat formulas against your `COMBAT.BIN`. |

## Notes
- [docs/disc-and-memory.md](docs/disc-and-memory.md) disc layout, modules, memory map
- [docs/demon-table.md](docs/demon-table.md) `DEVILS.BIN` record layout
- [docs/spell-table.md](docs/spell-table.md) `MAGTBL.BIN` layout and name text
- [docs/item-table.md](docs/item-table.md) `ITEMTBL.BIN` and `ITEMNAME.DAT`
- [docs/derived-stats.md](docs/derived-stats.md) combat numbers built from level and stats
- [docs/damage.md](docs/damage.md) damage calculation
- [docs/english-patch-notes.md](docs/english-patch-notes.md) what the fan patch changes

Each note marks what is **confirmed** (checked against data or game code) and
what is **inferred** (a guess from patterns).

## Status
Done: disc extraction; code module list; data table layouts above.
Open: second hit-check variant, damage multiplier byte; consumable and key item rows; fusion rules; map/event formats;
graphics and sound formats; everything involving the 3DS engine itself.
