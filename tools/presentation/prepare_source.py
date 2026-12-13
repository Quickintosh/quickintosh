#!/usr/bin/env python3
"""Prepare a replay copy of a BUILT Quickintosh source, never the host installation."""
from pathlib import Path
import argparse,shutil
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--destination',type=Path,required=True);a=p.parse_args();root=a.destination.resolve();origin=a.source.resolve();assert root.is_relative_to('/tmp') and root!=origin,'Use a new /tmp recording directory';root.mkdir(parents=True,exist_ok=True);assert not list(root.iterdir()),'Destination must be empty'
for child in origin.iterdir():(root/child.name).symlink_to(child.resolve(),target_is_directory=child.is_dir())
def detach(rel):
 p=root/rel;s=p.read_text();p.unlink();p.write_text(s);return p,s
# Expose a hub handle only to the capture IPC. No rendering or animation code changes.
p,s=detach('RosaIntegration.qml');p.write_text(s.replace('    id: root','    id: root\n    readonly property var captureHub:islandLoader.item',1))
p,s=detach('shell.qml');s=s.replace('    FloatingMusic {}','    FloatingMusic {id:presentationFloatingPlayer}');s=s.replace('import qs.services as RenderPolicy','import qs.rosa.services as PresentationIsland\nimport qs.services as RenderPolicy',1);pos=s.rfind('}')
api='''
IpcHandler {target:'presentation'
 function forecast():void{
  const w=RenderPolicy.WeatherState
  w.city='Lisbon';w.tempC=21;w.weatherCode=1;w.description='Mostly clear';w.isDay=true
  w.hourly=[21,22,23,22,21,20].map((temp,i)=>({time:'2026-12-12T'+(12+i)+':00',temp,code:i<3?1:2,isDay:true}))
  w.forecast=[23,22,20,19,20,21,22].map((tempMax,i)=>({date:'2026-12-'+(12+i),tempMax,tempMin:tempMax-6,code:i%3}))
  w.available=true
 }
 function seedNotes():void{if(!NotesState.notes.length){NotesState.addNote('A little space to think\\nIdeas for the next thing.');NotesState.addNote('Weekend plans\\nTake the scenic route.')}}
 function theme(mode:string):void{ShellConfig.options.appearance.mode=mode}
 function detail(key:string):void{ShelfState.openDetail(key)}
 function editing(on:bool):void{ShelfState.editing=on}
 function basket(on:bool):void{ShelfState.basketOpen=on}
 function transform(on:bool):void{ShelfState.transformPaths=[Quickshell.env('HOME')+'/Downloads/Quickintosh.png'];ShelfState.transformOpen=on}
 function init():void{forecast();appRoot.interfaceShown=true;ShellConfig.options.dockAppearance.stackDisplay='folder';ShellConfig.options.dockAppearance.stackPreferences=[{path:Quickshell.env('HOME')+'/Downloads',display:'folder',view:'grid'}];PresentationIsland.IslandConfig.setStyle('privacy',false);PresentationIsland.IslandConfig.setStyle('srcSys',false)}
 function panel(name:string):void{appRoot.ccOpened=name==='control';appRoot.notifCenterOpened=name==='notifications';appRoot.appleMenuOpened=name==='apple';appRoot.volumeOpened=name==='volume'}
 function wallpaper(path:string,video:bool):void{ShellConfig.options.wallpaper.videoPath=video ? path:'';ShellConfig.options.wallpaper.path=video ? '':path}
 function floatPlayer(on:bool):void{if(on)presentationFloatingPlayer.content='player';ShelfState.playerOpen=on}
 function preview(path:string):void{QuickLookState.show([path],0,'presentation')}
 function clearPreview():void{QuickLookState.close()}
 function event(kind:string,expanded:bool):void{const h=rosaIsland.captureHub;if(!h)return;h.endDemo();h.downloadPhase='';
  if(kind==='download' || kind==='download-done'){h.downloadPhase=kind==='download' ? 'busy':'ok';h.downloadPath=Quickshell.env('HOME')+'/Downloads/Quickintosh.png';return}
  if(kind==='volume'){PresentationIsland.IslandConfig.setStyle('srcOsd',true);PresentationIsland.Feedback.flash('󰕾',.64,true,'Volume',false,'volume');return}
  if(kind==='notif'){h.arrive({app:'Quickintosh',summary:'Welcome to Quickintosh',body:'Your desktop, ready for the next thing.',image:'',icon:'',live:null});return}
  h.showDemo(kind);h.demoWide=expanded
 }
 function clearEvent():void{const h=rosaIsland.captureHub;if(h){h.endDemo();h.downloadPhase=''}}
}
'''
p.write_text(s[:pos]+api+s[pos:])
p,s=detach('settings.qml');s=s.replace("  target:'settingsWindow'",'''  target:'settingsWindow'
  function presentationIcon():string{let found=null;function visit(i){if(i.objectName==='custom-accent-add-icon')found=i;for(const c of i.children || [])visit(c)}visit(window.contentItem);if(!found)return '{}';const p=found.mapToItem(found.parent,found.width/2,found.height/2);return JSON.stringify({x:p.x,y:p.y,expectedX:found.parent.width/2,expectedY:found.parent.height/2})}
  function presentationSaveIcon(path:string):void{function visit(i){if(i.objectName==='custom-accent-add-icon')i.parent.grabToImage(r=>r.saveToFile(path));for(const c of i.children || [])visit(c)}visit(window.contentItem)}
''',1);p.write_text(s)
# Resolve the existing literal home token without touching production sources.
for rel in ['ui','ui/dock']:
 p=root/rel;src=p.resolve();p.unlink();p.mkdir()
 for child in src.iterdir():(p/child.name).symlink_to(child.resolve(),target_is_directory=child.is_dir())
p,s=detach('ui/dock/Dock.qml');p.write_text(s.replace('"$HOME/.config/quickintosh/dock"','Quickshell.env("HOME")+"/.config/quickintosh/dock"'))
print('Prepared capture-only source:',root)

# Independent real wallpaper component: UI work cannot block its decoder.
(root/"presentation-wallpaper.qml").write_text((Path(__file__).parent/"studio/presentation-wallpaper.qml").read_text())

# Avoid two background video decoders: move the existing wallpaper to its own process.
rel='ui/topbar/statusarea/spotlight/SpotlightWindow.qml'
parent=root
for part in Path(rel).parts[:-1]:
 parent=parent/part
 if parent.is_symlink():
  original=parent.resolve();parent.unlink();parent.mkdir()
  for child in original.iterdir():(parent/child.name).symlink_to(child.resolve(),target_is_directory=child.is_dir())
p,s=detach(rel)
p.write_text(s.replace('model: Quickshell.screens\n        PanelWindow {\n            id: bgWin','model: [] // Private studio has one independent wallpaper renderer.\n        PanelWindow {\n            id: bgWin'))
