# Fusion: what is confirmed and what is not

## Confirmed from the game's own files
- **Race of a demon comes from its record number.** Records are grouped in blocks, one block per race,
  and the game finds the race by comparing the record number against a table of block start numbers.
  The table has 43 entries (41 demon races, then 256..263 and 264..510 for two non-demon groups).
  Copies live at EVENT.BIN 0x45674 (starts), EVENT.BIN 0x34AA0, NORMCOM.BIN 0x15C60 and DA_3D.BIN 0xD0A0
  (ends, as 16-bit big-endian numbers).
- Block starts (record numbers, race order as stored): 1, 7, 14, 20, 25, 29, 33, 41, 46, 53, 57, 61, 66, 72,
  79, 87, 92, 100, 107, 114, 123, 130, 138, 142, 150, 157, 165, 172, 179, 184, 191, 196, 201, 208, 215,
  221, 226, 231, 238, 245, 251, then 256, 264, 511.
- Race lookup routine: EVENT.BIN 0x0602FC10 (record number -> race number). 0x0602FC48 then reads a
  per-race byte table at 0x060656D0 (values 0..14, meaning not yet known).
- A third-party fusion calculator for this game lists 255 demons. 254 of them match this disc's
  DEVILS.BIN record exactly on level and all six stats, so it describes the same game.

- The per-race byte table at EVENT.BIN 0x456D0 (43 values) is a **race group**: the third-party tool orders its
  25 fusion races exactly by this value (Deity/Enigma/Megami = 0, Fury/Lady/Kishin = 1, Genma/Yoma/Fairy/Night = 2,
  Herald/Divine/Fallen = 3, Dragon/Snake = 4, Avian/Flight = 5, Avatar/Holy/Beast/UMA = 6, Jirae/Brute/Femme = 7,
  Tree = 10). The fusion result is **not** a function of the two groups alone (41 of 45 group pairs conflict).

## Not found in the game files (yet)
- The race-pair result chart, the three-demon chart, the "dark" chart, the elemental (Salamander/Undine/
  Sylph/Gnome) chart and the special recipes. Searched: square race tables in DA_3D.BIN and EVENT.BIN,
  special recipes as demon-number triples across every disc file. Nothing found, so these are
  **unverified** (they exist only in the third-party tool).
- Also tried, mapping-agnostic (equal results must be equal bytes, different results different bytes), over every
  .BIN/.COF/.DAT/.ECD/.EVE file, square and triangular layouts, 8 and 16 bit: best score 0.51, which is noise.
  The chart is therefore not stored as a plain table in the files; it is probably compressed, computed, or only
  present in RAM when the fusion screen is active.
- Leads: the per-race byte table at 0x060656D0; the event-script files (.ECD/.EVE).
- No data from the third-party tool is copied into this repository.

## Save-state analysis (Kabuso x Ba, Yaba Sanshiro)

Status: **fusion rules still not decoded.** What the save state established:

- HWRAM/LWRAM images were recovered from the .yss OTHR chunk (16-bit byte-swapped).
  EVENT.BIN is resident at 0x06020000 while the fusion screen is up.
- Kabuso = record 137, Ba = record 106; both sit in several 68-byte fighter-style
  arrays (LWRAM 0x205200 / 0x205244 and copies in HWRAM 0x060BD864, 0x060BE918).
- The race lookup (0x0602FC10) and group lookup (0x0602FC48) are called only from
  list/status display code (around 0x0604A0xx, 0x06041Bxx, 0x0603C9xx). None of those
  callers is the fusion calculation.
- No race-pair chart exists in RAM in the fan tool's layout (square tables with strides
  20-69, 8/16-bit, either index base; and 3-byte (a,b,result) lists). Checked
  against 230 known race pairs from the tool.
- The per-race byte table at 0x060656D0 does **not** determine the result: pairs with the
  same group pair give different results in 36 of 42 group-pair classes. It is a
  different attribute (not a fusion key).
- Conclusion: the fusion computation is probably in code/data not visible in the loaded
  module (another overlay loaded only when fusing, or stored compressed). A save state
  taken *after* choosing the two demons and pressing the confirm button (result shown)
  would help, as would one taken inside the result screen.

## Update: two real fusions captured, rule adopted (partly verified)

A second save state after fusing **Pixie (122) x Ba (106)** showed the game produced **Stolas (164)**.
The community tool's rule predicts exactly this: Fairy x Flight = Fallen, and Stolas is the
lowest Fallen demon that satisfies `levelA + levelB + 5 <= 2 * level(result)`
(otherwise the highest of that race is used).

The engine (`engine/ds_fusion.c`, data in the generated `ds_fusion_data.c`) uses that rule with
the tool's public-domain chart. **Verified against the game: one fusion.** Everything else
(whole chart, level rule at the edges) is taken on trust from the tool, which matched the game
on 254/255 demons' levels and stats.

Not implemented yet: same-race (element) fusion, Mitama/element rules, three-demon fusion,
accidents (moon phase), alignment-dependent results, "cannot fuse" conditions, and
skill inheritance. The game's own fusion code and chart still were not located in the files.

## Three-demon fusion (implemented, NOT verified against the game)

`ds_fuse3` follows the community tool: the highest-level ingredient (ties: tool race order) is the
"third" demon; the other two are fused by the normal race chart to get an intermediate race; the
triple chart combines the third demon's race with that race to give the result race; the result is
the lowest demon of that race with `levelSum <= 3 * level - 9.75`. If that demon is one of the
ingredients, the next level up is used. Same-race pairs, element results and special trios (Saki
Mitama) are not handled. A save state of one real three-demon fusion would let me check this.
