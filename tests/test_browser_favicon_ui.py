"""Compiled artwork fallback on a private compositor, bus and browser profile."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time
from test_browser_favicon import chromium
from PIL import Image

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 for name in ['source','environment','output']:parser.add_argument('--'+name,type=Path,required=True)
 parser.add_argument('--scale',default='1');a=parser.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='qi-review-browser-art-') as temporary:
  root=Path(temporary);runtime=root/'runtime';runtime.mkdir(mode=0o700);app=root/'app';app.mkdir()
  for item in a.source.iterdir():
   if item.name!='shell.qml':(app/item.name).symlink_to(item)
  profile=root/'config/ardia/Default';blob=chromium(profile)
  import sqlite3
  from contextlib import closing
  with closing(sqlite3.connect(profile/'History')) as c,c:c.execute('UPDATE urls SET title=?',('Levitating',))
  art=root/'native.png';art.write_bytes(blob)
  e=dict(os.environ,**json.loads(a.environment.read_text()))
  e.update(HOME=temporary,XDG_RUNTIME_DIR=str(runtime),XDG_CONFIG_HOME=str(root/'config'),XDG_CACHE_HOME=str(root/'cache'),XDG_STATE_HOME=str(root/'state'),XDG_DATA_HOME=str(root/'data'),DBUS_SESSION_BUS_ADDRESS='unix:path='+temporary+'/bus',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',QT_SCALE_FACTOR=a.scale,QT_QPA_PLATFORM='wayland',QT_QPA_PLATFORMTHEME='',QA_MEDIA_ART='',QA_MEDIA_ART_SECOND=art.as_uri(),QA_MEDIA_IDENTITY='Ardia',QA_MEDIA_DESKTOP_ENTRY='ardia',WLR_BACKENDS='headless',WLR_RENDERER='gles2',WLR_RENDER_DRM_DEVICE='/dev/dri/renderD128',WLR_LIBINPUT_NO_DEVICES='1',XDG_CURRENT_DESKTOP='sway')
  for key in ['DISPLAY','WAYLAND_DISPLAY','SWAYSOCK']:e.pop(key,None)
  bus=sw=service=qsproc=None;qs=e['QUICKINTOSH_TEST_QS'];python='/nix/store/5rziv4y1hvkimk8d1x20k7afh9p5z1qd-python3-3.14.7-env/bin/python3'
  (root/'sway.conf').write_text('output * mode 1600x1000\nfor_window [title="Quickintosh Floating Player"] floating enable\n')
  (app/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services as Rosa
import qs.rosa.overlays as Compact
import "island-shelf" as Shelf
ShellRoot {
 id:qa
 property bool capturing:false
 property var frames:[]
 property int frameNumber:0
 Timer{interval:16;repeat:true;running:qa.capturing;onTriggered:{qa.frames=qa.frames.concat([{progress:media.metadataVisibility,x:media.metadataOffset,time:Date.now()}]);const index=++qa.frameNumber;media.grabToImage(result=>result.saveToFile('@OUTPUT@/pause-'+index+'.png'))}}
 PanelWindow { id:win; anchors{top:true;left:true} implicitWidth:600;implicitHeight:280;color:'#142a32'
  Shelf.ShelfMedia { id:media;anchors.fill:parent;anchors.margins:24;anchors.topMargin:62 }
  Compact.IslandPill{id:compact;x:24;y:12;width:implicitWidth;height:28;miniMedia:true}
 }
 Shelf.FloatingMusic{id:floating}
 function named(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const found=named(child,name);if(found)return found}return null}
 IpcHandler { target:'faviconQA'
  function floatPlayer(opened:bool):void{Rosa.IslandConfig.setStyle('floatingPlayerSize','mini');win.visible=!opened;ShelfState.playerOpen=opened}
  function floatingState():string{const image=named(floating.contentItem,'media-small-art');return JSON.stringify({visible:floating.visible,art:String(image?.source || ''),ready:image?.status===Image.Ready})}
  function toggle():void{MprisState.togglePlaying()}
  function reduce():void{SettingsPreferences.accessibility.reduceMotion=true}
  function capture(value:bool):void{qa.capturing=value}
  function state():string{return JSON.stringify({playing:MprisState.isPlaying,progress:media.metadataVisibility,offset:media.metadataOffset,browser:MprisState.browserPlayer,expanded:MprisState.expandedArtUrl,expandedSource:String(named(media,'media-small-art')?.source || ''),expandedReady:named(media,'media-small-art')?.status===Image.Ready,frames:qa.frames,title:MprisState.trackTitle,art:MprisState.artUrl,native:MprisState.nativeArtUrl,favicon:MprisState.browserFavicon,key:MprisState.faviconKey,compactArt:String(named(compact,'compact-media-art')?.source || ''),compactReady:named(compact,'compact-media-art')?.status===Image.Ready,compactFallback:named(compact,'compact-media-fallback')?.visible})}
 }
}'''.replace('@OUTPUT@',str(a.output)))
  # Provide an installed application's existing PNG in the private registry.
  registry=root/'state/quickintosh/app-identities.json';registry.parent.mkdir(parents=True,exist_ok=True);registry.write_text(json.dumps({'ardia':{'id':'ardia','name':'Ardia','icon':'/usr/share/icons/hicolor/256x256/apps/ardia.png','categories':['WebBrowser']}}))
  logpath=a.output/'qml.log'
  try:
   bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address='+e['DBUS_SESSION_BUS_ADDRESS']],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);address=bus.stdout.readline().strip();assert address.startswith(e['DBUS_SESSION_BUS_ADDRESS']);e['DBUS_SESSION_BUS_ADDRESS']=address
   with (a.output/'compositor.log').open('w') as log:sw=subprocess.Popen(['/nix/store/25r5j8hwb9z9pp43zc9xqsgm21p30mv3-sway-unwrapped-1.12/bin/sway','-c',str(root/'sway.conf')],env=e,stdout=log,stderr=log)
   for _ in range(100):
    sockets=[p for p in runtime.glob('wayland-*') if p.is_socket()]
    if sockets:break
    assert sw.poll() is None,(a.output/'compositor.log').read_text();time.sleep(.1)
   assert sockets;e['WAYLAND_DISPLAY']=sockets[0].name
   service=subprocess.Popen([python,str(Path(__file__).parent/'fixtures/mpris_player.py'),str(root/'actions.jsonl')],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);assert service.stdout.readline().strip()=='MPRIS_QA_READY'
   with logpath.open('w') as log:qsproc=subprocess.Popen([qs,'-p',str(app)],env=e,stdout=log,stderr=log)
   def state():return json.loads(subprocess.check_output([qs,'-p',str(app),'ipc','call','faviconQA','state'],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5))
   def wait(predicate):
    end=time.monotonic()+20;last={}
    while time.monotonic()<end:
     assert qsproc.poll() is None,logpath.read_text()[-5000:]
     try:
      last=state()
      if predicate(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(last)
   def track(name):
    subprocess.run(['gdbus','call','--session','--dest','org.mpris.MediaPlayer2.quickintoshQA','--object-path','/org/mpris/MediaPlayer2','--method','org.mpris.MediaPlayer2.TrackList.GoTo','/org/mpris/MediaPlayer2/track/'+name],env=e,check=True,stdout=subprocess.DEVNULL)
   first=wait(lambda s:s['favicon'] and not s['native'] and s['compactReady'] and s['compactArt']==s['art'] and not s['compactFallback']);assert first['art'].endswith('.png');assert first['browser'] and first['expanded'] and first['expanded']!=first['favicon'],first
   wait(lambda s:s['expandedReady'] and s['expandedSource']==s['expanded'])
   def ipc(method,*args):return subprocess.check_output([qs,'-p',str(app),'ipc','call','faviconQA',method,*map(str,args)],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   ipc('capture','true');ipc('toggle');paused=wait(lambda s:not s['playing'] and s['progress']<.001);time.sleep(.05);ipc('capture','false');frames=state()['frames'];middle=[f['progress'] for f in frames if .02<f['progress']<.98];assert len(middle)>=3,frames;assert paused['offset']>0
   captures=sorted(a.output.glob('pause-*.png'),key=lambda p:int(p.stem.split('-')[-1]));assert len(captures)>=3,len(captures)
   def top_alpha(path):
    with Image.open(path) as image:
     values=list(image.convert('RGBA').crop((0,0,image.width,80)).getchannel('A').getdata());return sum(values)/len(values)
   assert top_alpha(captures[0])>top_alpha(captures[-1])+5
   assert all(frames[i]['progress']>=frames[i+1]['progress'] for i in range(len(frames)-1)),frames
   (a.output/'pause-timeline.json').write_text(json.dumps(frames,indent=1))
   ipc('toggle');wait(lambda s:s['playing'] and s['progress']>.999)
   ipc('toggle');time.sleep(.08);mid=state();assert 0<mid['progress']<1,mid
   ipc('toggle');wait(lambda s:s['playing'] and s['progress']>.999)
   ipc('reduce');ipc('toggle');wait(lambda s:not s['playing'] and s['progress']==0);ipc('toggle');wait(lambda s:s['playing'] and s['progress']==1)
   ipc('floatPlayer','true');time.sleep(.5);floating=json.loads(ipc('floatingState'));assert floating['visible'] and floating['ready'] and floating['art']==state()['expanded'],floating
   subprocess.run(['grim',str(a.output/'floating.png')],env=e,check=True);ipc('floatPlayer','false')
   subprocess.run(['grim',str(a.output/'favicon.png')],env=e,check=True)
   track('second');native=wait(lambda s:s['native']==art.as_uri() and s['art']==art.as_uri() and not s['favicon'] and s['compactArt']==art.as_uri() and s['compactReady'] and not s['compactFallback'])
   assert native['expanded']==first['expanded'] and native['expanded']!=art.as_uri(),native
   track('test');wait(lambda s:s['favicon'] and not s['native'] and s['compactArt']==s['art'] and s['compactReady'])
   service.terminate();service.wait(timeout=5);wait(lambda s:not s['art'] and not s['favicon'] and not s['compactArt'])
   e.update(QA_MEDIA_ART=art.as_uri(),QA_MEDIA_IDENTITY='QA Audio Player',QA_MEDIA_DESKTOP_ENTRY='qa-audio')
   service=subprocess.Popen([python,str(Path(__file__).parent/'fixtures/mpris_player.py'),str(root/'actions-audio.jsonl')],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);assert service.stdout.readline().strip()=='MPRIS_QA_READY'
   wait(lambda s:not s['browser'] and s['native']==art.as_uri() and s['expanded']==art.as_uri() and s['expandedReady'])
   text=logpath.read_text()
   for issue in ['ReferenceError:','TypeError:','Binding loop','Failed to load configuration','Cannot assign']:assert issue not in text,text[-5000:]
   (a.output/'result.json').write_text(json.dumps(dict(compactBrowserIcon=True,compactNativeCover=True,compactClearedAfterPlayerExit=True,cachedBrowserIcon=True,nativeCoverPriority=True,expandedBrowserIcon=True,floatingBrowserIcon=True,nonBrowserAlbumArt=True,pauseMotionFrames=len(frames),rapidReversal=True,reducedMotion=True,restoredAfterTrackSwitch=True,clearedAfterPlayerExit=True),indent=2))
   print('PASS expanded browser icon, compact-only favicon, captured pause frames and rapid reversal; native cover priority, track switch and player disappearance; private browser profile/bus/compositor')
  finally:
   for process in [qsproc,service,sw,bus]:
    if process and process.poll() is None:process.terminate();process.wait(timeout=5)

if __name__=='__main__':main()
