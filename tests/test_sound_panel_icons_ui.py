"""Compiled VolumePanel PNG family and controls against private null PipeWire sinks."""
import inspect
import test_shell_locale_menus_ui as menus
menus.QML=menus.QML.replace('import qs.services','import qs.components\nimport Quickshell.Services.Pipewire\nimport qs.ui.topbar.statusarea.volume as Volume\nimport qs.services',1)
menus.QML=menus.QML.replace(' id:qa',''' id:qa
 FloatingWindow{id:audioHost;visible:true;title:'Private sound panel QA';implicitWidth:360;implicitHeight:400;color:'#20242c'
  Volume.VolumePanel{id:audioPanel;anchors{top:parent.top;left:parent.left;right:parent.right}}
  Row{anchors.bottom:parent.bottom;anchors.horizontalCenter:parent.horizontalCenter;anchors.bottomMargin:20;spacing:30
   SoundLevelIcon{size:16;quiet:true}
   SoundLevelIcon{size:16;level:'medium'}
   SoundLevelIcon{size:16}
   SoundLevelIcon{size:16;muted:true}
  }
 }
 function findSlider(item){if(item.from===0 && item.to===1 && item.value!==undefined)return item;for(const child of item.children || []){const found=findSlider(child);if(found)return found}return null}
''',1)
menus.QML=menus.QML.replace('  function focusRetention()', '''  function audioState():string{
   const icon=qa.find(audioPanel,'volume-panel-level');let pngs=[]
   function collect(item){if(item.objectName==='sound-level-png')pngs.push({status:item.status,source:String(item.source)});for(const c of item.children || [])collect(c)}collect(audioPanel)
   return JSON.stringify({outputs:audioPanel.outputs.map(n=>({name:n.name,id:n.id})),sink:audioPanel.sink?.name,volume:audioPanel.volume,muted:audioPanel.muted,level:icon?.resolvedLevel,pngs:pngs})
  }
  function audioSelect(name:string):void{const node=audioPanel.outputs.find(n=>n.name===name);audioPanel.setDefaultOutput(node)}
  function audioSlider(value:real):void{const s=qa.findSlider(audioPanel);pointer.mouseClick(s,s.width*value,s.height/2)}
  function audioMute():void{const icon=qa.find(audioPanel,'volume-panel-level');pointer.mouseClick(icon,icon.width/2,icon.height/2)}
  function focusRetention()''',1)
source=inspect.getsource(menus.main)
source=source.replace("  for key in ['DISPLAY','WAYLAND_DISPLAY','SWAYSOCK','QT_SCALE_FACTOR']:","  e['GIO_USE_VFS']='local';e['GIO_USE_VOLUME_MONITOR']='unix'\n  for key in ['DISPLAY','WAYLAND_DISPLAY','SWAYSOCK','QT_SCALE_FACTOR']:")
source=source.replace("   # Keep the private seat's keyboard capability",'''   e['PIPEWIRE_RUNTIME_DIR']=str(runtime);e['PIPEWIRE_REMOTE']='pipewire-0'
   audioConfig=(Path(__file__).parent/'fixtures/private-pipewire.conf').read_text()
   audioConfig=audioConfig.replace('context.objects = [','context.objects = [\\n { factory=adapter args={ factory.name=support.null-audio-sink node.name=qa-second media.class=Audio/Sink audio.position=[ FL FR ] } }')
   (root/'private-audio.conf').write_text(audioConfig)
   audioLog=(a.output/'pipewire.log').open('w')
   pw=subprocess.Popen(['pipewire','-c',str(root/'private-audio.conf')],env=e,stdout=audioLog,stderr=audioLog);processes.append(pw)
   end=time.monotonic()+8
   while not (runtime/'pipewire-0').exists():
    assert pw.poll() is None;assert time.monotonic()<end;time.sleep(.05)
   policy=subprocess.Popen(['wireplumber','-p','policy'],env=e,stdout=audioLog,stderr=audioLog);processes.append(policy)
   # Keep the private seat's keyboard capability''')
checks='''    def audioWait(predicate):
     end=time.monotonic()+12;last={}
     while time.monotonic()<end:
      last=json.loads(ipc('audioState'))
      if predicate(last):return last
      time.sleep(.08)
     raise AssertionError(last)
    audioWait(lambda s:len(s['outputs'])==2)
    ipc('audioSelect','qa-sink');audioWait(lambda s:s.get('sink')=='qa-sink')
    audioResults=[]
    for value,level in [(0,'muted'),(.15,'low'),(.5,'medium'),(.9,'high')]:
     ipc('audioSlider',value);result=audioWait(lambda s:s.get('level')==level and abs(s['volume']-value)<.09)
     assert all(x['status']==1 and x['source'].endswith('.png') for x in result['pngs']),result
     audioResults.append(result)
     subprocess.run(['grim',str(a.output/f'audio-{scale}-{level}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
    ipc('audioMute');audioWait(lambda s:s['muted'] and s['level']=='muted')
    ipc('audioMute');audioWait(lambda s:not s['muted'] and s['level']=='high')
    ipc('audioSelect','qa-second');audioWait(lambda s:s.get('sink')=='qa-second')
    ipc('audioSelect','qa-sink');audioWait(lambda s:s.get('sink')=='qa-sink')
    (a.output/f'audio-{scale}.json').write_text(json.dumps(audioResults,indent=1))
'''
anchor='    # Real PopupMenu -> singleton -> Python subprocess -> addressed command.'
assert anchor in source
exec(source.replace(anchor,checks+anchor),menus.__dict__)
if __name__=='__main__':menus.main()
