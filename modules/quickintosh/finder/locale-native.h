/* Private Nautilus 50 checkpoint protocol. Not a general GTK session API. */
#pragma once
#include <gtk/gtk.h>
#include "nautilus-types.h"
#include "nautilus-application.h"

void qi_locale_init(NautilusApplication *app);
void qi_locale_activity_begin(void);
void qi_locale_activity_end(void);
int qi_locale_activity_count(void);
void qi_locale_hold(GApplication *app);
void qi_locale_release(GApplication *app);
void qi_locale_clipboard_read_value_async(GdkClipboard *clipboard,GType type,int priority,
                                         GCancellable *cancel,GAsyncReadyCallback callback,gpointer data);
const char *qi_locale_widget_busy(GtkWidget *widget);
GVariant *qi_locale_window_snapshot(NautilusWindow *window, const char **reason);
NautilusWindow *qi_locale_window_restore(NautilusApplication *app, GVariant *state);
GVariant *qi_locale_slot_snapshot(NautilusWindowSlot *slot, const char **reason);
void qi_locale_slot_restore(NautilusWindowSlot *slot, GVariant *state);
GVariant *qi_locale_view_snapshot(NautilusFilesView *view, const char **reason);
void qi_locale_view_restore(NautilusFilesView *view, GVariant *state, gboolean selection);
GVariant *qi_locale_query_snapshot(NautilusQuery *query);
NautilusQuery *qi_locale_query_restore(GVariant *state);

/* All records are a{sv}; binary snapshots are normal-form aa{sv}, versioned by
 * the envelope. No filenames enter command lines or a persistent state file. */
static inline void qi_put(GVariantBuilder *b, const char *key, GVariant *value) {
    g_variant_builder_add(b,"{sv}",key,value);
}
static inline const char *qi_string(GVariant *state, const char *key) {
    const char *value="";g_variant_lookup(state,key,"&s",&value);return value;
}
static inline gboolean qi_bool(GVariant *state, const char *key) {
    gboolean value=FALSE;g_variant_lookup(state,key,"b",&value);return value;
}
static inline int qi_int(GVariant *state, const char *key) {
    int value=0;g_variant_lookup(state,key,"i",&value);return value;
}
static inline double qi_double(GVariant *state, const char *key) {
    double value=0;g_variant_lookup(state,key,"d",&value);return value;
}
