"""Private compositor regression: masked movable editor, Done-only dismissal."""
from pathlib import Path
import inspect, shlex
import test_shell_locale_menus_ui as base
base.__dict__['shlex']=shlex
base.QML=base.QML.replace('import QtQuick\n','import QtQuick\nimport QtTest\nimport qs.ui.topbar.statusarea.controlcenter as CC\n',1)
base.QML=base.QML.replace(' id:qa',''' id:qa
 CC.ControlGallery{id:gallery}
''',1)
base.QML=base.QML.replace('  function focusRetention()', '''  function openGallery():void{ControlCatalog.galleryOpen=true}
  function galleryState():string{
   const win=gallery.qaWindow;if(!ControlCatalog.galleryOpen || !win)return JSON.stringify({open:false})
   const panel=qa.find(win.contentItem,'control-gallery-panel');let controls=0
   function count(item){if(item.objectName==='window-minimize' || item.objectName==='window-maximize' || item.objectName==='window-close')controls++;for(const c of item.children || [])count(c)}
   count(panel)
   return JSON.stringify({open:true,x:panel.x,y:panel.y,width:panel.width,height:panel.height,screenWidth:win.width,screenHeight:win.height,controls:controls,done:!!qa.find(panel,'control-gallery-done'),mask:!!win.mask})
  }
  function dragGallery():void{const area=qa.find(gallery.qaWindow.contentItem,'control-gallery-header-drag');pointer.mousePress(area,40,12);pointer.mouseMove(area,90,42,80);pointer.mouseRelease(area,90,42)}
  function doneGallery():void{const item=qa.find(gallery.qaWindow.contentItem,'control-gallery-done');pointer.mouseClick(item,item.width/2,item.height/2)}
  function focusRetention()''',1)
src=inspect.getsource(base.main)
fixture='''  gallery=app/'ui/topbar/statusarea/controlcenter/ControlGallery.qml'
  for parent in reversed(gallery.parents):
   if parent.is_relative_to(app) and parent.is_symlink():
    original=parent.resolve();parent.unlink();parent.mkdir()
    for child in original.iterdir():(parent/child.name).symlink_to(child,target_is_directory=child.is_dir())
  content=gallery.read_text();gallery.unlink();gallery.write_text(content.replace('    id: root','    id: root\\n    property var qaWindow:null',1).replace('                id: win','                id: win\\n                Component.onCompleted:root.qaWindow=win',1))
'''
src=src.replace("  (app/'ReviewSettings.qml').write_text",fixture+"  (app/'ReviewSettings.qml').write_text",1)
a=src.index("    wait(lambda s:s['ready']);")
b=src.index('    os.killpg(proc.pid',a)
src=src[:a]+'''    wait(lambda s:s['ready'])
    def galleryState():return json.loads(ipc('galleryState'))
    for lang in ['en','pt_BR','es']:
     ipc('language',lang);wait(lambda s:s['lang']==lang);ipc('openGallery');time.sleep(.5)
     before=galleryState();assert before['open'] and before['mask'] and before['done'] and before['controls']==0,before
     assert before['width']<before['screenWidth'] and before['height']<before['screenHeight'],before
     ipc('dragGallery');time.sleep(.1);after=galleryState();assert after['x']>before['x'] and after['y']>before['y'],(before,after)
     subprocess.run(['grim',str(a.output/f'overlay-{lang}-{scale}.png')],env=e,check=True,timeout=8)
     ipc('doneGallery');time.sleep(.1);assert not galleryState()['open']
     report.append(dict(scale=scale,lang=lang,before=before,after=after))
''' +src[b:]
src=src.replace("PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales","PASS control editor overlay bounds, pointer drag, Done-only controls and dismissal at scales")
exec(compile(src,__file__,'exec'),base.__dict__)
if __name__=='__main__':base.main()
