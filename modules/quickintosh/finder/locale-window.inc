/* Compiled inside NautilusWindow: tab_view order is authoritative, slots is not. */
#include "locale-native.h"
GVariant *qi_locale_window_snapshot(NautilusWindow *self,const char **reason) {
    if(!gtk_widget_get_visible(GTK_WIDGET(self)) || g_object_get_data(G_OBJECT(self),"qi-minimizing")) {
        *reason="minimized-window";return NULL;
    }
    if(adw_tab_view_get_is_transferring_page(self->tab_view)) {*reason="tab-drag";return NULL;}
    if(g_list_model_get_n_items(adw_application_window_get_dialogs(ADW_APPLICATION_WINDOW(self)))) {
        *reason="dialog";return NULL;
    }
    GtkWidget *focus=gtk_window_get_focus(GTK_WINDOW(self));
    for(GtkWidget *w=focus;w;w=gtk_widget_get_parent(w)) {
        if(GTK_IS_EDITABLE(w) || GTK_IS_TEXT_VIEW(w)) {*reason="text-editing";return NULL;}
    }
    const char *busy=qi_locale_widget_busy(GTK_WIDGET(self));
    if(busy) {*reason=busy;return NULL;}
    GVariantBuilder b,tabs;g_variant_builder_init(&b,G_VARIANT_TYPE_VARDICT);
    g_variant_builder_init(&tabs,G_VARIANT_TYPE("aa{sv}"));
    int active=0;
    for(int i=0;i<adw_tab_view_get_n_pages(self->tab_view);i++) {
        AdwTabPage *page=adw_tab_view_get_nth_page(self->tab_view,i);
        NautilusWindowSlot *slot=NAUTILUS_WINDOW_SLOT(adw_tab_page_get_child(page));
        g_autoptr(GVariant) tab=qi_locale_slot_snapshot(slot,reason);
        if(!tab) {g_variant_builder_clear(&b);g_variant_builder_clear(&tabs);return NULL;}
        if(adw_tab_view_get_selected_page(self->tab_view)==page)active=i;
        g_variant_builder_add_value(&tabs,tab);
    }
    qi_put(&b,"tabs",g_variant_builder_end(&tabs));qi_put(&b,"active-tab",g_variant_new_int32(active));
    /* Gtk popover activation can temporarily mark two toplevels active. The
     * application's single active-window owner is the checkpoint authority. */
    GtkApplication *application=gtk_window_get_application(GTK_WINDOW(self));
    qi_put(&b,"active-window",g_variant_new_boolean(application && gtk_window_is_active(GTK_WINDOW(self)) && gtk_application_get_active_window(application)==GTK_WINDOW(self)));
    int width,height;gtk_window_get_default_size(GTK_WINDOW(self),&width,&height);
    if(!gtk_window_is_maximized(GTK_WINDOW(self)) && !gtk_window_is_fullscreen(GTK_WINDOW(self))) {
        width=gtk_widget_get_width(GTK_WIDGET(self));height=gtk_widget_get_height(GTK_WIDGET(self));
    }
    qi_put(&b,"width",g_variant_new_int32(width));qi_put(&b,"height",g_variant_new_int32(height));
    qi_put(&b,"maximized",g_variant_new_boolean(gtk_window_is_maximized(GTK_WINDOW(self))));
    qi_put(&b,"fullscreen",g_variant_new_boolean(gtk_window_is_fullscreen(GTK_WINDOW(self))));
    qi_put(&b,"sidebar",g_variant_new_boolean(adw_overlay_split_view_get_show_sidebar(ADW_OVERLAY_SPLIT_VIEW(self->split_view))));
    return g_variant_ref_sink(g_variant_builder_end(&b));
}
NautilusWindow *qi_locale_window_restore(NautilusApplication *app,GVariant *state) {
    NautilusWindow *self=nautilus_application_create_window(app,NULL);
    gtk_window_set_default_size(GTK_WINDOW(self),MAX(200,qi_int(state,"width")),MAX(200,qi_int(state,"height")));
    if(qi_bool(state,"maximized"))gtk_window_maximize(GTK_WINDOW(self));
    else gtk_window_unmaximize(GTK_WINDOW(self));
    if(qi_bool(state,"fullscreen"))gtk_window_fullscreen(GTK_WINDOW(self));
    adw_overlay_split_view_set_show_sidebar(ADW_OVERLAY_SPLIT_VIEW(self->split_view),qi_bool(state,"sidebar"));
    g_autoptr(GVariant) tabs=g_variant_lookup_value(state,"tabs",G_VARIANT_TYPE("aa{sv}"));
    if(tabs)for(gsize i=0;i<g_variant_n_children(tabs);i++) {
        NautilusWindowSlot *slot=nautilus_window_create_and_init_slot(self);
        AdwTabPage *page=adw_tab_view_get_page(self->tab_view,GTK_WIDGET(slot));
        adw_tab_view_reorder_page(self->tab_view,page,(int)i);
        g_autoptr(GVariant) tab=g_variant_get_child_value(tabs,i);qi_locale_slot_restore(slot,tab);
    }
    if(adw_tab_view_get_n_pages(self->tab_view)) {
        int index=CLAMP(qi_int(state,"active-tab"),0,adw_tab_view_get_n_pages(self->tab_view)-1);
        AdwTabPage *page=adw_tab_view_get_nth_page(self->tab_view,index);
        set_active_slot(self,NAUTILUS_WINDOW_SLOT(adw_tab_page_get_child(page)));
    }
    return self;
}
