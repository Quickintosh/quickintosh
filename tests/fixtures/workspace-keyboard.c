// Only for the private qwo-* nested compositor. Send Linux keycodes with a
// normal keymap, unlike text injection which remaps an arbitrary spare key.
#define _GNU_SOURCE
#include <wayland-client.h>
#include <xkbcommon/xkbcommon.h>
#include <sys/mman.h>
#include <linux/input-event-codes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>

static const struct wl_message requests[] = {
    {"keymap","uhu",NULL}, {"key","uuu",NULL}, {"modifiers","uuuu",NULL}, {"destroy","",NULL}
};
static const struct wl_interface keyboard = {"zwp_virtual_keyboard_v1",1,4,requests,0,NULL};
static const struct wl_interface *types[] = {&wl_seat_interface,&keyboard};
static const struct wl_message create[] = {{"create_virtual_keyboard","on",types}};
static const struct wl_interface manager = {"zwp_virtual_keyboard_manager_v1",1,1,create,0,NULL};
static struct wl_proxy *factory, *seat, *kb;
static struct wl_display *display;
static void global(void *data, struct wl_registry *reg,uint32_t id,const char *name,uint32_t version) {
    if (!strcmp(name,manager.name)) factory=wl_registry_bind(reg,id,&manager,1);
    if (!strcmp(name,"wl_seat")) seat=wl_registry_bind(reg,id,&wl_seat_interface,1);
}
static void removed(void *data,struct wl_registry *reg,uint32_t id) {}
static void key(unsigned code,unsigned down,unsigned mask) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    wl_proxy_marshal(kb,1,(uint32_t)(t.tv_sec*1000+t.tv_nsec/1000000),code,down);
    wl_proxy_marshal(kb,2,mask,0,0,0);
    wl_display_roundtrip(display);
    usleep(50000);
}
int main(int argc,char **argv) {
    const char *runtime=getenv("XDG_RUNTIME_DIR"), *socket=getenv("WAYLAND_DISPLAY");
    if (!runtime || strncmp(runtime,"/tmp/qwo-",9) || !socket || strchr(socket,'/') || getenv("WAYLAND_SOCKET")) return 2;
    display=wl_display_connect(NULL);
    if (!display) return 3;
    struct wl_registry *reg=wl_display_get_registry(display);
    static const struct wl_registry_listener listener={global,removed};
    wl_registry_add_listener(reg,&listener,NULL);
    wl_display_roundtrip(display);
    if (!seat || !factory) return 4;
    kb=wl_proxy_marshal_constructor(factory,0,&keyboard,seat,NULL);
    struct xkb_context *ctx=xkb_context_new(0);
    struct xkb_rule_names names={.layout="br"};
    struct xkb_keymap *map=xkb_keymap_new_from_names(ctx,&names,0);
    if (!map) return 5;
    char *text=xkb_keymap_get_as_string(map,XKB_KEYMAP_FORMAT_TEXT_V1);
    int fd=memfd_create("workspace-test",0);
    size_t n=strlen(text)+1;
    if (write(fd,text,n)!=(ssize_t)n) return 6;
    wl_proxy_marshal(kb,0,1,fd,(uint32_t)n);
    wl_display_roundtrip(display);
    close(fd);
    usleep(200000);
    unsigned mask=argc>1 ? 65 : 64;
    key(KEY_LEFTMETA,1,64);
    if(argc>1) key(KEY_LEFTSHIFT,1,mask);
    key(KEY_TAB,1,mask);
    key(KEY_TAB,0,mask);
    if(argc>1) key(KEY_LEFTSHIFT,0,64);
    key(KEY_LEFTMETA,0,0);
    wl_proxy_marshal(kb,3);
    wl_display_roundtrip(display);
    return 0;
}
