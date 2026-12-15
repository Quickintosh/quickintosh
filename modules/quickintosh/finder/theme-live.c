#include <sys/wait.h>
/* Refresh the user's Finder material/palette after atomic profile updates. */
#include <gtk/gtk.h>
#include <gio/gio.h>
#include <gdk/wayland/gdkwayland.h>
#include <unistd.h>
#include <string.h>
#include <dlfcn.h>
#include "locale-context.h"
void qi_focus_attach(GtkWindow *window);

/* Native document, script and executable launches all obtain this context.
 * Keep the shell language override local to Finder, including GTK URI launches. */
GdkAppLaunchContext *gdk_display_get_app_launch_context(GdkDisplay *display) {
    typedef GdkAppLaunchContext *(*GetContext)(GdkDisplay *);
    GetContext original = (GetContext)dlsym(RTLD_NEXT,"gdk_display_get_app_launch_context");
    if(!original)return NULL;
    GdkAppLaunchContext *context=original(display);
    finder_locale_launch_context(G_APP_LAUNCH_CONTEXT(context));
    return context;
}

static gboolean window_buttons_enabled=TRUE;
static GFileMonitor *buttons_monitor;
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
/* Unmap without destroying GTK state: Hyprland/Hyprimate owns the exact close
 * animation and its glass snapshot. No client-side opacity animation. */
static GHashTable *hidden_windows;
static guint hidden_serial;
typedef struct {GtkWindow *window;char *token;} FinderMinimize;
static void forget_hidden(const char *token){
    const char *helper=g_getenv("QUICKINTOSH_FINDER_CONTROL");
    if(!helper)return;
    char *args[]={(char*)helper,"forget",(char*)token,NULL};
    g_spawn_async(NULL,args,NULL,G_SPAWN_DEFAULT,NULL,NULL,NULL,NULL);
}
static void hidden_action(GSimpleAction *action,GVariant *parameter,gpointer unused){
    (void)action;(void)unused;const char *operation,*token;
    g_variant_get(parameter,"(&s&s)",&operation,&token);
    GtkWindow *window=hidden_windows ? g_hash_table_lookup(hidden_windows,token):NULL;
    if(!window)return;
    g_object_ref(window);
    GtkApplication *app=gtk_window_get_application(window);
    if(g_strcmp0(operation,"restore")==0)gtk_window_present(window);
    else if(g_strcmp0(operation,"close")==0)gtk_window_destroy(window);
    else {g_object_unref(window);return;}
    forget_hidden(token);g_hash_table_remove(hidden_windows,token);
    if(app)g_application_release(G_APPLICATION(app));
    g_object_unref(window);
}
static void finder_minimize_done(GPid pid,gint status,gpointer data){
    FinderMinimize *pending=data;GError *error=NULL;
    if(WIFEXITED(status) && WEXITSTATUS(status)==10){
        /* The compositor keeps the mapped surface alive on its hidden workspace. */
        forget_hidden(pending->token);
    }else if(g_spawn_check_wait_status(status,&error) && gtk_widget_get_visible(GTK_WIDGET(pending->window))){
        GtkApplication *app=gtk_window_get_application(pending->window);
        if(app)g_application_hold(G_APPLICATION(app));
        g_hash_table_insert(hidden_windows,g_strdup(pending->token),g_object_ref(pending->window));
        gtk_widget_set_visible(GTK_WIDGET(pending->window),FALSE);
    }else{
        if(error){g_warning("Finder minimize: %s",error->message);g_clear_error(&error);}
        forget_hidden(pending->token);
    }
    g_object_set_data(G_OBJECT(pending->window),"qi-minimizing",NULL);
    g_spawn_close_pid(pid);g_object_unref(pending->window);g_free(pending->token);g_free(pending);
}
static void finder_minimize(GtkButton *button,gpointer unused){
    (void)unused;GtkRoot *root=gtk_widget_get_root(GTK_WIDGET(button));
    const char *helper=g_getenv("QUICKINTOSH_FINDER_CONTROL");
    if(!helper || !GTK_IS_WINDOW(root) || g_object_get_data(G_OBJECT(root),"qi-minimizing"))return;
    GtkApplication *app=gtk_window_get_application(GTK_WINDOW(root));
    if(!hidden_windows)hidden_windows=g_hash_table_new_full(g_str_hash,g_str_equal,g_free,g_object_unref);
    if(app && !g_action_map_lookup_action(G_ACTION_MAP(app),"quickintosh-window")){
        GSimpleAction *action=g_simple_action_new("quickintosh-window",G_VARIANT_TYPE("(ss)"));
        g_signal_connect(action,"activate",G_CALLBACK(hidden_action),NULL);
        g_action_map_add_action(G_ACTION_MAP(app),G_ACTION(action));g_object_unref(action);
    }
    FinderMinimize *pending=g_new0(FinderMinimize,1);
    pending->window=g_object_ref(GTK_WINDOW(root));
    pending->token=g_strdup_printf("%ld-%u",(long)getpid(),++hidden_serial);
    char *pid=g_strdup_printf("%ld",(long)getpid());
    const char *title=gtk_window_get_title(GTK_WINDOW(root));
    char *args[]={(char*)helper,"remember",pid,(char*)(title?title:""),pending->token,NULL};
    GPid child;GError *error=NULL;
    if(g_spawn_async(NULL,args,NULL,G_SPAWN_DO_NOT_REAP_CHILD,NULL,NULL,&child,&error)){
        g_object_set_data(G_OBJECT(root),"qi-minimizing",GINT_TO_POINTER(1));
        g_child_watch_add(child,finder_minimize_done,pending);
    }else{
        g_warning("Finder minimize: %s",error->message);g_clear_error(&error);
        g_object_unref(pending->window);g_free(pending->token);g_free(pending);
    }
    g_free(pid);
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
/* A single completion row must not inherit the vertical scrollbar's minimum
 * height. Keep the native model, selection and keyboard controller unchanged. */
static void completion_policy(GtkTreeView *view) {
    GtkWidget *scroll=gtk_widget_get_ancestor(GTK_WIDGET(view),GTK_TYPE_SCROLLED_WINDOW);
    GtkTreeModel *model=gtk_tree_view_get_model(view);
    if(!scroll)return;
    int count=model ? gtk_tree_model_iter_n_children(model,NULL):0;
    gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(scroll),GTK_POLICY_NEVER,
        count<=1 ? GTK_POLICY_NEVER:GTK_POLICY_AUTOMATIC);
}
static void completion_inserted(GtkTreeModel *model,GtkTreePath *path,GtkTreeIter *iter,gpointer view) {
    (void)model;(void)path;(void)iter;completion_policy(GTK_TREE_VIEW(view));
}
static void completion_deleted(GtkTreeModel *model,GtkTreePath *path,gpointer view) {
    (void)model;(void)path;completion_policy(GTK_TREE_VIEW(view));
}
static void completion_model(GObject *object,GParamSpec *spec,gpointer unused) {
    (void)spec;(void)unused;GtkTreeView *view=GTK_TREE_VIEW(object);
    GtkTreeModel *model=gtk_tree_view_get_model(view);
    GtkTreeModel *previous=g_object_get_data(object,"qi-completion-model");
    if(model!=previous){
        if(previous)g_signal_handlers_disconnect_by_data(previous,view);
        g_object_set_data_full(object,"qi-completion-model",model ? g_object_ref(model):NULL,model ? g_object_unref:NULL);
        if(model){
            g_signal_connect_object(model,"row-inserted",G_CALLBACK(completion_inserted),view,0);
            g_signal_connect_object(model,"row-deleted",G_CALLBACK(completion_deleted),view,0);
        }
    }
    completion_policy(view);
}
static void watch_completion(GtkWidget *widget) {
    if(!GTK_IS_TREE_VIEW(widget))return;
    GtkWidget *popup=gtk_widget_get_ancestor(widget,GTK_TYPE_POPOVER);
    if(!popup || !gtk_widget_has_css_class(popup,"entry-completion"))return;
    if(!g_object_get_data(G_OBJECT(widget),"qi-completion-watch")){
        g_object_set_data(G_OBJECT(widget),"qi-completion-watch",GINT_TO_POINTER(1));
        g_signal_connect(widget,"notify::model",G_CALLBACK(completion_model),NULL);
    }
    completion_model(G_OBJECT(widget),NULL,NULL);
}
static void completion_mapped(GtkWidget *widget,gpointer unused) {
    (void)unused;watch_completion(widget);
    for(GtkWidget *child=gtk_widget_get_first_child(widget);child;child=gtk_widget_get_next_sibling(child))completion_mapped(child,NULL);
}
/* GTK's maximized hint is not the actual Hyprland layout mode for floating
 * windows. Delegate green toggles to the exact native client instead. */
static void finder_maximize(GtkButton *button,gpointer unused) {
    (void)unused;
    GtkRoot *root=gtk_widget_get_root(GTK_WIDGET(button));
    const char *helper=g_getenv("QUICKINTOSH_FINDER_CONTROL");
    if(!helper || !GTK_IS_WINDOW(root))return;
    char *pid=g_strdup_printf("%ld",(long)getpid());
    const char *title=gtk_window_get_title(GTK_WINDOW(root));
    char *args[]={(char*)helper,"maximize",pid,(char*)(title?title:""),NULL};
    GError *error=NULL;
    if(!g_spawn_async(NULL,args,NULL,G_SPAWN_DEFAULT,NULL,NULL,NULL,&error)){
        g_warning("Finder maximize: %s",error->message);g_clear_error(&error);
    }
    g_free(pid);
}
static gboolean watch_controls(gpointer data);
static void controls_changed(GListModel *model,guint pos,guint removed,guint added,gpointer widget) {
    (void)model;(void)pos;(void)removed;(void)added;watch_controls(widget);
}
static void controls_mapped(GtkWidget *widget,gpointer unused) {(void)unused;watch_controls(widget);}
static gboolean watch_controls(gpointer data) {
    GtkWidget *widget=GTK_WIDGET(data);
    watch_completion(widget);
    if(GTK_IS_WINDOW_CONTROLS(widget))gtk_widget_set_visible(widget,window_buttons_enabled);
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
    if(GTK_IS_BUTTON(widget) && gtk_widget_has_css_class(widget,"maximize") &&
       g_getenv("QUICKINTOSH_FINDER_CONTROL") && !g_object_get_data(G_OBJECT(widget),"qi-maximize")){
        g_signal_connect(widget,"notify::action-name",G_CALLBACK(minimize_action_changed),NULL);
        g_signal_connect(widget,"notify::sensitive",G_CALLBACK(minimize_sensitive),NULL);
        gtk_actionable_set_action_name(GTK_ACTIONABLE(widget),NULL);
        guint clicked=g_signal_lookup("clicked",GTK_TYPE_BUTTON);
        g_signal_handlers_block_matched(widget,G_SIGNAL_MATCH_ID,clicked,0,NULL,NULL,NULL);
        g_signal_connect(widget,"clicked",G_CALLBACK(finder_maximize),NULL);
        g_object_set_data(G_OBJECT(widget),"qi-maximize",GINT_TO_POINTER(1));
        gtk_widget_set_sensitive(widget,TRUE);
    }
    for(GtkWidget *child=gtk_widget_get_first_child(widget);child;child=gtk_widget_get_next_sibling(child))watch_controls(child);
    return G_SOURCE_REMOVE;
}
static void reload_window_buttons(void) {
    char *path=g_build_filename(g_get_user_config_dir(),"quickintosh","core","window-buttons",NULL),*value=NULL;
    window_buttons_enabled=!(g_file_get_contents(path,&value,NULL,NULL) && g_strcmp0(g_strstrip(value),"false")==0);
    g_free(value);g_free(path);
    GListModel *windows=gtk_window_get_toplevels();
    for(guint i=0;i<g_list_model_get_n_items(windows);i++){
        GtkWindow *window=g_list_model_get_item(windows,i);
        if(g_strcmp0(G_OBJECT_TYPE_NAME(window),"NautilusWindow")==0)watch_controls(window);
        g_object_unref(window);
    }
}
static void buttons_changed(GFileMonitor *m,GFile *file,GFile *other,GFileMonitorEvent event,gpointer unused) {
    (void)m;(void)other;(void)event;(void)unused;
    char *name=g_file_get_basename(file);
    if(g_strcmp0(name,"window-buttons")==0)reload_window_buttons();
    g_free(name);
}
static gboolean controls_ready(gpointer data){watch_controls(data);g_object_unref(data);return G_SOURCE_REMOVE;}
static void restore_renderer_environment(GtkWidget *widget,gpointer unused){
    (void)unused;
    const char *parent=g_getenv("QUICKINTOSH_FINDER_PARENT_GSK_DEBUG");
    if(!parent)return;
    GskRenderer *renderer=gtk_native_get_renderer(GTK_NATIVE(widget));
    if(!renderer || !gsk_renderer_is_realized(renderer))return;
    /* GSK has cached its flags on renderer construction. Restore the original
     * environment before Finder launches unrelated applications; no renderer
     * reset, extra frames or timer is necessary. */
    char *saved=g_strdup(parent);
    if(*saved)g_setenv("GSK_DEBUG",saved,TRUE);else g_unsetenv("GSK_DEBUG");
    g_unsetenv("QUICKINTOSH_FINDER_PARENT_GSK_DEBUG");g_free(saved);
}
static void windows_changed(GListModel *windows,guint position,guint removed,guint added,gpointer unused) {
    (void)removed;(void)unused;
    for(guint i=position;i<position+added;i++){
        GtkWindow *window=g_list_model_get_item(windows,i);
        if((g_strcmp0(G_OBJECT_TYPE_NAME(window),"NautilusWindow")==0 ||
            g_strcmp0(G_OBJECT_TYPE_NAME(window),"NautilusFileChooser")==0) &&
           !g_object_get_data(G_OBJECT(window),"qi-renderer-environment")){
            g_object_set_data(G_OBJECT(window),"qi-renderer-environment",GINT_TO_POINTER(1));
            g_signal_connect_after(window,"map",G_CALLBACK(restore_renderer_environment),NULL);
            if(gtk_widget_get_mapped(GTK_WIDGET(window)))restore_renderer_environment(GTK_WIDGET(window),NULL);
        }
        if(g_strcmp0(G_OBJECT_TYPE_NAME(window),"NautilusFileChooser")==0 && !g_object_get_data(G_OBJECT(window),"qi-chooser")){
            g_object_set_data(G_OBJECT(window),"qi-chooser",GINT_TO_POINTER(1));
            g_signal_connect(window,"realize",G_CALLBACK(chooser_realized),NULL);
            g_signal_connect(window,"map",G_CALLBACK(completion_mapped),NULL);
            /* GTK may restore its app id during map; set the chooser id in
             * that same mapping turn, before the compositor presents it. */
            g_signal_connect(window,"map",G_CALLBACK(chooser_realized),NULL);
            if(gtk_widget_get_realized(GTK_WIDGET(window)))chooser_realized(GTK_WIDGET(window),NULL);
        }
        if(g_strcmp0(G_OBJECT_TYPE_NAME(window),"NautilusWindow")==0)qi_focus_attach(window);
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
    reload_window_buttons();
    char *core=g_build_filename(g_get_user_config_dir(),"quickintosh","core",NULL);
    g_mkdir_with_parents(core,0700);
    GFile *core_folder=g_file_new_for_path(core);
    buttons_monitor=g_file_monitor_directory(core_folder,G_FILE_MONITOR_NONE,NULL,NULL);
    if(buttons_monitor)g_signal_connect(buttons_monitor,"changed",G_CALLBACK(buttons_changed),NULL);
    g_object_unref(core_folder);g_free(core);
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
