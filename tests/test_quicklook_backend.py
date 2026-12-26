import importlib.util,json,os,struct,subprocess,sys,tempfile,threading,unittest,zipfile,zlib
from pathlib import Path
from unittest.mock import patch
QUICKLOOK=Path(__file__).resolve().parents[1]/'shell/src/quicklook';sys.path.insert(0,str(QUICKLOOK))
spec=importlib.util.spec_from_file_location('quicklook_backend',QUICKLOOK/'backend.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
class QuickLookBackendTests(unittest.TestCase):
 def test_focus_uses_native_eval_without_importing_dock(self):
  with patch.object(b.subprocess,'run') as run,patch.object(b,'emit') as emit:
   b.focus_preview('0xabc123')
   args=run.call_args.args[0]
   self.assertEqual(args[:2],['hyprctl','eval'])
   self.assertIn('hl.dispatch(hl.dsp.focus',args[2])
   self.assertIn('address:0xabc123',args[2])
   emit.assert_called_once_with('focused',address='0xabc123')
  for address in ['0x','bad','0xabc;exit']:
   with self.assertRaises(ValueError):b.focus_preview(address)

 def test_preview_cache_invalidates_changed_file(self):
  with tempfile.TemporaryDirectory() as folder:
   p=Path(folder)/'preview.txt';p.write_text('first')
   first=b.describe(str(p));self.assertEqual(first,b.describe(str(p)))
   p.write_text('different content');third=b.describe(str(p))
   self.assertEqual((third['size'],third['text']),(17,'different content'))

 def test_pipe_neither_opened_nor_copied(self):
  # Opening one waits for a writer that never comes, so the work runs in a process that can be stopped.
  with tempfile.TemporaryDirectory() as folder:
   for name in ['picture.png','notes.txt','no-suffix']:os.mkfifo(Path(folder)/name)
   script="""import importlib.util,json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1]);spec=importlib.util.spec_from_file_location('backend',sys.argv[1]+'/backend.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
root=Path(sys.argv[2]);(root/'target').mkdir();kinds=[b.describe(str(p))['kind'] for p in sorted(root.iterdir()) if p.is_fifo()]
try:b.transfer([str(root/'notes.txt')],str(root/'target'));copied=True
except ValueError:copied=False
print(json.dumps([kinds,copied,len(list((root/'target').iterdir()))]))"""
   result=subprocess.run([sys.executable,'-c',script,str(QUICKLOOK),folder],capture_output=True,text=True,timeout=20)
   self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(json.loads(result.stdout),[['info']*3,False,0])
 def test_preview_does_not_wait_for_file_work(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);(root/'bin').mkdir();program=root/'bin/ffmpeg'
   program.write_text('#!/bin/sh\nexec sleep 20\n');program.chmod(0o755)
   for name in ['a.wav','b.wav','note.txt']:(root/name).write_text(name)
   env=dict(os.environ,PATH=f"{root/'bin'}:{os.environ['PATH']}",HOME=folder,XDG_RUNTIME_DIR=folder,DBUS_SESSION_BUS_ADDRESS='unix:path='+folder+'/none')
   worker=subprocess.Popen([sys.executable,str(QUICKLOOK/'backend.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,env=env)
   guard=threading.Timer(15,worker.kill);guard.start() # A missing answer ends the read below.
   try:
    for name in ['a.wav','b.wav']:worker.stdin.write(json.dumps({'action':'trim','path':str(root/name),'start':0,'end':1})+'\n')
    worker.stdin.write(json.dumps({'action':'inspect','id':7,'path':str(root/'note.txt')})+'\n');worker.stdin.flush()
    answers=[]
    for line in worker.stdout:
     answers.append(json.loads(line))
     if answers[-1].get('id')==7 and answers[-1].get('data',{'complete':True}).get('complete'):break # Name and size come first.
    self.assertEqual(answers[-1].get('data',{}).get('text'),'note.txt',answers[-2:])
   finally:guard.cancel();worker.kill();worker.wait();worker.stdin.close();worker.stdout.close()
 def test_impossible_picture_is_refused_with_a_reason(self):
  with tempfile.TemporaryDirectory() as folder:
   def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
   p=Path(folder)/'huge.png';p.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',60000,60000,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(bytes(99))))
   # 14 GB when unpacked. The window then shows the icon and says why, with everything else still possible.
   shown=b.describe(str(p));self.assertEqual((shown['kind'],shown['message']),('info','This picture is too large to preview.'))

 def test_local_uri_and_text_limits(self):
  with tempfile.TemporaryDirectory() as folder:
   p=Path(folder)/'space # á.txt';p.write_text('Hello preview')
   self.assertEqual(b.local_path(p.as_uri()),p)
   self.assertEqual(b.describe(p.as_uri())['text'],'Hello preview')
   p.write_text('a'*(b.SHOWN_TEXT+8));self.assertIn('truncated',b.describe(str(p))['text'])
  for uri in ['https://example.org/a','file://remote/tmp/a','relative.txt']:
   with self.assertRaises(ValueError):b.local_path(uri)
 def test_text_is_never_too_long_to_lay_out(self):
  with tempfile.TemporaryDirectory() as folder:
   def preview(name,text):
    p=Path(folder)/name;p.write_text(text,encoding='utf-8');return b.describe(str(p))
   plain=preview('plain.md','# Title\n\nSome words. '*100)
   self.assertEqual((plain['text'],plain['unbroken']),('# Title\n\nSome words. '*100,False))
   picture=preview('picture.md','Before\n![x](data:image/png;base64,'+'iVBORw0K'*9000+')\nAfter')
   self.assertTrue(picture['unbroken']);self.assertTrue(picture['text'].endswith('After'))
   chinese=preview('chinese.md','漢字仮名交じり文'*1500);self.assertFalse(chinese['unbroken']);self.assertNotIn('truncated',chinese['text'])
   self.assertLess(len(preview('line.json','"漢字": "x", '*90000)['text']),b.SHOWN_MIXED_TEXT+100)
   self.assertLessEqual(len(preview('long.txt','word '*300000)['text']),b.SHOWN_TEXT+100)
 def test_text_cut_inside_a_character_is_still_text(self):
  with tempfile.TemporaryDirectory() as folder:
   p=Path(folder)/'long.md';p.write_text('a'+'é'*b.SHOWN_TEXT,encoding='utf-8')
   self.assertEqual(b.describe(str(p))['kind'],'text')
   p.write_bytes('é'.encode()*20+b'\xc3');self.assertEqual(b.describe(str(p))['kind'],'binary')
 def test_copy_move_collision_and_link(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);src=root/'source';dst=root/'target';src.mkdir();dst.mkdir();p=src/'sample.txt';p.write_text('preserve me');(dst/p.name).write_text('existing')
   outputs=b.transfer([p.as_uri()],str(dst));self.assertEqual((dst/'sample.txt').read_text(),'existing');self.assertEqual(Path(outputs[0]).read_text(),'preserve me');self.assertTrue(p.exists())
   outputs=b.transfer([str(p)],str(dst),'move');self.assertFalse(p.exists());self.assertEqual(Path(outputs[0]).read_text(),'preserve me')
   f=src/'folder';f.mkdir();(f/'inside').write_text('contents')
   output=b.transfer([str(f)],str(dst),'link')[0];self.assertTrue(Path(output).is_symlink())
   with self.assertRaises(ValueError):b.transfer([str(src)],str(f))
 def test_same_folder_copy_duplicates_but_move_preserves_path(self):
  with tempfile.TemporaryDirectory() as folder:
   p=Path(folder)/'existing.txt';p.write_text('original')
   copied=b.transfer([str(p)],folder,'copy');self.assertNotEqual(copied,[str(p)]);self.assertEqual(p.read_text(),'original')
   self.assertEqual(b.transfer([str(p)],folder,'move'),[str(p)])
 def test_rotate_saves_copy_without_overwrite(self):
  from PIL import Image
  with tempfile.TemporaryDirectory() as folder:
   original=Path(folder)/'photo.png';Image.new('RGB',(60,40),'red').save(original);before=original.read_bytes()
   a=b.rotate_copy(str(original),-90);c=b.rotate_copy(str(original),-90)
   self.assertNotEqual(a,c);self.assertEqual(original.read_bytes(),before)
   with Image.open(a) as image:self.assertEqual(image.size,(40,60))
 def test_file_menu_rename_and_duplicate_do_not_overwrite(self):
  from gi.repository import GLib
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);source=root/'before.txt';source.write_text('original');other=root/'occupied.txt';other.write_text('preserve')
   with self.assertRaises(GLib.Error):b.file_operation('rename',[str(source)],'occupied.txt')
   self.assertEqual(source.read_text(),'original');self.assertEqual(other.read_text(),'preserve')
   for name in ['../escape','.','', 'a/b']:
    with self.assertRaises(ValueError):b.file_operation('rename',[str(source)],name)
   result=b.file_operation('rename',[str(source)],'after # á.txt');target=Path(result['paths'][0]);self.assertFalse(source.exists());self.assertEqual(target.read_text(),'original');self.assertEqual(result['changes'],[{'old':str(source),'new':str(target)}])
   duplicated=b.file_operation('duplicate',[str(target)]);self.assertNotEqual(duplicated['paths'],[str(target)]);self.assertEqual(Path(duplicated['paths'][0]).read_text(),'original')
 def test_permanent_delete_rejects_files_outside_trash(self):
  with tempfile.TemporaryDirectory() as folder:
   file=Path(folder)/'keep.txt';file.write_text('preserved')
   for value in [str(file),file.as_uri(),'trash:///../keep.txt','trash:///']:
    with self.assertRaises(ValueError):b.file_operation('delete',[value])
   self.assertEqual(file.read_text(),'preserved')
 def test_paste_uses_file_clipboard_and_preserves_existing_targets(self):
  import types
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);dest=root/'destination';dest.mkdir();source=root/'one # á.txt';source.write_text('copy');(dest/source.name).write_text('existing')
   content=('copy\n'+source.as_uri()+'\n').encode()
   with patch.object(b.subprocess,'run',return_value=types.SimpleNamespace(returncode=0,stdout=content)):
    result=b.file_operation('paste',[],destination=str(dest))
   self.assertEqual(source.read_text(),'copy');self.assertEqual((dest/source.name).read_text(),'existing');self.assertEqual(Path(result['paths'][0]).read_text(),'copy')
 def test_archive_preview_never_extracts(self):
  with tempfile.TemporaryDirectory() as folder:
   p=Path(folder)/'archive.zip'
   with zipfile.ZipFile(p,'w') as archive:archive.writestr('../outside','content')
   result=b.describe(str(p));self.assertEqual(result['kind'],'archive');self.assertEqual(result['entries'][0]['name'],'../outside');self.assertFalse((Path(folder)/'outside').exists())
 def test_docx_text_and_binary(self):
  with tempfile.TemporaryDirectory() as folder:
   p=Path(folder)/'document.docx'
   with zipfile.ZipFile(p,'w') as archive:archive.writestr('word/document.xml','<document><p>Quick Look document</p></document>')
   self.assertIn('Quick Look document',b.describe(str(p))['text'])
   p=Path(folder)/'binary';p.write_bytes(b'\0\xff\0');self.assertEqual(b.describe(str(p))['kind'],'binary')
class QuickLookAssociationTests(unittest.TestCase):
 def test_external_app_never_returns_quicklook_default(self):
  import sys,json,types
  from mime_types import external_app,DESKTOP_ID
  class App:
   def __init__(self,key):self.key=key
   def get_id(self):return self.key
  quicklook=App(DESKTOP_ID);editor=App('editor.desktop')
  fake=types.SimpleNamespace(AppInfo=types.SimpleNamespace(get_default_for_type=lambda *_:quicklook,get_all_for_type=lambda *_:[quicklook,editor]),DesktopAppInfo=types.SimpleNamespace(new=lambda key:editor if key=='editor.desktop' else None))
  with tempfile.TemporaryDirectory() as folder,patch.dict(sys.modules,{'gi.repository':types.SimpleNamespace(Gio=fake)}),patch.object(Path,'home',return_value=Path(folder)):
   self.assertIs(external_app('text/plain'),editor)
 def test_skip_current_legacy_and_renamed_preview_handlers(self):
  from mime_types import external_app
  import types,sys,json
  def app(key,exe):
   return types.SimpleNamespace(get_id=lambda:key,get_executable=lambda:exe)
  old=app('lickintosh-quicklook.desktop','legacy')
  alias=app('custom.desktop','/bin/quickintosh-quicklook')
  editor=app('editor.desktop','editor')
  handlers=[old,alias,editor]
  fake=types.SimpleNamespace(AppInfo=types.SimpleNamespace(get_default_for_type=lambda *_:old,get_all_for_type=lambda *_:handlers),
                             DesktopAppInfo=types.SimpleNamespace(new=lambda _:alias))
  with tempfile.TemporaryDirectory() as folder,patch.dict(sys.modules,{'gi.repository':types.SimpleNamespace(Gio=fake)}),patch.object(Path,'home',return_value=Path(folder)):
   previous=Path(folder)/'.local/state/quickintosh/desktop-profile/previous-openers.json'
   previous.parent.mkdir(parents=True)
   previous.write_text(json.dumps({'image/png':'custom.desktop'}))
   self.assertIs(external_app('image/png'),editor)
   handlers.pop()
   self.assertIsNone(external_app('image/png'))
 def test_rotate_pdf_page_beside_document(self):
  from PIL import Image
  with tempfile.TemporaryDirectory() as tmp:
   folder=Path(tmp)
   cache=folder/'cache';cache.mkdir()
   preview=cache/'hash.png';Image.new('RGB',(12,7)).save(preview)
   document=folder/'example.pdf';document.write_bytes(b'original')
   target=Path(b.rotate_copy(preview.as_uri(),-90,str(document),3))
   self.assertEqual(target,folder/'example page 3 rotated.png')
   with Image.open(target) as output:self.assertEqual(output.size,(7,12))
   self.assertEqual(document.read_bytes(),b'original')
 def test_default_opener_encodes_selection_for_quickshell_cli(self):
  import sys,types,json,base64
  spec=importlib.util.spec_from_file_location('quicklook_opener',Path(__file__).resolve().parents[1]/'shell/src/quicklook/open.py');opener=importlib.util.module_from_spec(spec);spec.loader.exec_module(opener)
  fake=types.SimpleNamespace(content_type_guess=lambda *_:('text/plain',False))
  with tempfile.TemporaryDirectory() as folder,patch.dict(sys.modules,{'gi.repository':types.SimpleNamespace(Gio=fake)}):
   paths=[Path(folder)/'file [one] # á.txt',Path(folder)/'file two.txt']
   for path in paths:path.write_text('test')
   with patch.object(opener.subprocess,'run',return_value=types.SimpleNamespace(returncode=0,stdout='opened\n')) as call:
    self.assertEqual(opener.main([str(path) for path in paths]),0)
    command=call.call_args.args[0];self.assertEqual(command[1:5],['ipc','call','quicklook','openFiles'])
    self.assertEqual(json.loads(base64.b64decode(command[-1])),[str(path) for path in paths])
 def test_supported_types_exclude_programs_and_directories(self):
  from mime_types import compatible_mime
  for mime in ['image/png','video/mp4','application/pdf','text/x-python','application/zip']:
   self.assertTrue(compatible_mime(mime))
  for mime in ['application/x-executable','application/x-desktop','inode/directory']:
   self.assertFalse(compatible_mime(mime))

if __name__=='__main__' :unittest.main()
