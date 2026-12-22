#pragma once
#include <stdint.h>

// VST 2.4 C ABI, using the native pointer width of each Wine worker.
typedef struct Effect Effect;
typedef intptr_t (__cdecl *Dispatch)(Effect *, int32_t, int32_t, intptr_t, void *, float);
typedef void (__cdecl *Process)(Effect *, float **, float **, int32_t);

struct Effect {
    int32_t magic;
    Dispatch dispatch;
    Process legacy;
    void (__cdecl *set)(Effect *, int32_t, float);
    float (__cdecl *get)(Effect *, int32_t);
    int32_t programs, parameters, inputs, outputs, flags;
    intptr_t reserved[2];
    int32_t latency, quality[2];
    float ratio;
    void *instance, *user;
    int32_t id, version;
    Process replace;
    void (__cdecl *replace64)(Effect *, double **, double **, int32_t);
    char padding[56];
};
typedef Effect *(__cdecl *Factory)(Dispatch);
enum { MAGIC=0x56737450, OPEN=0, CLOSE=1, RATE=10, BLOCK=11, POWER=12, START=71, STOP=72 };
_Static_assert(sizeof(Effect)==(sizeof(void*)==8 ? 192 : 144),"VST ABI mismatch");
