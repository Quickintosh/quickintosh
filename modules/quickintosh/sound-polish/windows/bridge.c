// Stereo LADSPA endpoint for an already running per-effect Wine relay.
// No process launch, blocking IO, locks or allocations in the audio callback.
#include <ladspa.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

enum { FRAMES=256, DEPTH=8, SLOTS=16 };
typedef struct {
    uint32_t sequence, rate;
    float audio[FRAMES][2];
} Packet;
typedef struct {
    float *port[4];
    int fd;
    uint32_t serial, rate, offset;
    Packet pending[DEPTH];
} Bridge;

static LADSPA_Descriptor descriptors[SLOTS];
static char labels[SLOTS][24];
static const LADSPA_PortDescriptor ports[] = {
    LADSPA_PORT_INPUT|LADSPA_PORT_AUDIO, LADSPA_PORT_INPUT|LADSPA_PORT_AUDIO,
    LADSPA_PORT_OUTPUT|LADSPA_PORT_AUDIO, LADSPA_PORT_OUTPUT|LADSPA_PORT_AUDIO
};
static const char *const names[]={"Left input","Right input","Left output","Right output"};
static const LADSPA_PortRangeHint hints[4]={0};

static LADSPA_Handle create(const LADSPA_Descriptor *d, unsigned long rate) {
    const char *runtime=getenv("XDG_RUNTIME_DIR");
    if(!runtime || !*runtime) return NULL;
    struct sockaddr_un addr={.sun_family=AF_UNIX};
    int n=snprintf(addr.sun_path,sizeof(addr.sun_path),"%s/quickintosh-vst/%ld",runtime,d-descriptors);
    if(n<0 || (size_t)n>=sizeof(addr.sun_path)) return NULL;
    int fd=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC|SOCK_NONBLOCK,0);
    if(fd<0) return NULL;
    if(connect(fd,(struct sockaddr *)&addr,sizeof(addr))<0) {
        close(fd);
        return NULL;
    }
    Bridge *b=calloc(1,sizeof(*b));
    if(!b) {close(fd); return NULL;}
    b->rate=rate;
    b->fd=fd;
    return b;
}

static void wire(LADSPA_Handle instance,unsigned long i,LADSPA_Data *data) {
    ((Bridge *)instance)->port[i]=data;
}

static void process(LADSPA_Handle instance,unsigned long count) {
    Bridge *b=instance;
    for(unsigned long i=0;i<count;i++) {
        Packet *slot=&b->pending[b->serial%DEPTH];
        if(!b->offset) {
            // Only accept complete blocks before their playback deadline.
            for(int k=0;k<DEPTH;k++) {
                Packet result;
                if(recv(b->fd,&result,sizeof(result),MSG_DONTWAIT|MSG_TRUNC)!=sizeof(result)) break;
                uint32_t age=b->serial-result.sequence;
                if(age && age<=DEPTH && result.rate==b->rate)
                    b->pending[result.sequence%DEPTH]=result;
            }
        }
        for(int c=0;c<2;c++) {
            float in=b->port[c][i];
            float out=slot->audio[b->offset][c];
            // Missing responses leave the matching delayed dry samples intact.
            slot->audio[b->offset][c]=in;
            b->port[2+c][i]=isfinite(out)?out:0;
        }
        if(++b->offset==FRAMES) {
            slot->sequence=b->serial++;
            slot->rate=b->rate;
            send(b->fd,slot,sizeof(*slot),MSG_DONTWAIT|MSG_NOSIGNAL);
            b->offset=0;
        }
    }
}

static void cleanup(LADSPA_Handle instance) {
    Bridge *b=instance;
    close(b->fd);
    free(b);
}

__attribute__((constructor)) static void init(void) {
    for(int i=0;i<SLOTS;i++) {
        snprintf(labels[i],sizeof(labels[i]),"quickintosh_vst_%d",i);
        descriptors[i]=(LADSPA_Descriptor){
            .UniqueID=850100+i,.Label=labels[i],.Name=labels[i],
            .Maker="Quickintosh",.Copyright="Quickintosh",.PortCount=4,
            .PortDescriptors=ports,.PortNames=names,.PortRangeHints=hints,
            .instantiate=create,.connect_port=wire,.run=process,.cleanup=cleanup
        };
    }
}

const LADSPA_Descriptor *ladspa_descriptor(unsigned long i) {
    return i<SLOTS?descriptors+i:NULL;
}
