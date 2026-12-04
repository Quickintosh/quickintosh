// Real Wayland pointer events, refused outside the review's private runtime.
#include <wayland-client.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
#include "pointer-client.h"
static struct zwlr_virtual_pointer_manager_v1 *manager;
static void global(void *data,struct wl_registry *registry,uint32_t name,const char *interface,uint32_t version){
 (void)data;(void)version;
 if(!strcmp(interface,"zwlr_virtual_pointer_manager_v1"))manager=wl_registry_bind(registry,name,&zwlr_virtual_pointer_manager_v1_interface,1);
}
static void removed(void *data,struct wl_registry *registry,uint32_t name){(void)data;(void)registry;(void)name;}
int main(int argc,char **argv){
 const char *review=getenv("QUICKINTOSH_REVIEW_DIR"),*runtime=getenv("XDG_RUNTIME_DIR");char expected[4096];
 if(!review||!runtime||argc!=3)return 2;snprintf(expected,sizeof expected,"%s/runtime",review);if(strcmp(expected,runtime))return 2;
 struct wl_display *display=wl_display_connect(NULL);if(!display)return 3;
 struct wl_registry *registry=wl_display_get_registry(display);const struct wl_registry_listener listener={global,removed};wl_registry_add_listener(registry,&listener,NULL);wl_display_roundtrip(display);if(!manager)return 4;
 struct zwlr_virtual_pointer_v1 *pointer=zwlr_virtual_pointer_manager_v1_create_virtual_pointer(manager,NULL);
 struct timespec ts;clock_gettime(CLOCK_MONOTONIC,&ts);uint32_t t=(uint32_t)(ts.tv_sec*1000+ts.tv_nsec/1000000);
 zwlr_virtual_pointer_v1_motion_absolute(pointer,t,atoi(argv[1]),atoi(argv[2]),1920,1080);zwlr_virtual_pointer_v1_frame(pointer);wl_display_roundtrip(display);usleep(150000);zwlr_virtual_pointer_v1_motion(pointer,t+100,wl_fixed_from_int(1),wl_fixed_from_int(0));zwlr_virtual_pointer_v1_frame(pointer);wl_display_roundtrip(display);usleep(150000);
 zwlr_virtual_pointer_v1_button(pointer,t+150,272,1);zwlr_virtual_pointer_v1_frame(pointer);wl_display_roundtrip(display);usleep(50000);
 zwlr_virtual_pointer_v1_button(pointer,t+200,272,0);zwlr_virtual_pointer_v1_frame(pointer);wl_display_roundtrip(display);
 usleep(350000);zwlr_virtual_pointer_v1_destroy(pointer);zwlr_virtual_pointer_manager_v1_destroy(manager);wl_registry_destroy(registry);wl_display_flush(display);wl_display_disconnect(display);return 0;
}
