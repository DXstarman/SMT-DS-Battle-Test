/* Battle layer on top of the verified core (ds_core). Original code.
 * Scope for now: demon versus demon, one target per action, attack and damage spells
 * and physical skills, the stat-stage spells (Tarunda..Dekunda), healing, and instant-kill / ailment spells (hit
 * chance and status application verified; what each ailment DOES during a battle is not decoded yet).
 * NOT covered yet: humans, items, barriers, escaping, summoning, AI choices.
 *
 * Each function says whether it reproduces something verified against the game's own
 * code ("VERIFIED") or is a stand-in ("PLACEHOLDER") that must be replaced. */
#ifndef DS_BATTLE_H
#define DS_BATTLE_H
#include "ds_core.h"

#define DS_MAX_UNITS 12
#define DS_SIDE_PARTY 0
#define DS_SIDE_FOES  1

typedef struct {
    int active;
    int side;               /* DS_SIDE_PARTY or DS_SIDE_FOES */
    int demon_id;           /* DEVILS.BIN record number */
    int level;
    int stat[6];            /* DEVILS.BIN bytes 12-17 */
    int hp, max_hp;         /* DEVILS.BIN bytes 6-7 (confirmed) */
    int mp, max_mp;         /* DEVILS.BIN bytes 10-11. OPEN QUESTION: a fan tool lists MP 20 higher */
    ds_derived d;           /* VERIFIED derived numbers */
    int spells[9];          /* slots 0-4 = DEVILS.BIN bytes 35-39 (MAGTBL rows, 0 = empty); 5-8 unused */
    int defending;
    int status;             /* status word as the game keeps it (0x8000 = dead); verified application rules */
} ds_unit;

typedef struct {
    ds_tables *t;
    ds_unit unit[DS_MAX_UNITS];
    int stage[2][4];        /* per SIDE counters -4..+7: attack, defense, accuracy, magic (VERIFIED use) */
    uint32_t rng;           /* VERIFIED generator */
} ds_battle;

typedef enum {
    DS_OK = 0, DS_BAD_UNIT, DS_DEAD_TARGET, DS_NO_SPELL, DS_NOT_ENOUGH_MP, DS_UNSUPPORTED
} ds_status;

typedef struct {
    ds_status status;
    int hit;                /* 1 if the attack connected */
    int element;            /* element used for the resistance lookup */
    int outcome;            /* 0 normal, 0x40 none, 0x80 repel, 0xC0 drain (VERIFIED meaning) */
    int damage;             /* damage dealt to the target (0 if it missed / was nulled) */
    int healed;             /* HP restored to the target by a drain */
    int reflected;          /* damage the attacker took from a repel (PLACEHOLDER rule) */
    int target_died, attacker_died;
    int mp_spent;
    int stage_index;        /* stat-stage spells: which counter (0 attack,1 defense,2 accuracy,3 magic), -1 none */
    int stage_delta;        /* +1 / -1 applied, 0 when it had no effect (already at the limit) */
    int revived;            /* 1 if a dead demon was brought back */
    int stage_cleared;      /* Dekaja / Dekunda: how many counters were reset */
    int status_chance;      /* ailment / kill spells: the game's chance value (hits when > random & 63) */
    int status_before, status_after;   /* target's status word around the spell */
} ds_result;

void ds_battle_init(ds_battle *b, ds_tables *t, uint32_t seed);
/* Adds a demon (DEVILS.BIN record number) to a side. Returns the unit index or -1. */
int  ds_battle_add_demon(ds_battle *b, int side, int demon_id);

/* Plain physical attack (kind 0). */
ds_result ds_battle_attack(ds_battle *b, int attacker, int target);
/* Uses the attacker's spell/skill slot 0-8. */
ds_result ds_battle_cast(ds_battle *b, int attacker, int slot, int target);

/* 1 if the MAGTBL row is an instant-kill / ailment spell handled by the verified status code. */
int ds_is_status_row(int row);

/* Same, but with a MAGTBL row number given directly (for tests and for items/other sources). */
ds_result ds_battle_cast_row(ds_battle *b, int attacker, int row, int target);

/* Acting order for a round: units sorted by Agility (stat 5, then random). PLACEHOLDER:
 * how the game really orders turns has not been decoded. Returns how many entries. */
int  ds_battle_order(ds_battle *b, int order[DS_MAX_UNITS]);

/* 0 = still going, 1 = party won, 2 = foes won. */
int  ds_battle_winner(const ds_battle *b);
#endif
