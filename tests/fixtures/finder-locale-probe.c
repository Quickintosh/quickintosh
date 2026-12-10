/* Test-only native control bridge. Loaded solely on a private compositor/bus;
 * all navigation, selections, rename and dialogs use real GTK/Nautilus state. */
#include <gtk/gtk.h>
#include <adwaita.h>
#include <string.h>
static GSimpleAction *report;
static GtkWidget *find_type(GtkWidget *w,const char *type) {
    if(!strcmp(G_OBJECT_TYPE_NAME(w),type))return w;
    for(GtkWidget *child=gtk_widget_get_first_child(w);child;child=gtk_widget_get_next_sibling(child)) {
        GtkWidget *found=find_type(child,type);if(found)return found;
    }
    return NULL;
}
static GtkWindow *window_by_id(int id) {
    GListModel *windows=gtk_window_get_toplevels();
    for(guint i=0;i<g_list_model_get_n_items(windows);i++) {
        GtkWindow *window=g_list_model_get_item(windows,i);g_object_unref(window);
        if(!strcmp(G_OBJECT_TYPE_NAME(window),"NautilusWindow") &&
           (!id || gtk_application_window_get_id(GTK_APPLICATION_WINDOW(window))==(guint)id))return window;
    }
    return NULL;
}
static void labels(GtkWidget *w,GVariantBuilder *b) {
    if(GTK_IS_LABEL(w) && gtk_widget_get_visible(w))g_variant_builder_add(b,"s",gtk_label_get_text(GTK_LABEL(w)));
    for(GtkWidget *child=gtk_widget_get_first_child(w);child;child=gtk_widget_get_next_sibling(child))labels(child,b);
}
static void describe(void) {
    GVariantBuilder b,windows;g_variant_builder_init(&b,G_VARIANT_TYPE_VARDICT);
    g_variant_builder_init(&windows,G_VARIANT_TYPE("aa{sv}"));
    GListModel *model=gtk_window_get_toplevels();
    for(guint i=0;i<g_list_model_get_n_items(model);i++) {
        g_autoptr(GtkWindow) window=g_list_model_get_item(model,i);
        GVariantBuilder w,text;g_variant_builder_init(&w,G_VARIANT_TYPE_VARDICT);
        g_variant_builder_add(&w,"{sv}","type",g_variant_new_string(G_OBJECT_TYPE_NAME(window)));
        const char *title=gtk_window_get_title(window);
        g_variant_builder_add(&w,"{sv}","title",g_variant_new_string(title ? title:""));
        g_variant_builder_add(&w,"{sv}","visible",g_variant_new_boolean(gtk_widget_get_visible(GTK_WIDGET(window))));
        if(GTK_IS_APPLICATION_WINDOW(window))g_variant_builder_add(&w,"{sv}","id",g_variant_new_int32(gtk_application_window_get_id(GTK_APPLICATION_WINDOW(window))));
        if(!strcmp(G_OBJECT_TYPE_NAME(window),"NautilusWindow")) {
            GObject *slot=NULL;g_object_get(window,"active-slot",&slot,NULL);
            if(slot) {
                GFile *file=NULL;g_object_get(slot,"location",&file,NULL);
                g_autofree char *uri=file ? g_file_get_uri(file):g_strdup("");
                g_variant_builder_add(&w,"{sv}","uri",g_variant_new_string(uri));
                g_clear_object(&file);g_object_unref(slot);
            }
            AdwTabView *tabs=ADW_TAB_VIEW(find_type(GTK_WIDGET(window),"AdwTabView"));
            if(tabs)g_variant_builder_add(&w,"{sv}","tabs",g_variant_new_int32(adw_tab_view_get_n_pages(tabs)));
            if(tabs) {
                GVariantBuilder details;g_variant_builder_init(&details,G_VARIANT_TYPE("aa{sv}"));
                for(int j=0;j<adw_tab_view_get_n_pages(tabs);j++) {
                    GtkWidget *child=adw_tab_page_get_child(adw_tab_view_get_nth_page(tabs,j));
                    gboolean loading=FALSE,stop=FALSE;g_object_get(child,"loading",&loading,"allow-stop",&stop,NULL);
                    GVariantBuilder detail;g_variant_builder_init(&detail,G_VARIANT_TYPE_VARDICT);
                    g_variant_builder_add(&detail,"{sv}","loading",g_variant_new_boolean(loading));
                    g_variant_builder_add(&detail,"{sv}","stop",g_variant_new_boolean(stop));
                    g_variant_builder_add(&detail,"{sv}","mapped",g_variant_new_boolean(gtk_widget_get_mapped(child)));
                    g_variant_builder_add(&detail,"{sv}","rooted",g_variant_new_boolean(gtk_widget_get_root(child)!=NULL));
                    g_variant_builder_add(&detail,"{sv}","restoring",g_variant_new_boolean(g_object_get_data(G_OBJECT(child),"qi-locale-restoring")!=NULL));
                    g_variant_builder_add(&detail,"{sv}","parked",g_variant_new_boolean(g_object_get_data(G_OBJECT(child),"qi-locale-pending")!=NULL));
                    g_variant_builder_add_value(&details,g_variant_builder_end(&detail));
                }
                g_variant_builder_add(&w,"{sv}","tab-details",g_variant_builder_end(&details));
            }

        }
        g_variant_builder_init(&text,G_VARIANT_TYPE_STRING_ARRAY);labels(GTK_WIDGET(window),&text);
        g_variant_builder_add(&w,"{sv}","labels",g_variant_builder_end(&text));
        g_variant_builder_add_value(&windows,g_variant_builder_end(&w));
    }
    g_variant_builder_add(&b,"{sv}","windows",g_variant_builder_end(&windows));
    g_simple_action_set_state(report,g_variant_builder_end(&b));
}
static void command(GSimpleAction *action,GVariant *parameter,gpointer unused) {
    (void)action;(void)unused;const char *op,*value;int id;
    g_variant_get(parameter,"(&si&s)",&op,&id,&value);
    GtkWindow *window=window_by_id(id);if(!window) {describe();return;}
    g_autoptr(GObject) slot=NULL;g_object_get(window,"active-slot",&slot,NULL);
    GtkWidget *view=slot ? find_type(GTK_WIDGET(slot),"NautilusFilesView"):NULL;
    if(!strcmp(op,"navigate") && slot) {
        gtk_widget_activate_action(GTK_WIDGET(window),"slot.open-location","s",value);
    }else if(!strcmp(op,"new-tab"))gtk_widget_activate_action(GTK_WIDGET(window),"win.new-tab",NULL);
    else if(!strcmp(op,"select-tab")) {
        AdwTabView *tabs=ADW_TAB_VIEW(find_type(GTK_WIDGET(window),"AdwTabView"));
        if(tabs)adw_tab_view_set_selected_page(tabs,adw_tab_view_get_nth_page(tabs,atoi(value)));
    }else if(!strcmp(op,"present"))gtk_window_present(window);
    else if(!strcmp(op,"focus") && view)gtk_widget_grab_focus(view);
    else if(!strcmp(op,"action") && view)gtk_widget_activate_action(view,value,NULL);
    else if(!strcmp(op,"mode"))gtk_widget_activate_action(GTK_WIDGET(window),"slot.files-view-mode","u",(guint)atoi(value));
    else if(!strcmp(op,"select") && view) {
        GtkWidget *list=find_type(view,"GtkGridView");if(!list)list=find_type(view,"GtkColumnView");
        if(list) {
            GObject *model=NULL;g_object_get(list,"model",&model,NULL);
            if(model) {gtk_selection_model_select_item(GTK_SELECTION_MODEL(model),atoi(value),TRUE);g_object_unref(model);}
        }
    }else if(!strcmp(op,"scroll") && view) {
        GtkScrolledWindow *scroll=GTK_SCROLLED_WINDOW(find_type(view,"GtkScrolledWindow"));
        if(scroll)gtk_adjustment_set_value(gtk_scrolled_window_get_vadjustment(scroll),g_ascii_strtod(value,NULL));
    }else if(!strcmp(op,"popover-close")) {
        GtkWidget *popover=find_type(view ? view:GTK_WIDGET(window),"NautilusRenameFilePopover");
        if(popover)gtk_popover_popdown(GTK_POPOVER(popover));
        if(view)gtk_widget_grab_focus(view);
    }else if(!strcmp(op,"dialog")) {
        AdwDialog *dialog=adw_alert_dialog_new("Locale guard test","Do not restart while this native dialog is open");
        adw_alert_dialog_add_response(ADW_ALERT_DIALOG(dialog),"cancel","Cancel");
        adw_dialog_present(dialog,GTK_WIDGET(window));
    }else if(!strcmp(op,"dialog-close")) {
        AdwDialog *dialog=adw_application_window_get_visible_dialog(ADW_APPLICATION_WINDOW(window));
        if(dialog)adw_dialog_force_close(dialog);
        if(view)gtk_widget_grab_focus(view);
    }else if(!strcmp(op,"cancel-conflict")) {
        GListModel *windows=gtk_window_get_toplevels();
        for(guint i=0;i<g_list_model_get_n_items(windows);i++) {
            g_autoptr(GtkWindow) other=g_list_model_get_item(windows,i);
            if(!strcmp(G_OBJECT_TYPE_NAME(other),"NautilusFileConflictDialog"))gtk_window_close(other);
        }
        if(view)gtk_widget_grab_focus(view);
    }
    describe();
}
static gboolean install(gpointer unused) {
    (void)unused;
    GApplication *app=g_application_get_default();
    if(!app || !g_application_get_is_registered(app))return G_SOURCE_CONTINUE;
    if(g_application_get_is_remote(app))return G_SOURCE_REMOVE;
    report=g_simple_action_new_stateful("test-locale-state",NULL,g_variant_new_array(G_VARIANT_TYPE("{sv}"),NULL,0));
    g_action_map_add_action(G_ACTION_MAP(app),G_ACTION(report));
    GSimpleAction *control=g_simple_action_new("test-locale-command",G_VARIANT_TYPE("(sis)"));
    g_signal_connect(control,"activate",G_CALLBACK(command),NULL);g_action_map_add_action(G_ACTION_MAP(app),G_ACTION(control));g_object_unref(control);
    return G_SOURCE_REMOVE;
}
__attribute__((constructor)) static void initialize(void) {
    if(g_strcmp0(g_getenv("QUICKINTOSH_TEST_LOCALE"),"private")==0)g_timeout_add(100,install,NULL);
}
