#include "3ds.h"
#include <stdlib.h>
static int frames; static u32 cur;
void gfxInitDefault(void){} void consoleInit(int a,void*b){(void)a;(void)b;} void gfxFlushBuffers(void){} void gfxSwapBuffers(void){}
void gspWaitForVBlank(void){} void gfxExit(void){}
int aptMainLoop(void){ return frames++ < 40000; }
void hidScanInput(void){ int r=rand()%12; cur = r==0?KEY_A:r==1?KEY_A:r==2?KEY_B:r==3?KEY_DOWN:r==4?KEY_UP:r==5?KEY_LEFT:r==6?KEY_RIGHT:r==7?KEY_A:0; if(frames>39990) cur=KEY_START; }
u32 hidKeysDown(void){ return cur; }
