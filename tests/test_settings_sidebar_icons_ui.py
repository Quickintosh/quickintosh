"""Compare real Settings sidebar artwork, padding, DPI and selected/hover states."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time
from PIL import Image


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 for name in ['source','environment','output']:parser.add_argument('--'+name,type=Path,required=True)
 parser.add_argument('--overlay-icon',type=Path)
 parser.add_argument('--phase',choices=['before','after'],default='after');a=parser.parse_args();a.output.mkdir(parents=True,exist_ok=True);report=[]
 with tempfile.TemporaryDirectory(prefix='qi-i-settings-icons-') as tmp:
  root=Path(tmp);runtime=root/'runtime';runtime.mkdir(mode=0o700);(root/'sway.conf').write_text('output * mode 1400x1000\n')
  e=dict(os.environ,**json.loads(a.environment.read_text()));e.update(HOME=tmp,XDG_RUNTIME_DIR=str(runtime),XDG_CONFIG_HOME=tmp+'/config',XDG_DATA_HOME=tmp+'/data',XDG_STATE_HOME=tmp+'/state',XDG_CACHE_HOME=tmp+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORMTHEME='',WLR_BACKENDS='headless',WLR_RENDERER='gles2',WLR_RENDER_DRM_DEVICE='/dev/dri/renderD128',WLR_LIBINPUT_NO_DEVICES='1')
  for key in ['DISPLAY','WAYLAND_DISPLAY','SWAYSOCK']:e.pop(key,None)
  with (a.output/'compositor.log').open('w') as log:sw=subprocess.Popen(['/nix/store/25r5j8hwb9z9pp43zc9xqsgm21p30mv3-sway-unwrapped-1.12/bin/sway','-c',str(root/'sway.conf')],env=e,stdout=log,stderr=log)
  try:
   for _ in range(100):
    sockets=[p for p in runtime.glob('wayland-*') if p.is_socket()]
    if sockets:break
    assert sw.poll() is None;time.sleep(.1)
   assert sockets;e['WAYLAND_DISPLAY']=sockets[0].name
   catalog=json.loads((a.source/'settingsapp/catalog.json').read_text());names=sorted({Path(row['icon']).name for row in catalog if '../settings-png/' in row.get('icon','')})
   assert len(names)==48
   for scale in [1,1.25,1.5,2]:
    app=root/('app-'+str(scale));app.mkdir()
    for item in a.source.iterdir():
     if item.name!='shell.qml':(app/item.name).symlink_to(item)
    if a.overlay_icon:
     directory=app/'settingsapp';original=directory.resolve();directory.unlink();directory.mkdir()
     for item in original.iterdir():
      if item.name=='SettingsSidebarIcon.qml':(directory/item.name).write_bytes(a.overlay_icon.read_bytes())
      else:(directory/item.name).symlink_to(item)
    # This is the actual Settings window, with a QA-only pointer entry point.
    settings=(a.source/'settings.qml').read_text()
    if a.phase=='before':settings=settings.replace("Image{visible:modelData.id!=='account';Layout.preferredWidth:","Image{objectName:'settings-sidebar-icon-'+modelData.id;visible:modelData.id!=='account';Layout.preferredWidth:",1)
    (app/'ReviewSettings.qml').write_text(settings);directory=app/'qmldir';original=directory.read_text();directory.unlink();directory.write_text(original+'\nReviewSettings ReviewSettings.qml\n')
    folder=a.output/str(scale);folder.mkdir(exist_ok=True)
    icon="SettingsSidebarIcon{source:parent.iconSource;width:parent.edge;height:parent.edge;anchors.centerIn:parent}" if a.phase=='after' else "Image{source:parent.iconSource;width:parent.edge;height:parent.edge;anchors.centerIn:parent;sourceSize:Qt.size(64,64);fillMode:Image.PreserveAspectFit;asynchronous:true}"
    qml='''import QtQuick
import QtQuick.Layouts
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.settingsapp
ShellRoot{
 TestCase{id:pointer;when:false;name:'PrivateSettingsIconPointer'}
 property var settingsObject:null
 Component{id:settingsComponent;ReviewSettings{}}
 PanelWindow{id:win;anchors{top:true;left:true}implicitWidth:1100;implicitHeight:700;color:'transparent'
  Grid{id:gallery;columns:12;spacing:8;x:12.25;y:12.25
   Repeater{id:tiles;model:@NAMES@
    Item{required property string modelData;property real edge:23;property url iconSource:Quickshell.shellDir+'/assets/icons/settings-png/'+modelData;width:48;height:48
     @ICON@
    }
   }
  }
 }
 function named(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const hit=named(child,name);if(hit)return hit}return null}
 function ready(item){if(item instanceof Image && item.status!==Image.Ready)return false;for(const child of item.children || [])if(!ready(child))return false;return true}
 IpcHandler{target:'sidebarIconQA'
  function state():string{return JSON.stringify({ready:ready(gallery),count:tiles.count})}
  function size(edge:int):void{for(let i=0;i<tiles.count;i++)tiles.itemAt(i).edge=edge}
  function capture(path:string):void{for(let i=0;i<tiles.count;i++){const item=tiles.itemAt(i),name=item.modelData;item.grabToImage(r=>r.saveToFile(path+'/'+name),Qt.size(Math.round(48*@SCALE@),Math.round(48*@SCALE@)))}}
  function settings():void{settingsObject=settingsComponent.createObject(null);win.visible=false}
  function hover(key:string):string{const item=named(settingsObject.contentItem,'settings-sidebar-icon-'+key);if(!item)return 'missing';pointer.mouseMove(item,item.width/2,item.height/2);return 'hovered'}
  function select(key:string):string{const item=named(settingsObject.contentItem,'settings-sidebar-icon-'+key);if(!item)return 'missing';pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton);return 'selected'}
  function theme(mode:string):void{Theme.setMode(mode)}
  function historyAction(key:string,action:string):string{
   const item=named(settingsObject.contentItem,'settings-'+key)
   if(!item || !item.enabled)return 'disabled'
   const x=item.width/2,y=item.height/2
   if(action==='hover')pointer.mouseMove(item,x,y)
   if(action==='press')pointer.mousePress(item,x,y,Qt.LeftButton)
   if(action==='release')pointer.mouseRelease(item,x,y,Qt.LeftButton)
   if(action==='click')pointer.mouseClick(item,x,y,Qt.LeftButton)
   return 'ok'
  }
  function route():string{return settingsObject?.route || ''}
 }
}'''.replace('@NAMES@',json.dumps(names)).replace('@ICON@',icon).replace('@SCALE@',str(scale))
    (app/'shell.qml').write_text(qml);e['QUICKINTOSH_PAGE']='wifi';e['QT_SCALE_FACTOR']=str(scale);proc=None;logpath=folder/'qml.log';qs=e['QUICKINTOSH_TEST_QS']
    try:
     with logpath.open('w') as log:proc=subprocess.Popen([qs,'-p',str(app)],env=e,stdout=log,stderr=log)
     def ipc(*args):return subprocess.check_output([qs,'-p',str(app),'ipc','call','sidebarIconQA',*map(str,args)],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5).strip()
     end=time.monotonic()+15
     while time.monotonic()<end:
      assert proc.poll() is None,logpath.read_text()[-4000:]
      try:
       state=json.loads(ipc('state'))
       if state['ready'] and state['count']==48:break
      except (ValueError,subprocess.SubprocessError):pass
      time.sleep(.1)
     else:raise AssertionError('Icon gallery not ready')
     for size in [19,23,27]:
      target=folder/str(size);target.mkdir(exist_ok=True);ipc('size',size);time.sleep(.1);ipc('capture',str(target))
      for _ in range(80):
       if len(list(target.glob('*.png')))==48:break
       time.sleep(.05)
      for name in names:
       with Image.open(target/name) as picture:
        alpha=picture.convert('RGBA').getchannel('A');bbox=alpha.getbbox();assert bbox and bbox[0]>2 and bbox[1]>2 and bbox[2]<picture.width-2 and bbox[3]<picture.height-2,(scale,size,name,'external clipping')
      report.append(dict(scale=scale,size=size,icons=48,allSidesClear=True))
     subprocess.run(['grim',str(folder/'gallery.png')],env=e,check=True)
     ipc('settings');time.sleep(.7);assert ipc('hover','appearance')=='hovered';subprocess.run(['grim',str(folder/'hover.png')],env=e,check=True)
     assert ipc('select','appearance')=='selected';time.sleep(.4);assert ipc('route')=='appearance';subprocess.run(['grim',str(folder/'selected.png')],env=e,check=True)
     if a.phase=='after':
      assert ipc('historyAction','forward','hover')=='disabled'
      for mode in ['light','dark']:
       ipc('theme',mode);time.sleep(.35)
       def snapshot(state):
        time.sleep(.2)
        subprocess.run(['grim',str(folder/(mode+'-'+state+'.png'))],env=e,check=True)
       snapshot('rest')
       for action in ['hover','press','release']:
        assert ipc('historyAction','back',action)=='ok'
        snapshot(action)
       assert ipc('route')!='appearance'
       assert ipc('historyAction','forward','click')=='ok'
       time.sleep(.35)
       assert ipc('route')=='appearance'
       ipc('hover','appearance')
     text=logpath.read_text()
     for term in ['ReferenceError:','TypeError:','Binding loop','Cannot assign','Failed to load configuration']:assert term not in text,text[-5000:]
    finally:
     if proc and proc.poll() is None:proc.terminate();proc.wait(timeout=5)
  finally:
   if sw.poll() is None:sw.terminate();sw.wait(timeout=5)
 (a.output/'result.json').write_text(json.dumps(report,indent=2));print('PASS',a.phase,'48 PNGs x 3 sizes x 4 DPI scales; four-sided padding; actual Settings hover/selection/navigation')
if __name__=='__main__':main()
