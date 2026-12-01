#include "theme-live.c"
static int native_calls,unmaps;
static void unmapped(GtkWidget*w,gpointer p){(void)w;(void)p;unmaps++;}
static void old_clicked(GtkButton *button,gpointer p){(void)button;(void)p;native_calls++;}
static GtkWidget* find_min(GtkWidget*w){if(gtk_widget_has_css_class(w,"minimize"))return w;for(GtkWidget*c=gtk_widget_get_first_child(w);c;c=gtk_widget_get_next_sibling(c)){GtkWidget*r=find_min(c);if(r)return r;}return NULL;}
int main(void){const char *helper=g_getenv("QUICKINTOSH_TEST_FINDER_HELPER");g_setenv("QUICKINTOSH_FINDER_CONTROL",helper?helper:"/usr/bin/true",TRUE);gtk_init();GtkWidget*w=gtk_window_new();gtk_window_set_title(GTK_WINDOW(w),"Isolated Finder fixture");g_signal_connect(w,"unmap",G_CALLBACK(unmapped),NULL);GtkWidget*contents=gtk_entry_new();gtk_editable_set_text(GTK_EDITABLE(contents),"preserved folder and selection");gtk_window_set_child(GTK_WINDOW(w),contents);GtkWidget*header=gtk_header_bar_new();gtk_window_set_titlebar(GTK_WINDOW(w),header);GtkWidget*controls=gtk_window_controls_new(GTK_PACK_START);gtk_window_controls_set_decoration_layout(GTK_WINDOW_CONTROLS(controls),"close,minimize,maximize:");gtk_header_bar_pack_start(GTK_HEADER_BAR(header),controls);gtk_window_present(GTK_WINDOW(w));gint64 end=g_get_monotonic_time()+300000;while(g_get_monotonic_time()<end){while(g_main_context_iteration(NULL,FALSE));g_usleep(1000);}GtkWidget*b=find_min(controls);g_assert_nonnull(b);gtk_widget_set_sensitive(b,FALSE);g_signal_connect(b,"clicked",G_CALLBACK(old_clicked),NULL);gtk_actionable_set_action_name(GTK_ACTIONABLE(b),"window.minimize");watch_controls(w);g_assert_null(gtk_actionable_get_action_name(GTK_ACTIONABLE(b)));gtk_actionable_set_action_name(GTK_ACTIONABLE(b),"window.minimize");g_assert_null(gtk_actionable_get_action_name(GTK_ACTIONABLE(b)));g_assert_true(gtk_widget_get_sensitive(b));gtk_widget_set_sensitive(b,FALSE);g_assert_true(gtk_widget_get_sensitive(b));g_signal_emit_by_name(b,"clicked");g_assert_cmpint(native_calls,==,0);
 g_assert_nonnull(g_object_get_data(G_OBJECT(w),"qi-minimizing"));
 end=g_get_monotonic_time()+1500000;while(g_get_monotonic_time()<end && g_object_get_data(G_OBJECT(w),"qi-minimizing")){while(g_main_context_iteration(NULL,FALSE));g_usleep(1000);}
 g_assert_null(g_object_get_data(G_OBJECT(w),"qi-minimizing"));
 g_assert_false(gtk_widget_get_visible(w));g_assert_false(gtk_widget_get_mapped(w));g_assert_cmpint(unmaps,==,1);
 g_assert_cmpfloat(gtk_widget_get_opacity(w),==,1.);
 g_assert_cmpuint(g_hash_table_size(hidden_windows),==,1);
 GList *tokens=g_hash_table_get_keys(hidden_windows);char *token=g_strdup(tokens->data);g_list_free(tokens);
 GVariant *parameter=g_variant_ref_sink(g_variant_new("(ss)","restore",token));hidden_action(NULL,parameter,NULL);g_variant_unref(parameter);g_free(token);
 end=g_get_monotonic_time()+200000;while(g_get_monotonic_time()<end){while(g_main_context_iteration(NULL,FALSE));g_usleep(1000);}
 g_assert_true(gtk_widget_get_visible(w));g_assert_true(gtk_widget_get_mapped(w));g_assert_cmpuint(g_hash_table_size(hidden_windows),==,0);
 g_assert_cmpstr(gtk_editable_get_text(GTK_EDITABLE(contents)),==,"preserved folder and selection");
 g_assert_cmpstr(gtk_window_get_title(GTK_WINDOW(w)),==,"Isolated Finder fixture");
 g_print("PASS: real GTK minimize button enabled, stays enabled, unmaps with full opacity for native close effects and restores the same GTK window.\n");gtk_window_destroy(GTK_WINDOW(w));g_assert_cmpint(unmaps,==,2);return 0;}
