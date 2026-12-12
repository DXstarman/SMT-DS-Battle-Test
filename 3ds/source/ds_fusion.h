/* Two-demon fusion. Original code; rule and chart data come from the community fusion tool
 * (public domain) and are checked against the game only where noted in docs/fusion.md. */
#ifndef DS_FUSION_H
#define DS_FUSION_H
#include "ds_core.h"
extern const signed char ds_fusion_chart[41][41];
extern const signed char ds_fusion_chart3[41][41];
extern const unsigned char ds_race_order[41];
extern const unsigned char ds_fusion_ok[256];
extern const unsigned short ds_fusion_special[][3];
extern const int ds_fusion_special_n;

int ds_demon_race(int record);                 /* 0..40, -1 if invalid */
/* Returns the result record, or 0 when the pair cannot be fused (same race, no chart entry...). */
int ds_fuse(const ds_tables *t, int rec_a, int rec_b);
/* Three-demon fusion. Rule taken from the community tool, NOT yet checked against the game.
 * Returns the result record or 0 when impossible. */
int ds_fuse3(const ds_tables *t, int rec_a, int rec_b, int rec_c);
#endif
