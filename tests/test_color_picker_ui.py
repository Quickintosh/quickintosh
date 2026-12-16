"""Independent color window and shared confirmation motion on private Sway."""
from pathlib import Path
import inspect, re, shlex, subprocess
import test_shell_locale_menus_ui as menus
import test_finder_focus_drop_ui as pointer_fixture

menus.__dict__['shlex']=shlex
menus.QML=menus.QML.replace('import QtQuick\n','import QtQuick\nimport QtQuick.Window\nimport QtQuick.Layouts\nimport qs.components\n',1)
menus.QML=menus.QML.replace(' id:qa',''' id:qa
 property color selectedColor:'#a1c9ff'
 function pickerWindow(){for(const item of picker.data)if(item.objectName==='color-picker-window')return item;return null}
 FloatingWindow{id:colorHost;visible:true;title:'Private Color Host';implicitWidth:640;implicitHeight:480;color:'#303030'
  ColumnLayout{anchors.centerIn:parent;width:400
   ColorSetting{id:picker;label:'Custom color';value:qa.selectedColor;onPicked:value=>qa.selectedColor=value}
   TahoeButton{id:otherConfirm;text:'Confirm';highlighted:true}
   TahoeButton{id:otherCancel;text:'Cancel'}
  }
 }
''',1)
menus.QML=menus.QML.replace('  function focusRetention()', '''  function colorOpen():void{picker.open()}
  function colorReset():void{qa.selectedColor='#a1c9ff'}
  function colorTheme(mode:string):void{Theme.setMode(mode)}
  function colorHex(value:string):void{const field=qa.find(qa.pickerWindow().contentItem,'color-picker-hex');field.forceActiveFocus();field.text=value;field.textEdited()}
  function colorClose():void{qa.pickerWindow().contentItem.Window.window.close()}
  function colorClick(name:string):void{const item=qa.find(qa.pickerWindow().contentItem,name);pointer.mouseClick(item,item.width/2,item.height/2)}
  function colorSlider(index:int):void{const item=qa.find(qa.pickerWindow().contentItem,'color-picker-slider-'+index);pointer.mouseClick(item,item.width*.6,item.height/2)}
  function colorHover(active:bool):void{const win=qa.pickerWindow(),item=qa.find(win.contentItem,'color-picker-done');if(active)pointer.mouseMove(item,item.width/2,item.height/2);else pointer.mouseMove(win.contentItem,3,win.height-3)}
  function colorReduce(value:bool):void{SettingsPreferences.accessibility.reduceMotion=value}
  function colorSharedHover(secondary:bool):void{const item=secondary ? otherCancel:otherConfirm;pointer.mouseMove(item,item.width/2,item.height/2)}
  function colorSharedState():string{return JSON.stringify({primary:otherConfirm.confirmationScale,secondary:otherCancel.confirmationScale})}
  function colorState():string{
   const win=qa.pickerWindow();if(!win)return '{}'
   const native=win.contentItem.Window.window,button=qa.find(win.contentItem,'color-picker-done'),field=qa.find(win.contentItem,'color-picker-hex'),header=qa.find(win.contentItem,'color-picker-drag-header')
   const p=header.mapToItem(win.contentItem,0,0);let clipped=[],texts=[]
   qa.inspectText(win.contentItem,clipped)
   function collect(item){if(item.text && item.font)texts.push(item.text);for(const c of item.children || [])collect(c)}collect(win.contentItem)
   return JSON.stringify({visible:win.visible,title:win.title,width:win.width,height:win.height,surface:String(win.color),background:String(qa.find(win.contentItem,'color-picker-background').color),chosen:String(win.chosen),selected:String(qa.selectedColor),hex:field.text,valid:field.acceptableInput,enabled:button.enabled,scale:button.confirmationScale,backgroundScale:button.background.scale,textScale:button.contentItem.scale,buttonWidth:button.width,buttonHeight:button.height,parented:win.parentWindow===colorHost,native:String(native),header:{x:p.x,y:p.y,width:header.width,height:header.height},clipped:clipped,texts:texts})
  }
  function focusRetention()''',1)

source=inspect.getsource(menus.main)
source=source.replace("  e=dict(os.environ,", "  (root/'.config/quickintosh/core').mkdir(parents=True,exist_ok=True)\n  (root/'.config/quickintosh/shell-config.json').write_text('{}')\n  e=dict(os.environ,")
source=source.replace("  for key in ['DISPLAY'", "  e['GIO_USE_VFS']='local';e['GIO_USE_VOLUME_MONITOR']='unix'\n  for key in ['DISPLAY'",1)
source=source.replace('output * mode 1600x1000\\n', 'output * mode 1920x1080\\ndefault_border none\\ndefault_floating_border none\\nfor_window [title="Private Color Host"] floating enable\\n')
# Reuse the standard protocol fixture, without drawing or changing UI assets.
start=inspect.getsource(pointer_fixture.main).index("    protocol = args.output/'virtual-pointer.xml'")
end=inspect.getsource(pointer_fixture.main).index('    reports = []',start)
build=inspect.getsource(pointer_fixture.main)[start:end]
build='\n'.join(line[4:] for line in build.splitlines()).replace('args.output','a.output').replace('REPO','Path(__file__).resolve().parents[1]')
source=source.replace(" qs='/nix/store/",' '+build.replace('\n','\n ')+'\n qs=\'/nix/store/',1)
anchor="    for lang,help,clear in "
a=source.index(anchor);b=source.index('    os.killpg(proc.pid',a)
checks='''    def colorWait(predicate):
     until=time.monotonic()+10;last={}
     while time.monotonic()<until:
      last=json.loads(ipc('colorState'))
      if predicate(last):return last
      time.sleep(.025)
     raise AssertionError(last)
    for lang in ['en','pt_BR','es']:
     ipc('language',lang);wait(lambda s:s['lang']==lang)
     for mode in ['dark','light']:
      ipc('colorTheme',mode);ipc('colorReset');ipc('colorOpen')
      state=colorWait(lambda s:s.get('visible') and s.get('width',0)>0)
      assert state['parented'] and not state['clipped'],state
      assert state['surface']==state['background']==('#2b2b2d' if mode=='dark' else '#ffffff'),state
      expected={'en':['Hue','Saturation','Brightness'],'pt_BR':['Matiz','Saturação','Brilho'],'es':['Matiz','Saturación','Brillo']}[lang]
      assert all(text in state['texts'] for text in expected),(expected,state)
      native=state['native'];ipc('colorHex','#ff8040');ipc('colorOpen');assert json.loads(ipc('colorState'))['native']==native
      for index in range(3):ipc('colorSlider',index)
      ipc('colorHex','#12');bad=colorWait(lambda s:not s['valid']);assert not bad['enabled'],bad
      ipc('colorHex','#ff8040');colorWait(lambda s:s['valid'])
      ipc('colorHover','false');time.sleep(.23);before=json.loads(ipc('colorState'));ipc('colorHover','true')
      timeline=[];until=time.monotonic()+.24
      while time.monotonic()<until:timeline.append(json.loads(ipc('colorState')));time.sleep(.015)
      state=timeline[-1];assert abs(state['scale']-1.015)<.0001,state
      assert any(1<x['scale']<1.015 for x in timeline),timeline
      assert all(x['buttonWidth']==before['buttonWidth'] and x['buttonHeight']==before['buttonHeight'] for x in timeline)
      assert all(abs(x['backgroundScale']-x['scale'])<.0001 and abs(x['textScale']-x['scale'])<.0001 for x in timeline)
      ipc('colorReduce','true');assert json.loads(ipc('colorState'))['scale']==1;ipc('colorReduce','false')
      subprocess.run(['grim',str(a.output/f'{lang}-{mode}-{scale}-picker.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
      ipc('colorClick','color-picker-cancel');colorWait(lambda s:not s['visible']);assert json.loads(ipc('colorState'))['selected']=='#a1c9ff'
      ipc('colorOpen');colorWait(lambda s:s['visible']);ipc('colorHex','#ff8040');ipc('colorClick','color-picker-done');state=colorWait(lambda s:not s['visible']);assert state['selected']=='#ff8040',state
      ipc('colorOpen');state=colorWait(lambda s:s['visible']);assert state['chosen']=='#ff8040';ipc('colorHex','#123456');ipc('colorClose');state=colorWait(lambda s:not s['visible']);assert state['selected']=='#ff8040'
      ipc('colorOpen');colorWait(lambda s:s['visible']);subprocess.run([a.wtype,'-k','Escape'],env=e,check=True,timeout=5);colorWait(lambda s:not s['visible'])
      report.append(dict(lang=lang,mode=mode,scale=scale,clipped=state['clipped'],motion=[x['scale'] for x in timeline],parented=state['parented']))
    ipc('colorSharedHover','false');time.sleep(.22);shared=json.loads(ipc('colorSharedState'));assert abs(shared['primary']-1.015)<.0001,shared
    ipc('colorSharedHover','true');time.sleep(.22);shared=json.loads(ipc('colorSharedState'));assert shared['primary']==1 and shared['secondary']==1,shared
    ipc('colorOpen');state=colorWait(lambda s:s['visible'])
    socket=next(runtime.glob('sway-ipc.*.sock'));env=dict(e,SWAYSOCK=str(socket))
    swaymsg='/nix/store/25r5j8hwb9z9pp43zc9xqsgm21p30mv3-sway-unwrapped-1.12/bin/swaymsg'
    def client():
     tree=json.loads(subprocess.check_output([swaymsg,'-t','get_tree','-r'],env=env,text=True))
     def find(node):
      if node.get('name')==state['title'] and node.get('app_id')=='org.quickshell':return node
      for c in node.get('nodes',[])+node.get('floating_nodes',[]):
       found=find(c)
       if found:return found
     return find(tree)
    deadline=time.monotonic()+5;original=client()
    while not original and time.monotonic()<deadline:time.sleep(.05);original=client()
    assert original,(state,subprocess.check_output([swaymsg,'-t','get_tree','-r'],env=env,text=True))
    assert abs(original['rect']['width']-state['width']*scale)<3,(original['rect'],state)
    vp=subprocess.Popen([str(pointer_binary)],env=e,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True);processes.append(vp)
    def pointer(command):vp.stdin.write(command+'\\n');vp.stdin.flush();assert vp.stdout.readline().strip()=='ok'
    point=state['header'];x=original['rect']['x']+(point['x']+point['width']/2)*scale;y=original['rect']['y']+(point['y']+point['height']/2)*scale
    pointer(f'at {x} {y}');time.sleep(.12);pointer('down');time.sleep(.1)
    for i in range(8):pointer('move 8 4');time.sleep(.02)
    pointer('up');time.sleep(.15);moved=client();assert moved['rect']['x']-original['rect']['x']>=50,(original['rect'],moved['rect'])
    assert moved['rect']['width']==original['rect']['width'] and moved['rect']['height']==original['rect']['height']
    (a.output/f'drag-{scale}.json').write_text(json.dumps(dict(before=original['rect'],after=moved['rect'])))
    vp.terminate();vp.wait(timeout=5);processes.remove(vp);ipc('colorClick','color-picker-cancel')
'''
source=source[:a]+checks+source[b:]
source=source.replace("print('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales',a.scales)","print('PASS independent color picker, drag, translations and shared confirmation motion at scales',a.scales)")
exec(source,menus.__dict__)
if __name__=='__main__':menus.main()
