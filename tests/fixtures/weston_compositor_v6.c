/* Private-test backend adapter only. Weston 16 advertises wl_compositor v5,
 * while Aquamarine's nested backend binds v6. Both v6 revisions add optional surface
 * events, no requests. Advertise the linked interface's supported version;
 * this does not replace any renderer, input, surface or buffer operation.
 * Never preload this library into the production session. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <string.h>
struct wl_interface { const char *name; int version; };
void *wl_global_create(void *display, const struct wl_interface *iface,
                      int version, void *data, void *bind) {
    typedef void *(*create_fn)(void *, const struct wl_interface *, int, void *, void *);
    create_fn create = (create_fn)dlsym(RTLD_NEXT, "wl_global_create");
    if ((!strcmp(iface->name, "wl_compositor") || !strcmp(iface->name, "xdg_wm_base"))
        && iface->version >= 6 && version == 5)
        version = 6;
    return create(display, iface, version, data, bind);
}
