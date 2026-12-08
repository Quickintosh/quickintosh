#include <gtk/gtk.h>
#include <stdio.h>
#include <unistd.h>
#include <string.h>
static int ticks;
static GtkWidget *window;
static void visit(GtkWidget *w,FILE *f,int depth){
 const char *type=G_OBJECT_TYPE_NAME(w);char **classes=gtk_widget_get_css_classes(w);graphene_rect_t b=GRAPHENE_RECT_INIT(0,0,0,0);gboolean measured=gtk_widget_compute_bounds(w,window,&b);(void)measured;
 fprintf(f,"%*s%s %.1f %.1f %.1f %.1f visible=%d",depth,"",type,b.origin.x,b.origin.y,b.size.width,b.size.height,gtk_widget_get_visible(w));
 for(char **c=classes;*c;c++)fprintf(f," .%s",*c);g_strfreev(classes);
 if(GTK_IS_BUTTON(w))fprintf(f," action=%s",gtk_actionable_get_action_name(GTK_ACTIONABLE(w)));
 fprintf(f," state=%u\n",gtk_widget_get_state_flags(w));
 for(GtkWidget *c=gtk_widget_get_first_child(w);c;c=gtk_widget_get_next_sibling(c))visit(c,f,depth+1);
}
static GtkWidget *find(GtkWidget *w,const char *kind,const char *action){
 if((!kind || !strcmp(G_OBJECT_TYPE_NAME(w),kind)) && (!action || (GTK_IS_ACTIONABLE(w) && !g_strcmp0(gtk_actionable_get_action_name(GTK_ACTIONABLE(w)),action))))return w;
 for(GtkWidget *c=gtk_widget_get_first_child(w);c;c=gtk_widget_get_next_sibling(c)){GtkWidget *hit=find(c,kind,action);if(hit)return hit;}return NULL;
}
static void command(void){
 char *path=g_strconcat(g_getenv("QI_LAYOUT_DUMP"),".command",NULL),*text=NULL;
 if(g_file_get_contents(path,&text,NULL,NULL)){unlink(path);
  if(!strcmp(text,"menu")){GtkWidget *controls=find(window,"NautilusViewControls",NULL),*button=controls?find(controls,"GtkMenuButton",NULL):NULL;if(button)gtk_menu_button_popup(GTK_MENU_BUTTON(button));}
  if(!strcmp(text,"closemenu")){GtkWidget *controls=find(window,"NautilusViewControls",NULL),*popover=controls?find(controls,"GtkPopoverMenu",NULL):NULL;if(popover)gtk_popover_popdown(GTK_POPOVER(popover));}
  if(!strcmp(text,"drop")){GtkWidget *view=find(window,"NautilusGridView",NULL);if(view)gtk_widget_set_state_flags(view,GTK_STATE_FLAG_DROP_ACTIVE,FALSE);}
  if(!strcmp(text,"undrop")){GtkWidget *view=find(window,"NautilusGridView",NULL);if(view)gtk_widget_unset_state_flags(view,GTK_STATE_FLAG_DROP_ACTIVE);}
  if(!strcmp(text,"plus") || !strcmp(text,"minus")){GtkWidget *button=find(window,"GtkButton",!strcmp(text,"plus")?"view.zoom-in":"view.zoom-out");if(button)g_signal_emit_by_name(button,"clicked");}
  g_free(text);
 }g_free(path);
}
static gboolean probe(gpointer unused){
 (void)unused;ticks++;
 GListModel *windows=gtk_window_get_toplevels();
 for(guint i=0;i<g_list_model_get_n_items(windows);i++){
  GtkWidget *w=g_list_model_get_item(windows,i);
  if(!strcmp(G_OBJECT_TYPE_NAME(w),"NautilusWindow")){window=w;command();FILE *f=fopen(g_getenv("QI_LAYOUT_DUMP"),"w");if(f){visit(w,f,0);fclose(f);}g_object_unref(w);break;}
  g_object_unref(w);
 }
 return ticks<100 ? G_SOURCE_CONTINUE:G_SOURCE_REMOVE;
}
__attribute__((constructor)) static void init(void){char exe[4096];ssize_t n=readlink("/proc/self/exe",exe,sizeof(exe)-1);if(n<0)return;exe[n]=0;if(strstr(exe,".nautilus-wrapped"))g_timeout_add(500,probe,NULL);}
