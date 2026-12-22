#include <windows.h>
#include <fcntl.h>
#include <io.h>
#include <stdio.h>
#include <math.h>
#include "vst2.h"

static int rate, frames;
static intptr_t __cdecl host(Effect *e,int32_t op,int32_t index,intptr_t value,void *ptr,float opt) {
    switch (op) {
        case 1: return 2400;
        case 16: return rate;
        case 17: return frames;
        default: return 0;
    }
}

static int stream(Effect *effect) {
    float *samples=calloc(6*frames,sizeof(float));
    if (!samples) return 5;
    float *in[]={samples+2*frames,samples+3*frames};
    float *out[]={samples+4*frames,samples+5*frames};
    int result=0;
    for (;;) {
        size_t count=fread(samples,1,2*frames*sizeof(float),stdin);
        if (!count && feof(stdin)) break;
        if (count!=2*frames*sizeof(float)) {result=6;break;}
        for(int i=0;i<frames;i++)
            for(int c=0;c<2;c++) in[c][i]=samples[2*i+c];
        effect->replace(effect,in,out,frames);
        for(int i=0;i<frames;i++)
            for(int c=0;c<2;c++) samples[2*i+c]=isfinite(out[c][i]) ? out[c][i] : 0;
        if(fwrite(samples,sizeof(float),2*frames,stdout)!=(size_t)2*frames || fflush(stdout)) {
            result=7;
            break;
        }
    }
    free(samples);
    return result;
}

// Only the managed relay expects this prefix. Direct clients use raw PCM.
static int describe(Effect *e) {
    uint32_t count = e->parameters;
    if (count > 4096 || (count && !e->get)) return 0;
    if (fwrite(&count, sizeof(count), 1, stdout) != 1) return 0;
    for (unsigned i = 0; i < count; ++i) {
        float value = e->get(e, i);
        if (!isfinite(value) || value<0 || value>1) value=0;
        if (fwrite(&value, sizeof(value), 1, stdout) != 1) return 0;
        // effGetParamName, effGetParamDisplay and effGetParamLabel.
        for (int op=8; op>=6; --op) {
            char text[256]={0};
            e->dispatch(e,op,i,0,text,0);
            text[63]=0;
            if (fwrite(text, 1, 64, stdout)!=64) return 0;
        }
    }
    return fflush(stdout)==0;
}

// Run in a dedicated process. Only load a plugin explicitly selected by the user.
int wmain(int argc,wchar_t **argv) {
    if(argc<4) {fprintf(stderr,"argc=%d\n",argc);return 1;}
    rate=_wtoi(argv[2]);
    frames=_wtoi(argv[3]);
    if(rate<8000 || rate>384000 || frames<1 || frames>32768) {fprintf(stderr,"rate=%d frames=%d\n",rate,frames);return 1;}
    _setmode(_fileno(stdin),_O_BINARY);
    _setmode(_fileno(stdout),_O_BINARY);
    HMODULE module=LoadLibraryExW(argv[1],NULL,LOAD_WITH_ALTERED_SEARCH_PATH);
    if(!module) {fprintf(stderr,"LoadLibrary failed (%lu)\n",GetLastError());return 2;}
    Factory create=(Factory)(void*)GetProcAddress(module,"VSTPluginMain");
    if(!create) return 3;
    Effect *e=create(host);
    if(!e || e->magic!=MAGIC || !e->dispatch) return 3;
    e->dispatch(e,OPEN,0,0,NULL,0);
    int result=4;
    if(e->inputs!=2 || e->outputs!=2 || !e->replace || argc-4>e->parameters) goto done;
    e->dispatch(e,RATE,0,0,NULL,(float)rate);
    e->dispatch(e,BLOCK,0,frames,NULL,0);
    for(int i=4;i<argc;i++) {
        wchar_t *end;
        float v=wcstof(argv[i],&end);
        if(!e->set || end==argv[i] || *end || !isfinite(v) || v<0 || v>1) goto done;
        e->set(e,i-4,v);
    }
    if (getenv("QUICKINTOSH_VST_DESCRIBE") && !describe(e)) goto done;
    e->dispatch(e,POWER,0,1,NULL,0);
    e->dispatch(e,START,0,0,NULL,0);
    result=stream(e);
    e->dispatch(e,STOP,0,0,NULL,0);
    e->dispatch(e,POWER,0,0,NULL,0);
done:
    e->dispatch(e,CLOSE,0,0,NULL,0);
    FreeLibrary(module);
    return result;
}
