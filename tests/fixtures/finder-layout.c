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
  if(!strcmp(text,"scroll-top")){
   GtkWidget *view=find(window,"NautilusGridView",NULL),*scroller=view?find(view,"GtkScrolledWindow",NULL):NULL;
   if(scroller){GtkAdjustment *a=gtk_scrolled_window_get_vadjustment(GTK_SCROLLED_WINDOW(scroller));gtk_adjustment_set_value(a,gtk_adjustment_get_lower(a));}
  }
  if(!strcmp(text,"select-scroll")){
   GtkWidget *grid=find(window,"GtkGridView",NULL),*view=find(window,"NautilusGridView",NULL);
   if(grid){gtk_widget_grab_focus(grid);gtk_selection_model_select_item(gtk_grid_view_get_model(GTK_GRID_VIEW(grid)),0,TRUE);}
   GtkWidget *scroller=view?find(view,"GtkScrolledWindow",NULL):NULL;
   if(scroller){GtkAdjustment *a=gtk_scrolled_window_get_vadjustment(GTK_SCROLLED_WINDOW(scroller));gtk_adjustment_set_value(a,gtk_adjustment_get_upper(a)-gtk_adjustment_get_page_size(a));}
  }
  if(!strcmp(text,"undrop")){GtkWidget *view=find(window,"NautilusGridView",NULL);if(view)gtk_widget_unset_state_flags(view,GTK_STATE_FLAG_DROP_ACTIVE);}
  if(!strcmp(text,"plus") || !strcmp(text,"minus")){GtkWidget *button=find(window,"GtkButton",!strcmp(text,"plus")?"view.zoom-in":"view.zoom-out");if(button)g_signal_emit_by_name(button,"clicked");}
  if(!strcmp(text,"frame")){
   GdkPaintable *paintable=gtk_widget_paintable_new(window);
   GtkSnapshot *snapshot=gtk_snapshot_new();
   int width=gtk_widget_get_width(window),height=gtk_widget_get_height(window);
   gdk_paintable_snapshot(paintable,GDK_SNAPSHOT(snapshot),width,height);
   GskRenderNode *node=gtk_snapshot_free_to_node(snapshot);
   if(node){
    graphene_rect_t viewport=GRAPHENE_RECT_INIT(0,0,width,height);
    GdkTexture *texture=gsk_renderer_render_texture(gtk_native_get_renderer(GTK_NATIVE(window)),node,&viewport);
    if(texture){char *name=g_strconcat(g_getenv("QI_LAYOUT_DUMP"),".png",NULL);gdk_texture_save_to_png(texture,name);g_free(name);g_object_unref(texture);}
    gsk_render_node_unref(node);
   }
   g_object_unref(paintable);
  }
  g_free(text);
 }g_free(path);
}
static gboolean probe(gpointer unused){
 (void)unused;ticks++;
 GListModel *windows=gtk_window_get_toplevels();
 for(guint i=0;i<g_list_model_get_n_items(windows);i++){
  GtkWidget *w=g_list_model_get_item(windows,i);
  if(!strcmp(G_OBJECT_TYPE_NAME(w),"NautilusWindow")){window=w;command();char *next=g_strconcat(g_getenv("QI_LAYOUT_DUMP"),".next",NULL);FILE *f=fopen(next,"w");if(f){fprintf(f,"GSK_DEBUG=%s parent-marker=%s\n",g_getenv("GSK_DEBUG")?g_getenv("GSK_DEBUG"):"<unset>",g_getenv("QUICKINTOSH_FINDER_PARENT_GSK_DEBUG")?"present":"absent");visit(w,f,0);fclose(f);rename(next,g_getenv("QI_LAYOUT_DUMP"));}g_free(next);g_object_unref(w);break;}
  g_object_unref(w);
 }
 return ticks<400 ? G_SOURCE_CONTINUE:G_SOURCE_REMOVE;
}
__attribute__((constructor)) static void init(void){char exe[4096];ssize_t n=readlink("/proc/self/exe",exe,sizeof(exe)-1);if(n<0)return;exe[n]=0;if(strstr(exe,".nautilus-wrapped"))g_timeout_add(500,probe,NULL);}
