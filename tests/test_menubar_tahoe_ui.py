"""Real menus and status targets on a private bus/compositor, at four scales."""
from pathlib import Path
import argparse,json,os,re,subprocess,tempfile,time,shutil,signal,importlib.util,types
from PIL import Image

QML='''import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Io
import qs.services
import qs.ui.topbar.statusarea as Status
import qs.ui.topbar.statusarea.controlcenter as CC
import qs.ui.topbar.statusarea.notifcenter as Notifications
import qs.ui.topbar.menubar.applemenu as Apple
import qs.ui.topbar.menubar.globalmenu as Global
import qs.ui.widgets as Widgets
ShellRoot {
 id:qa
 property string selected:""
 property int picked:0
 Component.onCompleted:{ShellConfig.options.topbar.showSystemTray=false;ShellConfig.options.topbar.showWifi=true;ShellConfig.options.topbar.showBluetooth=true;ShellConfig.options.topbar.showControlCenter=true}
 PanelWindow{id:back;anchors{top:true;bottom:true;left:true;right:true}exclusionMode:ExclusionMode.Ignore;WlrLayershell.layer:WlrLayer.Background;color:'#164e87'
  Rectangle{anchors.fill:parent;gradient:Gradient{GradientStop{position:0;color:'#65afd6'}GradientStop{position:.5;color:'#174e88'}GradientStop{position:1;color:'#192a45'}}}
  Repeater{model:12;Rectangle{x:index*100;y:0;width:24;height:parent.height;color:index%2 ? '#4b7597':'#3472a0'}}
 }
 PanelWindow{id:bar;anchors{top:true;left:true;right:true}implicitHeight:32;color:'transparent';WlrLayershell.layer:WlrLayer.Top
  Status.StatusArea{id:area;anchors{right:parent.right;verticalCenter:parent.verticalCenter;rightMargin:20}hostWindow:bar;barWidth:bar.width
   onToggleCC:qa.open('cc');onToggleVolume:x=>qa.open('status');onToggleBattery:x=>qa.open('status');onToggleWifi:x=>qa.open('status');onToggleBluetooth:x=>qa.open('status')}
  Global.GlobalMenuBar{id:appmenus;anchors{left:parent.left;verticalCenter:parent.verticalCenter;leftMargin:60}}
  Item{id:host;anchors.fill:parent;Widgets.WidgetContextMenu{id:widgetMenu;onChosen:action=>qa.picked++}}
 }
 Global.PopupMenu{id:menu;opened:qa.selected==='global';xPos:200;yPos:40;items:[{label:'Nova aba',shortcut:'⌘T',action:'new'},{label:'Nova janela',shortcut:'⌘N',action:'window'},{separator:true},{label:'Fechar aba',action:'close'}];onCloseRequested:qa.selected=''}
 PanelWindow{anchors{top:true;bottom:true;left:true;right:true}exclusionMode:ExclusionMode.Ignore;color:'transparent';visible:qa.selected==='notification';WlrLayershell.layer:WlrLayer.Overlay;WlrLayershell.namespace:'quickshell:notifcenter'
  Notifications.NotifContextMenu{anchors.fill:parent;visible_:qa.selected==='notification';menuX:200;menuY:80;notification:({id:1,appName:'QA notification'})}
 }
 CC.ControlCenter{opened:qa.selected==='cc' || qa.selected==='privacy';onClosing:qa.selected=''}
 Timer{interval:50;repeat:true;running:qa.selected==='privacy';onTriggered:MediaCaptureState.detected=[{kind:'screen',app:'QA screen sharing'}]}
 Apple.AppleMenuWindow{id:apple;opened:qa.selected==='apple';onCloseRequested:qa.selected=''}
 Status.StatusSubMenuWindow{id:status;opened:qa.selected==='status';xPos:520;onCloseRequested:qa.selected='';contentComponent:Component{Item{signal closeRequested();implicitHeight:180;Text{anchors.centerIn:parent;text:'Saída de áudio';color:'white';font.pixelSize:16}}}}
 function open(name){widgetMenu.close();appmenus.closeMenus();qa.selected=name;if('openedPanels' in StatusMenuState)StatusMenuState.openedPanels=({ccOpened:name==='cc' || name==='privacy',volumeOpened:name==='status'});if(name==='app')appmenus.openMenu(0,60,Global.GlobalMenuService.menus[0].items);if(name==='widget')widgetMenu.openAt(480,45,[{label:'Edit Widget…',action:'configure'},{label:'Remove Widget',action:'remove'},{label:'Estilo',children:[{label:'Pequeno',action:'small'},{label:'Médio',action:'medium'}]},{label:'Move Up',action:'up'}])}
 function find(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const found=find(child,name);if(found)return found}return null}
 IpcHandler{target:'tahoeQA'
  function open(name:string):void{qa.open(name)}
  function reduce(value:bool):void{SettingsPreferences.accessibility.reduceTransparency=value}
  function state():string{let targets=[];for(const key of ['volumeOpened','batteryOpened','bluetoothOpened','wifiOpened','ccOpened']){const item=qa.find(area,'menubar-target-'+key);if(item){const point=item.mapToItem(area,0,0);targets.push({key:key,shown:item.visible,x:point.x,width:item.width,height:item.height,highlight:item.children.some(c=>c.active===true && c.visible)})}}return JSON.stringify({selected:qa.selected,appIndex:appmenus.openIndex,targets:targets,picked:qa.picked,widgetOpen:widgetMenu.visible})}
 }
}'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['source','bundle','output']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--modes',nargs='+',default=['global','apple','app','status','widget','notification','cc','privacy','']);p.add_argument('--scales',type=float,nargs='+',default=[1,1.25,1.5,2]);p.add_argument('--baseline',action='store_true');p.add_argument('--hyprland',action='store_true');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 wrapper=(a.bundle/'runtime/bin/quickintosh').read_text();imports={}
 for key in ['QML_IMPORT_PATH','QT_PLUGIN_PATH']:
  values=re.findall(r'export '+key+r'="([^"\n]+)"',wrapper)
  imports[key]=':'.join(re.sub(r'\$\{[^}]+\}','',v).strip(':') for v in values)
 qs='/nix/store/84llqjz63a7x3mb44hd5d289i42zayhc-quickshell-wrapped-0.3.1/bin/qs'
 with tempfile.TemporaryDirectory(prefix='qm-') as tmp:
  root=Path(tmp);runtime=root/'r';runtime.mkdir(mode=0o700);app=root/'app';app.mkdir()
  for item in a.source.iterdir():
   if item.name!='shell.qml':(app/item.name).symlink_to(item)
  (app/'shell.qml').write_text(QML)
  e=dict(os.environ,**imports,HOME=tmp,XDG_RUNTIME_DIR=str(runtime),XDG_CONFIG_HOME=tmp+'/config',XDG_STATE_HOME=tmp+'/state',XDG_CACHE_HOME=tmp+'/cache',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path='+tmp+'/bus',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORM='wayland',QT_QPA_PLATFORMTHEME='',HYPRLAND_INSTANCE_SIGNATURE='private-tahoe-test',WLR_BACKENDS='headless',WLR_RENDERER='gles2',WLR_RENDER_DRM_DEVICE='/dev/dri/renderD128',WLR_LIBINPUT_NO_DEVICES='1',XDG_CURRENT_DESKTOP='sway')
  for key in ['DISPLAY','WAYLAND_DISPLAY','SWAYSOCK','QT_SCALE_FACTOR']:e.pop(key,None)
  (root/'sway.conf').write_text('output * mode 2560x1600\n')
  if a.hyprland:
   e.update(AQ_BACKEND='headless',HYPRLAND_NO_SD_NOTIFY='1',HYPRLAND_NO_RT='1')
   e['PATH']=str(a.bundle/'runtime/bin')+':'+e['PATH']
   library=re.search(r'load-plugin.py hyprglass (/nix/store/[^ ]+/lib/hyprglass.so)',wrapper).group(1)
   include=Path(e['XDG_STATE_HOME'])/'quickintosh/settings/native-glass-config.lua'
   config='hl.monitor({output="",mode="2560x1600@60",position="auto",scale=1})\nhl.config({misc={disable_hyprland_logo=true,disable_splash_rendering=true,disable_xdg_env_checks=true},animations={enabled=false}})\n'
   config+='hl.workspace_rule({workspace="2",default=true,persistent=true})\n'
   config+='dofile('+json.dumps(str(Path(__file__).resolve().parents[1]/'modules/quickintosh/menu-bar/layout/session-start.lua'))+')\n'
   config+='hl.plugin.load('+json.dumps(library)+')\nhl.plugin.hyprglass.config({enabled=true,layers={enabled=true}})\n'
   config+='local f=io.open('+json.dumps(str(include))+',"r");if f then f:close();dofile('+json.dumps(str(include))+') end\n'
   (root/'hyprland.lua').write_text(config)
  parentenv=dict(e)
  if a.hyprland:
   shim=root/'weston-core-v6.so'
   subprocess.run(['cc','-shared','-fPIC','-O2',str(Path(__file__).parent/'fixtures/weston_compositor_v6.c'),'-o',str(shim),'-ldl'],check=True)
   parentenv['LD_PRELOAD']=str(shim)
  processes=[];inner=None
  try:
   bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address='+e['DBUS_SESSION_BUS_ADDRESS']],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);processes.append(bus);e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip()
   with (a.output/('parent-compositor.log' if a.hyprland else 'compositor.log')).open('w') as f:sw=subprocess.Popen(['/nix/store/bym3mrisbsrph2654wj5bhc1x5ijhv0q-weston-16.0.0/bin/weston','--backend=headless','--renderer=gl','--width=2560','--height=1600','--socket=wayland-outer','--idle-time=0','--no-config'] if a.hyprland else ['/nix/store/25r5j8hwb9z9pp43zc9xqsgm21p30mv3-sway-unwrapped-1.12/bin/sway','-c',str(root/'sway.conf')],env=parentenv,stdout=f,stderr=f);processes.append(sw)
   for _ in range(100):
    sockets=[s for s in runtime.glob('wayland-*') if s.is_socket()]
    if sockets:break
    assert sw.poll() is None,'Private parent compositor exited';time.sleep(.1)
   assert sockets;e['WAYLAND_DISPLAY']=sockets[0].name
   if a.hyprland:
    parent_socket=e['WAYLAND_DISPLAY']
    innerenv=dict(e)
    with (a.output/'compositor.log').open('w') as f:inner=subprocess.Popen([str(a.bundle/'runtime/bin/start-hyprland'),'--no-nixgl','--path',str(a.bundle/'runtime/bin/Hyprland'),'--','--config',str(root/'hyprland.lua')],env=innerenv,stdout=f,stderr=f,start_new_session=True);processes.append(inner)
    for _ in range(150):
     sockets=[s for s in runtime.glob('wayland-*') if s.is_socket() and s.name!=parent_socket]
     if sockets:break
     assert inner.poll() is None,(a.output/'compositor.log').read_text()[-5000:];time.sleep(.1)
    assert sockets;e['WAYLAND_DISPLAY']=sockets[0].name
    sockets=list(runtime.glob('hypr/*/.socket.sock'));assert sockets
    e['HYPRLAND_INSTANCE_SIGNATURE']=sockets[0].parent.name
    def ctl(*args):return subprocess.check_output([str(a.bundle/'runtime/bin/hyprctl'),*args],env=e,text=True,stderr=subprocess.STDOUT,timeout=10)
    assert not ctl('configerrors').strip()
    time.sleep(.3)
    if not json.loads(ctl('-j','monitors')):ctl('output','create','wayland')
    for _ in range(50):
     monitors=json.loads(ctl('-j','monitors'))
     if monitors:break
     time.sleep(.1)
    assert monitors,ctl('systeminfo')
    ctl('eval','hl.dispatch(hl.dsp.focus({workspace=2}))');ctl('reload');time.sleep(.3)
    assert json.loads(ctl('-j','monitors'))[0]['activeWorkspace']['id']==2,'Reload stole workspace focus'
    spec=importlib.util.spec_from_file_location('glass',Path(__file__).resolve().parents[1]/'modules/quickintosh/compositor/native_glass.py');glass=importlib.util.module_from_spec(spec);spec.loader.exec_module(glass)
    def lua(v):
     if isinstance(v,dict):return '{'+','.join('['+json.dumps(k)+']='+lua(value) for k,value in v.items())+'}'
     if isinstance(v,bool):return 'true' if v else 'false'
     return json.dumps(v)
    api=types.SimpleNamespace(STATE=include.parent,os=types.SimpleNamespace(environ=e),lua=lua,run=lambda argv:ctl(*argv[1:]),write_json=lambda path,value:path.write_text(json.dumps(value)))
    glass.apply(api,{})
    assert not ctl('configerrors').strip()
    ctl('seterror','disable')

   results=[]
   for scale in a.scales:
    e['QT_SCALE_FACTOR']=str(scale);log=a.output/('qml-'+str(scale)+'.log')
    with log.open('w') as f:process=subprocess.Popen([qs,'-p',str(app)],env=e,stdout=f,stderr=f,start_new_session=True);processes.append(process)
    def ipc(method,*args):return subprocess.check_output([qs,'-p',str(app),'ipc','call','tahoeQA',method,*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
    state=None
    for _ in range(120):
     assert process.poll() is None,log.read_text()[-4000:]
     try:state=json.loads(ipc('state'));break
     except (ValueError,subprocess.SubprocessError):time.sleep(.1)
    assert state is not None,log.read_text()
    for mode in a.modes:
     ipc('open',mode);time.sleep(.65);state=json.loads(ipc('state'));state.update(scale=scale,mode=mode);results.append(state)
     if not a.baseline:
      assert state['appIndex']==(0 if mode=='app' else -1),state
      assert len(state['targets'])==5,state
      assert all(abs(t['height']-26)<.01 for t in state['targets']),state
      visible=[t for t in state['targets'][:4] if t['shown']]
      for left,right in zip(visible,visible[1:]):
       assert abs(right['x']-left['x']-left['width']-2)<.01,state
      highlighted=[t['key'] for t in state['targets'] if t['highlight']]
      assert highlighted==(['ccOpened'] if mode in ['cc','privacy'] else ['volumeOpened'] if mode=='status' else []),state
     if mode:
      subprocess.run(['grim',str(a.output/(mode+'-'+str(scale)+'.png'))],env=e,check=True,timeout=10,stderr=subprocess.DEVNULL)
    ipc('reduce','true');ipc('open','global');time.sleep(.5)
    subprocess.run(['grim',str(a.output/('reduced-'+str(scale)+'.png'))],env=e,check=True,timeout=10,stderr=subprocess.DEVNULL)
    os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=8);processes.remove(process)
    if a.hyprland:
     assert json.loads(ctl('-j','monitors'))[0]['activeWorkspace']['id']==2,'Shell/menu restart stole workspace focus'
    errors=[line for line in log.read_text().splitlines() if any(t in line for t in ['ReferenceError','TypeError','Cannot assign','is not a type'])]
    assert not errors,errors[:12]
   if a.hyprland:
    stats=json.loads(ctl('-j','hyprglass','stats'));draws=sum(m['layerGlassDraws'] for m in stats['monitors']);assert draws>0,stats
    (a.output/'native-glass-stats.json').write_text(json.dumps(stats,indent=2))
   (a.output/'result.json').write_text(json.dumps(results,indent=2))
   print('PASS real Apple/app/status/widget menus, scales '+str(a.scales)+', open/dismiss highlights and reduced-transparency states')
  finally:
   if a.hyprland:
    for path in runtime.glob('hypr/*/hyprland.log'):
     shutil.copyfile(path,a.output/'hyprland-detail.log')
   for proc in reversed(processes):
    if proc.poll() is None:
     if proc is inner:os.killpg(proc.pid,signal.SIGTERM)
     else:proc.terminate()
     try:proc.wait(timeout=8)
     except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=='__main__':main()
