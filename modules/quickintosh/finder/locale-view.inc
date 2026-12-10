/* Compiled inside NautilusFilesView. Capture the actual per-tab values rather
 * than trusting folder/global metadata shared by other tabs. */
#include "locale-native.h"
#include "nautilus-list-base-private.h"
GVariant *qi_locale_view_snapshot(NautilusFilesView *self, const char **reason) {
    if(self->loading || self->begin_loading_delayed || self->pending_selection ||
       self->subdirectories_loading) {
        *reason="view-loading";return NULL;
    }
    /* Expanded tree rows need a separate tree checkpoint; never silently
     * collapse them on the user's behalf. Retry once they are collapsed. */
    if(self->subdirectory_list) {*reason="expanded-tree";return NULL;}
    if(self->rename_file_popover && gtk_widget_get_mapped(self->rename_file_popover)) {
        *reason="rename-editor";return NULL;
    }
    if(!self->list_base) {*reason="view-unavailable";return NULL;}
    GVariantBuilder b,selected;g_variant_builder_init(&b,G_VARIANT_TYPE_VARDICT);
    qi_put(&b,"id",g_variant_new_int32(nautilus_files_view_get_view_id(self)));
    qi_put(&b,"zoom",g_variant_new_int32(nautilus_list_base_get_zoom_level(self->list_base)));
    qi_put(&b,"hidden",g_variant_new_boolean(self->show_hidden_files));
    qi_put(&b,"auto-selection",g_variant_new_boolean(self->auto_selection));
    g_autoptr(GVariant) sort=nautilus_list_base_get_sort_state(self->list_base);
    if(sort)qi_put(&b,"sort",sort);
    GtkScrolledWindow *scroll=GTK_SCROLLED_WINDOW(nautilus_list_base_get_scrolled_window(self->list_base));
    qi_put(&b,"scroll-x",g_variant_new_double(gtk_adjustment_get_value(gtk_scrolled_window_get_hadjustment(scroll))));
    qi_put(&b,"scroll-y",g_variant_new_double(gtk_adjustment_get_value(gtk_scrolled_window_get_vadjustment(scroll))));
    g_variant_builder_init(&selected,G_VARIANT_TYPE_STRING_ARRAY);
    g_autolist(NautilusFile) files=nautilus_files_view_get_selection(self);
    for(GList *l=files;l;l=l->next) {
        g_autofree char *uri=nautilus_file_get_uri(l->data);g_variant_builder_add(&selected,"s",uri);
    }
    qi_put(&b,"selection",g_variant_builder_end(&selected));
    if(self->search_query) {
        g_autoptr(GVariant) query=qi_locale_query_snapshot(self->search_query);
        qi_put(&b,"query",query);
        g_autofree char *base=self->location_before_search ? g_file_get_uri(self->location_before_search):g_filename_to_uri(g_get_home_dir(),NULL,NULL);
        qi_put(&b,"search-base",g_variant_new_string(base));
    }
    return g_variant_ref_sink(g_variant_builder_end(&b));
}
void qi_locale_view_restore(NautilusFilesView *self, GVariant *state, gboolean selection) {
    if(!self->list_base)return;
    if(selection) {
        /* Restore sort before selection, then scroll after GTK has allocated the
         * sorted model. Folder preferences can differ across simultaneous tabs. */
        GAction *hidden=g_action_map_lookup_action(G_ACTION_MAP(self->view_action_group),"show-hidden-files");
        if(hidden)g_action_change_state(hidden,g_variant_new_boolean(qi_bool(state,"hidden")));
        g_autoptr(GVariant) sort=g_variant_lookup_value(state,"sort",NULL);
        if(sort) {
            GAction *action=g_action_map_lookup_action(G_ACTION_MAP(self->view_action_group),"sort");
            if(action)g_action_change_state(action,sort);
            else nautilus_list_base_set_sort_state(self->list_base,sort);
        }
        nautilus_list_base_set_zoom_level(self->list_base,qi_int(state,"zoom"));
        g_autoptr(GVariant) uris=g_variant_lookup_value(state,"selection",G_VARIANT_TYPE_STRING_ARRAY);
        g_autolist(NautilusFile) files=NULL;
        if(uris)for(gsize i=0;i<g_variant_n_children(uris);i++) {
            const char *uri;g_variant_get_child(uris,i,"&s",&uri);
            files=g_list_append(files,nautilus_file_get_by_uri(uri));
        }
        nautilus_files_view_set_selection(self,files,qi_bool(state,"auto-selection"));
    }else {
        GtkScrolledWindow *scroll=GTK_SCROLLED_WINDOW(nautilus_list_base_get_scrolled_window(self->list_base));
        gtk_adjustment_set_value(gtk_scrolled_window_get_hadjustment(scroll),qi_double(state,"scroll-x"));
        gtk_adjustment_set_value(gtk_scrolled_window_get_vadjustment(scroll),qi_double(state,"scroll-y"));
    }
}
