#include "ds_battle.h"
#include <string.h>

static int u16be(const uint8_t *p) { return (p[0] << 8) | p[1]; }
static int s8(int v) { return (int8_t)v; }

void ds_battle_init(ds_battle *b, ds_tables *t, uint32_t seed) {
    memset(b, 0, sizeof *b);
    b->t = t; b->rng = seed;
}

int ds_battle_add_demon(ds_battle *b, int side, int demon_id) {
    if (demon_id < 1 || (size_t)(demon_id + 1) * 44 > b->t->devils_len) return -1;
    for (int i = 0; i < DS_MAX_UNITS; i++) {
        if (b->unit[i].active) continue;
        const uint8_t *r = b->t->devils + demon_id * 44;
        ds_unit *u = &b->unit[i];
        memset(u, 0, sizeof *u);
        u->active = 1; u->side = side; u->demon_id = demon_id; u->level = r[0];
        for (int k = 0; k < 6; k++) u->stat[k] = r[12 + k];
        u->max_hp = u->hp = u16be(r + 6);
        u->max_mp = u->mp = u16be(r + 10);
        /* Spell rows are DEVILS bytes 35-39. Bytes 33-34 almost never match any spell and are not spells
         * (checked against a fan tool: 494 of 748 slots in 35-39 match, 10 of 500 in 33-34). */
        for (int k = 0; k < 5; k++) u->spells[k] = r[35 + k];
        ds_derive(u->level, u->stat, &u->d);
        return i;
    }
    return -1;
}

int ds_is_status_row(int row) {
    return (row >= 21 && row <= 26) || (row >= 30 && row <= 41) || (row >= 90 && row <= 101) || row == 112;
}

static int unit_ok(const ds_battle *b, int i) {
    return i >= 0 && i < DS_MAX_UNITS && b->unit[i].active;
}

/* Resistance lookup flag for a demon: 0x40 enemy-side demon, 0x80 party-side demon. */
static ds_resist resist_of(ds_battle *b, const ds_unit *def, int element) {
    int none[4] = {0, 0, 0, 0};
    return ds_resist_lookup(b->t, element, def->side == DS_SIDE_PARTY ? 0x80 : 0x40,
                            def->demon_id, def->status, none, 0);
}

/* Shared resolution once the move's kind, power and element are known.
 * VERIFIED pieces: hit threshold, damage, resistance factor/outcome, spread, random numbers.
 * PLACEHOLDERS: moon phase (flat), spread multiplier (1), repel and drain consequences. */
static ds_result resolve(ds_battle *b, int ai, int ti, int kind, int power, int element,
                         int cost_mp) {
    ds_result r; memset(&r, 0, sizeof r); r.stage_index = -1;
    ds_unit *a = &b->unit[ai], *d = &b->unit[ti];
    r.element = element; r.mp_spent = cost_mp;
    a->mp -= cost_mp;

    int as = a->side, dsd = d->side;
    int acc = a->d.acc30 * ds_stage_eighths(b->t, b->stage[as][2]);
    acc = (int16_t)((acc < 0 ? acc + 7 : acc) >> 3);
    int s3 = a->stat[2] * ds_stage_eighths(b->t, b->stage[as][3]);
    s3 = (int16_t)((s3 < 0 ? s3 + 7 : s3) >> 3);
    int thr = ds_hit_threshold(kind == 3 ? 3 : 0, acc, s3, a->stat[1],
                               d->d.eva34, s8(d->stat[1]), d->status);
    if (thr >= 0) {
        uint32_t roll = ds_lcg_next(&b->rng);
        if (thr > 254 || (int)(roll & 0xFF) < thr) { r.hit = 0; return r; }
    }
    r.hit = 1;

    ds_resist rs = resist_of(b, d, element);
    r.outcome = rs.outcome;
    int aff = rs.table_byte & 0x3F;
    int attack = (kind == 3) ? a->d.mag36 : a->d.atk28;
    attack = attack * ds_stage_eighths(b->t, b->stage[as][kind == 3 ? 3 : 0]) / 8;
    int defense = d->d.def32 * ds_stage_eighths(b->t, b->stage[dsd][1]) / 8;
    int dmg = ds_damage(b->t, kind, attack, power, defense, d->d.mdef38, 16, aff, d->defending);
    dmg = ds_spread(dmg, 1, ds_lcg_next(&b->rng));

    if (rs.outcome == 0x40) {            /* no damage */
        dmg = 0;
    } else if (rs.outcome == 0xC0) {     /* drain: target recovers (PLACEHOLDER amount rule) */
        int heal = dmg; if (d->hp + heal > d->max_hp) heal = d->max_hp - d->hp;
        d->hp += heal; r.healed = heal; dmg = 0;
    } else if (rs.outcome == 0x80) {     /* repel: attacker takes it (PLACEHOLDER) */
        a->hp -= dmg; r.reflected = dmg; if (a->hp <= 0) { a->hp = 0; a->status = 0x8000; r.attacker_died = 1; }
        dmg = 0;
    }
    if (dmg > 0) {
        d->hp -= dmg; if (d->hp <= 0) { d->hp = 0; d->status = 0x8000; r.target_died = 1; }
        r.damage = dmg;
    }
    return r;
}

static ds_result fail(ds_status s) { ds_result r; memset(&r, 0, sizeof r); r.status = s; r.stage_index = -1; return r; }

ds_result ds_battle_attack(ds_battle *b, int attacker, int target) {
    if (!unit_ok(b, attacker) || !unit_ok(b, target)) return fail(DS_BAD_UNIT);
    if (b->unit[target].hp <= 0 || b->unit[attacker].hp <= 0) return fail(DS_DEAD_TARGET);
    /* element 16 = "Demon attack" in the game's own resistance text */
    return resolve(b, attacker, target, 0, 0, 16, 0);
}

ds_result ds_battle_cast(ds_battle *b, int attacker, int slot, int target) {
    if (!unit_ok(b, attacker)) return fail(DS_BAD_UNIT);
    if (slot < 0 || slot > 8 || b->unit[attacker].spells[slot] == 0) return fail(DS_NO_SPELL);
    return ds_battle_cast_row(b, attacker, b->unit[attacker].spells[slot], target);
}

ds_result ds_battle_cast_row(ds_battle *b, int attacker, int row, int target) {
    if (!unit_ok(b, attacker) || !unit_ok(b, target)) return fail(DS_BAD_UNIT);
    ds_unit *a = &b->unit[attacker];
    int heal_row = (row >= 46 && row <= 51) || (row >= 61 && row <= 63) || (row >= 102 && row <= 104);
    if (a->hp <= 0) return fail(DS_DEAD_TARGET);
    if (b->unit[target].hp <= 0 && !(heal_row && row >= 46)) return fail(DS_DEAD_TARGET);
    if (row < 1 || row > 255) return fail(DS_NO_SPELL);
    const uint8_t *m = b->t->magtbl + row * 8;
    int type = m[0], power = m[1], group = m[4], cost = m[3];
    int mp_cost = 0, hp_pct = 0;
    if (row < 160) mp_cost = cost; else hp_pct = cost;
    if (mp_cost > a->mp) return fail(DS_NOT_ENOUGH_MP);
    /* Healing and revival (rows 46-51, 61-63, 102-104). The AMOUNT is verified against the game's routine
     * (COMBAT.BIN 0x060306C0). One random number is always consumed, as in the game. How the game then applies
     * the amount (cap at max HP, what HP a revived demon gets, whether a negative amount does anything) has not been
     * decoded: PLACEHOLDER rule here = add up to max HP; a revived demon gets the amount (at least 1).
     * Healing a LIVING target is VERIFIED (0x06031ECC: nothing if amount <= 0 or HP already full, else add and cap at
     * max HP); only the revive of a dead demon is still a placeholder. */
    if (heal_row) {
        ds_result r; memset(&r, 0, sizeof r); r.stage_index = -1;
        ds_unit *t = &b->unit[target];
        a->mp -= mp_cost; r.mp_spent = mp_cost; r.hit = 1;
        int dead = t->hp <= 0;
        int amount = ds_heal_amount(row, a->stat[2], t->stat[5], t->stat[1], t->max_hp, dead, ds_lcg_next(&b->rng));
        if (dead) {
            if (amount > 0) { t->hp = amount > t->max_hp ? t->max_hp : amount; t->status = 0; r.revived = 1; r.healed = t->hp; }
        } else if (amount > 0 && (t->status & 0x4000)) {
            /* VERIFIED (0x06031ECC): a target with status 0x4000 gets no healing; an enemy demon is killed instead. */
            if (t->side == DS_SIDE_FOES) { t->hp = 0; t->status = 0x8000; r.target_died = 1; }
        } else if (amount > 0) {
            int room = t->max_hp - t->hp; r.healed = amount < room ? amount : room; t->hp += r.healed;
        }
        return r;
    }
    /* Instant-kill and ailment spells (rows 21-26 Hama..Mudoon, 30-41 Dormina..Makajam, 90-101 Bind Voice..Petrify,
     * 112 Evil Eye). VERIFIED against the game: hit chance (COMBAT.BIN 0x0602FE30), the status application
     * (0x0603D4D0) and the loop over the row's status word bits (0x060346BC). A miss does nothing else (the resist
     * "null / repel / drain" codes simply make the chance 0). What an ailment DOES afterwards (skipped turns,
     * poison damage, charm, ...) is decoded elsewhere and not implemented. */
    if (ds_is_status_row(row)) {
        ds_result r; memset(&r, 0, sizeof r); r.stage_index = -1;
        ds_unit *t = &b->unit[target];
        a->mp -= mp_cost; r.mp_spent = mp_cost;
        int el = type - 0x20, sw = u16be(m + 6);
        ds_resist rs = resist_of(b, t, el);
        r.element = el; r.status_before = t->status;
        r.status_chance = ds_status_chance(a->stat[1], a->stat[5], power, t->stat[1], t->stat[5], rs.table_byte & 255);
        int used = 0;
        uint32_t rv = 0;
        if (!((t->status & 0x4000) && el == 7)) rv = ds_lcg_next(&b->rng);
        r.hit = ds_status_hit(r.status_chance, t->status, el, rv, &used);
        if (r.hit) {
            for (int idx = 0; idx < 16; idx++) {
                if (!(sw & (0x8000 >> idx))) continue;
                if (ds_status_inflict(&t->status, idx) && idx == 0) { t->hp = 0; r.target_died = 1; }
            }
        }
        r.status_after = t->status;
        return r;
    }
    int kind, element;
    /* Stat-stage spells. The game's executor (COMBAT.BIN 0x0602E166, jump table at 0x0602E238, keyed by
     * MAGTBL row) does this: rows 42-44 (Tarunda, Rakunda, Sukunda) lower counter 0/1/2 of the TARGET's side by 1
     * unless it is already -4; row 45 (Dekaja) resets the target side's positive counters to 0; rows 67-70
     * (Tarukaja, Rakukaja, Sukukaja, Makakaja) raise counter 0-3 of the CASTER's side by 1 unless it is already 7;
     * row 71 (Dekunda) resets the caster's negative counters to 0. What the game does BEFORE reaching those
     * handlers (any hit roll or resist check) has not been decoded, so none is applied here (PLACEHOLDER). */
    if ((row >= 42 && row <= 45) || (row >= 67 && row <= 71)) {
        ds_result r; memset(&r, 0, sizeof r); r.stage_index = -1;
        ds_unit *t = &b->unit[target];
        a->mp -= mp_cost; r.mp_spent = mp_cost; r.hit = 1;
        if (row <= 44) {
            int *c = &b->stage[t->side][row - 42];
            r.stage_index = row - 42;
            if (*c > -4) { (*c)--; r.stage_delta = -1; }
        } else if (row == 45) {
            for (int i = 0; i < 4; i++) if (b->stage[t->side][i] > 0) { b->stage[t->side][i] = 0; r.stage_cleared++; }
        } else if (row <= 70) {
            int *c = &b->stage[a->side][row - 67];
            r.stage_index = row - 67;
            if (*c <= 6) { (*c)++; r.stage_delta = 1; }
        } else {
            for (int i = 0; i < 4; i++) if (b->stage[a->side][i] < 0) { b->stage[a->side][i] = 0; r.stage_cleared++; }
        }
        return r;
    }
    /* MAGTBL byte 0 is hexadecimal: 0x21 fire ... 0x29, and 0x31-0x33 physical. Subtracting 0x20
     * gives the element number used by the resistance table (1-9, and 17-19 for physical).
     * The 1-9 cases are checked against the game's own text; 17-19 for physical skills is a
     * natural fit but PLACEHOLDER until a physical skill is traced in the game. */
    if (group == 0x01 && type >= 0x21 && type <= 0x29) { kind = 3; element = type - 0x20; }
    else if (group == 0x02 && type >= 0x31 && type <= 0x33) { kind = 1; element = type - 0x20; }
    else return fail(DS_UNSUPPORTED);   /* heals, buffs, ailments, instant kills: later */
    if (hp_pct) {                         /* physical skills cost a percentage of max HP */
        int c = a->max_hp * hp_pct / 100;
        if (c >= a->hp) c = a->hp - 1;
        a->hp -= c;
    }
    return resolve(b, attacker, target, kind, power, element, mp_cost);
}

int ds_battle_order(ds_battle *b, int order[DS_MAX_UNITS]) {
    int n = 0, key[DS_MAX_UNITS];
    for (int i = 0; i < DS_MAX_UNITS; i++) {
        if (!b->unit[i].active || b->unit[i].hp <= 0 || ds_can_act(b->unit[i].status) != 1) continue;   /* VERIFIED can-act rule */
        order[n] = i; key[n] = b->unit[i].stat[4] * 256 + (int)(ds_lcg_next(&b->rng) & 0xFF); n++;
    }
    for (int i = 1; i < n; i++) {
        int o = order[i], k = key[i], j = i - 1;
        while (j >= 0 && key[j] < k) { order[j + 1] = order[j]; key[j + 1] = key[j]; j--; }
        order[j + 1] = o; key[j + 1] = k;
    }
    return n;
}

int ds_battle_winner(const ds_battle *b) {
    int party = 0, foes = 0;
    for (int i = 0; i < DS_MAX_UNITS; i++) {
        if (!b->unit[i].active || b->unit[i].hp <= 0) continue;
        if (b->unit[i].side == DS_SIDE_PARTY) party++; else foes++;
    }
    if (party && !foes) return 1;
    if (foes && !party) return 2;
    return 0;
}
