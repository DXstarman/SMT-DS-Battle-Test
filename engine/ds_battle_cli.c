/* Runs a scripted demo fight and a batch of single moves, printing plain numbers so the
 * result can be compared with an independent Python recomposition (test_battle.py). */
#include "ds_battle.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

static void show(const ds_battle *b) {
    for (int i = 0; i < DS_MAX_UNITS; i++) if (b->unit[i].active)
        printf("  unit %d side %d demon %d L%d HP %d/%d MP %d/%d\n", i, b->unit[i].side,
               b->unit[i].demon_id, b->unit[i].level, b->unit[i].hp, b->unit[i].max_hp,
               b->unit[i].mp, b->unit[i].max_mp);
}

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: ds_battle_cli <folder> [seed]\n"); return 1; }
    ds_tables t; if (ds_load(&t, argv[1])) { fprintf(stderr, "could not load tables\n"); return 1; }
    char cmd[16];
    ds_battle b; ds_battle_init(&b, &t, argc > 2 ? (uint32_t)strtoul(argv[2], 0, 10) : 1);
    /* one command per line: add side id | attack a t | cast a slot t | order | show | winner */
    while (scanf("%15s", cmd) == 1) {
        int x, y, z;
        if (!strcmp(cmd, "add")) { scanf("%d %d", &x, &y); printf("add %d\n", ds_battle_add_demon(&b, x, y)); }
        else if (!strcmp(cmd, "attack")) {
            scanf("%d %d", &x, &y); ds_result r = ds_battle_attack(&b, x, y);
            printf("attack st=%d hit=%d el=%d out=%d dmg=%d heal=%d refl=%d died=%d\n", r.status, r.hit, r.element, r.outcome, r.damage, r.healed, r.reflected, r.target_died);
        } else if (!strcmp(cmd, "cast")) {
            scanf("%d %d %d", &x, &y, &z); ds_result r = ds_battle_cast(&b, x, y, z);
            printf("cast st=%d hit=%d el=%d out=%d dmg=%d heal=%d refl=%d died=%d mp=%d\n", r.status, r.hit, r.element, r.outcome, r.damage, r.healed, r.reflected, r.target_died, r.mp_spent);
        } else if (!strcmp(cmd, "castrow")) {
            scanf("%d %d %d", &x, &y, &z); ds_result r = ds_battle_cast_row(&b, x, y, z);
            printf("castrow st=%d hit=%d el=%d out=%d dmg=%d heal=%d refl=%d died=%d mp=%d si=%d sd=%d sc=%d rv=%d\n", r.status, r.hit, r.element, r.outcome, r.damage, r.healed, r.reflected, r.target_died, r.mp_spent, r.stage_index, r.stage_delta, r.stage_cleared, r.revived);
        } else if (!strcmp(cmd, "castst")) {
            scanf("%d %d %d", &x, &y, &z); ds_result r = ds_battle_cast_row(&b, x, y, z);
            printf("castst st=%d hit=%d ch=%d before=%d after=%d died=%d mp=%d\n", r.status, r.hit, r.status_chance, r.status_before, r.status_after, r.target_died, r.mp_spent);
        } else if (!strcmp(cmd, "setstatus")) {
            if (scanf("%d %d", &x, &y) == 2 && x >= 0 && x < DS_MAX_UNITS) b.unit[x].status = y;
        } else if (!strcmp(cmd, "sethp")) {
            if (scanf("%d %d", &x, &y) == 2 && x >= 0 && x < DS_MAX_UNITS) b.unit[x].hp = y;
        } else if (!strcmp(cmd, "stages")) {
            printf("stages"); for (int s = 0; s < 2; s++) for (int i = 0; i < 4; i++) printf(" %d", b.stage[s][i]); printf("\n");
        } else if (!strcmp(cmd, "order")) {
            int o[DS_MAX_UNITS]; int n = ds_battle_order(&b, o);
            printf("order"); for (int i = 0; i < n; i++) printf(" %d", o[i]); printf("\n");
        } else if (!strcmp(cmd, "dname")) { char nb[24]; scanf("%d", &x); printf("dname %s\n", ds_demon_name(&t, x, nb)); }
        else if (!strcmp(cmd, "sname")) { char nb[24]; scanf("%d", &x); printf("sname %s\n", ds_spell_name(&t, x, nb)); }
        else if (!strcmp(cmd, "show")) show(&b);
        else if (!strcmp(cmd, "winner")) printf("winner %d\n", ds_battle_winner(&b));
    }
    ds_free(&t); return 0;
}
