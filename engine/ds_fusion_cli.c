#include <stdio.h>
#include <stdlib.h>
#include "ds_fusion.h"
/* usage: ds_fusion_cli <folder>   then reads "a b" record pairs from stdin, prints the result record */
int main(int argc, char **argv) {
    ds_tables t; int a, b;
    if (argc < 2 || ds_load(&t, argv[1])) { fprintf(stderr, "cannot load tables\n"); return 1; }
    char line[128];
    while (fgets(line, sizeof line, stdin)) {
        int c, n = sscanf(line, "%d %d %d", &a, &b, &c);
        if (n == 3) printf("%d\n", ds_fuse3(&t, a, b, c));
        else if (n == 2) printf("%d\n", ds_fuse(&t, a, b));
    }
    ds_free(&t); return 0;
}
