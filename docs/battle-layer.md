# Battle layer (engine/ds_battle.c)

Demon versus demon, one target, attack and damage spells / physical skills. It only wires together
pieces that are verified against the game's own code (hit check, damage, resistance, spread, random
numbers), and says in the code where it uses a stand-in.

## Verified pieces used
Derived stats, hit threshold, damage, resistance factor and outcome, random spread, the random number
generator. `engine/test_battle.py` recomposes the same pieces independently in Python and compares
4,088 results (394 spell casts), 0 mismatches. That shows the wiring is as written, not that the game
does it that way.

## Facts found while building it
- Spell slots are DEVILS bytes 35-39 (see demon-table.md). MAGTBL byte 0 is **hexadecimal**. `type - 0x20` is the element number: 0x21 fire ... 0x29, and
  0x31-0x33 (physical skills) give 17-19 (Rush, Skill, Sword). The 1-9 cases match the game's text;
  17-19 is an unconfirmed but natural fit.
- Attack magic is effect group 0x01, physical skills group 0x02. Other groups (0x03 instant kill, 0x05
  ailments, 0x81-0x8B heal/buff, 0x0E, 0xFF) are not implemented.
- DEVILS bytes 6-7 are HP (matches a fan tool for 254 of 254 demons). Bytes 10-11 are MP, but the fan
  tool lists MP exactly 20 higher for every demon checked. Open question; the engine uses the record value.

## Placeholders (not verified)
- Turn order (Agility, then random).
- What a repel does (attacker takes the damage) and what a drain does (target heals the damage).
- Moon phase factor (flat), spread multiplier (1).
- Elements 17-19 for physical skills; humans, items, barriers, what ailments DO during a battle, escape,
  summoning, enemy AI.


## Update: stat stages and healing

The battle layer now keeps per-side stat-stage counters (used in hit and damage) and supports the
stat-stage spells and the healing and revive spells. See "Decoded effect rules" in spell-table.md.
Tests: `make test` runs test_core, test_battle (now with stages), test_stages, test_heal and test_fusion.


## Update: instant kill and ailments

Rows 21-26, 30-41, 90-101 and 112 now work: hit chance, roll, status application and death are the game's own rules (see
"Decoded effect rules" in spell-table.md). Healing a living target uses the game's application rule. `make test` also runs
test_status; `tools/check_status.py` checks the core pieces against the game's routines in the emulator.
A unit's `status` word is kept as the game keeps it; damage that brings HP to 0 sets it to 0x8000, a revive clears it.
