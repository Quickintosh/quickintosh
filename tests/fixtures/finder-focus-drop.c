/* Native menu/drop drawing fixture: no replacement icons or DND handlers. */
#include <gtk/gtk.h>
#include <stdio.h>
#include <unistd.h>
#include <string.h>
void qi_focus_attach(GtkWindow *window);
static GtkWidget *window, *menus[3], *row;
static const char *output;

static void capture(GtkWidget *widget, const char *name)
{
    GdkPaintable *p = gtk_widget_paintable_new(widget);
    GtkSnapshot *s = gtk_snapshot_new();
    int w = gtk_widget_get_width(widget), h = gtk_widget_get_height(widget);
    gdk_paintable_snapshot(p, GDK_SNAPSHOT(s), w, h);
    GskRenderNode *node = gtk_snapshot_free_to_node(s);
    if (node) {
        graphene_rect_t bounds = GRAPHENE_RECT_INIT(0, 0, w, h);
        GskRenderer *renderer = gtk_native_get_renderer(gtk_widget_get_native(widget));
        GdkTexture *texture = gsk_renderer_render_texture(renderer, node, &bounds);
        char *path = g_strdup_printf("%s/%s.png", output, name);
        gdk_texture_save_to_png(texture, path);
        g_free(path);g_object_unref(texture);gsk_render_node_unref(node);
    }
    g_object_unref(p);
}

static void dump(GtkWidget *w, FILE *f)
{
    graphene_rect_t b;
    gboolean measured = gtk_widget_compute_bounds(w, window, &b);
    if (measured && gtk_widget_get_mapped(w))
        fprintf(f, "%s %.1f %.1f %.1f %.1f state=%u focus=%d\n",
                gtk_widget_get_css_name(w), b.origin.x,b.origin.y,b.size.width,b.size.height,
                gtk_widget_get_state_flags(w),gtk_widget_has_focus(w));
    for (GtkWidget *c=gtk_widget_get_first_child(w); c; c=gtk_widget_get_next_sibling(c))dump(c,f);
}

static gboolean poll_commands(gpointer unused)
{
    (void)unused;
    char *path=g_strdup_printf("%s/command",output), *text=NULL;
    if (g_file_get_contents(path,&text,NULL,NULL)) {
        if (!strcmp(text,"drop")) gtk_widget_set_state_flags(row,GTK_STATE_FLAG_DROP_ACTIVE,FALSE);
        if (!strcmp(text,"selected-drop")) gtk_widget_set_state_flags(row,GTK_STATE_FLAG_DROP_ACTIVE|GTK_STATE_FLAG_SELECTED,FALSE);
        if (!strcmp(text,"undrop")) gtk_widget_unset_state_flags(row,GTK_STATE_FLAG_DROP_ACTIVE|GTK_STATE_FLAG_SELECTED);
        if (g_str_has_prefix(text,"frame ")) {
            const char *label=text+6;
            capture(window,label);
            for (int i=0;i<3;i++) {
                GtkPopover *p=gtk_menu_button_get_popover(GTK_MENU_BUTTON(menus[i]));
                if (gtk_widget_get_mapped(GTK_WIDGET(p))) {
                    char *name=g_strdup_printf("%s-menu",label);capture(GTK_WIDGET(p),name);g_free(name);
                }
            }
            char *name=g_strdup_printf("%s-row",label);capture(row,name);g_free(name);
        }
        g_free(text);unlink(path);
    }
    char *next=g_strdup_printf("%s/state.next",output), *state=g_strdup_printf("%s/state",output);
    FILE *f=fopen(next,"w");
    fprintf(f,"pointer=%d\n",gtk_widget_has_css_class(window,"qi-pointer-focus"));dump(window,f);fclose(f);rename(next,state);
    g_free(next);g_free(state);g_free(path);return G_SOURCE_CONTINUE;
}

static void sort_changed(GSimpleAction *action, GVariant *value, gpointer unused)
{ (void)unused;g_simple_action_set_state(action,value); }

int main(int argc,char **argv)
{
    if (argc!=3 || !g_str_has_prefix(g_getenv("XDG_RUNTIME_DIR"),"/tmp/qi-focus-")) return 2;
    output=argv[2];gtk_init();
    GtkCssProvider *css=gtk_css_provider_new();gtk_css_provider_load_from_path(css,argv[1]);
    gtk_style_context_add_provider_for_display(gdk_display_get_default(),GTK_STYLE_PROVIDER(css),GTK_STYLE_PROVIDER_PRIORITY_USER);
    window=gtk_window_new();gtk_window_set_title(GTK_WINDOW(window),"Finder focus drop QA");gtk_window_set_default_size(GTK_WINDOW(window),700,400);
    gtk_widget_add_css_class(window,"nautilus-window");
    qi_focus_attach(GTK_WINDOW(window));qi_focus_attach(GTK_WINDOW(window)); /* idempotent */
    GSimpleActionGroup *group=g_simple_action_group_new();
    GSimpleAction *sort=g_simple_action_new_stateful("sort",G_VARIANT_TYPE_STRING,g_variant_new_string("az"));
    g_signal_connect(sort,"activate",G_CALLBACK(sort_changed),NULL);g_action_map_add_action(G_ACTION_MAP(group),G_ACTION(sort));
    gtk_widget_insert_action_group(window,"qa",G_ACTION_GROUP(group));
    GtkWidget *box=gtk_box_new(GTK_ORIENTATION_HORIZONTAL,12),*content=gtk_box_new(GTK_ORIENTATION_VERTICAL,0),*bar=gtk_box_new(GTK_ORIENTATION_HORIZONTAL,12);
    gtk_widget_set_margin_start(box,16);gtk_widget_set_margin_end(box,16);gtk_widget_set_margin_top(box,16);
    gtk_window_set_child(GTK_WINDOW(window),box);gtk_box_append(GTK_BOX(content),bar);
    const char *labels[]={"Menu","Sort","Size"};
    for (int i=0;i<3;i++) {
        GMenu *model=g_menu_new();
        if(i==1) {g_menu_append(model,"A-Z","qa.sort::az");g_menu_append(model,"Z-A","qa.sort::za");}
        else {g_menu_append(model,i==0?"New Window":"Smaller","qa.sort::az");g_menu_append(model,i==0?"New Tab":"Larger","qa.sort::za");}
        menus[i]=gtk_menu_button_new();gtk_menu_button_set_label(GTK_MENU_BUTTON(menus[i]),labels[i]);
        gtk_menu_button_set_menu_model(GTK_MENU_BUTTON(menus[i]),G_MENU_MODEL(model));
        gtk_box_append(GTK_BOX(bar),menus[i]);g_object_unref(model);
    }
    GtkWidget *pane=gtk_box_new(GTK_ORIENTATION_VERTICAL,0),*list=gtk_list_box_new();
    gtk_widget_add_css_class(pane,"sidebar-pane");gtk_widget_add_css_class(list,"navigation-sidebar");
    gtk_widget_set_size_request(pane,230,230);gtk_widget_set_halign(pane,GTK_ALIGN_START);
    gtk_box_append(GTK_BOX(box),pane);gtk_box_append(GTK_BOX(box),content);gtk_box_append(GTK_BOX(pane),list);
    row=gtk_list_box_row_new();gtk_list_box_row_set_child(GTK_LIST_BOX_ROW(row),gtk_label_new("Downloads"));
    gtk_widget_set_size_request(row,218,32);gtk_list_box_append(GTK_LIST_BOX(list),row);
    gtk_window_present(GTK_WINDOW(window));g_timeout_add(50,poll_commands,NULL);
    GMainLoop *loop=g_main_loop_new(NULL,FALSE);g_main_loop_run(loop);return 0;
}
