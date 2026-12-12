# 3DS battle screen

On the demon list, press **A** to start a fight: the demon you are looking at and the one before it (your side) against
the next two records (foes). You choose for your demons: Attack, Spell (the five spell slots) or Defend; then a target.
Up/Down move, A confirms, B goes back. Foes act automatically.

All the verified rules are used (hit, damage, resistance, stat stages, healing, instant kill and ailment spells, who can act).
PLACEHOLDERS: turn order, the foe AI (random usable spell or plain attack), Defend, what an ailment does on later turns, revive HP,
and spells that are not implemented yet (shown as "(n/a)" and cannot be picked).

Testing without a 3DS: `tools/host_test_fake3ds.c` fakes the 3DS library so the whole program can run on a PC with random key
presses under the address and undefined-behaviour sanitizers (hundreds of battles ran without errors).
