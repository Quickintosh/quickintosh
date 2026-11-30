#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdint.h>
#include <stdarg.h>
#include <string.h>
struct wl_proxy;
struct wl_interface {const char *name; int version;};
typedef struct wl_proxy *(*marshal_fn)(struct wl_proxy*,uint32_t,const struct wl_interface*,uint32_t,uint32_t,...);
struct wl_proxy *wl_proxy_marshal_flags(struct wl_proxy *proxy,uint32_t opcode,const struct wl_interface *iface,uint32_t version,uint32_t flags,...) {
 void *arguments=__builtin_apply_args();
 marshal_fn real=(marshal_fn)dlsym(RTLD_NEXT,"wl_proxy_marshal_flags");
 if(iface && !strcmp(iface->name,"xdg_wm_base") && version==6 && opcode==0){
  va_list ap;va_start(ap,flags);uint32_t name=va_arg(ap,uint32_t);const char *kind=va_arg(ap,const char*);(void)va_arg(ap,uint32_t);void *id=va_arg(ap,void*);va_end(ap);
  return real(proxy,opcode,iface,5,flags,name,kind,5,id);
 }
 void *result=__builtin_apply((void(*)())real,arguments,256);__builtin_return(result);
}
