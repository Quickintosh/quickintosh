"""Native playback signals and actual transport clicks, on a private D-Bus/compositor."""
from pathlib import Path
import inspect,shlex
import test_shell_locale_menus_ui as base
base.__dict__['shlex']=shlex
base.QML=base.QML.replace('import QtQuick\n','import QtQuick\nimport qs.ui.topbar.statusarea.controlcenter as CC\n',1)
base.QML=base.QML.replace(' id:qa',' id:qa\n CC.ControlCenter{id:cc}\n',1)
base.QML=base.QML.replace('  function focusRetention()', '''  function openMedia():void{cc.opened=true}
  function mediaState():string{const button=cc.qaWindow ? qa.find(cc.qaWindow.contentItem,'qa-media-play'):null;return JSON.stringify({hasPlayer:MprisState.hasPlayer,playing:cc.musicPlaying,button:!!button,kind:button?.kind || ''})}
  function toggleMedia():void{const button=qa.find(cc.qaWindow.contentItem,'qa-media-play');pointer.mouseClick(button,button.width/2,button.height/2)}
  function focusRetention()''',1)
src=inspect.getsource(base.main)
fixture='''  cc=app/'ui/topbar/statusarea/controlcenter/ControlCenter.qml'
  for parent in reversed(cc.parents):
   if parent.is_relative_to(app) and parent.is_symlink():
    original=parent.resolve();parent.unlink();parent.mkdir()
    for child in original.iterdir():(parent/child.name).symlink_to(child,target_is_directory=child.is_dir())
  content=cc.read_text();cc.unlink();content=content.replace('    id: root','    id: root\\n    property var qaWindow:null',1).replace('id: ccWindow','id: ccWindow\\n                Component.onCompleted:root.qaWindow=ccWindow',1).replace('kind: root.musicPlaying', 'objectName:"qa-media-play";kind: root.musicPlaying',1);cc.write_text(content)
'''
src=src.replace("  (app/'ReviewSettings.qml').write_text",fixture+"  (app/'ReviewSettings.qml').write_text",1)
a=src.index("    wait(lambda s:s['ready']);");b=src.index('    os.killpg(proc.pid',a)
src=src[:a]+'''    wait(lambda s:s['ready'])
    fixture=root/'mpris-player.py'
    fixture.write_text((Path(__file__).parent/'fixtures/mpris_player.py').read_text().replace('unix:path=/tmp/qi-review-','unix:path=/tmp/qi-menu-locale-'))
    service=subprocess.Popen(['/nix/store/5rziv4y1hvkimk8d1x20k7afh9p5z1qd-python3-3.14.7-env/bin/python3',str(fixture),str(a.output/f'actions-{scale}.jsonl')],env=e,stdout=subprocess.PIPE,stderr=(a.output/f'service-{scale}.log').open('w'),text=True);processes.append(service)
    assert service.stdout.readline().strip()=='MPRIS_QA_READY'
    ipc('openMedia')
    def mediaWait(predicate):
     start=time.monotonic();last={}
     while time.monotonic()-start<8:
      last=json.loads(ipc('mediaState'))
      if predicate(last):return last
      time.sleep(.01)
     raise AssertionError(last)
    mediaWait(lambda s:s['hasPlayer'] and s['button'] and s['kind']=='pause');time.sleep(.5)
    for playing in [False,True,False,True]:
     start=time.monotonic();ipc('toggleMedia');state=mediaWait(lambda s:s['playing']==playing and s['kind']==('pause' if playing else 'play'));elapsed=time.monotonic()-start
     assert elapsed<.6,(elapsed,state)
     report.append(dict(scale=scale,playing=playing,latencySeconds=elapsed,state=state))
     subprocess.run(['grim',str(a.output/f'playback-{playing}-{scale}.png')],env=e,check=True,timeout=8)
    ccpath=a.source/'ui/topbar/statusarea/controlcenter/ControlCenter.qml'
    assert '_pStatus' not in ccpath.read_text()
''' +src[b:]
src=src.replace('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales','PASS actual Control Center transport clicks and event-driven glyph latency at scales')
exec(compile(src,__file__,'exec'),base.__dict__)
if __name__=='__main__':base.main()
