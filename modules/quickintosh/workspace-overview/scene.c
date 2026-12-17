// One private Wayland connection per snapshot. Only export the compositor's
// filtered workspace plane, never the screen containing Mission Control.
#define _GNU_SOURCE
#include "ext-image-capture-source.h"
#include "ext-image-copy-capture.h"
#include "ext-workspace.h"
#include "workspace.h"
#include <cairo.h>
#include <glib.h>
#include <stdio.h>
#include <sys/mman.h>
#include <unistd.h>

static struct wl_shm *shm;
static struct ext_workspace_handle_v1 *target;
static struct ext_image_copy_capture_manager_v1 *copy;
static struct hyprland_workspace_image_capture_source_manager_v1 *source;
static const char *name;
static unsigned width, height;
static int format = -1, ready;

static void named(void *data, struct ext_workspace_handle_v1 *ws,
                  const char *label) {
  if (!strcmp(label, name))
    target = ws;
}
static void removed(void *data, struct ext_workspace_handle_v1 *ws) {
  if (ws == target)
    exit(1);
}
static void skip_id(void *p, struct ext_workspace_handle_v1 *obj,
                    const char *id) {}
static void skip_coordinates(void *p, struct ext_workspace_handle_v1 *obj,
                             struct wl_array *a) {}
static void skip_state(void *p, struct ext_workspace_handle_v1 *obj,
                       unsigned value) {}
static void skip_capabilities(void *p, struct ext_workspace_handle_v1 *obj,
                              unsigned caps) {}
static const struct ext_workspace_handle_v1_listener handles = {
    .id = skip_id,
    .coordinates = skip_coordinates,
    .state = skip_state,
    .capabilities = skip_capabilities,
    .name = named,
    .removed = removed};
static void workspace(void *data, struct ext_workspace_manager_v1 *m,
                      struct ext_workspace_handle_v1 *ws) {
  ext_workspace_handle_v1_add_listener(ws, &handles, NULL);
}
static void skip_workspace_group(void *p, struct ext_workspace_manager_v1 *obj,
                                 struct ext_workspace_group_handle_v1 *group) {}
static void skip_done(void *p, struct ext_workspace_manager_v1 *obj) {}
static void skip_finished(void *p, struct ext_workspace_manager_v1 *obj) {}
static const struct ext_workspace_manager_v1_listener manager = {
    .workspace_group = skip_workspace_group,
    .done = skip_done,
    .finished = skip_finished,
    .workspace = workspace};
static void bind_global(void *data, struct wl_registry *r, uint32_t id,
                        const char *type, uint32_t version) {
#define BIND(n) wl_registry_bind(r, id, &n##_interface, 1)
  if (!strcmp(type, "wl_shm"))
    shm = BIND(wl_shm);
  if (!strcmp(type, "ext_workspace_manager_v1"))
    ext_workspace_manager_v1_add_listener(BIND(ext_workspace_manager_v1),
                                          &manager, NULL);
  if (!strcmp(type, "ext_image_copy_capture_manager_v1"))
    copy = BIND(ext_image_copy_capture_manager_v1);
  if (!strcmp(type, "hyprland_workspace_image_capture_source_manager_v1"))
    source = BIND(hyprland_workspace_image_capture_source_manager_v1);
}
static void skip_global_remove(void *p, struct wl_registry *obj, unsigned id) {}
static const struct wl_registry_listener globals = {
    .global_remove = skip_global_remove, .global = bind_global};
typedef struct ext_image_copy_capture_session_v1 Session;
typedef struct ext_image_copy_capture_frame_v1 Frame;
static void size(void *p, Session *s, unsigned w, unsigned h) {
  width = w;
  height = h;
}
static void pixel(void *p, Session *s, unsigned f) {
  if (f == WL_SHM_FORMAT_ARGB8888 ||
      (format < 0 && f == WL_SHM_FORMAT_XRGB8888))
    format = f;
}
static void finish(void *p, Session *s) { ready = 1; }
static void stop(void *p, Session *s) { exit(1); }
static void done(void *p, Frame *f) { ready = 1; }
static void fail(void *p, Frame *f, unsigned reason) { exit(1); }
static void skip_dmabuf_device(void *p, Session *obj, struct wl_array *dev) {}
static void skip_dmabuf_format(void *p, Session *obj, unsigned fmt,
                               struct wl_array *mods) {}
static const struct ext_image_copy_capture_session_v1_listener sessionEvents = {
    .dmabuf_device = skip_dmabuf_device,
    .dmabuf_format = skip_dmabuf_format,
    .buffer_size = size,
    .shm_format = pixel,
    .done = finish,
    .stopped = stop};
static void skip_transform(void *p, Frame *obj, unsigned t) {}
static void skip_damage(void *p, Frame *obj, int x, int y, int w, int h) {}
static void skip_presentation_time(void *p, Frame *obj, unsigned hi,
                                   unsigned lo, unsigned ns) {}
static const struct ext_image_copy_capture_frame_v1_listener frameEvents = {
    .transform = skip_transform,
    .damage = skip_damage,
    .presentation_time = skip_presentation_time,
    .ready = done,
    .failed = fail};
static cairo_status_t append(void *out, const unsigned char *bytes,
                             unsigned length) {
  g_byte_array_append(out, bytes, length);
  return CAIRO_STATUS_SUCCESS;
}
int main(int argc, char **argv) {
  if (argc != 2)
    return 1;
  alarm(3);
  name = argv[1];
  struct wl_display *d = wl_display_connect(NULL);
  if (!d)
    return 1;
  wl_registry_add_listener(wl_display_get_registry(d), &globals, NULL);
  if (wl_display_roundtrip(d) < 0 || wl_display_roundtrip(d) < 0 || !target ||
      !shm || !copy || !source)
    return 1;
  struct ext_image_capture_source_v1 *src =
      hyprland_workspace_image_capture_source_manager_v1_create_source(
          source, target,
          HYPRLAND_WORKSPACE_IMAGE_CAPTURE_SOURCE_MANAGER_V1_CAPTURE_MODE_WINDOWS_ONLY);
  Session *s = ext_image_copy_capture_manager_v1_create_session(copy, src, 0);
  ext_image_copy_capture_session_v1_add_listener(s, &sessionEvents, NULL);
  while (!ready)
    if (wl_display_dispatch(d) < 0)
      return 1;
  if (!width || !height || width > 16384 || height > 16384 || format < 0)
    return 1;
  int fd = memfd_create("workspace", MFD_CLOEXEC), len = width * height * 4;
  if (fd < 0 || ftruncate(fd, len))
    return 1;
  unsigned char *bytes =
      mmap(NULL, len, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
  if (bytes == MAP_FAILED)
    return 1;
  struct wl_shm_pool *pool = wl_shm_create_pool(shm, fd, len);
  struct wl_buffer *buf =
      wl_shm_pool_create_buffer(pool, 0, width, height, width * 4, format);
  Frame *f = ext_image_copy_capture_session_v1_create_frame(s);
  ready = 0;
  ext_image_copy_capture_frame_v1_add_listener(f, &frameEvents, NULL);
  ext_image_copy_capture_frame_v1_attach_buffer(f, buf);
  ext_image_copy_capture_frame_v1_damage_buffer(f, 0, 0, width, height);
  ext_image_copy_capture_frame_v1_capture(f);
  while (!ready)
    if (wl_display_dispatch(d) < 0)
      return 1;
  cairo_surface_t *image = cairo_image_surface_create_for_data(
      bytes,
      format == WL_SHM_FORMAT_ARGB8888 ? CAIRO_FORMAT_ARGB32
                                       : CAIRO_FORMAT_RGB24,
      width, height, width * 4);
  // The strip is at most 116 logical pixels tall. Downsample before PNG
  // compression, IPC and decoding, keeping a 2x texture for high-DPI outputs.
  if (height > 232) {
    const unsigned w = MAX(1u, (width * 232 + height / 2) / height);
    cairo_surface_t *tile = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, w, 232);
    cairo_t *cr = cairo_create(tile);
    cairo_scale(cr, (double)w / width, 232.0 / height);
    cairo_set_source_surface(cr, image, 0, 0);
    cairo_pattern_set_filter(cairo_get_source(cr), CAIRO_FILTER_GOOD);
    cairo_set_operator(cr, CAIRO_OPERATOR_SOURCE);
    cairo_paint(cr);
    if (cairo_status(cr) != CAIRO_STATUS_SUCCESS)
      return 1;
    cairo_destroy(cr);
    cairo_surface_destroy(image);
    image = tile;
  }
  GByteArray *png = g_byte_array_new();
  if (cairo_surface_write_to_png_stream(image, append, png))
    return 1;
  puts(g_base64_encode(png->data, png->len));
  return 0;
}
