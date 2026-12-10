/* Live Finder locale coordinator. All GTK state/commit work runs on the main
 * context. Workers only update the atomic operation counter. In particular,
 * cancelled progress is NOT a completed operation. No --quit, kill, delay-based
 * safety guess or inspection of the host compositor is used. */
#include "locale-native.h"
#include "nautilus-application.h"
#include "nautilus-window.h"
#include "nautilus-window-slot.h"
#include "nautilus-files-view.h"
#include "nautilus-file.h"
#include "nautilus-clipboard.h"
#include "nautilus-progress-info.h"
#include "nautilus-progress-info-manager.h"
#include "nautilus-file-undo-manager.h"
#include <gio/gunixinputstream.h>
#include <gio/gunixoutputstream.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>

static gint qi_operations;
void qi_locale_activity_begin(void) {g_atomic_int_inc(&qi_operations);}
void qi_locale_activity_end(void) {g_assert(g_atomic_int_get(&qi_operations)>0);g_atomic_int_add(&qi_operations,-1);}
int qi_locale_activity_count(void) {return g_atomic_int_get(&qi_operations);}
void qi_locale_hold(GApplication *app) {qi_locale_activity_begin();g_application_hold(app);}
void qi_locale_release(GApplication *app) {g_application_release(app);qi_locale_activity_end();}

/* Cover the async clipboard interval BEFORE a paste job has been constructed. */
typedef struct {GAsyncReadyCallback callback;gpointer data;} QiClipboardRead;
static void qi_clipboard_ready(GObject *source,GAsyncResult *result,gpointer data) {
    QiClipboardRead *r=data;if(r->callback)r->callback(source,result,r->data);
    qi_locale_activity_end();g_free(r);
}
void qi_locale_clipboard_read_value_async(GdkClipboard *clipboard,GType type,int priority,
                                         GCancellable *cancel,GAsyncReadyCallback callback,gpointer data) {
    QiClipboardRead *r=g_new0(QiClipboardRead,1);r->callback=callback;r->data=data;
    qi_locale_activity_begin();gdk_clipboard_read_value_async(clipboard,type,priority,cancel,qi_clipboard_ready,r);
}

const char *qi_locale_widget_busy(GtkWidget *widget) {
    /* Closed GtkPopovers may retain visible=true while child-visible=false.
     * Only mapped widgets can own a live interaction; do not defer forever
     * after a rename/menu has actually closed. */
    if(!gtk_widget_get_mapped(widget))return NULL;
    if(GTK_IS_POPOVER(widget))return "popover";
    if(gtk_widget_get_state_flags(widget)&GTK_STATE_FLAG_DROP_ACTIVE)return "drop";
    g_autoptr(GListModel) controllers=gtk_widget_observe_controllers(widget);
    for(guint i=0;i<g_list_model_get_n_items(controllers);i++) {
        g_autoptr(GObject) controller=g_list_model_get_item(controllers,i);
        if(GTK_IS_DRAG_SOURCE(controller) && gtk_drag_source_get_drag(GTK_DRAG_SOURCE(controller)))return "drag";
        if(GTK_IS_DROP_TARGET(controller) && gtk_drop_target_get_current_drop(GTK_DROP_TARGET(controller)))return "drop";
        if(GTK_IS_GESTURE(controller) && gtk_gesture_is_active(GTK_GESTURE(controller)))return "gesture";
    }
    for(GtkWidget *child=gtk_widget_get_first_child(widget);child;child=gtk_widget_get_next_sibling(child)) {
        const char *reason=qi_locale_widget_busy(child);if(reason)return reason;
    }
    return NULL;
}

typedef struct {
    NautilusApplication *app;
    GSimpleAction *status,*inspect;
    char *effective,*desired,*config,*watch_path;
    gboolean resolving,preparing,stopping,config_valid;
    guint timer,debounce,generation,resolver_generation;
    GFileMonitor *monitor;
    GSubprocess *child;
    GDataInputStream *ready;
    int snapshot_fd;
    GVariant *recovery;
} QiLocale;

static void qi_status(QiLocale *s,const char *phase,const char *reason) {
    g_simple_action_set_state(s->status,g_variant_new("(ssss)",s->effective,s->desired,phase,reason ? reason:""));
}
static const char *qi_busy(QiLocale *s) {
    if(qi_locale_activity_count())return "file-operation";
    if(nautilus_file_undo_manager_is_operating())return "undo-operation";
    if(g_application_get_is_busy(G_APPLICATION(s->app)))return "application-busy";
    g_autoptr(NautilusProgressInfoManager) manager=nautilus_progress_info_manager_dup_singleton();
    for(GList *l=nautilus_progress_info_manager_get_all_infos(manager);l;l=l->next)
        if(!nautilus_progress_info_get_is_finished(l->data))return "progress-operation";
    GListModel *windows=gtk_window_get_toplevels();
    for(guint i=0;i<g_list_model_get_n_items(windows);i++) {
        g_autoptr(GtkWindow) window=g_list_model_get_item(windows,i);
        if(!NAUTILUS_IS_WINDOW(window))return "other-window-or-dialog";
        const char *reason=NULL;
        g_autoptr(GVariant) snapshot=qi_locale_window_snapshot(NAUTILUS_WINDOW(window),&reason);
        if(!snapshot)return reason ? reason:"unknown-window-state";
    }
    return NULL;
}

static GVariant *qi_snapshot(QiLocale *s,const char **reason) {
    const char *busy=qi_busy(s);if(busy) {*reason=busy;return NULL;}
    GVariantBuilder envelope,windows;g_variant_builder_init(&envelope,G_VARIANT_TYPE_VARDICT);
    g_variant_builder_init(&windows,G_VARIANT_TYPE("aa{sv}"));
    GList *list=nautilus_application_get_windows(s->app);
    for(GList *l=list;l;l=l->next) {
        g_autoptr(GVariant) state=qi_locale_window_snapshot(l->data,reason);
        if(!state) {g_variant_builder_clear(&windows);g_variant_builder_clear(&envelope);return NULL;}
        g_variant_builder_add_value(&windows,state);
    }
    qi_put(&envelope,"version",g_variant_new_int32(1));
    qi_put(&envelope,"windows",g_variant_builder_end(&windows));
    /* Preserve Finder-owned cut/copy data, leave an external clipboard alone. */
    GdkClipboard *clipboard=gdk_display_get_clipboard(gdk_display_get_default());
    GdkContentProvider *provider=gdk_clipboard_get_content(clipboard);
    if(provider) {
        GValue value=G_VALUE_INIT;g_value_init(&value,NAUTILUS_TYPE_CLIPBOARD);
        if(gdk_content_provider_get_value(provider,&value,NULL)) {
            NautilusClipboard *clip=g_value_get_boxed(&value);
            if(clip) {
                GVariantBuilder uris;g_variant_builder_init(&uris,G_VARIANT_TYPE_STRING_ARRAY);
                for(GList *l=nautilus_clipboard_peek_files(clip);l;l=l->next) {
                    g_autofree char *uri=nautilus_file_get_uri(l->data);g_variant_builder_add(&uris,"s",uri);
                }
                qi_put(&envelope,"clipboard",g_variant_builder_end(&uris));
                qi_put(&envelope,"cut",g_variant_new_boolean(nautilus_clipboard_is_cut(clip)));
            }
        }else {
            /* Local text/other content cannot be reconstituted as a native file
             * clipboard. Preserve it by deferring rather than losing ownership. */
            g_value_unset(&value);
            g_variant_builder_clear(&envelope);*reason="local-clipboard";return NULL;
        }
        g_value_unset(&value);
    }
    return g_variant_ref_sink(g_variant_builder_end(&envelope));
}
static void qi_inspect(GSimpleAction *action,GVariant *parameter,gpointer data) {
    QiLocale *s=data;const char *reason=NULL;g_autoptr(GVariant) state=qi_snapshot(s,&reason);
    if(state) {
        g_simple_action_set_state(action,state);
        qi_status(s,strcmp(s->effective,s->desired) ? "pending":"current","");
    }else {
        /* Inspection is a fresh observation, never an old successful snapshot
         * paired with a newer async resolver status. Keep recovery explicit. */
        GVariantBuilder deferred;g_variant_builder_init(&deferred,G_VARIANT_TYPE_VARDICT);
        qi_put(&deferred,"deferred",g_variant_new_string(reason ? reason:"unknown-window-state"));
        if(s->recovery)qi_put(&deferred,"recovery",s->recovery);
        g_simple_action_set_state(action,g_variant_builder_end(&deferred));
        qi_status(s,"deferred",reason);
    }
}
static void qi_abort_child(QiLocale *s) {
    if(s->child)g_subprocess_force_exit(s->child);
    g_clear_object(&s->child);g_clear_object(&s->ready);
    if(s->snapshot_fd>=0)close(s->snapshot_fd);
    s->snapshot_fd=-1;s->preparing=FALSE;
}
static void qi_handoff_ready(GObject *object,GAsyncResult *result,gpointer data) {
    QiLocale *s=data;gsize length=0;g_autoptr(GError) error=NULL;
    g_autofree char *line=g_data_input_stream_read_line_finish(G_DATA_INPUT_STREAM(object),result,&length,&error);
    if(s->stopping) {qi_abort_child(s);return;}
    if(!line || strcmp(line,"ready") || !s->config_valid || !strcmp(s->effective,s->desired)) {
        qi_status(s,"deferred",error ? "handoff-failed":"handoff-cancelled");qi_abort_child(s);return;
    }
    /* No main-context dispatch between this final guard, checkpoint and quit.
     * No new UI or D-Bus operation can start in that interval. Workers retain
     * their count until their actual finalizers/callbacks have completed. */
    const char *reason=NULL;g_autoptr(GVariant) state=qi_snapshot(s,&reason);
    if(!state) {qi_status(s,"deferred",reason);qi_abort_child(s);return;}
    g_autoptr(GVariant) normal=g_variant_get_normal_form(state);
    gsize size=g_variant_get_size(normal);
    if(size>8*1024*1024) {qi_status(s,"deferred","checkpoint-too-large");qi_abort_child(s);return;}
    g_autoptr(GOutputStream) output=g_unix_output_stream_new(s->snapshot_fd,FALSE);
    if(!g_output_stream_write_all(output,g_variant_get_data(normal),size,NULL,NULL,&error) ||
       lseek(s->snapshot_fd,0,SEEK_SET)<0 ||
       fcntl(s->snapshot_fd,F_ADD_SEALS,F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL)<0) {
        qi_status(s,"deferred","checkpoint-write-failed");qi_abort_child(s);return;
    }
    GOutputStream *commit=g_subprocess_get_stdin_pipe(s->child);
    if(!g_output_stream_write_all(commit,"commit\n",7,NULL,NULL,&error)) {
        qi_status(s,"deferred","handoff-commit-failed");qi_abort_child(s);return;
    }
    qi_status(s,"restarting","");
    /* Child already holds its own sealed checkpoint and a pidfd for this exact
     * process. It will not acquire the application name until this process has
     * really exited. Closing windows is left to normal GtkApplication shutdown. */
    close(s->snapshot_fd);s->snapshot_fd=-1;
    g_application_quit(G_APPLICATION(s->app));
}
static void qi_prepare(QiLocale *s) {
    const char *python=g_getenv("QUICKINTOSH_FINDER_PYTHON"),*helper=g_getenv("QUICKINTOSH_FINDER_LOCALE_HELPER"),*launcher=g_getenv("QUICKINTOSH_FINDER_RESTART_COMMAND");
    if(!python || !helper || !launcher) {qi_status(s,"deferred","restart-integration-unavailable");return;}
    s->snapshot_fd=memfd_create("quickintosh-finder-locale",MFD_CLOEXEC|MFD_ALLOW_SEALING);
    if(s->snapshot_fd<0) {qi_status(s,"deferred","checkpoint-unavailable");return;}
    g_autoptr(GSubprocessLauncher) spawn=g_subprocess_launcher_new(G_SUBPROCESS_FLAGS_STDIN_PIPE|G_SUBPROCESS_FLAGS_STDOUT_PIPE);
    int child_fd=fcntl(s->snapshot_fd,F_DUPFD_CLOEXEC,10);
    if(child_fd<0) {qi_abort_child(s);qi_status(s,"deferred","checkpoint-dup-failed");return;}
    g_subprocess_launcher_take_fd(spawn,child_fd,3);
    g_autofree char *pid=g_strdup_printf("%ld",(long)getpid());
    g_autoptr(GError) error=NULL;
    s->child=g_subprocess_launcher_spawn(spawn,&error,python,helper,"--handoff",pid,launcher,NULL);
    if(!s->child) {qi_abort_child(s);qi_status(s,"deferred","handoff-spawn-failed");return;}
    s->preparing=TRUE;qi_status(s,"preparing","");
    s->ready=g_data_input_stream_new(g_subprocess_get_stdout_pipe(s->child));
    g_data_input_stream_read_line_async(s->ready,G_PRIORITY_DEFAULT,NULL,qi_handoff_ready,s);
}
static gboolean qi_tick(gpointer data);
static gboolean qi_resolve_config(gpointer data);
static void qi_schedule_config(QiLocale *s) {
    if(s->stopping)return;
    s->generation++;s->config_valid=FALSE;
    if(s->timer) {g_source_remove(s->timer);s->timer=0;}
    if(s->debounce)g_source_remove(s->debounce);
    s->debounce=g_timeout_add(150,qi_resolve_config,s);
}
static void qi_resolved(GObject *object,GAsyncResult *result,gpointer data) {
    QiLocale *s=data;g_autofree char *out=NULL;g_autofree char *err=NULL;g_autoptr(GError) error=NULL;
    gboolean success=g_subprocess_communicate_utf8_finish(G_SUBPROCESS(object),result,&out,&err,&error) &&
                     g_subprocess_get_successful(G_SUBPROCESS(object));
    s->resolving=FALSE;
    if(s->stopping)return;
    if(s->resolver_generation!=s->generation) {
        if(!s->debounce)s->debounce=g_timeout_add(150,qi_resolve_config,s);
        return;
    }
    if(!success) {qi_status(s,"deferred","invalid-config");return;}
    g_strstrip(out);
    if(strcmp(out,"en") && strcmp(out,"es") && strcmp(out,"pt_BR")) {qi_status(s,"deferred","invalid-language");return;}
    s->config_valid=TRUE;g_free(s->desired);s->desired=g_strdup(out);
    if(!strcmp(s->desired,s->effective))qi_status(s,"current","");
    else if(!s->timer)s->timer=g_timeout_add(500,qi_tick,s);
}
static gboolean qi_resolve_config(gpointer data) {
    QiLocale *s=data;s->debounce=0;
    if(s->stopping || s->resolving)return G_SOURCE_REMOVE;
    const char *python=g_getenv("QUICKINTOSH_FINDER_PYTHON"),*helper=g_getenv("QUICKINTOSH_FINDER_LOCALE_HELPER");
    if(python && helper) {
        g_autoptr(GError) error=NULL;
        g_autoptr(GSubprocess) resolver=g_subprocess_new(G_SUBPROCESS_FLAGS_STDOUT_PIPE|G_SUBPROCESS_FLAGS_STDERR_PIPE,&error,python,helper,"--resolve",NULL);
        if(resolver) {
            s->resolving=TRUE;s->resolver_generation=s->generation;
            g_subprocess_communicate_utf8_async(resolver,NULL,NULL,qi_resolved,s);
        }else qi_status(s,"deferred","resolver-unavailable");
    }
    return G_SOURCE_REMOVE;
}
static gboolean qi_tick(gpointer data) {
    QiLocale *s=data;
    if(s->stopping || !s->config_valid || !strcmp(s->desired,s->effective)) {
        s->timer=0;return G_SOURCE_REMOVE;
    }
    if(!s->preparing) {
        const char *reason=qi_busy(s);
        if(reason)qi_status(s,"deferred",reason);else qi_prepare(s);
    }
    return G_SOURCE_CONTINUE;
}
static void qi_watch_config(QiLocale *s);
static gboolean qi_relevant_file(QiLocale *s,GFile *file) {
    if(!file)return FALSE;
    g_autofree char *path=g_file_get_path(file);
    if(!path)return FALSE;
    if(!strcmp(path,s->watch_path) || !strcmp(path,s->config))return TRUE;
    gsize length=strlen(path);
    return g_str_has_prefix(s->config,path) && s->config[length]=='/';
}
static void qi_config_changed(GFileMonitor *monitor,GFile *file,GFile *other,GFileMonitorEvent event,gpointer data) {
    QiLocale *s=data;
    if(!qi_relevant_file(s,file) && !qi_relevant_file(s,other))return;
    /* Watch the directory (not the old inode): atomic save/rename, removal and
     * recreation all invalidate a pending result. Reattach to the deepest
     * existing ancestor when the directory itself is created/replaced. */
    if(event==G_FILE_MONITOR_EVENT_DELETED || event==G_FILE_MONITOR_EVENT_RENAMED ||
       event==G_FILE_MONITOR_EVENT_MOVED || event==G_FILE_MONITOR_EVENT_CREATED ||
       event==G_FILE_MONITOR_EVENT_UNMOUNTED || event==G_FILE_MONITOR_EVENT_MOVED_IN ||
       event==G_FILE_MONITOR_EVENT_MOVED_OUT)qi_watch_config(s);
    qi_schedule_config(s);
}
static void qi_watch_config(QiLocale *s) {
    g_autofree char *directory=g_path_get_dirname(s->config);
    while(!g_file_test(directory,G_FILE_TEST_IS_DIR) && strcmp(directory,"/")) {
        char *parent=g_path_get_dirname(directory);g_free(directory);directory=parent;
    }
    if(s->monitor)g_file_monitor_cancel(s->monitor);
    g_clear_object(&s->monitor);g_free(s->watch_path);s->watch_path=g_strdup(directory);
    g_autoptr(GFile) folder=g_file_new_for_path(directory);
    s->monitor=g_file_monitor_directory(folder,G_FILE_MONITOR_WATCH_MOVES,NULL,NULL);
    if(s->monitor)g_signal_connect(s->monitor,"changed",G_CALLBACK(qi_config_changed),s);
    else qi_status(s,"deferred","config-monitor-unavailable");
}
static void qi_stop(GApplication *app,gpointer data) {
    QiLocale *s=data;s->stopping=TRUE;if(s->timer) {g_source_remove(s->timer);s->timer=0;}
    if(s->debounce) {g_source_remove(s->debounce);s->debounce=0;}
    if(s->monitor)g_file_monitor_cancel(s->monitor);
    /* A committed handoff must survive its parent. An uncommitted helper exits
     * on stdin EOF, so ordinary user shutdown never causes a relaunch. */
}
typedef struct {GtkWindow *active;GdkFrameClock *clock;gint64 frame,started;} QiActiveMap;
static void qi_active_map_free(gpointer data) {
    QiActiveMap *map=data;g_clear_object(&map->clock);g_object_unref(map->active);g_free(map);
}
static gboolean qi_present_active_last(gpointer data) {
    QiActiveMap *map=data;GtkApplication *app=gtk_window_get_application(map->active);
    if(!app)return G_SOURCE_REMOVE;
    GtkWidget *owner=NULL;
    for(GList *l=gtk_application_get_windows(app);l;l=l->next) {
        if(l->data==map->active || !NAUTILUS_IS_WINDOW(l->data))continue;
        GtkWidget *other=GTK_WIDGET(l->data);
        if(gtk_widget_get_visible(other) && !gtk_widget_get_mapped(other))return G_SOURCE_CONTINUE;
        if(gtk_widget_get_mapped(other))owner=other;
    }
    GdkFrameClock *clock=owner ? gtk_widget_get_frame_clock(owner):NULL;
    if(clock && clock!=map->clock) {
        g_set_object(&map->clock,clock);map->frame=gdk_frame_clock_get_frame_counter(clock);
    }
    /* Map the old active window only after a preceding surface has painted.
     * Queue a single frame rather than relying on an idle GtkWindow tick (a
     * window without damage need not keep its frame clock running). */
    if(clock && gdk_frame_clock_get_frame_counter(clock)<=map->frame &&
       g_get_monotonic_time()-map->started<2*G_USEC_PER_SEC) {
        gtk_widget_queue_draw(owner);return G_SOURCE_CONTINUE;
    }
    /* An output suspended by DPMS may not paint; still restore the window. */
    gtk_window_present(map->active);return G_SOURCE_REMOVE;
}
static void qi_restore(QiLocale *s) {
    g_autofree char *value=g_strdup(g_getenv("QUICKINTOSH_FINDER_RESTORE_FD"));if(!value)return;
    char *end=NULL;long number=strtol(value,&end,10);g_unsetenv("QUICKINTOSH_FINDER_RESTORE_FD");
    if(!*value || !end || *end || number<3 || number>1024)return;
    int fd=(int)number;struct stat st;
    if(fstat(fd,&st)<0 || st.st_size<=0 || st.st_size>8*1024*1024 ||
       (fcntl(fd,F_GET_SEALS)&(F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK))!=(F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK)) {
        close(fd);g_warning("Finder locale: invalid checkpoint descriptor");return;
    }
    g_autoptr(GInputStream) input=g_unix_input_stream_new(fd,TRUE);
    gpointer bytes=g_malloc(st.st_size);gsize count=0;
    if(!g_input_stream_read_all(input,bytes,st.st_size,&count,NULL,NULL) || count!=(gsize)st.st_size) {g_free(bytes);return;}
    GVariant *state=g_variant_ref_sink(g_variant_new_from_data(G_VARIANT_TYPE_VARDICT,bytes,count,FALSE,g_free,bytes));
    if(!g_variant_is_normal_form(state) || qi_int(state,"version")!=1) {g_variant_unref(state);return;}
    /* Retain the complete original in memory for diagnostics/recovery even if
     * a location becomes unreachable during the handoff. */
    s->recovery=state;g_simple_action_set_state(s->inspect,state);
    g_autoptr(GVariant) windows=g_variant_lookup_value(state,"windows",G_VARIANT_TYPE("aa{sv}"));
    NautilusWindow *active=NULL,*frame_owner=NULL;
    if(windows)for(gsize i=0;i<g_variant_n_children(windows);i++) {
        g_autoptr(GVariant) window=g_variant_get_child_value(windows,i);
        NautilusWindow *restored=qi_locale_window_restore(s->app,window);
        if(qi_bool(window,"active-window") && !active)active=restored;
        else {gtk_widget_set_visible(GTK_WIDGET(restored),TRUE);frame_owner=restored;}
    }
    if(active && frame_owner) {
        QiActiveMap *map=g_new0(QiActiveMap,1);map->active=g_object_ref(GTK_WINDOW(active));map->started=g_get_monotonic_time();
        g_timeout_add_full(G_PRIORITY_DEFAULT,25,qi_present_active_last,map,qi_active_map_free);
    }else if(active)gtk_window_present(GTK_WINDOW(active));
    g_autoptr(GVariant) clipboard=g_variant_lookup_value(state,"clipboard",G_VARIANT_TYPE_STRING_ARRAY);
    if(clipboard) {
        g_autolist(NautilusFile) files=NULL;
        for(gsize i=0;i<g_variant_n_children(clipboard);i++) {
            const char *uri;g_variant_get_child(clipboard,i,"&s",&uri);files=g_list_append(files,nautilus_file_get_by_uri(uri));
        }
        nautilus_clipboard_prepare_for_files(gdk_display_get_clipboard(gdk_display_get_default()),files,qi_bool(state,"cut"));
    }
}
void qi_locale_init(NautilusApplication *app) {
    const char *start_lock=g_getenv("QUICKINTOSH_FINDER_START_LOCK_FD");
    if(start_lock) {int fd=atoi(start_lock);if(fd>=3 && fd<=1024)close(fd);g_unsetenv("QUICKINTOSH_FINDER_START_LOCK_FD");}
    if(!g_getenv("QUICKINTOSH_FINDER_LOCALE_HELPER"))return;
    QiLocale *s=g_new0(QiLocale,1);s->app=app;s->snapshot_fd=-1;
    const char *effective=g_getenv("QUICKINTOSH_FINDER_LOCALE_EFFECTIVE");
    s->effective=g_strdup(effective ? effective:"inherited");s->desired=g_strdup(s->effective);
    s->config=g_build_filename(g_get_user_config_dir(),"quickintosh","shell-config.json",NULL);
    s->status=g_simple_action_new_stateful("quickintosh-locale-status",NULL,g_variant_new("(ssss)",s->effective,s->desired,"current",""));
    g_action_map_add_action(G_ACTION_MAP(app),G_ACTION(s->status));
    GVariantBuilder empty;g_variant_builder_init(&empty,G_VARIANT_TYPE_VARDICT);
    s->inspect=g_simple_action_new_stateful("quickintosh-locale-inspect",NULL,g_variant_builder_end(&empty));
    g_signal_connect(s->inspect,"activate",G_CALLBACK(qi_inspect),s);
    g_action_map_add_action(G_ACTION_MAP(app),G_ACTION(s->inspect));
    g_signal_connect(app,"shutdown",G_CALLBACK(qi_stop),s);
    qi_restore(s);
    const char *lock=g_getenv("QUICKINTOSH_FINDER_RESTART_LOCK_FD");
    if(lock) {int fd=atoi(lock);if(fd>=3 && fd<=1024)close(fd);g_unsetenv("QUICKINTOSH_FINDER_RESTART_LOCK_FD");}
    qi_watch_config(s);qi_schedule_config(s);
}
