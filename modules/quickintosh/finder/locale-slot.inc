/* Native tab checkpoint, including both navigation directions and selections. */
#include "locale-native.h"
static GVariant *qi_bookmarks_snapshot(GList *list) {
    GVariantBuilder b;g_variant_builder_init(&b,G_VARIANT_TYPE("a(sas)"));
    for(GList *l=list;l;l=l->next) {
        g_autofree char *uri=nautilus_bookmark_get_uri(l->data);
        GStrv selected=nautilus_bookmark_get_selected_uris(l->data);
        g_variant_builder_add(&b,"(s^as)",uri,selected ? selected:(char*[]){NULL});
    }
    return g_variant_builder_end(&b);
}
static GList *qi_bookmarks_restore(GVariant *state,const char *key) {
    GList *list=NULL;g_autoptr(GVariant) bookmarks=g_variant_lookup_value(state,key,G_VARIANT_TYPE("a(sas)"));
    if(bookmarks)for(gsize i=0;i<g_variant_n_children(bookmarks);i++) {
        const char *uri;char **selected;
        g_variant_get_child(bookmarks,i,"(&s^as)",&uri,&selected);
        g_autoptr(GFile) file=g_file_new_for_uri(uri);
        NautilusBookmark *bookmark=nautilus_bookmark_new(file,NULL);
        nautilus_bookmark_take_selected_uris(bookmark,selected);list=g_list_append(list,bookmark);
    }
    return list;
}
GVariant *qi_locale_slot_snapshot(NautilusWindowSlot *self,const char **reason) {
    /* Inactive restored tabs have no allocated GTK list yet. Their immutable
     * checkpoint remains authoritative until first map; do not block another
     * locale change on a view that GTK intentionally has not rendered. */
    GVariant *parked=g_object_get_data(G_OBJECT(self),"qi-locale-pending");
    if(parked && !gtk_widget_get_mapped(GTK_WIDGET(self)))return g_variant_ref(parked);
    if(!self->location || !self->content_view || self->pending_location || self->pending_file_to_activate ||
       self->find_mount_cancellable || self->mount_cancellable || self->loading || self->allow_stop ||
       g_object_get_data(G_OBJECT(self),"qi-locale-restoring")) {
        *reason="tab-loading";return NULL;
    }
    if(self->filter) {*reason="tab-filter";return NULL;}
    g_autoptr(GVariant) view=qi_locale_view_snapshot(self->content_view,reason);
    if(!view)return NULL;
    GVariantBuilder b,down;g_variant_builder_init(&b,G_VARIANT_TYPE_VARDICT);
    g_autofree char *uri=g_file_get_uri(self->location);
    qi_put(&b,"uri",g_variant_new_string(uri));qi_put(&b,"view",view);
    qi_put(&b,"back",qi_bookmarks_snapshot(self->back_list));
    qi_put(&b,"forward",qi_bookmarks_snapshot(self->forward_list));
    g_variant_builder_init(&down,G_VARIANT_TYPE_STRING_ARRAY);
    for(GList *l=self->down_list;l;l=l->next) {
        g_autofree char *item=g_file_get_uri(l->data);g_variant_builder_add(&down,"s",item);
    }
    qi_put(&b,"down",g_variant_builder_end(&down));
    return g_variant_ref_sink(g_variant_builder_end(&b));
}

typedef struct {NautilusWindowSlot *slot;GVariant *state;int stage;gint64 started;} QiRestoreSlot;
static void qi_restore_slot_free(gpointer data) {
    QiRestoreSlot *r=data;g_object_set_data(G_OBJECT(r->slot),"qi-locale-restoring",NULL);
    g_variant_unref(r->state);g_object_unref(r->slot);g_free(r);
}
static gboolean qi_restore_slot_tick(gpointer data) {
    QiRestoreSlot *r=data;NautilusWindowSlot *self=r->slot;
    if(g_get_monotonic_time()-r->started>60*G_USEC_PER_SEC) {
        g_warning("Finder locale: timed out restoring a tab; retained checkpoint is available via locale-inspect");
        return G_SOURCE_REMOVE;
    }
    if(!gtk_widget_get_root(GTK_WIDGET(self)))return G_SOURCE_REMOVE;
    if(!gtk_widget_get_mapped(GTK_WIDGET(self))) {
        g_object_set_data_full(G_OBJECT(self),"qi-locale-pending",g_variant_ref(r->state),(GDestroyNotify)g_variant_unref);
        return G_SOURCE_REMOVE;
    }
    if(self->loading || self->allow_stop || self->pending_location || !self->content_view)return G_SOURCE_CONTINUE;
    g_autoptr(GVariant) view=g_variant_lookup_value(r->state,"view",G_VARIANT_TYPE_VARDICT);
    g_autoptr(GVariant) query=g_variant_lookup_value(view,"query",G_VARIANT_TYPE_VARDICT);
    if(r->stage==0) {
        r->stage=1;
        if(query) {
            g_autoptr(NautilusQuery) restored=qi_locale_query_restore(query);
            nautilus_window_slot_search(self,restored);return G_SOURCE_CONTINUE;
        }
    }
    if(r->stage==1) {
        r->stage=2;nautilus_window_slot_set_view_id(self,qi_int(view,"id"));
        return G_SOURCE_CONTINUE;
    }
    if(r->stage==2) {
        /* Restore histories after the initial navigation/search has committed;
         * otherwise native location loading would rewrite them. */
        g_list_free_full(self->back_list,g_object_unref);self->back_list=qi_bookmarks_restore(r->state,"back");
        g_list_free_full(self->forward_list,g_object_unref);self->forward_list=qi_bookmarks_restore(r->state,"forward");
        g_list_free_full(self->down_list,g_object_unref);self->down_list=NULL;
        g_autoptr(GVariant) down=g_variant_lookup_value(r->state,"down",G_VARIANT_TYPE_STRING_ARRAY);
        if(down)for(gsize i=0;i<g_variant_n_children(down);i++) {
            const char *uri;g_variant_get_child(down,i,"&s",&uri);
            self->down_list=g_list_append(self->down_list,g_file_new_for_uri(uri));
        }
        update_back_forward_actions(self);
        qi_locale_view_restore(self->content_view,view,TRUE);r->stage=3;
        return G_SOURCE_CONTINUE;
    }
    /* Give virtualized GTK list/grid layouts two frames to size their scroll
     * adjustments after selection reveal. Offscreen tabs get their scroll
     * position again on map, when GTK finally allocates their model. */
    if(r->stage++<5)return G_SOURCE_CONTINUE;
    qi_locale_view_restore(self->content_view,view,FALSE);
    if(!gtk_widget_get_mapped(GTK_WIDGET(self)))
        g_object_set_data_full(G_OBJECT(self),"qi-locale-scroll",g_variant_ref(view),(GDestroyNotify)g_variant_unref);
    return G_SOURCE_REMOVE;
}
static void qi_restore_slot_map(GtkWidget *widget,gpointer unused) {
    GVariant *pending=g_object_steal_data(G_OBJECT(widget),"qi-locale-pending");
    if(pending) {
        QiRestoreSlot *r=g_new0(QiRestoreSlot,1);r->slot=g_object_ref(NAUTILUS_WINDOW_SLOT(widget));r->state=pending;r->started=g_get_monotonic_time();
        g_object_set_data(G_OBJECT(widget),"qi-locale-restoring",GINT_TO_POINTER(1));
        g_timeout_add_full(G_PRIORITY_DEFAULT,50,qi_restore_slot_tick,r,qi_restore_slot_free);
        return;
    }
    GVariant *view=g_object_get_data(G_OBJECT(widget),"qi-locale-scroll");
    if(view) {
        /* Keep it until a frame with an allocation; consumed by the tick. */
        QiRestoreSlot *r=g_new0(QiRestoreSlot,1);r->slot=g_object_ref(NAUTILUS_WINDOW_SLOT(widget));r->stage=5;r->started=g_get_monotonic_time();
        GVariantBuilder b;g_variant_builder_init(&b,G_VARIANT_TYPE_VARDICT);qi_put(&b,"view",view);
        r->state=g_variant_ref_sink(g_variant_builder_end(&b));
        g_object_set_data(G_OBJECT(widget),"qi-locale-scroll",NULL);
        g_timeout_add_full(G_PRIORITY_DEFAULT,50,qi_restore_slot_tick,r,qi_restore_slot_free);
    }
}
void qi_locale_slot_restore(NautilusWindowSlot *self,GVariant *state) {
    g_autoptr(GVariant) view=g_variant_lookup_value(state,"view",G_VARIANT_TYPE_VARDICT);
    const char *base=qi_string(view,"search-base");
    g_autoptr(GFile) file=g_file_new_for_uri(*base ? base:qi_string(state,"uri"));
    self->default_view_id=qi_int(view,"id");
    QiRestoreSlot *r=g_new0(QiRestoreSlot,1);r->slot=g_object_ref(self);r->state=g_variant_ref(state);r->started=g_get_monotonic_time();
    g_object_set_data(G_OBJECT(self),"qi-locale-restoring",GINT_TO_POINTER(1));
    g_signal_connect(self,"map",G_CALLBACK(qi_restore_slot_map),NULL);
    nautilus_window_slot_open_location_full(self,file,NULL);
    g_timeout_add_full(G_PRIORITY_DEFAULT,50,qi_restore_slot_tick,r,qi_restore_slot_free);
}
