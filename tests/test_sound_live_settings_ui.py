"""Real Settings navigation, held-slider percentages and native audio events privately."""
import sys,inspect
import test_sound_panel_icons_ui as audio
menus=audio.menus
menus.QML=menus.QML.replace('import qs.components','import qs.ui.topbar.statusarea as Status\nimport qs.components',1)
menus.QML=menus.QML.replace("  Volume.VolumePanel{id:audioPanel;","  Status.StatusArea{id:statusStrip;anchors.right:parent.right;anchors.bottom:parent.bottom;anchors.bottomMargin:130;hostWindow:audioHost;barWidth:audioHost.width}\n  Volume.VolumePanel{id:audioPanel;",1)
menus.QML=menus.QML.replace("  Row{anchors.bottom:",'''  Rectangle{anchors.bottom:parent.bottom;anchors.bottomMargin:55;anchors.horizontalCenter:parent.horizontalCenter;width:220;height:40;color:TopBarStyle.colorMode==='dark' ? '#fafafa':'#20242c'
   Volume.Volume{id:bar;anchors.centerIn:parent}
  }
  Row{anchors.bottom:''',1)
menus.QML=menus.QML.replace('  function audioState()', '''  function settingsShortcut():void{const button=qa.find(audioPanel,'sound-settings-shortcut');pointer.mouseClick(button,button.width/2,button.height/2)}
  function soundMenuState():string{const item=qa.find(statusStrip,'menubar-target-volumeOpened');return JSON.stringify({visible:item.visible,enabled:ShellConfig.options.topbar.volumeVisible})}
  function barMode(mode:string):void{ShellConfig.options.topbar.foregroundMode=mode}
  function barState():string{const icon=qa.find(audioHost.contentItem,'menubar-sound-png');const png=qa.find(icon,'sound-level-png');return JSON.stringify({level:icon.resolvedLevel,color:String(icon.tintColor),size:icon.size,opacity:icon.opacity,pixelAligned:icon.pixelAligned,pngWidth:png.width,pngX:png.x,pngY:png.y,mipmap:png.mipmap,sourceWidth:png.sourceSize.width})}
  function audioState()''',1)
settings_methods='''
  function qaFind(item,name){if(item.objectName===name)return item;for(const c of item.children || []){const f=qaFind(c,name);if(f)return f}return null}
  function qaReveal(row){let ancestor=row.parent;while(ancestor){if(ancestor.contentY!==undefined && ancestor.contentItem){const y=row.mapToItem(ancestor.contentItem,0,0).y;ancestor.contentY=Math.max(0,Math.min(ancestor.contentHeight-ancestor.height,y-45));return}ancestor=ancestor.parent}}
  function qaSoundMenuToggle():void{const row=qaFind(window.contentItem,'menubar-volume-visibility');qaReveal(row);function findSwitch(item){if(item.checkable===true && item.checked!==undefined)return item;for(const child of item.children || []){const found=findSwitch(child);if(found)return found}return null}const control=findSwitch(row);settingsPointer.mouseClick(control,control.width/2,control.height/2)}
  function qaVolume(id:string):string{const row=qaFind(window.contentItem,'settings-row-'+id);if(!row)return '{}';const slider=qaFind(row,'settings-slider-control'),label=qaFind(row,'settings-slider-value');return JSON.stringify({value:slider.value,number:row.number,text:label.text,pressed:slider.pressed,pending:slider.pending,identity:row.valueIdentity})}
  function qaDrag(id:string,fraction:real):void{const row=qaFind(window.contentItem,'settings-row-'+id);qaReveal(row);const slider=qaFind(row,'settings-slider-control');settingsPointer.mousePress(slider,slider.width*.2,slider.height/2);settingsPointer.mouseMove(slider,slider.width*fraction,slider.height/2)}
  function qaHold(id:string,fraction:real):void{const slider=qaFind(qaFind(window.contentItem,'settings-row-'+id),'settings-slider-control');settingsPointer.mouseMove(slider,slider.width*fraction,slider.height/2)}
  function qaRelease(id:string):void{const slider=qaFind(qaFind(window.contentItem,'settings-row-'+id),'settings-slider-control');settingsPointer.mouseRelease(slider,slider.width*.72,slider.height/2)}
  function qaStale(id:string,value:real):void{if(id==='Notification Volume')SettingsPreferences.notifications.soundVolume=value;else SettingsState.data=Object.assign({},SettingsState.data,{audio:{output:{volume:value},input:{volume:value}}})}
'''
settings_helpers=settings_methods[:settings_methods.index('  function qaSoundMenuToggle')]
settings_methods=settings_methods[settings_methods.index('  function qaSoundMenuToggle'):].replace('qaFind(', 'window.qaFind(').replace('qaReveal(row)', 'window.qaReveal(row)')
source=audio.source
fixture='''  (root/'.config/quickintosh/core').mkdir(parents=True,exist_ok=True)
  (root/'.config/quickintosh/shell-config.json').write_text('{}')
  (root/'.config/quickintosh/core/settings-preferences.json').write_text('{}')
  settings=app/'settings.qml';content=settings.read_text();settings.unlink()
  content=content.replace('import QtQuick\\n','import QtQuick\\nimport QtTest\\n',1).replace(' id:window',' id:window\\n'+SETTINGS_HELPERS+'\\n TestCase{id:settingsPointer;when:false;name:"SettingsLiveAudioPointer"}',1)
  content=content.replace("  function state():string{",SETTINGS_METHODS+"\\n  function state():string{",1)
  settings.write_text(content)
  (bin/'quickshell').symlink_to(qs)
'''
source=source.replace("  (app/'shell.qml').write_text(qml)",fixture+"  (app/'shell.qml').write_text(qml)")
checks=audio.checks+'''    barResults=[]
    for mode,expected in [('dark','#17171a'),('light','#fafafa')]:
     ipc('barMode',mode);time.sleep(.15);bar=json.loads(ipc('barState'));assert bar['color']==expected and bar['size']==14 and bar['opacity']==1 and bar['pixelAligned'] and not bar['mipmap'] and abs(bar['sourceWidth']-bar['pngWidth']*scale)<.001,bar
     assert all(abs(bar[k]*scale-round(bar[k]*scale))<.001 for k in ['pngWidth','pngX','pngY']),bar;barResults.append(bar)
     subprocess.run(['grim',str(a.output/f'menubar-sound-{scale}-{mode}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
    def settingsIPC(method,*args):return subprocess.check_output([qs,'-p',str(app/'settings.qml'),'ipc','call','settingsWindow',method,*map(str,args)],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5).strip()
    def settingsWait(method,predicate,*args):
     until=time.monotonic()+20;last={}
     while time.monotonic()<until:
      try:
       last=json.loads(settingsIPC(method,*args))
       if predicate(last):return last
      except (ValueError,subprocess.SubprocessError):pass
      time.sleep(.08)
     raise AssertionError((method,args,last))
    ipc('settingsShortcut');cold=settingsWait('state',lambda s:s.get('page')=='sound' and s.get('loaded') and s.get('owner',0)>0)
    settingsIPC('open','appearance');settingsWait('state',lambda s:s.get('page')=='appearance')
    ipc('settingsShortcut');warm=settingsWait('state',lambda s:s.get('page')=='sound')
    assert cold['owner']==warm['owner'],(cold,warm)
    row='Output volume';settingsWait('qaVolume',lambda s:s.get('identity','0')!='0',row)
    held=[]
    for row in ['Output volume','Input volume','Notification Volume']:
     settingsIPC('qaDrag',row,.72)
     # The pressed handle grows for a third of a second, which moves the value under a still pointer.
     time.sleep(.5);settingsIPC('qaHold',row,.71);settingsIPC('qaHold',row,.72);time.sleep(.12)
     dragged=json.loads(settingsIPC('qaVolume',row));assert dragged['pressed'] and dragged['text']==str(round(dragged['value']*100))+'%' and dragged['value']>.6,dragged
     settingsIPC('qaStale',row,.1)
     if row!='Notification Volume':
      token='@DEFAULT_AUDIO_SINK@' if row=='Output volume' else '@DEFAULT_AUDIO_SOURCE@'
      subprocess.run(['wpctl','set-volume',token,'.1'],env=e,check=True,capture_output=True);time.sleep(.1)
     stale=json.loads(settingsIPC('qaVolume',row));assert stale['pressed'] and abs(stale['value']-dragged['value'])<.01,stale
     held.append({'row':row,'dragged':dragged,'stale':stale})
     settingsIPC('qaRelease',row)
     settingsWait('qaVolume',lambda s:not s.get('pending') and abs(s.get('number',0)-dragged['value'])<.02,row)
    for kind,row in [('SINK','Output volume'),('SOURCE','Input volume')]:
     subprocess.run(['wpctl','set-volume','@DEFAULT_AUDIO_'+kind+'@','.37'],env=e,check=True,capture_output=True)
     settingsWait('qaVolume',lambda s:abs(s.get('value',0)-.37)<.015 and s.get('text')=='37%',row)
    second=next(n['id'] for n in json.loads(ipc('audioState'))['outputs'] if n['name']=='qa-second')
    ipc('audioSelect','qa-second');settingsWait('qaVolume',lambda s:s.get('identity')==str(second),'Output volume')
    subprocess.run(['wpctl','set-volume','@DEFAULT_AUDIO_SINK@','.22'],env=e,check=True,capture_output=True)
    settingsWait('qaVolume',lambda s:s.get('text')=='22%','Output volume')
    ipc('audioSelect','qa-sink')
    settingsIPC('open','menubar');settingsWait('state',lambda s:s.get('page')=='menubar' and s.get('loaded'))
    visibility=[]
    for enabled in [False,True]:
     settingsIPC('qaSoundMenuToggle');until=time.monotonic()+8
     while True:
      state=json.loads(ipc('soundMenuState'))
      path=Path(e['HOME'])/'.config/quickintosh/shell-config.json'
      saved=json.loads(path.read_text()) if path.exists() else {}
      if state['visible']==enabled and state['enabled']==enabled and saved.get('topbar',{}).get('volumeVisible')==enabled:break
      assert time.monotonic()<until,(state,saved);time.sleep(.1)
     visibility.append(state)
     subprocess.run(['grim',str(a.output/f'sound-visibility-{scale}-{enabled}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
    (a.output/f'sound-visibility-{scale}.json').write_text(json.dumps(visibility))
    (a.output/f'live-settings-{scale}.json').write_text(json.dumps(dict(cold=cold,warm=warm,held=held,bar=barResults),indent=1))
    subprocess.run([qs,'kill','-p',str(app/'settings.qml')],env=e,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5)
'''
source=source.replace("  finally:\n", "  finally:\n   subprocess.run([qs,'kill','-p',str(app/'settings.qml')],env=e,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5)\n",1)
menus.__dict__['SETTINGS_METHODS']=settings_methods
menus.__dict__['SETTINGS_HELPERS']=settings_helpers
assert audio.anchor in source
exec(source.replace(audio.anchor,checks+audio.anchor),menus.__dict__)
if __name__=='__main__':menus.main()
