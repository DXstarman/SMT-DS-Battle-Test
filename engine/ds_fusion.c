#include "ds_fusion.h"
static const int starts[43] = {1,7,14,20,25,29,33,41,46,53,57,61,66,72,79,87,92,100,107,114,123,130,138,142,
    150,157,165,172,179,184,191,196,201,208,215,221,226,231,238,245,251,256,264};
int ds_demon_race(int r) {
    int i;
    if (r < 1 || r > 255) return -1;
    for (i = 40; i >= 0; i--) if (r >= starts[i]) return i;
    return -1;
}
static int lvl(const ds_tables *t, int r) { return (size_t)(r + 1) * 44 <= t->devils_len ? t->devils[r * 44] : 0; }
int ds_fuse(const ds_tables *t, int a, int b) {
    int i, ra, rb, rr, sum, best = 0, last = 0, bl = 0, ll = 0, r;
    if (a == b) return 0;
    for (i = 0; i < ds_fusion_special_n; i++)
        if ((ds_fusion_special[i][1] == a && ds_fusion_special[i][2] == b) ||
            (ds_fusion_special[i][1] == b && ds_fusion_special[i][2] == a)) return ds_fusion_special[i][0];
    ra = ds_demon_race(a); rb = ds_demon_race(b);
    if (ra < 0 || rb < 0 || ra == rb) return 0;
    rr = ds_fusion_chart[ra][rb];
    if (rr < 0) return 0;
    sum = lvl(t, a) + lvl(t, b);
    for (r = 1; r < 256; r++) {                     /* lowest level that satisfies the rule, else the highest */
        int L;
        if (ds_demon_race(r) != rr || !ds_fusion_ok[r]) continue;
        L = lvl(t, r);
        if (L >= 100) continue;
        if (2 * L - 5 >= sum && (!best || L < bl)) best = r, bl = L;
        if (!last || L > ll) last = r, ll = L;
    }
    return best ? best : last;
}

/* Is demon x "higher" than y for the role of the third ingredient (higher level; tie: earlier race order)? */
static int higher(const ds_tables *t, int x, int y) {
    int lx = lvl(t, x), ly = lvl(t, y);
    return lx > ly || (lx == ly && ds_race_order[ds_demon_race(x)] < ds_race_order[ds_demon_race(y)]);
}
int ds_fuse3(const ds_tables *t, int a, int b, int c) {
    int ids[3], i, T = -1, n1 = 0, n2 = 0, rt, rn1, rn2, r2, rr, sum, best = 0, bl = 0, r, k = 0;
    ids[0] = a; ids[1] = b; ids[2] = c;
    if (a == b || a == c || b == c) return 0;
    for (i = 0; i < 3; i++) {
        int j, ok = 1;
        if (ds_demon_race(ids[i]) < 0) return 0;
        for (j = 0; j < 3; j++) if (j != i && !higher(t, ids[i], ids[j])) ok = 0;
        if (ok) T = i;
    }
    if (T < 0) return 0;                       /* equal level and race: role undefined, no result */
    for (i = 0; i < 3; i++) if (i != T) { if (k++ == 0) n1 = ids[i]; else n2 = ids[i]; }
    rt = ds_demon_race(ids[T]); rn1 = ds_demon_race(n1); rn2 = ds_demon_race(n2);
    if (rn1 == rn2) return 0;
    r2 = ds_fusion_chart[rn1][rn2];
    if (r2 < 0) return 0;
    rr = ds_fusion_chart3[rt][r2];
    if (rr < 0) return 0;
    sum = lvl(t, a) + lvl(t, b) + lvl(t, c);
    for (r = 1; r < 256; r++) {
        int L;
        if (ds_demon_race(r) != rr || !ds_fusion_ok[r]) continue;
        L = lvl(t, r);
        if (L >= 100) continue;
        if (3 * L - 10 >= sum && (!best || L < bl)) best = r, bl = L;   /* sum <= 3L-9.75 means sum <= 3L-10 for whole numbers */
    }
    if (!best) return 0;
    if (best == a || best == b || best == c) {                         /* the tool then takes the next level up */
        int nx = 0, nl = 1000;
        for (r = 1; r < 256; r++) {
            int L;
            if (ds_demon_race(r) != rr || !ds_fusion_ok[r]) continue;
            L = lvl(t, r);
            if (L < 100 && L > bl && L < nl) nx = r, nl = L;
        }
        return nx;
    }
    return best;
}
