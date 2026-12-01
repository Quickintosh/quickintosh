"""Exercise patched Nautilus recent-file resolution against a real isolated trash."""
from pathlib import Path
import os,shlex,shutil,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
def function(text,name):
 start=text.index('static '+('gboolean' if name=='can_trash_all' else 'void')+'\n'+name+' (')
 body=text.index('{',start);depth=0
 for i in range(body,len(text)):
  if text[i]=='{':depth+=1
  elif text[i]=='}':
   depth-=1
   if not depth:return text[start:i+1]
 raise AssertionError(name)
@unittest.skipUnless(os.getenv('QUICKINTOSH_NAUTILUS_SOURCE') and shutil.which('cc'),'Nautilus source required')
class RecentTrash(unittest.TestCase):
 def test_recent_original_and_history_removal_are_separate(self):
  with tempfile.TemporaryDirectory(prefix='qi-recent-trash-') as td:
   root=Path(td);(root/'src').mkdir();shutil.copy(Path(os.environ['QUICKINTOSH_NAUTILUS_SOURCE'])/'nautilus-files-view.c',root/'src')
   subprocess.run(['patch','-s','-p1','-i',str(ROOT/'modules/quickintosh/finder/recent-trash.patch')],cwd=td,check=True)
   text=(root/'src/nautilus-files-view.c').read_text()
   code=r'''
#include <gio/gio.h>
#include <assert.h>
typedef struct {GFile *actual,*reference;gboolean recent;} NautilusFile;
typedef struct {gboolean selection_was_removed;} NautilusFilesView;
typedef void (*NautilusDeleteCallback)(void);
static const char *original;static gboolean history_only;static int calls;
static void file_free(NautilusFile*f){g_object_unref(f->actual);g_object_unref(f->reference);g_free(f);}
G_DEFINE_AUTOPTR_CLEANUP_FUNC(NautilusFile,file_free)
static GList *nautilus_files_view_get_selection_for_file_transfer(NautilusFilesView*v){
 NautilusFile*f=g_new0(NautilusFile,1);f->recent=TRUE;f->actual=g_file_new_for_path(original);f->reference=g_file_new_for_uri("recent:///fixture");return g_list_prepend(NULL,f);
}
static int nautilus_file_is_in_recent(NautilusFile*f){return f->recent;}
static GFile *nautilus_file_get_activation_location(NautilusFile*f){return g_object_ref(f->actual);}
static GFile *nautilus_file_get_location(NautilusFile*f){return g_object_ref(f->reference);}
static int nautilus_file_can_trash(NautilusFile*f){return !f->recent;}
static void *nautilus_files_view_get_containing_window(NautilusFilesView*v){return NULL;}
static void trash_or_delete_done_cb(void){}
static void nautilus_file_operations_trash_or_delete_async(GList*files,void*w,void*c,NautilusDeleteCallback cb,NautilusFilesView*v){
 assert(g_list_length(files)==1);GFile*f=files->data;calls++;
 if(history_only){assert(g_file_has_uri_scheme(f,"recent"));assert(g_file_test(original,G_FILE_TEST_EXISTS));}
 else {GError*e=NULL;assert(g_file_is_native(f));assert(g_file_trash(f,NULL,&e));assert(e==NULL);}
}
'''
   code+=function(text,'can_trash_all')+'\n'+function(text,'trash_or_delete_selected_files')+r'''
int main(int argc,char**argv){
 original=argv[1];NautilusFilesView view={0};
 GList*selection=nautilus_files_view_get_selection_for_file_transfer(&view);assert(can_trash_all(selection));g_list_free_full(selection,(GDestroyNotify)file_free);
 history_only=TRUE;trash_or_delete_selected_files(&view,FALSE);assert(calls==1);assert(g_file_test(original,G_FILE_TEST_EXISTS));
 view.selection_was_removed=FALSE;history_only=FALSE;trash_or_delete_selected_files(&view,TRUE);assert(calls==2);assert(!g_file_test(original,G_FILE_TEST_EXISTS));
 trash_or_delete_selected_files(&view,TRUE);assert(calls==2);
 return 0;
}
'''
   (root/'test.c').write_text(code);file=root/'original.txt';file.write_text('recoverable contents')
   flags=shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','gio-2.0'],text=True))
   subprocess.run(['cc',str(root/'test.c'),'-o',str(root/'test'),*flags],check=True,capture_output=True)
   env=dict(os.environ,HOME=td,XDG_DATA_HOME=td+'/data',XDG_CONFIG_HOME=td+'/config',XDG_CACHE_HOME=td+'/cache')
   subprocess.run([str(root/'test'),str(file)],env=env,check=True)
   self.assertEqual((root/'data/Trash/files/original.txt').read_text(),'recoverable contents')
   self.assertIn('NAUTILUS_FILES_VIEW (user_data), TRUE',text)
   self.assertIn('NAUTILUS_FILES_VIEW (user_data), FALSE',text)
if __name__=='__main__':unittest.main()
