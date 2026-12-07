#include "theme-live.c"
#include <stdio.h>
static void drain(void){gint64 end=g_get_monotonic_time()+700000;while(g_get_monotonic_time()<end){while(g_main_context_iteration(NULL,FALSE));g_usleep(1000);}}
static GtkWidget* find_type(GtkWidget *w,GType type){if(G_TYPE_CHECK_INSTANCE_TYPE(w,type))return w;for(GtkWidget*c=gtk_widget_get_first_child(w);c;c=gtk_widget_get_next_sibling(c)){GtkWidget*r=find_type(c,type);if(r)return r;}return NULL;}
static void measure(GtkWidget *entry,int expected,FILE *log){
 GtkWidget *view=find_type(entry,GTK_TYPE_TREE_VIEW);g_assert_nonnull(view);
 GtkWidget *scroll=gtk_widget_get_ancestor(view,GTK_TYPE_SCROLLED_WINDOW);g_assert_nonnull(scroll);
 GtkWidget *popup=gtk_widget_get_ancestor(view,GTK_TYPE_POPOVER);g_printerr("popupvisible=%d mapped=%d entrymapped=%d focus=%s active=%d text=%s\n",gtk_widget_get_visible(popup),gtk_widget_get_mapped(popup),gtk_widget_get_mapped(entry),G_OBJECT_TYPE_NAME(gtk_root_get_focus(GTK_ROOT(gtk_widget_get_root(entry)))),gtk_window_is_active(GTK_WINDOW(gtk_widget_get_root(entry))),gtk_editable_get_text(GTK_EDITABLE(entry)));g_assert_true(gtk_widget_get_mapped(popup));
 GtkTreeModel *model=gtk_tree_view_get_model(GTK_TREE_VIEW(view));g_assert_cmpint(gtk_tree_model_iter_n_children(model,NULL),==,expected);
 GtkTreePath *path=gtk_tree_path_new_first();GdkRectangle cell;gtk_tree_view_get_cell_area(GTK_TREE_VIEW(view),path,gtk_tree_view_get_column(GTK_TREE_VIEW(view),0),&cell);gtk_tree_path_free(path);
 GtkPolicyType h,v;gtk_scrolled_window_get_policy(GTK_SCROLLED_WINDOW(scroll),&h,&v);g_assert_cmpint(v,==,expected==1 ? GTK_POLICY_NEVER:GTK_POLICY_AUTOMATIC);
 int height=gtk_widget_get_height(scroll);g_assert_cmpint(height,<=,expected*cell.height+8);g_assert_cmpint(height,>=,expected*cell.height);
 fprintf(log,"{\"rows\":%d,\"rowHeight\":%d,\"scrollHeight\":%d,\"popupHeight\":%d,\"policy\":%d}\n",expected,cell.height,height,gtk_widget_get_height(popup),v);fflush(log);drain();
 GtkWidget *focus=gtk_root_get_focus(GTK_ROOT(gtk_widget_get_root(entry)));g_assert_nonnull(focus);g_assert_true(focus==entry || gtk_widget_is_ancestor(focus,entry));
}
int main(int argc,char **argv){
 g_assert_cmpint(argc,==,2);gtk_init();install(NULL);
 GtkWidget *window=gtk_window_new();gtk_window_set_title(GTK_WINDOW(window),"Finder completion review");gtk_window_set_default_size(GTK_WINDOW(window),680,260);gtk_widget_add_css_class(window,"nautilus-window");
 GtkWidget *body=gtk_box_new(GTK_ORIENTATION_VERTICAL,0);gtk_widget_add_css_class(body,"content-pane");gtk_window_set_child(GTK_WINDOW(window),body);
 GtkWidget *header=gtk_header_bar_new();gtk_box_append(GTK_BOX(body),header);
 GtkWidget *group=gtk_box_new(GTK_ORIENTATION_HORIZONTAL,0);gtk_widget_add_css_class(group,"linked");gtk_widget_add_css_class(group,"quickintosh-location");gtk_header_bar_set_title_widget(GTK_HEADER_BAR(header),group);
 GtkWidget *entry=gtk_entry_new();gtk_editable_set_width_chars(GTK_EDITABLE(entry),48);gtk_box_append(GTK_BOX(group),entry);gtk_box_append(GTK_BOX(group),gtk_button_new_with_label("Cancel"));
 GtkEntryCompletion *completion=gtk_entry_completion_new();GtkListStore *store=gtk_list_store_new(1,G_TYPE_STRING);gtk_entry_completion_set_model(completion,GTK_TREE_MODEL(store));gtk_entry_completion_set_text_column(completion,0);gtk_entry_completion_set_popup_single_match(completion,TRUE);gtk_entry_completion_set_inline_completion(completion,FALSE);gtk_entry_set_completion(GTK_ENTRY(entry),completion);
 GtkTreeIter iter;gtk_list_store_append(store,&iter);gtk_list_store_set(store,&iter,0,"/tmp/Folder one/",-1);
 gtk_window_present(GTK_WINDOW(window));drain();watch_controls(window);gtk_widget_grab_focus(entry);gtk_editable_set_text(GTK_EDITABLE(entry),"/tmp/F");drain();
 FILE *log=fopen(argv[1],"w");g_assert_nonnull(log);measure(entry,1,log);
 for(int i=0;i<3;i++){char *value=g_strdup_printf("/tmp/Folder extra %d/",i);gtk_list_store_append(store,&iter);gtk_list_store_set(store,&iter,0,value,-1);g_free(value);}gtk_editable_set_text(GTK_EDITABLE(entry),"/tmp/Fo");drain();measure(entry,4,log);
 for(int i=0;i<3;i++){GtkTreePath *path=gtk_tree_path_new_from_indices(1,-1);g_assert_true(gtk_tree_model_get_iter(GTK_TREE_MODEL(store),&iter,path));gtk_tree_path_free(path);gtk_list_store_remove(store,&iter);}gtk_editable_set_text(GTK_EDITABLE(entry),"/tmp/Fol");drain();measure(entry,1,log);
 fclose(log);gtk_window_destroy(GTK_WINDOW(window));g_object_unref(store);g_object_unref(completion);g_print("PASS native GTK completion 1/4/1 rows, compact sizing and editable focus retained\n");return 0;
}
