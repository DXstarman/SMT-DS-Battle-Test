/* Tiny command-line tester: prints results for lines of numbers on stdin so the
 * C core can be compared with the Python reference (tools/damage.py). */
#include "ds_core.h"
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: ds_cli <folder with extracted files>\n"); return 1; }
    ds_tables t;
    if (ds_load(&t, argv[1])) { fprintf(stderr, "could not load tables\n"); return 1; }
    char cmd[16];
    while (scanf("%15s", cmd) == 1) {
        if (!strcmp(cmd, "derive")) {
            int L, s[6]; ds_derived d;
            scanf("%d %d %d %d %d %d %d", &L, &s[0], &s[1], &s[2], &s[3], &s[4], &s[5]);
            ds_derive(L, s, &d);
            printf("%d %d %d %d %d %d %d\n", d.atk28, d.acc30, d.def32, d.eva34, d.mag36, d.mdef38, d.byte42);
        } else if (!strcmp(cmd, "damage")) {
            int k, a, p, d, md, m, af, df;
            scanf("%d %d %d %d %d %d %d %d", &k, &a, &p, &d, &md, &m, &af, &df);
            printf("%d\n", ds_damage(&t, k, a, p, d, md, m, af, df));
        } else if (!strcmp(cmd, "hit")) {
            int k, a, s3, s2, e, st, ds;
            scanf("%d %d %d %d %d %d %d", &k, &a, &s3, &s2, &e, &st, &ds);
            printf("%d\n", ds_hit_threshold(k, a, s3, s2, e, st, ds));
        } else if (!strcmp(cmd, "spread")) {
            int d, m; unsigned st; scanf("%d %d %u", &d, &m, &st);
            uint32_t s = st; uint32_t v = ds_lcg_next(&s);
            printf("%d %u\n", ds_spread(d, m, v), v);
        } else if (!strcmp(cmd, "resist")) {
            int e, k, id, fl, eq[4], sw;
            scanf("%d %d %d %d %d %d %d %d %d", &e, &k, &id, &fl, &eq[0], &eq[1], &eq[2], &eq[3], &sw);
            ds_resist r = ds_resist_lookup(&t, e, k, id, fl, eq, sw);
            printf("%d %d %d\n", r.table_byte, r.outcome, r.used_bits);
        }
    }
    ds_free(&t);
    return 0;
}
