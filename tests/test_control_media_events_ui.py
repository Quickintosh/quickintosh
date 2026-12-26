"""Native playback signals and actual transport clicks, on a private D-Bus/compositor."""
from pathlib import Path
import inspect,shlex
import test_shell_locale_menus_ui as base
base.__dict__['shlex']=shlex
base.QML=base.QML.replace('import QtQuick\n','import QtQuick\nimport qs.ui.topbar.statusarea.controlcenter as CC\nimport qs.ui.lockscreen.mac as Lock\n',1)
base.QML=base.QML.replace(' id:qa',' id:qa\n CC.ControlCenter{id:cc}\n FloatingWindow{id:lockHost;visible:true;implicitWidth:640;implicitHeight:480;Item{id:scene;anchors.fill:parent;Item{id:clockItem}Item{id:loginItem;y:400}Lock.MacNowPlaying{id:lock;sceneParent:scene;clock:clockItem;login:loginItem}}}\n',1)
base.QML=base.QML.replace('  function focusRetention()', '''  function openMedia():void{cc.opened=true}
  function mediaState():string{const button=cc.qaWindow ? qa.find(cc.qaWindow.contentItem,'qa-media-play'):null;return JSON.stringify({lockCover:lock.coverUrl,sharedCover:MprisState.artUrl,hasPlayer:MprisState.hasPlayer,playing:cc.musicPlaying,button:!!button,kind:button?.kind || '',art:cc.musicArt,title:cc.musicTitle,artist:cc.musicArtist,iconWidth:cc.qaWindow ? qa.find(cc.qaWindow.contentItem,'qa-media-art')?.width:0,iconHeight:cc.qaWindow ? qa.find(cc.qaWindow.contentItem,'qa-media-art')?.height:0,renderedArt:cc.qaWindow ? String(qa.find(cc.qaWindow.contentItem,'qa-media-art')?.source || ''):''})}
  function captureLabels(path:string):bool{
   function search(item){
    if(item.children.length===2 && item.children[0].text===cc.musicTitle &&
       item.children[1].text===cc.musicArtist && item.children[0].morphBlur===0)
     return item.grabToImage(result=>result.saveToFile(path))
    for(const child of item.children) if(search(child)) return true
    return false
   }
   return search(lockHost.contentItem)
  }
  function toggleMedia():void{const button=qa.find(cc.qaWindow.contentItem,'qa-media-play');pointer.mouseClick(button,button.width/2,button.height/2)}
  function focusRetention()''',1)
src=inspect.getsource(base.main)
fixture='''  cc=app/'ui/topbar/statusarea/controlcenter/ControlCenter.qml'
  for parent in reversed(cc.parents):
   if parent.is_relative_to(app) and parent.is_symlink():
    original=parent.resolve();parent.unlink();parent.mkdir()
    for child in original.iterdir():(parent/child.name).symlink_to(child,target_is_directory=child.is_dir())
  content=cc.read_text();cc.unlink();content=content.replace('objectName: "control-media-application-icon"','objectName: "qa-media-art"',1).replace('    id: root','    id: root\\n    property var qaWindow:null',1).replace('id: ccWindow','id: ccWindow\\n                Component.onCompleted:root.qaWindow=ccWindow',1).replace('kind: root.musicPlaying', 'objectName:"qa-media-play";kind: root.musicPlaying',1);cc.write_text(content)
'''
src=src.replace("  (app/'ReviewSettings.qml').write_text",fixture+"  (app/'ReviewSettings.qml').write_text",1)
src=src.replace("  for key in ['DISPLAY'", "  e['GIO_USE_VFS']='local';e['GIO_USE_VOLUME_MONITOR']='unix';e['QT_NO_XDG_DESKTOP_PORTAL']='1'\n  for key in ['DISPLAY'",1)
a=src.index("    wait(lambda s:s['ready']);");b=src.index('    os.killpg(proc.pid',a)
src=src[:a]+'''    wait(lambda s:s['ready'])
    fixture=root/'mpris-player.py'
    fixture.write_text((Path(__file__).parent/'fixtures/mpris_player.py').read_text().replace('unix:path=/tmp/qi-review-','unix:path=/tmp/qi-menu-locale-'))
    expectedArt=str(a.source/'assets/control-gallery/music.png')
    e['QA_MEDIA_DESKTOP_ENTRY']=expectedArt;e['QA_MEDIA_ART']='';e['QA_MEDIA_ART_MISSING']='file:///nonexistent-media-cover-qa.png'
    service=subprocess.Popen(['python3',str(fixture),str(a.output/f'actions-{scale}.jsonl')],env=e,stdout=subprocess.PIPE,stderr=(a.output/f'service-{scale}.log').open('w'),text=True);processes.append(service)
    assert service.stdout.readline().strip()=='MPRIS_QA_READY'
    ipc('openMedia')
    def mediaWait(predicate):
     start=time.monotonic();last={}
     while time.monotonic()-start<8:
      last=json.loads(ipc('mediaState'))
      if predicate(last):return last
      time.sleep(.01)
     raise AssertionError(last)
    initial=mediaWait(lambda s:s['hasPlayer'] and s['button'] and s['kind']=='pause' and s['title']=='Levitating' and bool(s['art']));assert initial['art'].lower().endswith('/music.png') and initial['art']!=e['QA_MEDIA_ART'],initial
    assert initial['renderedArt']==initial['art'] and initial['artist']=='Dua Lipa',initial
    assert initial['iconWidth']==52 and initial['iconHeight']==52,initial
    mediaWait(lambda s:s['lockCover']==s['art'] and s['sharedCover']==s['art'])
    time.sleep(.5)
    for playing in [False,True,False,True]:
     start=time.monotonic();ipc('toggleMedia');state=mediaWait(lambda s:s['playing']==playing and s['kind']==('pause' if playing else 'play'));elapsed=time.monotonic()-start
     assert elapsed<.6,(elapsed,state)
     report.append(dict(scale=scale,playing=playing,latencySeconds=elapsed,state=state))
     if os.environ.get('QI_SETTLE_MEDIA') == '1':
      # Measure the command before allowing the last cover animation to settle.
      time.sleep(1.3)
      assert json.loads(ipc('mediaState'))['playing'] == playing
      labels=a.output/f'labels-{scale}-{len(report)}.png'
      assert ipc('captureLabels',str(labels.resolve()))=='true'
      for _ in range(100):
       if labels.is_file() and labels.stat().st_size>0:break
       time.sleep(.02)
      else:raise AssertionError(labels)
      subprocess.run(['grim',str(a.output/f'settled-{scale}-{len(report)}.png')],env=e,check=True,timeout=8)
     subprocess.run(['grim',str(a.output/f'playback-{playing}-{scale}.png')],env=e,check=True,timeout=8)
    subprocess.run(['gdbus','call','--session','--dest','org.mpris.MediaPlayer2.quickintoshQA','--object-path','/org/mpris/MediaPlayer2','--method','org.mpris.MediaPlayer2.TrackList.GoTo','/org/mpris/MediaPlayer2/track/missing'],env=e,check=True,stdout=subprocess.DEVNULL,timeout=5)
    mediaWait(lambda s:s['sharedCover']==e['QA_MEDIA_ART_MISSING'] and s['lockCover']==s['art'])
    service.terminate();service.wait(timeout=5);mediaWait(lambda s:not s['hasPlayer'] and s['art']=='' and s['title']=='Not Playing' and s['lockCover']=='')
    ccpath=a.source/'ui/topbar/statusarea/controlcenter/ControlCenter.qml'
    assert '_pStatus' not in ccpath.read_text()
''' +src[b:]
src=src.replace('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales','PASS actual Control Center transport clicks and event-driven glyph latency at scales')
exec(compile(src,__file__,'exec'),base.__dict__)
if __name__=='__main__':base.main()
