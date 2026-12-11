/* Exercise GtkWindowControls after the production minimize interception. */
#include "theme-live.c"
void qi_focus_attach(GtkWindow *window) {(void)window;}
static GtkWidget *window;
static const char *directory;
static GtkWidget *find_control(GtkWidget *widget,const char *kind) {
    if(GTK_IS_BUTTON(widget) && gtk_widget_has_css_class(widget,kind))return widget;
    for(GtkWidget *child=gtk_widget_get_first_child(widget);child;child=gtk_widget_get_next_sibling(child)){
        GtkWidget *found=find_control(child,kind);if(found)return found;
    }
    return NULL;
}
static gboolean poll_command(gpointer unused) {
    (void)unused;
    char *path=g_build_filename(directory,"command",NULL),*command=NULL;
    if(g_file_get_contents(path,&command,NULL,NULL)){
        unlink(path);
        if(g_strcmp0(command,"quit")==0){g_free(command);g_free(path);exit(0);}
        GtkWidget *button=find_control(window,command);
        g_assert_nonnull(button);
        g_print("click %s action=%s sensitive=%d maximized=%d\n",command,
            gtk_actionable_get_action_name(GTK_ACTIONABLE(button)),gtk_widget_is_sensitive(button),
            gtk_window_is_maximized(GTK_WINDOW(window)));
        g_signal_emit_by_name(button,"clicked");
    }
    g_free(command);g_free(path);
    path=g_build_filename(directory,"state",NULL);
    GdkSurface *surface=gtk_native_get_surface(GTK_NATIVE(window));
    char *state=g_strdup_printf("%d %d %d %d %d %u\n",
        gtk_window_is_maximized(GTK_WINDOW(window)),gtk_window_is_fullscreen(GTK_WINDOW(window)),
        gtk_widget_get_width(window),gtk_widget_get_height(window),gtk_widget_get_visible(window),
        surface ? gdk_toplevel_get_state(GDK_TOPLEVEL(surface)):0);
    g_file_set_contents(path,state,-1,NULL);g_free(path);g_free(state);
    return G_SOURCE_CONTINUE;
}
int main(int argc,char **argv) {
    g_assert_cmpint(argc,==,2);directory=argv[1];
    if(!g_getenv("QUICKINTOSH_FINDER_CONTROL"))g_setenv("QUICKINTOSH_FINDER_CONTROL","/usr/bin/true",TRUE);
    gtk_init();window=gtk_window_new();
    gtk_window_set_title(GTK_WINDOW(window),"Finder native maximize fixture");
    gtk_window_set_default_size(GTK_WINDOW(window),800,540);
    GtkWidget *header=gtk_header_bar_new();gtk_header_bar_set_show_title_buttons(GTK_HEADER_BAR(header),FALSE);
    gtk_window_set_titlebar(GTK_WINDOW(window),header);
    GtkWidget *controls=gtk_window_controls_new(GTK_PACK_START);
    gtk_window_controls_set_decoration_layout(GTK_WINDOW_CONTROLS(controls),"close,minimize,maximize:");
    gtk_header_bar_pack_start(GTK_HEADER_BAR(header),controls);
    gtk_window_set_child(GTK_WINDOW(window),gtk_label_new("Preserved Finder contents"));
    gtk_window_present(GTK_WINDOW(window));
    GdkSurface *surface=gtk_native_get_surface(GTK_NATIVE(window));
    if(GDK_IS_WAYLAND_TOPLEVEL(surface))gdk_wayland_toplevel_set_application_id(GDK_TOPLEVEL(surface),"org.gnome.Nautilus");
    watch_controls(window);watch_controls(window); /* idempotent, including rebuild observation */
    GtkWidget *green=find_control(window,"maximize"),*yellow=find_control(window,"minimize");
    g_assert_nonnull(green);g_assert_nonnull(yellow);
    g_assert_null(gtk_actionable_get_action_name(GTK_ACTIONABLE(green)));
    g_assert_nonnull(g_object_get_data(G_OBJECT(green),"qi-maximize"));
    g_assert_null(gtk_actionable_get_action_name(GTK_ACTIONABLE(yellow)));
    g_assert_nonnull(g_object_get_data(G_OBJECT(yellow),"qi-minimize"));
    g_timeout_add(40,poll_command,NULL);
    while(TRUE)g_main_context_iteration(NULL,TRUE);
}
