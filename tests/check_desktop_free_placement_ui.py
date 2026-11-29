"""Private full-QML desktop placement checks, without the user's file model."""
from pathlib import Path
import os,tempfile,subprocess,time,json,signal
assert os.environ['XDG_RUNTIME_DIR'].startswith('/tmp/')
assert os.environ['DBUS_SESSION_BUS_ADDRESS']=='unix:path=/nonexistent'
source=Path(os.environ['QI_QUICKLOOK_SOURCE']);out=Path(os.environ['QI_QUICKLOOK_OUTPUT']);out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix='qi-desktop-free-') as tmp:
 root=Path(tmp)
 for p in source.iterdir():
  if p.name not in ('shell.qml','ui'):(root/p.name).symlink_to(p,target_is_directory=p.is_dir())
 surfaceDir=root/'tahoedock';surfaceDir.unlink();surfaceDir.mkdir()
 for entry in (source/'tahoedock').iterdir():(surfaceDir/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
 surface=surfaceDir/'TahoeDockSurface.qml';surfaceText=surface.read_text().replace(' id:root',' id:root;property var reviewStack:sourceStack',1);surface.unlink();surface.write_text(surfaceText)
 (root/'ui').mkdir()
 for p in (source/'ui').iterdir():(root/'ui'/p.name).symlink_to(p,target_is_directory=p.is_dir())
 dockDir=root/'ui/dock';dockDir.unlink();dockDir.mkdir()
 for entry in (source/'ui/dock').iterdir():(dockDir/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
 dockFile=dockDir/'Dock.qml';dockSource=dockFile.read_text().replace('id: dockRoot','id: dockRoot;property var reviewSurface:tahoeSurface',1);dockFile.unlink();dockFile.write_text(dockSource)
 directory=root/'ui/desktop';directory.unlink();directory.mkdir()
 for p in (source/'ui/desktop').iterdir():(directory/p.name).symlink_to(p,target_is_directory=p.is_dir())
 p=directory/'DesktopLayer.qml';s=p.read_text().replace('id: root','id: root;property var reviewStage:stage',1).replace('id: stage','id: stage;objectName:"desktop-stage"',1);p.unlink();p.write_text(s)
 desk=root/'Desktop';desk.mkdir();(desk/'Example.txt').write_text('example');(desk/'Second.txt').write_text('second')
 downloads=root/'Downloads';downloads.mkdir();(downloads/'fixture.txt').write_text('test preview')
 (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.ui.desktop
import qs.tahoedock
import qs.ui.dock
ShellRoot{
 id:app
 property var motionSamples:[]
 property bool measuringMotion:false
 FrameAnimation{running:app.measuringMotion;onTriggered:{const s=app.surface();app.motionSamples=app.motionSamples.concat([{time:Date.now(),lens:s.lensStrength,opened:s.stackOpen,progress:s.reviewStack.progress}])}}
 DesktopLayer{id:desktop}
 Dock{id:reviewDock}
 DockTooltip{text:"Discord";width:90;height:30}
 function find(item){if(!item)return null;if(item.objectName==='desktop-stage')return item;for(const c of item.children || []){const result=find(c);if(result)return result}return null}
 function surface(){return reviewDock.reviewSurface}
 function stage(){return desktop.reviewStage}
 IpcHandler{target:'qa'
 function startMotion():void{const s=app.surface();motionSamples=[];s.lensHovered=true;s.lensPointer=1100;measuringMotion=true}
 function endMotion():string{measuringMotion=false;return JSON.stringify(motionSamples)}
 function closeDownloads():void{app.surface().stackOpen=false}
 function downloads():string{const s=app.surface();if(!s.workerReady)throw new Error("Dock backend not ready");s.openStack(Quickshell.env("HOME")+"/Downloads","Downloads",Qt.point(1100,1000),false);return "requested"}
 function downloadsState():string{const s=app.surface();return JSON.stringify({ready:s.workerReady,pending:s.stackPending,opened:s.stackOpen,files:s.files,previews:s.folderPreviews})}
 function check():string{const stage=app.stage();if(!stage)return 'no-stage';stage.iconCells=({'Example.txt':{col:0,row:0},'Second.txt':{col:1,row:1}});WidgetState.snapDesktopIcons=false;const drop=stage.computeDrop('Example.txt',stage.width-179.5,201.25);const cell=drop['Example.txt'];if(Number.isInteger(cell.col)&&Number.isInteger(cell.row))throw new Error('Free placement snapped');stage.commitCells(drop);const saved=WidgetState.iconPositions.find(p=>p.name==='Example.txt');if(saved.col!==cell.col || saved.row!==cell.row)throw new Error('Position not persisted');stage.iconPaths=({'Example.txt':'/tmp/Example.txt','Second.txt':'/tmp/Second.txt'});DesktopFiles.selectOnly('/tmp/Example.txt');DesktopFiles.toggleSelected('/tmp/Second.txt');stage.iconCells=({'Example.txt':{col:2,row:2},'Second.txt':{col:3.75,row:2.5}});for(let i=0;i<40;i++){const next=stage.computeDrop('Example.txt',i%2 ? -10000:10000,i%3 ? -10000:10000);const a=next['Example.txt'],b=next['Second.txt'];if(Math.abs(b.col-a.col-1.75)>1e-8 || Math.abs(b.row-a.row-.5)>1e-8)throw new Error('Selection compressed at edge');stage.iconCells=next}if(Math.abs(stage.cellX(stage.iconCols-1)-stage.iconPad)>1e-6)throw new Error('Left grid edge inaccessible');if(Math.abs(stage.cellY(stage.iconRows-1)+stage.iconH-stage.height+stage.iconPad)>1e-6)throw new Error('Bottom grid edge inaccessible');DesktopFiles.clearSelection();WidgetState.snapDesktopIcons=true;const snapped=stage.computeDrop('Example.txt',200.25,180.75)['Example.txt'];if(!Number.isInteger(snapped.col)||!Number.isInteger(snapped.row))throw new Error('Grid mode did not snap');const menu=DesktopFiles.desktopMenu();if(!menu.some(item=>item.action==='desktop-snap'))throw new Error('Missing grid setting');return JSON.stringify({free:cell,grid:snapped,width:stage.width,height:stage.height})}
 }
}''')
 env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_STATE_HOME=tmp+'/.state',XDG_CACHE_HOME=tmp+'/.cache');qs=env['QI_TEST_QS']
 with (out/'desktop.log').open('w') as log:
  p=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
  try:
   time.sleep(8);result=subprocess.check_output([qs,'-p',tmp,'ipc','call','qa','check'],env=env,text=True,timeout=10);data=json.loads(result);subprocess.check_output([qs,'-p',tmp,'ipc','call','qa','downloads'],env=env,text=True,timeout=10);time.sleep(.5);downloadState=json.loads(subprocess.check_output([qs,'-p',tmp,'ipc','call','qa','downloadsState'],env=env,text=True,timeout=10));assert downloadState['ready'] and downloadState['opened'] and not downloadState['pending'] and any(item['name']=='fixture.txt' for item in downloadState['files']) and any(item['name']=='fixture.txt' for items in downloadState['previews'].values() for item in items),downloadState;(out/'downloads.json').write_text(json.dumps(downloadState,indent=2));trials=[]
   for cycle in range(4):
    subprocess.check_output([qs,'-p',tmp,'ipc','call','qa','closeDownloads'],env=env,text=True,timeout=10);subprocess.check_output([qs,'-p',tmp,'ipc','call','qa','startMotion'],env=env,text=True,timeout=10);time.sleep(.25);subprocess.check_output([qs,'-p',tmp,'ipc','call','qa','downloads'],env=env,text=True,timeout=10);time.sleep(.4);samples=json.loads(subprocess.check_output([qs,'-p',tmp,'ipc','call','qa','endMotion'],env=env,text=True,timeout=10));opening=[s for s in samples if s['opened'] and 0<s['progress']<1];assert len(opening)>=3,samples;assert all(b['progress']>=a['progress'] for a,b in zip(opening,opening[1:])),opening;assert all(b['lens']<=a['lens']+.00001 for a,b in zip(opening,opening[1:])),opening;trials.append(samples)
   (out/'downloads-motion.json').write_text(json.dumps(trials,indent=2))
   (out/'placement.json').write_text(json.dumps(data,indent=2));subprocess.run(['grim',str(out/'desktop.png')],env=env,check=True);print('DESKTOP_FREE_AND_GRID_OK',flush=True)
  finally:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=10)
 text=(out/'desktop.log').read_text();assert not any(s in text for s in ['TypeError','ReferenceError','Binding loop','Failed to load configuration']),text[-4000:]
