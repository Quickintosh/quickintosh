/* Finder menu input modality. Compile alongside theme-live.c and call
 * qi_focus_attach(window) once when attaching each NautilusWindow.
 * No focus changes or event consumption: GTK retains menu/radio semantics. */
#include <gtk/gtk.h>

static void qi_focus_watch_popovers(GtkWidget *widget, GtkWindow *window);

static gboolean qi_focus_event(GtkEventControllerLegacy *controller,
                               GdkEvent *event, gpointer unused)
{
    (void)controller;
    GtkWidget *window = GTK_WIDGET(unused);
    qi_focus_watch_popovers(window, GTK_WINDOW(window));
    switch (gdk_event_get_event_type(event)) {
    case GDK_BUTTON_PRESS:
    case GDK_TOUCH_BEGIN:
        gtk_widget_add_css_class(window, "qi-pointer-focus");
        break;
    case GDK_KEY_PRESS:
        /* Includes Tab/ISO_Left_Tab, arrows, Space, Return and menu shortcuts.
         * Modifier presses alone must not reveal an initial pointer focus. */
        switch (gdk_key_event_get_keyval(event)) {
        case GDK_KEY_Shift_L: case GDK_KEY_Shift_R:
        case GDK_KEY_Control_L: case GDK_KEY_Control_R:
        case GDK_KEY_Alt_L: case GDK_KEY_Alt_R:
        case GDK_KEY_Meta_L: case GDK_KEY_Meta_R:
        case GDK_KEY_Super_L: case GDK_KEY_Super_R:
            break;
        default:
            gtk_widget_remove_css_class(window, "qi-pointer-focus");
        }
        break;
    default:
        break;
    }
    return GDK_EVENT_PROPAGATE;
}

static void qi_focus_watch(GtkWidget *widget, GtkWindow *window)
{
    if (g_object_get_data(G_OBJECT(widget), "qi-focus-controller")) return;
    g_object_set_data(G_OBJECT(widget), "qi-focus-controller", GINT_TO_POINTER(1));
    GtkEventController *controller = gtk_event_controller_legacy_new();
    gtk_event_controller_set_propagation_phase(controller, GTK_PHASE_CAPTURE);
    gtk_event_controller_set_propagation_limit(controller, GTK_LIMIT_NONE);
    g_signal_connect_object(controller, "event", G_CALLBACK(qi_focus_event), window, 0);
    gtk_widget_add_controller(widget, controller);
}

static void qi_focus_watch_popovers(GtkWidget *widget, GtkWindow *window)
{
    /* GTK popup key handling can stop propagation at the native popover.
     * Observe it in capture phase as well, before GTK's own menu controller. */
    if (GTK_IS_POPOVER(widget)) qi_focus_watch(widget, window);
    for (GtkWidget *child = gtk_widget_get_first_child(widget); child;
         child = gtk_widget_get_next_sibling(child))
        qi_focus_watch_popovers(child, window);
}

static void qi_focus_changed(GObject *object, GParamSpec *spec, gpointer unused)
{
    (void)spec;(void)unused;
    qi_focus_watch_popovers(GTK_WIDGET(object), GTK_WINDOW(object));
}

void qi_focus_attach(GtkWindow *window)
{
    g_return_if_fail(GTK_IS_WINDOW(window));
    if (g_object_get_data(G_OBJECT(window), "qi-focus-input-attached")) return;
    g_object_set_data(G_OBJECT(window), "qi-focus-input-attached", GINT_TO_POINTER(1));
    gtk_widget_add_css_class(GTK_WIDGET(window), "qi-pointer-focus");
    qi_focus_watch(GTK_WIDGET(window), window);
    qi_focus_watch_popovers(GTK_WIDGET(window), window);
    g_signal_connect(window, "notify::focus-widget", G_CALLBACK(qi_focus_changed), NULL);
}
