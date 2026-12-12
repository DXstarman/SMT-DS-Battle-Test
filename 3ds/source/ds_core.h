/* Battle core for the Devil Summoner (Saturn) port. Original code.
 * All game constants are read from the player's own extracted files at run time. */
#ifndef DS_CORE_H
#define DS_CORE_H
#include <stdint.h>
#include <stddef.h>

#define DS_COMBAT_BASE 0x06020000u

typedef struct {
    uint8_t *combat;  size_t combat_len;   /* COMBAT.BIN: small lookup tables live inside it */
    uint8_t *devils;  size_t devils_len;   /* DEVILS.BIN */
    uint8_t *dvlmap;  size_t dvlmap_len;   /* DVLMAP.BIN (resistance profiles at 0x3F00) */
    uint8_t *magtbl;  size_t magtbl_len;   /* MAGTBL.BIN */
    uint8_t *itemtbl; size_t itemtbl_len;  /* ITEMTBL.BIN */
} ds_tables;

/* Loads the five files from a folder. Returns 0 on success. */
int  ds_load(ds_tables *t, const char *dir);
void ds_free(ds_tables *t);

/* Derived combat numbers from level and the six stats (verified against the game). */
typedef struct { int atk28, acc30, def32, eva34, mag36, mdef38, byte42; } ds_derived;
void ds_derive(int level, const int stat[6], ds_derived *out);

/* Resistance lookup. kind: 0 human, 0x40 enemy demon, 0x80 party demon, 0xC0 other.
 * outcome (top two bits): 0 normal, 0x40 none, 0x80 repel, 0xC0 drain. */
typedef struct { int table_byte; int outcome; int used_bits; } ds_resist;
ds_resist ds_resist_lookup(const ds_tables *t, int element, int kind, int demon_id,
                           int flags, const int equip[4], int status_word);

/* Damage. kind 3/16 magic, 1 physical skill with power, else plain physical. */
int ds_damage(const ds_tables *t, int kind, int attack, int power, int defense,
              int magic_defense, int moon_mult16, int aff_tenths, int defending);

/* Hit check. Returns -1 for an automatic hit, otherwise the threshold:
 * the attack hits when (random & 0xFF) >= threshold; above 254 always misses. */
int ds_hit_threshold(int kind, int acc, int stat3, int stat2, int d_eva, int d_stat,
                     int d_status);

/* Stat-stage multiplier in eighths for a stage counter -4 .. +7 (table at COMBAT.BIN 0x0602EDDC).
 * VERIFIED: used by the game's damage and hit routines (checked in the emulator for -4 .. +7). */
int ds_stage_eighths(const ds_tables *t, int stage);

/* Healing amount for demon caster and demon target (COMBAT.BIN 0x060306C0, VERIFIED in the emulator by
 * tools/check_heal.py). Stats are the signed bytes of the six DEVILS stats (index 2 for the caster,
 * 5 and 1 for the target). rand_value is one value from ds_lcg_next. Rows: 46-51, 61-63, 102-104. Returns the
 * amount as the game returns it (signed 16 bit); applying it (cap at max HP, revive) is up to the caller. */
int ds_heal_amount(int row, int caster_s3, int target_s6, int target_s2, int max_hp, int dead,
                   uint32_t rand_value);

/* Instant-kill and ailment spells (rows 21-26, 30-41, 90-101, 112; MAGTBL byte 2 has bit 0x40). All VERIFIED in the
 * emulator (tools/check_status.py: COMBAT.BIN 0x0602FE30, 0x0603D4D0, 0x0603D3FC).
 * ds_status_chance: a_s2/a_s6 = attacker's second and sixth stat bytes (+45, +49), same for the defender, power = MAGTBL
 * byte 1, table_byte = byte from the resistance lookup (top two bits set -> 0). The spell hits when the chance is greater
 * than (random & 63). ds_status_hit also returns whether a random number was used. */
int ds_status_chance(int a_s2, int a_s6, int power, int d_s2, int d_s6, int table_byte);
int ds_status_hit(int chance, int d_status, int element, uint32_t rand_value, int *used_random);
/* Adds status bit (0x8000 >> idx) to *status following the game's rules. Returns 1 if applied, 0 if refused. */
int ds_status_inflict(int *status, int idx);

/* Whether a fighter with this status word can act: 1 yes, 0 no (stone, paralysis, and the 0x0400/0x0200/0x00F0 ailments), -1 dead.
 * VERIFIED (COMBAT.BIN 0x0603D7D4, tools/check_status.py). */
int ds_can_act(int status);

/* Random numbers and damage spread. */
uint32_t ds_lcg_next(uint32_t *state);              /* returns 0..32768 */
int ds_spread(int dmg, int mult, uint32_t rand_value);

/* Table helpers. */
int ds_spell_power(const ds_tables *t, int row);
int ds_demon_resist_profile(const ds_tables *t, int demon_id);
int ds_demon_moon_type(const ds_tables *t, int demon_id);

/* English names, read from the player's own PATCHED COMBAT.BIN (plain text, 16-byte entries:
 * demons from file offset 0x1400 by record number - 1, spells from 0x39D0 by MAGTBL row).
 * Returns buf. If the file has no readable name there (for example the unpatched Japanese file),
 * a fallback like "Demon 12" / "Spell 7" is written instead. buf must hold at least 20 bytes. */
const char *ds_demon_name(const ds_tables *t, int demon_id, char *buf);
const char *ds_spell_name(const ds_tables *t, int row, char *buf);

#endif
