/* Refresh the user's Finder material/palette after atomic profile updates. */
#include <gtk/gtk.h>
#include <gio/gio.h>
#include <gdk/wayland/gdkwayland.h>
#include <unistd.h>
#include <string.h>
static GtkCssProvider *provider;
static GFileMonitor *monitor;
static char *stylesheet;
static guint pending;
static gboolean reload_css(gpointer unused) {
    (void)unused; pending=0;
    if(g_file_test(stylesheet,G_FILE_TEST_IS_REGULAR))
        gtk_css_provider_load_from_path(provider,stylesheet);
    return G_SOURCE_REMOVE;
}
static void changed(GFileMonitor *m,GFile *file,GFile *other,GFileMonitorEvent event,gpointer unused) {
    (void)m;(void)other;(void)event;(void)unused;
    char *name=g_file_get_basename(file);
    if(g_strcmp0(name,"quickintosh-live.css")==0 && !pending)
        pending=g_timeout_add(80,reload_css,NULL);
    g_free(name);
}
/* Only native portal choosers receive the floating-dialog application id. */
static void chooser_realized(GtkWidget *widget,gpointer unused) {
    (void)unused;
    GdkSurface *surface=gtk_native_get_surface(GTK_NATIVE(widget));
    if(surface && GDK_IS_WAYLAND_TOPLEVEL(surface))
        gdk_wayland_toplevel_set_application_id(GDK_TOPLEVEL(surface),"org.quickintosh.Finder.FileChooser");
}
/* File-view semantics only: never intercept a chooser or editable control. */
static gboolean file_key(GtkEventControllerKey *controller,guint key,guint code,GdkModifierType state,gpointer unused) {
    (void)code;(void)unused;
    GtkWidget *window=gtk_event_controller_get_widget(GTK_EVENT_CONTROLLER(controller));
    GtkWidget *focus=gtk_window_get_focus(GTK_WINDOW(window));
    if(!focus || state&(GDK_CONTROL_MASK|GDK_ALT_MASK|GDK_SUPER_MASK|GDK_SHIFT_MASK))return FALSE;
    if(key!=GDK_KEY_Return && key!=GDK_KEY_KP_Enter && key!=GDK_KEY_Delete && key!=GDK_KEY_KP_Delete)return FALSE;
    for(GtkWidget *w=focus;w && w!=window;w=gtk_widget_get_parent(w)){
        if(GTK_IS_EDITABLE(w) || GTK_IS_TEXT_VIEW(w))return FALSE;
    }
    for(GtkWidget *w=focus;w && w!=window;w=gtk_widget_get_parent(w)){
        if(g_str_has_prefix(G_OBJECT_TYPE_NAME(w),"Nautilus") && strstr(G_OBJECT_TYPE_NAME(w),"View"))
            return gtk_widget_activate_action(w,
                key==GDK_KEY_Delete || key==GDK_KEY_KP_Delete ? "view.move-to-trash" : "view.rename",NULL);
    }
    return FALSE;
}
/* Hyprland uses the dock's hidden workspaces instead of xdg minimize. */
typedef struct { GtkWindow *window; gint64 started; double opacity; } FinderMinimize;
static void finder_minimize_done(GPid pid,gint status,gpointer data){
    FinderMinimize *fade=data;GError *error=NULL;
    if(!g_spawn_check_wait_status(status,&error)){
        g_warning("Finder minimize helper failed: %s",error->message);g_clear_error(&error);
    }
    gtk_widget_set_opacity(GTK_WIDGET(fade->window),fade->opacity);
    g_object_set_data(G_OBJECT(fade->window),"qi-minimizing",NULL);
    g_spawn_close_pid(pid);g_object_unref(fade->window);g_free(fade);
}
static gboolean finder_minimize_tick(gpointer data) {
    FinderMinimize *fade=data;
    GtkWidget *window=GTK_WIDGET(fade->window);
    double progress=MIN(1.,(g_get_monotonic_time()-fade->started)/160000.);
    if(gtk_widget_get_visible(window) && progress<1.){
        gtk_widget_set_opacity(window,fade->opacity*(1.-progress*progress));
        return G_SOURCE_CONTINUE;
    }
    const char *helper=g_getenv("QUICKINTOSH_FINDER_CONTROL");
    char *pid=g_strdup_printf("%ld",(long)getpid());
    const char *title=gtk_window_get_title(fade->window);
    char *args[]={(char*)helper,"minimize",pid,(char*)(title?title:""),NULL};
    GError *error=NULL;GPid child=0;
    /* Keep GTK responsive while the compositor processes the workspace move. */
    if(gtk_widget_get_visible(window) && helper &&
       g_spawn_async(NULL,args,NULL,G_SPAWN_DO_NOT_REAP_CHILD,NULL,NULL,&child,&error)){
        FinderMinimize *pending=g_memdup2(fade,sizeof(*fade));
        pending->window=g_object_ref(fade->window);
        g_child_watch_add(child,finder_minimize_done,pending);
    }else{
        if(error){g_warning("Finder minimize helper failed: %s",error->message);g_clear_error(&error);}
        gtk_widget_set_opacity(window,fade->opacity);
        g_object_set_data(G_OBJECT(window),"qi-minimizing",NULL);
    }
    g_free(pid);
    return G_SOURCE_REMOVE;
}
static void finder_minimize_free(gpointer data){FinderMinimize *fade=data;g_object_unref(fade->window);g_free(fade);}
static void finder_minimize(GtkButton *button,gpointer unused) {
    (void)unused;
    GtkRoot *root=gtk_widget_get_root(GTK_WIDGET(button));
    if(!g_getenv("QUICKINTOSH_FINDER_CONTROL") || !GTK_IS_WINDOW(root) ||
       g_object_get_data(G_OBJECT(root),"qi-minimizing"))return;
    FinderMinimize *fade=g_new0(FinderMinimize,1);
    fade->window=g_object_ref(GTK_WINDOW(root));fade->started=g_get_monotonic_time();
    fade->opacity=gtk_widget_get_opacity(GTK_WIDGET(root));
    gboolean animations=TRUE;g_object_get(gtk_widget_get_settings(GTK_WIDGET(root)),"gtk-enable-animations",&animations,NULL);
    if(!animations)fade->started-=160000;
    g_object_set_data(G_OBJECT(root),"qi-minimizing",GINT_TO_POINTER(1));
    g_timeout_add_full(G_PRIORITY_DEFAULT,16,finder_minimize_tick,fade,finder_minimize_free);
}
static void minimize_action_changed(GObject *object,GParamSpec *spec,gpointer unused) {
    (void)spec;(void)unused;
    if(gtk_actionable_get_action_name(GTK_ACTIONABLE(object)))
        gtk_actionable_set_action_name(GTK_ACTIONABLE(object),NULL);
}
static void minimize_sensitive(GObject *object,GParamSpec *spec,gpointer unused) {
    (void)spec;(void)unused;
    if(!gtk_widget_get_sensitive(GTK_WIDGET(object)))gtk_widget_set_sensitive(GTK_WIDGET(object),TRUE);
}
static gboolean watch_controls(gpointer data);
static void controls_changed(GListModel *model,guint pos,guint removed,guint added,gpointer widget) {
    (void)model;(void)pos;(void)removed;(void)added;watch_controls(widget);
}
static void controls_mapped(GtkWidget *widget,gpointer unused) {(void)unused;watch_controls(widget);}
static gboolean watch_controls(gpointer data) {
    GtkWidget *widget=GTK_WIDGET(data);
    if(GTK_IS_LABEL(widget)){
        for(GtkWidget *parent=gtk_widget_get_parent(widget);parent;parent=gtk_widget_get_parent(parent)){
            if(gtk_widget_has_css_class(parent,"nautilus-pathbar")){
                gtk_widget_set_overflow(widget,GTK_OVERFLOW_VISIBLE);break;
            }
        }
    }
    if(GTK_IS_WINDOW_CONTROLS(widget) && !g_object_get_data(G_OBJECT(widget),"qi-controls-model")){
        GListModel *children=gtk_widget_observe_children(widget);
        g_object_set_data_full(G_OBJECT(widget),"qi-controls-model",children,g_object_unref);
        g_signal_connect_object(children,"items-changed",G_CALLBACK(controls_changed),widget,0);
    }
    if(GTK_IS_BUTTON(widget) && gtk_widget_has_css_class(widget,"minimize") &&
       g_getenv("QUICKINTOSH_FINDER_CONTROL") && !g_object_get_data(G_OBJECT(widget),"qi-minimize")){
        /* The disabled window.minimize action otherwise keeps controlling
         * activation independently of GtkWidget:sensitive. */
        g_signal_connect(widget,"notify::action-name",G_CALLBACK(minimize_action_changed),NULL);
        gtk_actionable_set_action_name(GTK_ACTIONABLE(widget),NULL);
        guint clicked=g_signal_lookup("clicked",GTK_TYPE_BUTTON);
        g_signal_handlers_block_matched(widget,G_SIGNAL_MATCH_ID,clicked,0,NULL,NULL,NULL);
        g_signal_connect(widget,"clicked",G_CALLBACK(finder_minimize),NULL);
        g_object_set_data(G_OBJECT(widget),"qi-minimize",GINT_TO_POINTER(1));
        gtk_widget_set_sensitive(widget,TRUE);
        g_signal_connect(widget,"notify::sensitive",G_CALLBACK(minimize_sensitive),NULL);
    }
    for(GtkWidget *child=gtk_widget_get_first_child(widget);child;child=gtk_widget_get_next_sibling(child))watch_controls(child);
    return G_SOURCE_REMOVE;
}
static gboolean controls_ready(gpointer data){watch_controls(data);g_object_unref(data);return G_SOURCE_REMOVE;}
static void windows_changed(GListModel *windows,guint position,guint removed,guint added,gpointer unused) {
    (void)removed;(void)unused;
    for(guint i=position;i<position+added;i++){
        GtkWindow *window=g_list_model_get_item(windows,i);
        if(g_strcmp0(G_OBJECT_TYPE_NAME(window),"NautilusFileChooser")==0 && !g_object_get_data(G_OBJECT(window),"qi-chooser")){
            g_object_set_data(G_OBJECT(window),"qi-chooser",GINT_TO_POINTER(1));
            g_signal_connect(window,"realize",G_CALLBACK(chooser_realized),NULL);
            /* GTK may restore its app id during map; set the chooser id in
             * that same mapping turn, before the compositor presents it. */
            g_signal_connect(window,"map",G_CALLBACK(chooser_realized),NULL);
            if(gtk_widget_get_realized(GTK_WIDGET(window)))chooser_realized(GTK_WIDGET(window),NULL);
        }
        if(g_strcmp0(G_OBJECT_TYPE_NAME(window),"NautilusWindow")==0 && !g_object_get_data(G_OBJECT(window),"qi-return-rename")){
            g_signal_connect(window,"map",G_CALLBACK(controls_mapped),NULL);
            g_idle_add(controls_ready,g_object_ref(window));
            GtkEventController *keys=gtk_event_controller_key_new();
            gtk_event_controller_set_propagation_phase(keys,GTK_PHASE_CAPTURE);
            g_signal_connect(keys,"key-pressed",G_CALLBACK(file_key),NULL);
            gtk_widget_add_controller(GTK_WIDGET(window),keys);
            g_object_set_data(G_OBJECT(window),"qi-return-rename",GINT_TO_POINTER(1));
        }
        g_object_unref(window);
    }
}
static gboolean install(gpointer unused) {
    (void)unused;
    GdkDisplay *display=gdk_display_get_default();
    if(!display)return G_SOURCE_CONTINUE;
    provider=gtk_css_provider_new();
    stylesheet=g_build_filename(g_get_user_config_dir(),"gtk-4.0","quickintosh-live.css",NULL);
    gtk_style_context_add_provider_for_display(display,GTK_STYLE_PROVIDER(provider),GTK_STYLE_PROVIDER_PRIORITY_USER+1);
    reload_css(NULL);
    char *directory=g_path_get_dirname(stylesheet);
    GFile *folder=g_file_new_for_path(directory);
    monitor=g_file_monitor_directory(folder,G_FILE_MONITOR_NONE,NULL,NULL);
    if(monitor)g_signal_connect(monitor,"changed",G_CALLBACK(changed),NULL);
    g_object_unref(folder);g_free(directory);
    return G_SOURCE_REMOVE;
}
__attribute__((constructor)) static void initialize(void) {
    char exe[4096]; ssize_t length=readlink("/proc/self/exe",exe,sizeof(exe)-1);
    if(length<0)return;
    exe[length]='\0';
    if(!strstr(exe,"/.nautilus-wrapped") && !g_getenv("QUICKINTOSH_THEME_LIVE_TEST"))return;
    /* The first portal request can create/map its chooser before the CSS
     * display timer runs. Observe the model now; this does not create a GTK
     * window or initialize a display. The application id must precede map. */
    GListModel *windows=gtk_window_get_toplevels();
    g_signal_connect(windows,"items-changed",G_CALLBACK(windows_changed),NULL);
    windows_changed(windows,0,0,g_list_model_get_n_items(windows),NULL);
    /* Do not propagate this GTK4-only provider into applications Finder opens. */
    const char *preload=g_getenv("LD_PRELOAD");
    if(preload){
        char **parts=g_strsplit(preload,":",-1);GString *kept=g_string_new(NULL);
        for(guint i=0;parts[i];i++)if(!strstr(parts[i],"quickintosh-finder-theme-live")){
            if(kept->len)g_string_append_c(kept,':');
            g_string_append(kept,parts[i]);
        }
        if(kept->len)g_setenv("LD_PRELOAD",kept->str,TRUE);else g_unsetenv("LD_PRELOAD");
        g_string_free(kept,TRUE);g_strfreev(parts);
    }
    g_timeout_add(50,install,NULL);
}
