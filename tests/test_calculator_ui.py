"""Calculator controls, geometry and responsive layouts on private Hyprland.

Set QUICKINTOSH_TEST_CALCULATOR_COMPILED=1 to validate the generated artifact.
"""
from pathlib import Path
import os,json,shutil,subprocess,tempfile,time,signal,unittest
SOURCE=os.environ.get('QUICKINTOSH_TEST_SOURCE','');QS=os.environ.get('QUICKINTOSH_TEST_QS','')
RUNTIME=os.environ.get('QUICKINTOSH_TEST_PRIVATE_RUNTIME','');WAYLAND=os.environ.get('QUICKINTOSH_TEST_PRIVATE_WAYLAND','');SIGNATURE=os.environ.get('QUICKINTOSH_TEST_PRIVATE_HYPRLAND','')
ROOT=Path(__file__).resolve().parents[1]
@unittest.skipUnless(all((SOURCE,QS,RUNTIME,WAYLAND,SIGNATURE)),'Built source and private compositor required')
class CalculatorUI(unittest.TestCase):
 def test_modes_arithmetic_and_repeated_mapping(self):
  self.assertNotEqual(Path(RUNTIME).resolve(),Path(os.environ.get('XDG_RUNTIME_DIR','/run/user/1000')).resolve())
  with tempfile.TemporaryDirectory(prefix='qi-calculator-test-') as directory:
   root=Path(directory);app=root/'app';app.mkdir();src=Path(SOURCE)
   for e in src.iterdir():
    if e.name!='shell.qml':(app/e.name).symlink_to(e,target_is_directory=e.is_dir())
   p=app/'components';original=p.resolve();p.unlink();p.mkdir()
   for e in original.iterdir():(p/e.name).symlink_to(e,target_is_directory=e.is_dir())
   p=app/'components/CalculatorApp.qml'
   text=p.read_text() if os.environ.get('QUICKINTOSH_TEST_CALCULATOR_COMPILED')=='1' else (ROOT/'shell/src/components/CalculatorApp.qml').read_text()
   p.unlink();text=text.replace('@@quickLookPython@@/bin/python3',shutil.which('python3'))
   text='import QtTest\nimport QtQuick.Window\n'+text
   text=text.replace(' id:app',''' id:app
 readonly property var testWindow:window
 TestCase{id:qaControls;when:false}
 function testControl(index,click){const names=['window-close','window-minimize','window-maximize'];let queue=[windowControls];while(queue.length){const item=queue.shift();if(item.objectName===names[index]){if(click)qaControls.mouseClick(item,item.width/2,item.height/2);else qaControls.mouseMove(item,item.width/2,item.height/2,10);return}for(const child of (item.children || []))queue.push(child)}throw new Error('Traffic control missing: '+names[index])}
 function testScroll(){qaControls.mouseWheel(main,main.width/2,main.height/2,0,-1440)}
 function testSize(w,h){windowControls.resize(w,h)}
 function testLayout(){return {rawMax:window.maximized,rawMin:window.minimized,nativeVisibility:window.contentItem.Window.window ? window.contentItem.Window.window.visibility:-1,maximized:windowControls.maximized,minimized:windowControls.minimized,fullscreen:window.fullscreen,opened:opened,stacked:pad.stacked,mainWidth:main.width,padX:pad.x,padWidth:pad.width,padY:pad.y,padHeight:pad.height,contentHeight:main.contentHeight,displayHeight:display.height,viewportHeight:main.height,contentY:main.contentY,cellWidth:pad.cell,rowHeight:pad.rowHeight}}
''',1)
   p.write_text(text)
   (app/'shell.qml').write_text((ROOT/'tests/fixtures/calculator-ui.qml').read_text().replace('history:calc.history.length','history:calc.history.length,layout:calc.testLayout()').replace('function begin():void','function scroll():void{calc.testScroll()}\n  function size(w:int,h:int):void{calc.testSize(w,h)}\n  function control(index:int):void{calc.testControl(index,true)}\n  function hover(index:int):void{calc.testControl(index,false)}\n  function action(value:string):void{calc.execute(value)}\n  function begin():void'))
   env=dict(os.environ,HOME=directory,XDG_CONFIG_HOME=directory+'/.config',XDG_STATE_HOME=directory+'/.state',XDG_CACHE_HOME=directory+'/.cache',XDG_RUNTIME_DIR=RUNTIME,WAYLAND_DISPLAY=WAYLAND,HYPRLAND_INSTANCE_SIGNATURE=SIGNATURE)
   env.pop('DISPLAY',None);env['DBUS_SESSION_BUS_ADDRESS']='unix:path=/nonexistent'
   log=root/'app.log'
   output=Path(os.environ['QUICKINTOSH_TEST_CALCULATOR_OUTPUT']) if os.environ.get('QUICKINTOSH_TEST_CALCULATOR_OUTPUT') else None
   if output:output.mkdir(parents=True,exist_ok=True)
   with log.open('w') as log_output:p=subprocess.Popen([QS,'-p',str(app)],env=env,stdout=log_output,stderr=log_output,start_new_session=True)
   try:
    def ipc(*args):
     r=subprocess.run([QS,'-p',str(app),'ipc','call','calculatorTest',*args],env=env,capture_output=True,text=True,timeout=5)
     self.assertEqual(r.returncode,0,r.stderr+log.read_text());return r.stdout.strip()
    def status():return json.loads(ipc('status'))
    deadline=time.monotonic()+12
    while time.monotonic()<deadline:
     self.assertIsNone(p.poll(),log.read_text())
     try:
      if status()['ready']:break
     except (AssertionError,ValueError):pass
     time.sleep(.1)
    self.assertTrue(status()['ready']);ipc('begin');ipc('keys','239.5*0.4=')
    deadline=time.monotonic()+4
    while status()['value']!='95.8' and time.monotonic()<deadline:time.sleep(.02)
    self.assertEqual(status()['value'],'95.8');self.assertTrue(status()['visible'])
    def wait_for(predicate):
     end=time.monotonic()+5
     while True:
      current=status()
      if predicate(current):return current
      self.assertLess(time.monotonic(),end,dict(status=current,clients=json.loads(subprocess.check_output(['hyprctl','-j','clients'],env=env,text=True))));time.sleep(.03)
    def client_state():
     return next((w for w in json.loads(subprocess.check_output(['hyprctl','-j','clients'],env=env,text=True)) if w['title']=='Quickintosh Calculator'),None)
    def hidden_client():
     c=client_state()
     return c is None or c.get('hidden') or not c.get('visible',True) or c.get('workspace',{}).get('name','').startswith('special:hidden_')
    ipc('size','740','620');wait_for(lambda s:s['width']==740 and s['height']==620)
    time.sleep(.25);before=client_state()
    ipc('control','2');wait_for(lambda s:s['layout']['maximized']);time.sleep(.3)
    maximized=client_state()
    if output:subprocess.run(['grim',str(output/'maximized.png')],env=env,check=True,timeout=10)
    self.assertEqual(maximized['fullscreen'],1)
    self.assertNotEqual(maximized['fullscreenClient'],2)
    monitor=next(m for m in json.loads(subprocess.check_output(['hyprctl','-j','monitors'],env=env,text=True)) if m['id']==maximized['monitor'])
    reserved=monitor['reserved']
    self.assertEqual(maximized['at'],[monitor['x']+reserved[0],monitor['y']+reserved[1]])
    self.assertEqual(maximized['size'],[round(monitor['width']/monitor['scale'])-reserved[0]-reserved[2],round(monitor['height']/monitor['scale'])-reserved[1]-reserved[3]])
    for mode in range(8):
     ipc('page',str(mode));time.sleep(.25);s=status()
     self.assertTrue(s['layout']['maximized'],s)
     self.assertEqual(client_state()['size'],maximized['size'])
     if output:subprocess.run(['grim',str(output/f'mode-{mode}-maximized.png')],env=env,check=True,timeout=10)
     if mode!=4:
      layout=s['layout'];self.assertGreaterEqual(layout['padX'],-.5)
      self.assertLessEqual(layout['padX']+layout['padWidth'],layout['mainWidth']+.5)
      self.assertGreaterEqual(layout['padY'],layout['displayHeight'])
      self.assertLessEqual(layout['padY']+layout['padHeight'],layout['contentHeight']+.5)
    ipc('control','1');wait_for(lambda s:s['layout']['minimized'] and hidden_client())
    ipc('begin');wait_for(lambda s:not s['layout']['minimized'] and s['layout']['maximized']);time.sleep(.3)
    self.assertEqual(client_state()['fullscreen'],1);self.assertEqual(client_state()['size'],maximized['size'])
    ipc('control','2');wait_for(lambda s:not s['layout']['maximized']);time.sleep(.3)
    restored=client_state();self.assertEqual(restored['at'],before['at']);self.assertEqual(restored['size'],before['size'])
    ipc('page','0');time.sleep(.25);ipc('keys','42+1=');wait_for(lambda s:s['value']=='43')
    ipc('size','740','620');wait_for(lambda s:s['width']==740 and s['height']==620)
    before_minimize=client_state()
    ipc('control','1');wait_for(lambda s:s['layout']['minimized'] and hidden_client())
    self.assertTrue(status()['layout']['opened'])
    minimized=client_state()
    self.assertTrue(minimized is None or minimized.get('hidden') or not minimized.get('visible',True) or minimized.get('workspace',{}).get('name','').startswith('special:hidden_'),minimized)
    ipc('begin');wait_for(lambda s:not s['layout']['minimized'] and s['visible'] and client_state() is not None)
    time.sleep(.2);self.assertEqual(client_state()['size'],before_minimize['size']);self.assertEqual(client_state()['at'],before_minimize['at']);self.assertEqual(status()['value'],'43')
    print('CALCULATOR_NATIVE_MINIMIZE_MAXIMIZE_RESTORE_OK')
    layouts=[]
    for mode in range(8):
     ipc('page',str(mode));time.sleep(.2)
     preferred_width=[330,610,730,590,640,330,330,330][mode]
     preferred_height=[570,570,570,680,570,720,650,720][mode]
     if mode:wait_for(lambda s:abs(s['width']-preferred_width)<=1 and abs(s['height']-preferred_height)<=1)
     for width in [330,900]:
      ipc('size',str(width),'570');time.sleep(.2);s=status()
      self.assertFalse(s['error']);self.assertTrue(s['visible']);self.assertAlmostEqual(s['width'],width,delta=1);self.assertAlmostEqual(s['height'],570,delta=1)
      if mode!=4:
       layout=s['layout'];self.assertGreaterEqual(layout['padX'],-.5)
       self.assertLessEqual(layout['padX']+layout['padWidth'],layout['mainWidth']+.5)
       self.assertGreaterEqual(layout['padY'],layout['displayHeight'])
       self.assertLessEqual(layout['padY']+layout['padHeight'],layout['contentHeight']+.5)
       self.assertGreaterEqual(layout['rowHeight'],44)
      layouts.append(dict(mode=mode,width=width,status=s))
      if output:subprocess.run(['grim',str(output/f'mode-{mode}-width-{width}.png')],env=env,check=True,timeout=10)
      if mode!=4 and s['layout']['contentHeight']>s['layout']['viewportHeight']+10:
       ipc('scroll');time.sleep(.25);self.assertGreater(status()['layout']['contentY'],0)
       if output:subprocess.run(['grim',str(output/f'mode-{mode}-width-{width}-scrolled.png')],env=env,check=True,timeout=10)
    if output:(output/'layouts.json').write_text(json.dumps(layouts,indent=2))
    print('CALCULATOR_RESPONSIVE_ALL_MODES_NARROW_WIDE_OK')
    durations=[]
    for _ in range(12):
     start=time.perf_counter();ipc('closeCalc');wait_for(lambda s:not s['visible']);ipc('begin');wait_for(lambda s:s['visible']);durations.append(time.perf_counter()-start)
    self.assertLess(max(durations),2,'Unexpected warm window mapping stall')
    print('CALCULATOR_UI_12_CYCLES_MAX_SECONDS',round(max(durations),4))
    text=log.read_text()
    for error in ['TypeError','ReferenceError','Failed to load configuration','has crashed','Binding loop detected']:self.assertNotIn(error,text)
   finally:
    if os.environ.get('QUICKINTOSH_TEST_CALCULATOR_OUTPUT'):
     saved=Path(os.environ['QUICKINTOSH_TEST_CALCULATOR_OUTPUT']);saved.mkdir(parents=True,exist_ok=True);shutil.copyfile(log,saved/'calculator.log')
    if p.poll() is None:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=4)
if __name__=='__main__':unittest.main()
