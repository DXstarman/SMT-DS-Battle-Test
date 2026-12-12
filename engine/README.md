# engine

Portable C core for the 3DS port: loads the player's own extracted tables at run time and
implements the verified battle rules (derived stats, damage, resistances, hit check, random
spread). It has no console-specific code, so it builds and is tested on a normal computer and
will be linked into the 3DS front end later.

    make                       # builds ds_cli
    make test FOLDER=<extracted folder>   # compares with the Python reference (tools/damage.py)

The Python reference was itself checked against the game's own routines in an emulator, so a
passing test chains back to the original code. Last run: 0 mismatches in 23,000 checks.

Not here yet: fusion (rules not found), menus, maps, events, graphics, sound, the 3DS front end.

## Battle layer
`ds_battle.h/.c` (see ../docs/battle-layer.md). Build with `make`, test with
`make test FOLDER=<folder with the five files>`.
