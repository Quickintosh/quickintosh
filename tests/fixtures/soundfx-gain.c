#include "vst2.h"
#include <stdio.h>
#include <string.h>
static float gain=.75f;
static int running;
static intptr_t __cdecl dispatch(Effect *e,int32_t op,int32_t index,intptr_t value,void *ptr,float opt) {
    if(op==8) strcpy(ptr,"Gain");
    if(op==7) sprintf((char *)ptr,"%.0f",gain*100);
    if(op==6) strcpy(ptr,"%");
    if(op==POWER) running=value;
    return 1;
}
static float __cdecl get(Effect *e,int32_t i) {return gain;}
static void __cdecl set(Effect *e,int32_t i,float v) {gain=v;}
static void __cdecl process(Effect *e,float **in,float **out,int32_t frames) {
    for(int i=0;i<frames;i++)
        for(int c=0;c<2;c++) out[c][i]=running ? in[c][i]*gain : 0;
}
__declspec(dllexport) Effect *__cdecl VSTPluginMain(Dispatch host) {
    static Effect e={.magic=MAGIC,.dispatch=dispatch,.set=set,.get=get,.parameters=1,
                     .inputs=2,.outputs=2,.flags=16,.replace=process};
    return host(0,1,0,0,0,0)==2400 ? &e : 0;
}
