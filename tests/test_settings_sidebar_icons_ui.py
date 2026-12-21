"""Compare real Settings sidebar artwork, padding, DPI and selected/hover states."""
from pathlib import Path
import argparse,json,os,re,subprocess,tempfile,time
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
   if a.phase=='after':
    menu=(a.source/'ui/settings/pages/TopBarPage.qml').read_text()
    menu_names=re.findall(r'settings-png/([\w-]+\.png)',menu)
    assert len(menu_names)==len(set(menu_names))==34,menu_names
    assert 'appearance.png' in menu_names
    for row in catalog:
     artwork='sharing' if row['id']=='hotspot' else row['id']
     assert row['icon']==f'../settings-png/{artwork}.png',row['id']
    names=sorted(set(names+menu_names+['energy.png']))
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
  function style(mode:string):void{WidgetState.widgetStyle=mode}
  function lockPage():void{
   ShellConfig.options.general.language='pt_BR'
   settingsObject.navigate('lock')
  }
  function headerPage():void{settingsObject.navigate('general')}
  function dockPage():void{
   const dock=ShellConfig.options.dockAppearance
   dock.position='right';dock.enable=false;dock.showPinButton=false
   dock.iconSize=57;dock.iconSpacing=9;dock.hoverToReveal=false
   settingsObject.navigate('desktop')
  }
  function dockState():string{
   const dock=ShellConfig.options.dockAppearance
   return JSON.stringify([dock.position,dock.enable,dock.showPinButton,
                          dock.iconSize,dock.iconSpacing,dock.hoverToReveal,ShellConfig.pinnedApps])
  }
  function dockReset(click:bool):string{
   const row=named(settingsObject.contentItem,'dock-position-visibility-reset')
   if(!row || !row.visible)return 'missing'
   let view=row.parent
   while(view && !(view instanceof Flickable))view=view.parent
   if(!click && view)view.contentY=Math.max(0,row.mapToItem(view.contentItem,0,0).y-200)
   if(click)pointer.mouseClick(row,row.width-32,row.height/2,Qt.LeftButton)
   return row.buttonText
  }
  function dockResetY():real{
   const row=named(settingsObject.contentItem,'dock-position-visibility-reset')
   return row.mapToItem(settingsObject.contentItem,0,0).y
  }
  function menu(expanded:bool):void{
   const bar=ShellConfig.options.topbar
   bar.notchVisible=!expanded
   bar.showSystemTray=expanded
   bar.batteryVisible=expanded
   bar.clockVisible=expanded
   bar.backgroundEnabled=expanded
   bar.blurEnabled=expanded
   bar.workspaceColorMode=expanded ? 'custom':'bar'
   bar.foregroundMode=expanded ? 'custom':'auto'
   ShellConfig.options.edges.roundMenuBackground=expanded
   settingsObject.navigate('menubar')
  }
  function menuImages():string{
   const result=[]
   function visit(item){
    if(item.objectName==='settings-sidebar-icon-image' && item.visible && item.status===Image.Ready){
     let parent=item.parent
     while(parent && !(parent instanceof Flickable))parent=parent.parent
     if(parent && !(parent instanceof ListView))result.push(String(item.source).split('/').pop())
    }
    for(const child of item.children || [])visit(child)
   }
   visit(settingsObject.contentItem)
   return JSON.stringify(result.sort())
  }
  function scrollToIcon(key:string):string{
   let target=null
   function visit(item){
    if(item.objectName==='settings-sidebar-icon-image' && item.visible && String(item.source).endsWith('/'+key+'.png')){
     let parent=item.parent
     while(parent && !(parent instanceof Flickable))parent=parent.parent
     if(parent && !(parent instanceof ListView))target=[item,parent]
    }
    for(const child of item.children || [])visit(child)
   }
   visit(settingsObject.contentItem)
   if(!target)return 'missing'
   const [item,view]=target
   view.contentY=Math.max(0,Math.min(view.contentHeight-view.height,item.mapToItem(view.contentItem,0,0).y-100))
   return item.status===Image.Ready ? String(item.source):'loading'
  }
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
       if state['ready'] and state['count']==len(names):break
      except (ValueError,subprocess.SubprocessError):pass
      time.sleep(.1)
     else:raise AssertionError('Icon gallery not ready')
     if a.phase=='after':
      ipc('theme','dark');ipc('style','dark');time.sleep(.4)
      assert json.loads(ipc('state'))['ready']
     for size in [17,20,22,23,27,19]:
      target=folder/str(size);target.mkdir(exist_ok=True)
      for old in target.glob('*.png'):old.unlink()
      ipc('size',size)
      for _ in range(100):
       time.sleep(.05)
       if json.loads(ipc('state'))['ready']:break
      else:raise AssertionError(('Timed out loading tiles',scale,size))
      time.sleep(.1);ipc('capture',str(target))
      for _ in range(80):
       if len(list(target.glob('*.png')))==len(names):time.sleep(.1);break
       time.sleep(.05)
      for name in names:
       with Image.open(target/name) as picture:
        alpha=picture.convert('RGBA').getchannel('A');bbox=alpha.getbbox();assert bbox and bbox[0]>2 and bbox[1]>2 and bbox[2]<picture.width-2 and bbox[3]<picture.height-2,(scale,size,name,'external clipping')
      report.append(dict(scale=scale,size=size,icons=len(names),allSidesClear=True))
     subprocess.run(['grim',str(folder/'gallery.png')],env=e,check=True)
     ipc('settings');time.sleep(.7);assert ipc('hover','appearance')=='hovered';subprocess.run(['grim',str(folder/'hover.png')],env=e,check=True)
     assert ipc('select','appearance')=='selected';time.sleep(.4);assert ipc('route')=='appearance';subprocess.run(['grim',str(folder/'selected.png')],env=e,check=True)
     if a.phase=='after':
      assert ipc('historyAction','forward','hover')=='disabled'
      for mode in ['light','dark']:
       ipc('theme',mode);ipc('style','color' if mode=='light' else 'dark');time.sleep(.35)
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
      ipc('lockPage');time.sleep(.5)
      assert ipc('route')=='lock'
      snapshot('lock-selected')
      ipc('headerPage');time.sleep(.5)
      for mode,prefix in [('light',''),('dark','dark/')]:
       ipc('theme',mode);ipc('style','auto');time.sleep(.4)
       asset=ipc('scrollToIcon','general-header')
       assert asset.endswith('/settings-png/'+prefix+'general-header.png'),asset
       snapshot('general-header')
      ipc('dockPage');time.sleep(.6)
      assert ipc('dockReset','false')=='Redefinir'
      snapshot('dock-before')
      before=json.loads(ipc('dockState'))
      assert before[:6]==['right',False,False,57,9,False],before
      y=float(ipc('dockResetY'))
      ipc('dockReset','true');time.sleep(.25)
      after=json.loads(ipc('dockState'))
      assert after==['bottom',True,True]+before[3:],after
      snapshot('dock-after')
      assert abs(float(ipc('dockResetY'))-y)<2,'Dock reset moved the form'
      for expanded in [False,True]:
       ipc('menu',str(expanded).lower());time.sleep(.6)
       assert ipc('route')=='menubar'
       if expanded:
        loaded=json.loads(ipc('menuImages'))
        assert loaded==sorted(menu_names),(loaded,sorted(menu_names))
       for key in (['hide-bar','weather','battery-text','radius','appearance','logo-select'] if expanded else ['battery-text']):
        assert ipc('scrollToIcon',key).endswith('/'+key+'.png'),key
        snapshot('menu-'+key+('-expanded' if expanded else '-disabled'))
      if scale==1:
       for style in ['clear','tinted','auto','color','dark']:
        ipc('style',style);time.sleep(.4)
        snapshot('menu-'+style)
       # The dots track the window theme independently of the icon style.
       ipc('style','color')
       for mode,prefix in [('light',''),('dark','dark/')]:
        ipc('theme',mode);time.sleep(.4)
        asset=ipc('scrollToIcon','workspace-manager')
        assert asset.endswith('/settings-png/'+prefix+'workspace-manager.png'),asset
        snapshot('workspace-manager')
     text=logpath.read_text()
     assert not any('settings-png/' in line and ('Cannot open' in line or 'Error decoding' in line) for line in text.splitlines()),text[-5000:]
     for term in ['Expected token', 'ReferenceError:','TypeError:','Binding loop','Cannot assign','Failed to load configuration']:assert term not in text,text[-5000:]
    finally:
     if proc and proc.poll() is None:proc.terminate();proc.wait(timeout=5)
  finally:
   if sw.poll() is None:sw.terminate();sw.wait(timeout=5)
 (a.output/'result.json').write_text(json.dumps(report,indent=2));print('PASS',a.phase,len(names),'PNGs x 6 sizes x 4 DPI scales, Settings navigation and menu rows')
if __name__=='__main__':main()
