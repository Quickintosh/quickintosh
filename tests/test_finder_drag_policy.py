"""Compile Nautilus' actual patched action chooser against controlled file metadata."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

class FinderDragPolicy(unittest.TestCase):
 @unittest.skipUnless(os.environ.get('QUICKINTOSH_NAUTILUS_SOURCE') and shutil.which('cc'), 'Nautilus source and C compiler required')
 def test_local_move_and_special_destinations(self):
  text=(Path(os.environ['QUICKINTOSH_NAUTILUS_SOURCE'])/'nautilus-dnd.c').read_text()
  chooser=text[text.index('GdkDragAction\nnautilus_dnd_get_preferred_action'):text.index('\ngboolean\nnautilus_dnd_perform_drop')]
  fixture=r'''
#include <assert.h>
#include <stdbool.h>
#include <string.h>
#include <stddef.h>
typedef int gboolean;
typedef int GdkDragAction;
typedef struct {int native,trash;} GFile;
typedef struct {GFile location;int writable,directory,editable,archive,starred,can_star,deletable,fs;} NautilusFile;
typedef NautilusFile NautilusDirectory;
#define g_autoptr(T) T *
#define g_return_val_if_fail(c,v) do {if(!(c))return v;}while(0)
#define NAUTILUS_IS_FILE(p) ((p)!=NULL)
#define G_IS_FILE(p) ((p)!=NULL)
#define GDK_ACTION_COPY 1
#define GDK_ACTION_MOVE 2
#define SCHEME_TRASH "trash"
static NautilusFile source;
static GFile *nautilus_file_get_location(NautilusFile*f){return &f->location;}
static int g_file_equal(GFile*a,GFile*b){return a==b;}
static NautilusDirectory *nautilus_directory_get_for_file(NautilusFile*f){return f;}
static int nautilus_is_file_roller_installed(void){return 1;}
static int nautilus_file_is_archive(NautilusFile*f){return f->archive;}
static int nautilus_file_is_starred_location(NautilusFile*f){return f->starred;}
static void *nautilus_tag_manager_get(void){return NULL;}
static int nautilus_tag_manager_can_star_contents(void*m,GFile*f){return source.can_star;}
static int nautilus_file_is_directory(NautilusFile*f){return f->directory;}
static int nautilus_file_can_write(NautilusFile*f){return f->writable;}
static int nautilus_directory_is_editable(NautilusDirectory*f){return f->editable;}
static int nautilus_file_is_in_trash(NautilusFile*f){return f->location.trash;}
static int g_file_has_uri_scheme(GFile*f,const char*s){return f->trash;}
static NautilusFile *nautilus_file_get(GFile*f){return &source;}
static int check_same_fs(NautilusFile*a,NautilusFile*b){return a->fs&&a->fs==b->fs;}
static int source_is_deletable(GFile*f){return source.deletable;}
static int g_file_is_native(GFile*f){return f->native;}
'''
  cases=r'''
int main(void){
 NautilusFile target={.location={.native=1},.writable=1,.directory=1,.editable=1,.fs=1};
 source=(NautilusFile){.location={.native=1},.deletable=1,.fs=2};
 assert(nautilus_dnd_get_preferred_action(&target,&source.location)==GDK_ACTION_MOVE);
 source.fs=0;assert(nautilus_dnd_get_preferred_action(&target,&source.location)==GDK_ACTION_MOVE);
 source.location.native=0;assert(nautilus_dnd_get_preferred_action(&target,&source.location)==GDK_ACTION_COPY);
 source.fs=1;assert(nautilus_dnd_get_preferred_action(&target,&source.location)==GDK_ACTION_MOVE);
 source.deletable=0;assert(nautilus_dnd_get_preferred_action(&target,&source.location)==GDK_ACTION_COPY);
 target.archive=1;assert(nautilus_dnd_get_preferred_action(&target,&source.location)==GDK_ACTION_COPY);target.archive=0;
 target.location.trash=1;assert(nautilus_dnd_get_preferred_action(&target,&source.location)==GDK_ACTION_MOVE);target.location.trash=0;
 target.writable=0;assert(nautilus_dnd_get_preferred_action(&target,&source.location)==0);target.writable=1;
 target.starred=1;assert(nautilus_dnd_get_preferred_action(&target,&source.location)==0);
 source.can_star=1;assert(nautilus_dnd_get_preferred_action(&target,&source.location)==GDK_ACTION_COPY);target.starred=0;
 assert(nautilus_dnd_get_preferred_action(&target,NULL)==GDK_ACTION_COPY);
 assert(nautilus_dnd_get_preferred_action(&target,&target.location)==0);
 return 0;
}
'''
  with tempfile.TemporaryDirectory(prefix='qi-finder-drag-') as td:
   p=Path(td);(p/'policy.c').write_text(fixture+chooser+cases)
   subprocess.run(['cc','-std=c11',str(p/'policy.c'),'-o',str(p/'policy')],check=True,capture_output=True)
   subprocess.run([str(p/'policy')],check=True)
if __name__=='__main__':unittest.main()
