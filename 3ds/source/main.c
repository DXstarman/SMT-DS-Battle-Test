/* First 3DS test program: loads your own extracted game tables from the SD card and lets
 * you browse the demon table, showing the verified combat numbers. Original code.
 *
 * Put these five files (from your own disc) in  sd:/ds/  on the SD card
 * (for an emulator, in its virtual SD folder):
 *   COMBAT.BIN  DEVILS.BIN  DVLMAP.BIN  MAGTBL.BIN  ITEMTBL.BIN
 */
#include <3ds.h>
#include <stdio.h>
#include <string.h>
#include "ds_core.h"
#include "ds_battle.h"
#include "ds_fusion.h"

static int be16(const uint8_t *p) { return (p[0] << 8) | p[1]; }

static void show(const ds_tables *t, int id) {
    const uint8_t *r = t->devils + id * 44;
    int level = r[0], hp = be16(r + 6), mp = be16(r + 10);
    int s[6];
    for (int i = 0; i < 6; i++) s[i] = r[12 + i];
    ds_derived d;
    ds_derive(level, s, &d);
    int profile = r[24], moon = r[23], align = r[22] & 3;
    static const char *an[4] = {"?", "Law", "Neutral", "Chaos"};
    printf("\x1b[2J\x1b[1;1H");
    char nm[24];
    printf("Demon record %d of 255:  %s\n\n", id, ds_demon_name(t, id, nm));
    printf("Level %d   HP %d   MP %d\n", level, hp, mp);
    printf("Stats  %d %d %d %d %d %d\n", s[0], s[1], s[2], s[3], s[4], s[5]);
    printf("Alignment: %s\n", an[align]);
    printf("Moon type %d   Resist profile %d\n\n", moon, profile);
    printf("Derived (from the game's formulas):\n");
    printf(" attack %d  accuracy %d\n", d.atk28, d.acc30);
    printf(" defense %d  evasion %d\n", d.def32, d.eva34);
    printf(" magic %d  magic def %d\n\n", d.mag36, d.mdef38);
    printf("Sample hit on itself (plain attack):\n");
    int dmg = ds_damage(t, 0, d.atk28, 0, d.def32, d.mdef38, 16, 10, 0);
    printf(" %d damage before random spread\n", dmg);
    { char n2[24], n3[24]; int f = ds_fuse(t, id, id < 255 ? id + 1 : id - 1), o = id < 255 ? id + 1 : id - 1;
      if (f) printf("\nFusion: %s + %s = %s\n", nm, ds_demon_name(t, o, n2), ds_demon_name(t, f, n3));
      else printf("\nFusion with %s: not possible\n", ds_demon_name(t, o, n2)); }
    printf("\nUp/Down +-1   Left/Right +-10\nA: fight (this demon + the one before it vs the next two)   START: exit\n");
}


/* ---- playable battle: you choose for your demons, the foes choose automatically ----
 * Rules used are the verified ones (damage, hit, resistance, stat stages, healing, kill and ailment spells, who can act).
 * PLACEHOLDERS: turn order, foe AI (picks a random usable spell or attacks), Defend, what ailments do on later turns. */
static ds_battle bt;
enum { M_CMD, M_SPELL, M_TARGET, M_END };
static int order_[DS_MAX_UNITS], order_n, order_pos, mstate, cmd_sel, spell_sel, tgt_sel, act_kind, act_slot;
static char blog[900];
static uint32_t ai_state = 777u;

static int ai_rand(int n) { ai_state = ai_state * 1103515245u + 12345u; return (int)((ai_state >> 16) % (uint32_t)n); }
static void logf_(const char *s) { if (strlen(blog) + strlen(s) < sizeof blog - 1) strcat(blog, s); }

static int is_heal_row(int row) { return (row >= 46 && row <= 51) || (row >= 61 && row <= 63) || (row >= 102 && row <= 104); }
static int row_supported(int row) {
    if (row <= 0) return 0;
    int g = bt.t->magtbl[row * 8 + 4], ty = bt.t->magtbl[row * 8];
    return (g == 1 && ty >= 0x21 && ty <= 0x29) || (g == 2 && ty >= 0x31 && ty <= 0x33) || is_heal_row(row) || (row >= 42 && row <= 45) || (row >= 67 && row <= 71) || ds_is_status_row(row);
}
/* which side a spell is aimed at: healing and own buffs at your own side, everything else at the other side */
static int aim_side(int actor_side, int row) {
    if (is_heal_row(row) || (row >= 67 && row <= 71)) return actor_side;
    return 1 - actor_side;
}
/* the k-th unit of a side (dead ones included only when the spell is a revive) */
static int nth_unit(int side, int k, int with_dead) {
    for (int i = 0; i < DS_MAX_UNITS; i++) {
        if (!bt.unit[i].active || bt.unit[i].side != side) continue;
        if (!with_dead && bt.unit[i].hp <= 0) continue;
        if (k-- == 0) return i;
    }
    return -1;
}
static int target_count(int who, int row) {
    int side = row < 0 ? 1 - bt.unit[who].side : aim_side(bt.unit[who].side, row);
    int revive = row >= 0 && (row == 61 || row == 62);
    int n = 0;
    for (int i = 0; i < DS_MAX_UNITS; i++)
        if (bt.unit[i].active && bt.unit[i].side == side && (bt.unit[i].hp > 0 || revive)) n++;
    return n;
}

static void describe_result(char *out, size_t n, int who, const char *verb, int row, int target, const ds_result *r) {
    char nm[24], tn[24];
    const char *me = ds_demon_name(bt.t, bt.unit[who].demon_id, nm);
    const char *tg = ds_demon_name(bt.t, bt.unit[target].demon_id, tn);
    if (r->status == DS_NOT_ENOUGH_MP) snprintf(out, n, "%s: not enough MP\n", me);
    else if (r->status == DS_UNSUPPORTED) snprintf(out, n, "%s: that spell is not implemented yet\n", me);
    else if (r->status != DS_OK) snprintf(out, n, "%s: cannot do that\n", me);
    else if (row > 0 && ds_is_status_row(row)) {
        if (!r->hit) snprintf(out, n, "%s %s on %s: no effect\n", me, verb, tg);
        else if (r->target_died) snprintf(out, n, "%s %s: %s dies!\n", me, verb, tg);
        else snprintf(out, n, "%s %s: %s is afflicted (status %04X)\n", me, verb, tg, r->status_after & 0xFFFF);
    } else if (r->revived) snprintf(out, n, "%s %s: %s revived with %d HP\n", me, verb, tg, r->healed);
    else if (row > 0 && is_heal_row(row)) snprintf(out, n, "%s %s: %s recovers %d HP\n", me, verb, tg, r->healed);
    else if (r->stage_index >= 0 || r->stage_cleared) {
        if (r->stage_cleared) snprintf(out, n, "%s %s: %d stat changes cleared\n", me, verb, r->stage_cleared);
        else snprintf(out, n, "%s %s: %s\n", me, verb, r->stage_delta > 0 ? "stat raised" : r->stage_delta < 0 ? "stat lowered" : "no change");
    }
    else if (!r->hit) snprintf(out, n, "%s %s: missed %s\n", me, verb, tg);
    else if (r->outcome == 0x40) snprintf(out, n, "%s %s: no effect on %s\n", me, verb, tg);
    else if (r->outcome == 0xC0) snprintf(out, n, "%s %s: %s drains, heals %d\n", me, verb, tg, r->healed);
    else if (r->outcome == 0x80) snprintf(out, n, "%s %s: repelled, took %d\n", me, verb, r->reflected);
    else snprintf(out, n, "%s %s: %d damage to %s%s\n", me, verb, r->damage, tg, r->target_died ? " (dies)" : "");
}

static void do_action(int who, int kind, int slot, int target) {
    char line[128], verb[48], sn[24];
    ds_result r; int row = -1;
    bt.unit[who].defending = 0;
    if (kind == 0) { r = ds_battle_attack(&bt, who, target); snprintf(verb, sizeof verb, "attacks"); }
    else if (kind == 1) {
        row = bt.unit[who].spells[slot];
        r = ds_battle_cast(&bt, who, slot, target);
        snprintf(verb, sizeof verb, "casts %s", ds_spell_name(bt.t, row, sn));
    } else { bt.unit[who].defending = 1; snprintf(line, sizeof line, "%s defends\n", ds_demon_name(bt.t, bt.unit[who].demon_id, sn)); logf_(line); return; }
    describe_result(line, sizeof line, who, verb, row, target, &r);
    logf_(line);
}

static void foe_ai(int who) {
    /* PLACEHOLDER AI: with a usable spell, 2 in 3 chance to use a random one; otherwise a plain attack. */
    int kind = 0, slot = 0, target = -1, row = -1;
    if (ai_rand(3) != 0) {
        int cand[9], nc = 0;
        for (int s = 0; s < 5; s++) {
            int r = bt.unit[who].spells[s];
            if (!row_supported(r) || bt.t->magtbl[r * 8 + 3] > bt.unit[who].mp) continue;
            if (r >= 160 || is_heal_row(r)) continue;       /* keep the placeholder AI simple */
            cand[nc++] = s;
        }
        if (nc) { kind = 1; slot = cand[ai_rand(nc)]; row = bt.unit[who].spells[slot]; }
    }
    int side = row < 0 ? 1 - bt.unit[who].side : aim_side(bt.unit[who].side, row);
    int n = 0, pick;
    for (int i = 0; i < DS_MAX_UNITS; i++) if (bt.unit[i].active && bt.unit[i].side == side && bt.unit[i].hp > 0) n++;
    if (!n) return;
    pick = ai_rand(n);
    for (int i = 0; i < DS_MAX_UNITS; i++)
        if (bt.unit[i].active && bt.unit[i].side == side && bt.unit[i].hp > 0 && pick-- == 0) { target = i; break; }
    do_action(who, kind, slot, target);
}

static void new_round(void) {
    order_n = ds_battle_order(&bt, order_);
    order_pos = 0; mstate = M_CMD; cmd_sel = 0; spell_sel = 0; tgt_sel = 0;
}

/* Runs foes (and skips the dead) until it is a party demon's turn or the battle ends. */
static void advance(void) {
    for (;;) {
        if (ds_battle_winner(&bt)) { mstate = M_END; return; }
        if (order_pos >= order_n) { new_round(); if (order_n == 0) { mstate = M_END; return; } }
        int u = order_[order_pos];
        if (bt.unit[u].hp <= 0) { order_pos++; continue; }
        if (ds_can_act(bt.unit[u].status) != 1) {
            char nm[24], l[80]; snprintf(l, sizeof l, "%s cannot move\n", ds_demon_name(bt.t, bt.unit[u].demon_id, nm)); logf_(l);
            order_pos++; continue;
        }
        if (bt.unit[u].side == DS_SIDE_FOES) { foe_ai(u); order_pos++; continue; }
        mstate = M_CMD; return;
    }
}

static void draw_battle(void) {
    char nm[24], sn[24];
    printf("\x1b[2J\x1b[1;1H");
    for (int i = 0; i < DS_MAX_UNITS; i++) {
        const ds_unit *u = &bt.unit[i];
        if (!u->active) continue;
        printf("%s%s %-11s L%2d HP%4d/%4d MP%3d%s\n", (mstate != M_END && order_pos < order_n && order_[order_pos] == i) ? ">" : " ",
               u->side == 0 ? "YOU" : "FOE", ds_demon_name(bt.t, u->demon_id, nm), u->level, u->hp, u->max_hp, u->mp,
               u->hp <= 0 ? " dead" : (u->status ? " *" : ""));
    }
    printf("\n%s\n", blog);
    if (mstate == M_END) {
        int w = ds_battle_winner(&bt);
        printf("%s\n\nB: back to the demon list\n", w == 1 ? "You win!" : w == 2 ? "You lose." : "No one can move.");
        return;
    }
    int u = order_[order_pos];
    printf("-- %s --\n", ds_demon_name(bt.t, bt.unit[u].demon_id, nm));
    if (mstate == M_CMD) {
        static const char *c[3] = {"Attack", "Spell", "Defend"};
        for (int i = 0; i < 3; i++) printf("%s%s\n", i == cmd_sel ? "> " : "  ", c[i]);
        printf("Up/Down A:ok\n");
    } else if (mstate == M_SPELL) {
        for (int s = 0; s < 5; s++) {
            int r = bt.unit[u].spells[s];
            if (r <= 0) { printf("%s-\n", s == spell_sel ? "> " : "  "); continue; }
            printf("%s%-14s MP%2d%s\n", s == spell_sel ? "> " : "  ", ds_spell_name(bt.t, r, sn),
                   r < 160 ? bt.t->magtbl[r * 8 + 3] : 0, row_supported(r) ? "" : " (n/a)");
        }
        printf("Up/Down A:ok B:back\n");
    } else {
        int row = act_kind == 1 ? bt.unit[u].spells[act_slot] : -1;
        int side = row < 0 ? 1 - bt.unit[u].side : aim_side(bt.unit[u].side, row);
        int revive = row == 61 || row == 62, k = 0;
        printf("Target:\n");
        for (int i = 0; i < DS_MAX_UNITS; i++) {
            if (!bt.unit[i].active || bt.unit[i].side != side || (bt.unit[i].hp <= 0 && !revive)) continue;
            printf("%s%s\n", k == tgt_sel ? "> " : "  ", ds_demon_name(bt.t, bt.unit[i].demon_id, nm)); k++;
        }
        printf("Up/Down A:ok B:back\n");
    }
}

/* returns 1 to stay in battle mode, 0 to go back to the list */
static int battle_key(u32 k) {
    if (mstate == M_END) return !(k & KEY_B);
    int u = order_[order_pos];
    if (mstate == M_CMD) {
        if (k & KEY_DOWN) cmd_sel = (cmd_sel + 1) % 3;
        if (k & KEY_UP) cmd_sel = (cmd_sel + 2) % 3;
        if (k & KEY_A) {
            blog[0] = 0;
            if (cmd_sel == 0) { act_kind = 0; act_slot = 0; tgt_sel = 0; mstate = M_TARGET; }
            else if (cmd_sel == 1) { spell_sel = 0; mstate = M_SPELL; }
            else { do_action(u, 2, 0, u); order_pos++; advance(); }
        }
    } else if (mstate == M_SPELL) {
        if (k & KEY_DOWN) spell_sel = (spell_sel + 1) % 5;
        if (k & KEY_UP) spell_sel = (spell_sel + 4) % 5;
        if (k & KEY_B) mstate = M_CMD;
        if (k & KEY_A) {
            int r = bt.unit[u].spells[spell_sel];
            if (row_supported(r) && (r >= 160 || bt.t->magtbl[r * 8 + 3] <= bt.unit[u].mp)) {
                act_kind = 1; act_slot = spell_sel; tgt_sel = 0; mstate = M_TARGET;
            }
        }
    } else {
        int row = act_kind == 1 ? bt.unit[u].spells[act_slot] : -1;
        int n = target_count(u, row);
        if (n < 1) { mstate = M_CMD; return 1; }
        if (k & KEY_DOWN) tgt_sel = (tgt_sel + 1) % n;
        if (k & KEY_UP) tgt_sel = (tgt_sel + n - 1) % n;
        if (k & KEY_B) mstate = act_kind == 1 ? M_SPELL : M_CMD;
        if (k & KEY_A) {
            int side = row < 0 ? 1 - bt.unit[u].side : aim_side(bt.unit[u].side, row);
            int tg = nth_unit(side, tgt_sel, row == 61 || row == 62);
            if (tg >= 0) { do_action(u, act_kind, act_slot, tg); order_pos++; advance(); }
        }
    }
    return 1;
}

static void start_battle(const ds_tables *t, int id) {
    int f1 = id < 255 ? id + 1 : 254, p2 = id > 1 ? id - 1 : 2, f2 = f1 > 1 ? f1 - 1 : 2;
    if (f2 == id) f2 = f1 + 1 > 255 ? f1 - 2 : f1 + 1;
    ds_battle_init(&bt, (ds_tables *)t, 12345u + (uint32_t)id);
    ds_battle_add_demon(&bt, DS_SIDE_PARTY, id);
    ds_battle_add_demon(&bt, DS_SIDE_PARTY, p2);
    ds_battle_add_demon(&bt, DS_SIDE_FOES, f1);
    ds_battle_add_demon(&bt, DS_SIDE_FOES, f2);
    blog[0] = 0; ai_state = 777u + (uint32_t)id;
    order_n = 0; order_pos = 0;
    new_round(); advance();
}

int main(void) {
    gfxInitDefault();
    consoleInit(GFX_TOP, NULL);
    ds_tables t;
    if (ds_load(&t, "sdmc:/ds") != 0) {
        printf("Could not load the game tables.\n\n");
        printf("Put COMBAT.BIN, DEVILS.BIN, DVLMAP.BIN,\nMAGTBL.BIN and ITEMTBL.BIN\nin the folder  ds  on the SD card.\n\nPress START to exit.\n");
        while (aptMainLoop()) {
            hidScanInput();
            if (hidKeysDown() & KEY_START) break;
            gfxFlushBuffers(); gfxSwapBuffers(); gspWaitForVBlank();
        }
        gfxExit();
        return 0;
    }
    int id = 1, mode = 0;
    show(&t, id);
    while (aptMainLoop()) {
        hidScanInput();
        u32 k = hidKeysDown();
        if (k & KEY_START) break;
        if (mode == 1) {
            if (k && !battle_key(k)) { mode = 0; show(&t, id); }
            else if (k) draw_battle();
            gfxFlushBuffers(); gfxSwapBuffers(); gspWaitForVBlank();
            continue;
        }
        if (k & KEY_A) {
            start_battle(&t, id);
            mode = 1; draw_battle();
            continue;
        }
        int old = id;
        if (k & KEY_DOWN) id++;
        if (k & KEY_UP) id--;
        if (k & KEY_RIGHT) id += 10;
        if (k & KEY_LEFT) id -= 10;
        if (id < 1) id = 1;
        if (id > 255) id = 255;
        if (id != old) show(&t, id);
        gfxFlushBuffers(); gfxSwapBuffers(); gspWaitForVBlank();
    }
    ds_free(&t);
    gfxExit();
    return 0;
}
