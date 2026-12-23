import tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shell/src/capture'))
from backend import save_png,filename,Worker
class CaptureTests(unittest.TestCase):
 def test_single_output_freezes_before_cleanup_and_layout_queries(self):
  import json
  for mode in ('fullscreen','region','window','annotate','ocr','scroll'):
   with self.subTest(mode=mode),tempfile.TemporaryDirectory() as directory:
    root=Path(directory);worker=Worker(root);previous=root/'old.png';previous.touch()
    calls=[]
    def capture(args,**kwargs):
     calls.append(args[0])
     self.assertTrue(previous.exists())
     self.assertEqual(args[args.index('-o')+1],'DP-1')
     Image.new('RGB',(80,60),'blue').save(args[-1])
    def read(args):
     calls.append(args[1])
     return json.dumps({'monitors':[dict(name='DP-1',width=80,height=60,x=0,y=0)],
                        'cursorpos':dict(x=5,y=7),'clients':[]}[args[1]])
    with patch('backend.run',side_effect=capture),patch('backend.output',side_effect=read),patch('backend.copy_png') as copy,patch('backend.emit') as emit:
     worker.command(dict(action='prepare',mode=mode,singleOutput='DP-1'))
    self.assertFalse(previous.exists())
    self.assertEqual(emit.call_args.kwargs['monitor'],'DP-1')
    if mode=='fullscreen':
     self.assertEqual(calls,['grim'])
     self.assertTrue(Path(copy.call_args.args[0]).exists())
    else:
     self.assertEqual(calls[0],'grim')
     self.assertEqual(emit.call_args.args,('prepared',))
     self.assertEqual(worker.frame.getpixel((0,0)),(0,0,255))
     self.assertTrue(Path(worker.meta['path']).exists())
 def test_multiple_outputs_still_follow_pointer_on_rotated_display(self):
  import json
  monitors=[dict(name='main',x=0,y=0,width=1920,height=1080,focused=True),
            dict(name='left',x=-720,y=0,width=1920,height=1080,transform=1,scale=1.5)]
  with tempfile.TemporaryDirectory() as directory:
   replies={'monitors':monitors,'cursorpos':dict(x=-700,y=1200)}
   with patch('backend.output',side_effect=lambda args:json.dumps(replies[args[1]])),patch('backend.run') as run,patch('backend.copy_png'),patch('backend.emit') as emit:
    Worker(directory).capture(dict(mode='fullscreen',singleOutput=''))
   args=run.call_args.args[0]
   self.assertEqual(args[args.index('-o')+1],'left')
   self.assertEqual(emit.call_args.kwargs['monitor'],'left')
 def test_worker_cancel_reaps_capture_process_group(self):
  import os,sys,subprocess,time,signal
  with tempfile.TemporaryDirectory() as directory:
   marker=Path(directory)/'pids'
   child="import os,subprocess,time;from pathlib import Path;p=subprocess.Popen(['sleep','30']);Path("+repr(str(marker))+").write_text(str(os.getpid())+' '+str(p.pid));time.sleep(30)"
   parent="import sys,signal;sys.path.insert(0,"+repr(str(Path(__file__).resolve().parents[1]/'shell/src/capture'))+");from backend import run;signal.signal(signal.SIGTERM,lambda *_:sys.exit(0));run([sys.executable,'-c',"+repr(child)+"])"
   process=subprocess.Popen([sys.executable,'-c',parent])
   try:
    deadline=time.monotonic()+5
    while not marker.exists() and time.monotonic()<deadline:time.sleep(.02)
    self.assertTrue(marker.exists())
    pids=[int(value) for value in marker.read_text().split()]
    process.terminate();process.wait(timeout=3)
    def running(pid):
     try:return Path('/proc/'+str(pid)+'/stat').read_text().split(') ',1)[1].split()[0]!='Z'
     except FileNotFoundError:return False
    self.assertFalse(any(running(pid) for pid in pids),pids)
   finally:
    if process.poll() is None:process.kill();process.wait()
 def test_shell_scale_keeps_pixels_window_rectangles_and_cursor_aligned(self):
  import json
  with tempfile.TemporaryDirectory() as private:
   worker=Worker(private)
   def read(command):
    if command[1]=='monitors':return json.dumps([dict(name='test',width=1920,height=1080,scale=1,x=100,y=50,focused=True,activeWorkspace={'id':1},specialWorkspace={'id':0})])
    if command[1]=='cursorpos':return json.dumps(dict(x=400,y=350))
    return json.dumps([dict(at=[250,200],size=[600,450],workspace={'id':1},mapped=True,hidden=False)])
   def capture(command,**kwargs):Image.new('RGB',(1920,1080),'blue').save(command[-1])
   with patch.dict('os.environ',{'QT_SCALE_FACTOR':'1.5'}),patch('backend.output',side_effect=read),patch('backend.run',side_effect=capture),patch('backend.emit'):
    worker.capture(dict(mode='region',config={}))
   self.assertEqual(worker.frame.size,(1920,1080))
   self.assertEqual((worker.meta['width'],worker.meta['height']),(1280,720))
   self.assertEqual(worker.meta['factor'],1.5)
   self.assertEqual((worker.meta['cursorX'],worker.meta['cursorY']),(200,200))
   self.assertEqual(worker.meta['windows'],[dict(x=100,y=100,w=400,h=300)])
 def test_window_targets_use_named_special_workspace_addresses(self):
  import json
  with tempfile.TemporaryDirectory() as private:
   worker=Worker(private)
   special={'address':'special:public','name':'special:public','type':'special'}
   monitor=dict(name='test',width=800,height=600,x=0,y=0,focused=True,activeWorkspace={'id':1},specialWorkspace=special)
   clients=[
    dict(at=[20,20],size=[100,100],workspace={'id':1}),
    dict(at=[50,50],size=[200,200],workspace=special),
    dict(at=[60,60],size=[300,300],workspace={'address':'special:right','type':'special'}),
   ]
   replies={'monitors':[monitor],'cursorpos':{'x':100,'y':100},'clients':clients}
   def read(command):return json.dumps(replies[command[1]])
   def capture(command,**kwargs):Image.new('RGB',(800,600),'blue').save(command[-1])
   with patch.dict('os.environ',{'QT_SCALE_FACTOR':'1'}),patch('backend.output',side_effect=read),patch('backend.run',side_effect=capture),patch('backend.emit'):
    worker.capture(dict(mode='region',config={}))
   self.assertEqual(worker.meta['windows'],[dict(x=50,y=50,w=200,h=200),dict(x=20,y=20,w=100,h=100)])
 def test_save_does_not_overwrite_and_templates_are_safe(self):
  with tempfile.TemporaryDirectory() as directory:
   src=Path(directory)/'source.png';Image.new('RGB',(31,19),'red').save(src)
   config=dict(directory=directory,filenameTemplate='../test_{w}_{h}.png')
   a=save_png(src,config,'region');b=save_png(src,config,'region')
   self.assertNotEqual(a,b);self.assertEqual(Path(a).parent,Path(directory));
   with Image.open(a) as image:self.assertEqual(image.size,(31,19))
   with Image.open(b) as image:self.assertEqual(image.getpixel((0,0)),(255,0,0))
 def test_markup_prepares_private_copy_and_preserves_original(self):
  import json,hashlib
  with tempfile.TemporaryDirectory() as directory,tempfile.TemporaryDirectory() as private:
   source=Path(directory)/'Original.png';Image.new('RGB',(640,420),'#4089c0').save(source);before=source.read_bytes();worker=Worker(private)
   monitors=json.dumps([dict(name='test',width=1920,height=1080,scale=1,focused=True)])
   with patch('backend.output',return_value=monitors),patch('backend.emit') as emit:worker.command(dict(action='editImage',path=source.as_uri()))
   self.assertEqual(source.read_bytes(),before);self.assertEqual(worker.frame.size,(1920,1080));self.assertEqual(worker.meta['editSelection']['w'],640)
   self.assertTrue(Path(worker.meta['path']).is_relative_to(private));self.assertEqual(worker.meta['filename'],'Original annotated.png');self.assertEqual(emit.call_args.args[0],'prepared')
 def test_worker_rejects_files_outside_its_private_directory(self):
  with tempfile.TemporaryDirectory() as directory:
   w=Worker(directory)
   with self.assertRaises(ValueError):w.owned('/etc/passwd')
 def test_prune_preserves_pinned_images(self):
  with tempfile.TemporaryDirectory() as directory:
   w=Worker(directory);pin=Path(directory)/'pin.png';temp=Path(directory)/'temp.png';pin.write_bytes(b'pinned');temp.write_bytes(b'temporary');w.pins.add(str(pin));w.prune();self.assertTrue(pin.exists());self.assertFalse(temp.exists())
 def test_review_does_not_replace_clipboard(self):
  with tempfile.TemporaryDirectory() as directory:
   source=Path(directory)/'text.png';Image.new('RGB',(80,40),'white').save(source)
   worker=Worker(directory)
   with patch('backend.output',return_value='Text'),patch('backend.copy_data') as copy,patch('backend.emit') as emit:
    worker.command(dict(action='finish',kind='ocrReview',path=str(source),config={}))
    copy.assert_not_called()
    emit.assert_called_once_with('result',title='Text Capture',text='Text')
 def test_ocr_copies_and_completes_without_a_result_window(self):
  with tempfile.TemporaryDirectory() as directory:
   source=Path(directory)/'text.png';Image.new('RGB',(80,40),'white').save(source)
   worker=Worker(directory)
   with patch('backend.output',return_value='Recognized example text'),patch('backend.copy_data') as copy,patch('backend.emit') as emit:
    worker.command(dict(action='finish',kind='ocr',path=str(source),config={}))
    copy.assert_called_once_with(text='Recognized example text')
    emit.assert_called_once_with('complete',action='ocr',saved='')
 def test_screenshot_has_one_completion_and_no_duplicate_notification(self):
  with tempfile.TemporaryDirectory() as directory:
   source=Path(directory)/'source.png';Image.new('RGB',(80,40),'blue').save(source)
   worker=Worker(directory)
   with patch('backend.copy_png'),patch('backend.notify') as notify,patch('backend.emit') as emit:
    worker.command(dict(action='finish',kind='copy',path=str(source),config={'autoSave':True,'directory':str(Path(directory)/'Desktop')}))
    notify.assert_not_called();self.assertEqual(emit.call_count,1)
    self.assertEqual(emit.call_args.args,('complete',));self.assertTrue(Path(emit.call_args.kwargs['saved']).is_file())
 def test_raw_export_crops_exact_pixels_and_preserves_png(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);worker=Worker(root);worker.session='fast';worker.frame=Image.new('RGB',(120,80),'blue');worker.frame.putpixel((20,10),(255,0,0));source=root/'frame.png';worker.frame.save(source);worker.meta={'factor':2,'path':str(source)}
   with patch('backend.copy_png'),patch('backend.emit') as emit:
    worker.command(dict(action='finishRaw',kind='save',box=[10,5,30,20],width=30,height=20,config={'directory':str(root/'saved')}))
   with Image.open(emit.call_args.kwargs['saved']) as result:
    self.assertEqual(result.size,(60,40));self.assertEqual(result.getpixel((0,0)),(255,0,0))
 def test_full_frame_export_reuses_source_and_validates_bounds(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);worker=Worker(root);worker.session='fast';worker.frame=Image.new('RGB',(120,80),'blue');source=root/'frame.png';worker.frame.save(source);worker.meta={'factor':1,'path':str(source)}
   with patch('backend.copy_png') as copy,patch('backend.emit'):
    worker.command(dict(action='finishRaw',kind='copy',box=[0,0,120,80],config={}))
    self.assertEqual(Path(copy.call_args.args[0]),source)
   for box in [[0,0,-1,2],[0,0,float('nan'),2],[130,0,20,20]]:
    with self.assertRaises(ValueError):worker.command(dict(action='finishRaw',box=box))
 def test_monitor_editor_prepares_full_frame_without_copying_or_saving(self):
  import json
  with tempfile.TemporaryDirectory() as directory:
   worker=Worker(Path(directory))
   def read(command):
    if command[1]=='monitors':return json.dumps([dict(name='test',width=800,height=600,scale=1,x=0,y=0,focused=True)])
    if command[1]=='cursorpos':return json.dumps(dict(x=20,y=20))
    if command[1]=='clients':return '[]'
    raise AssertionError(command)
   def capture(command,**kwargs):Image.new('RGB',(800,600),'blue').save(command[-1])
   with patch('backend.output',side_effect=read),patch('backend.run',side_effect=capture),patch('backend.copy_png') as copy,patch('backend.save_png') as save,patch('backend.emit') as emit:
    worker.capture(dict(mode='monitorEdit',config={'autoSave':True}))
   copy.assert_not_called();save.assert_not_called()
   self.assertEqual(emit.call_args.args[0],'prepared');self.assertEqual(emit.call_args.kwargs['mode'],'monitorEdit')
   self.assertEqual(worker.frame.size,(800,600))
   qml=(Path(__file__).resolve().parents[1]/'shell/src/capture/CaptureWindow.qml').read_text()
   self.assertIn("['annotate','recordFull','monitorEdit'].includes(CaptureState.mode)",qml)
 def test_fullscreen_reuses_grim_png_without_enumerating_windows(self):
  import json
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);worker=Worker(root)
   def read(command):
    if command[1]=='monitors':return json.dumps([dict(name='test',width=800,height=600,scale=1,x=0,y=0,focused=True)])
    if command[1]=='cursorpos':return json.dumps(dict(x=20,y=20))
    raise AssertionError('Full-display capture should not enumerate clients')
   def capture(command,**kwargs):Image.new('RGB',(800,600),'blue').save(command[-1])
   with patch('backend.output',side_effect=read),patch('backend.run',side_effect=capture),patch('backend.copy_png') as copy,patch('backend.emit') as emit:
    worker.capture(dict(mode='fullscreen',config={'directory':str(root/'saved'),'autoSave':True}))
   self.assertIsNone(worker.frame)
   self.assertEqual(emit.call_args.kwargs['action'],'fullscreen')
   self.assertEqual(Path(emit.call_args.kwargs['saved']).read_bytes(),Path(copy.call_args.args[0]).read_bytes())
 def test_screenshot_cursor_is_optional_and_copy_does_not_save_by_default(self):
  import json
  for cursor in [False,True]:
   with self.subTest(cursor=cursor),tempfile.TemporaryDirectory() as directory:
    root=Path(directory);(root/'cache').mkdir();worker=Worker(root/'cache')
    def read(command):
     if command[1]=='monitors':return json.dumps([dict(name='test',width=800,height=600,scale=1,x=0,y=0,focused=True)])
     if command[1]=='cursorpos':return json.dumps(dict(x=20,y=20))
     raise AssertionError(command)
    def capture(command,**kwargs):Image.new('RGB',(800,600),'blue').save(command[-1])
    with patch('backend.output',side_effect=read),patch('backend.run',side_effect=capture) as run,patch('backend.copy_png') as copy,patch('backend.emit') as emit:
     worker.capture(dict(mode='fullscreen',config={'directory':str(root/'saved'),'screenshotCursor':cursor}))
    self.assertEqual('-c' in run.call_args.args[0],cursor)
    copy.assert_called_once();self.assertEqual(emit.call_args.kwargs['saved'],'');self.assertFalse((root/'saved').exists())
 def test_region_copy_without_autosave_leaves_no_saved_file(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);worker=Worker(root);worker.session='copied'
   source=root/'copied.png';Image.new('RGB',(60,40),'blue').save(source)
   with patch('backend.copy_png') as copy,patch('backend.emit') as emit:
    worker.command(dict(action='finish',kind='copy',path=str(source),config={'directory':str(root/'saved'),'autoSave':False}))
   copy.assert_called_once();self.assertEqual(emit.call_args.kwargs['saved'],'');self.assertFalse((root/'saved').exists())
 def test_annotated_bmp_is_encoded_as_lossless_png_in_worker(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);worker=Worker(root);worker.session='annotated'
   bitmap=root/'export.bmp';image=Image.new('RGB',(60,40),'blue');image.putpixel((20,10),(255,0,0));image.save(bitmap)
   with patch('backend.copy_png') as copy,patch('backend.emit') as emit:
    worker.command(dict(action='finish',kind='save',path=str(bitmap),config={'directory':str(root/'saved')}))
   self.assertFalse(bitmap.exists())
   self.assertEqual(Path(copy.call_args.args[0]).suffix,'.png')
   with Image.open(emit.call_args.kwargs['saved']) as result:
    self.assertEqual(result.format,'PNG');self.assertEqual(result.size,(60,40));self.assertEqual(result.getpixel((20,10)),(255,0,0))
 def test_element_bounds_scale_and_fallback(self):
  from backend import element_box
  frame=Image.new('RGB',(240,180),'black')
  self.assertIsNone(element_box(frame,50,50,2))
  frame.paste('white',(50,60,170,130))
  self.assertEqual(element_box(frame,50,50,2),dict(x=25,y=30,w=60,h=35))
 def test_scroll_rejects_ambiguous_or_unrelated_content(self):
  from backend import scroll_shift
  a=Image.new('RGB',(100,90),'white')
  self.assertIsNone(scroll_shift(a,a))
  self.assertIsNone(scroll_shift(a,Image.new('RGB',a.size,'black')))
  self.assertIsNone(scroll_shift(a,Image.new('RGB',(80,90))))
 def test_scroll_crops_stitches_and_copies_once(self):
  with tempfile.TemporaryDirectory() as folder:
   directory=Path(folder)
   worker=Worker(directory)
   worker.session='demo'
   worker.meta=dict(factor=2,monitor='test')
   page=Image.effect_noise((200,270),90).convert('RGB')
   worker.frame=page.crop((0,0,200,200))
   with patch('backend.run',side_effect=lambda args,**kwargs:page.crop((0,70,200,270)).save(args[-1])),patch('backend.copy_png') as copy,patch('backend.emit'):
    worker.command(dict(action='scrollStart',box=[5,10,80,80]))
    worker.command(dict(action='scrollNext'))
    worker.command(dict(action='scrollFinish'))
    copy.assert_called_once()
    with Image.open(copy.call_args.args[0]) as result:
     self.assertEqual(result.size,(160,230))
     self.assertEqual(result.tobytes(),page.crop((10,20,170,250)).tobytes())
    self.assertIsNone(worker.scroll)
if __name__=='__main__':unittest.main()
