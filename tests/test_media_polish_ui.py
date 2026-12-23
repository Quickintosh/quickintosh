"""Capture actual media/calendar/battery surfaces in a private compositor."""
from pathlib import Path
import os,subprocess,tempfile,json,time,signal,unittest,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from test_island_compact_ui import REQUIRED
@unittest.skipUnless(all(os.environ.get(k) for k in REQUIRED),'Private compositor required')
class MediaPolishUI(unittest.TestCase):
 def test_surfaces(self):
  assert not Path(os.environ[REQUIRED[2]]).is_relative_to('/run/user')
  out=Path(os.environ['QUICKINTOSH_REVIEW_DIR'])/'media-polish';out.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(prefix='qi-review-media-polish-') as tmp:
   root=Path(tmp);source=Path(os.environ[REQUIRED[0]])
   for e in source.iterdir():
    if e.name!='shell.qml':(root/e.name).symlink_to(e,target_is_directory=e.is_dir())
   for relative in ['rosa','rosa/overlays']:
    folder=root/relative;original=folder.resolve();folder.unlink();folder.mkdir()
    for entry in original.iterdir():(folder/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
   island=root/'rosa/overlays/Island.qml';text=island.read_text();island.unlink()
   assert '    id: root' in text and '        IslandWindow {' in text
   island.write_text(text.replace('    id: root','    id: root\n    property var qaWindow:null',1).replace('        IslandWindow {','        IslandWindow {\n            Component.onCompleted:root.qaWindow=this',1))
   gates={key:threading.Event() for key in ['/small.png','/portrait.png']}
   art=(source/'island-shelf/icons/review/music.png').read_bytes()
   class ArtHandler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
     gates[self.path].wait(8);self.send_response(200);self.send_header('Content-Type','image/png');self.send_header('Content-Length',str(len(art)));self.end_headers();self.wfile.write(art)
   art_server=ThreadingHTTPServer(('127.0.0.1',0),ArtHandler);art_server.daemon_threads=True
   threading.Thread(target=art_server.serve_forever,daemon=True).start()
   (root/'shell.qml').write_text('''import QtQuick
import QtQuick.Layouts
import QtTest
import Quickshell
import Quickshell.Io
import Quickshell.Widgets
import Quickshell.Wayland
import qs.island-shelf
import qs.services
import qs.rosa.services
import qs.rosa.overlays as ReviewIsland
ShellRoot{
 ReviewIsland.Island{id:arrivalHub}
 Component.onCompleted:IslandConfig.setStyle('enabled',true)
 PanelWindow{anchors.top:true;anchors.bottom:true;anchors.left:true;anchors.right:true;exclusiveZone:-1;WlrLayershell.layer:WlrLayer.Background;Image{anchors.fill:parent;source:'file:///tmp/qi-review-dunes.png';fillMode:Image.PreserveAspectCrop}}
 TestCase{id:pointer;name:'PrivateMediaPointer';when:false}
 FloatingMusic{id:floatingPlayer}
 FloatingWindow{id:win;title:'Media Polish Review';visible:true;implicitWidth:560;implicitHeight:360;color:'transparent'
  property string page:'media'
  ClippingRectangle{anchors.fill:parent;radius:40;color:'#050509';antialiasing:true;layer.enabled:true;layer.samples:4
   Rectangle{anchors.fill:parent;gradient:Gradient{GradientStop{position:0;color:'#00000000'}GradientStop{position:1;color:'#3d265e'}}}
   Loader{id:loader;anchors.fill:parent;anchors.margins:24;sourceComponent:({media:media,queue:queue,calendar:calendar,batteries:batteries,empty:empty,icons:icons,focus:focus})[win.page]}
  }
 }
 Component{id:focus;ShelfFocus{}}
 Component{id:media;ShelfMedia{}}
 Component{id:queue;QueueShelf{}}
 Component{id:calendar;ShelfCalendar{today:new Date(2026,10,27)}}
 Component{id:batteries;BatteriesShelf{reviewDevices:[{id:'pc',name:'Laptop',kind:'laptop',percent:81,charging:true},{id:'phone',name:'Phone',kind:'phone',percent:64},{id:'bad',name:'',percent:0},{id:'offline',name:'Disconnected',percent:40,connected:false}]}}
 Component{id:empty;BatteriesShelf{reviewDevices:[]}}
 Component{id:icons;RowLayout{spacing:24;Repeater{model:['laptop.png','notch/home.svg','notch/inbox.svg','notch/grid.svg'];delegate:ColumnLayout{required property string modelData;spacing:16;ShelfIcon{icon:modelData;size:16}ShelfIcon{icon:modelData;size:24}ShelfIcon{icon:modelData;size:32}}}}}
 IpcHandler{target:'mediaQA'
  function tap(name:string):void{function find(item){if(!item.visible)return null;if(item.objectName===name)return item;for(const child of item.children || []){const hit=find(child);if(hit)return hit}return null}const item=find(floatingPlayer.contentItem);if(!item)throw new Error('Missing control '+name);pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}
  function iconInfo():string{function walk(item,rows){if(item.asset!==undefined)rows.push({icon:item.icon,asset:item.asset,children:(item.children || []).map(c=>({source:String(c.source || ''),status:c.status,visible:c.visible}))});for(const child of item.children || [])walk(child,rows)}const rows=[];walk(win.contentItem,rows);return JSON.stringify(rows)}
  function nativeArtworkState():var{const rows=[];function visit(item){if(['compact-media-art','orb-media-art'].includes(item.objectName))rows.push({name:item.objectName,visible:item.visible,status:item.status});if(['compact-media-fallback','orb-media-fallback'].includes(item.objectName))rows.push({name:item.objectName,visible:item.visible,asset:item.asset,pngReady:(item.children || []).some(child=>child.objectName==='generated-icon-image' && child.status===Image.Ready)});for(const child of item.children || [])visit(child)}if(arrivalHub.qaWindow)visit(arrivalHub.qaWindow.contentItem);return rows}
  function artworkState():var{const rows=[];function visit(item){if(item.objectName==='media-small-art' || item.objectName==='media-cover-art' || item.objectName==='queue-artwork')rows.push({name:item.objectName,visible:item.visible,status:item.status});if(item.objectName==='media-small-fallback' || item.objectName==='media-cover-fallback' || item.objectName==='queue-artwork-fallback')rows.push({name:item.objectName,visible:item.visible,asset:item.asset,pngReady:(item.children || []).some(child=>child.objectName==='generated-icon-image' && child.status===Image.Ready)});for(const child of item.children || [])visit(child)}visit(loader.item);return rows}
  function artworkCase(url:string,portrait:bool):void{ShelfState.playerOpen=false;win.visible=true;win.page='media';Qt.callLater(()=>{loader.item.portrait=portrait;loader.item.demo={media:{title:'Artwork fixture',artist:'Private review',art:url,length:203,progress:.3,playing:false}}})}
  function state():string{return JSON.stringify({nativeArtwork:nativeArtworkState(),artwork:loader.status===Loader.Ready ? artworkState():[],mediaReady:arrivalHub.mediaReady,floatingContent:floatingPlayer.content,page:win.page,playing:MprisState.isPlaying,has:MprisState.hasPlayer,loaded:loader.status===Loader.Ready,queue:ShelfState.queueData,playerOpen:ShelfState.playerOpen})}
  function page(name:string):void{win.page=name}
  function marquee():void{loader.item.demo={media:{title:'A very long track title that must scroll smoothly and expose the complete title on hover',artist:'Test Artist',length:203,progress:.3,playing:true}};Qt.callLater(()=>{function find(i){if(i.objectName==='player-title-viewport')return i;for(const c of i.children || []){const r=find(c);if(r)return r}return null}const target=find(loader.item);pointer.mouseMove(target,target.width/2,target.height/2)})}
  function marqueeState():string{function find(i){if(i.objectName==='player-title-text')return i;for(const c of i.children || []){const r=find(c);if(r)return r}return null}const text=find(loader.item);return JSON.stringify({x:text.x,width:text.width,viewport:text.parent.width})}
  function jumpQueue():void{function find(item){if(item.visible===false)return null;if(item.text==='Future Nostalgia')return item;for(const child of item.children || []){const result=find(child);if(result)return result}return null}const title=find(loader.item);if(!title)throw new Error('Missing next-track title');pointer.mouseClick(title,title.width/2,title.height/2,Qt.LeftButton)}
  function skip(which:string):void{function find(item){if(!item || item.visible===false)return null;if(item.objectName===which)return item;for(const child of item.children || []){const result=find(child);if(result)return result}return null}const button=find(loader.item);if(!button)throw new Error('Missing skip control '+which);pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
  function pause():void{MprisState.togglePlaying()}
  function floating(mode:string,content:string):void{IslandConfig.setStyle('floatingPlayerSize',mode);floatingPlayer.content=content;ShelfState.playerOpen=true;win.visible=false}
 }
}'''.replace("import qs.island-shelf","import 'island-shelf'"))
   env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_STATE_HOME=tmp+'/.state',XDG_CACHE_HOME=tmp+'/.cache',XDG_RUNTIME_DIR=os.environ[REQUIRED[2]],WAYLAND_DISPLAY=os.environ[REQUIRED[3]],HYPRLAND_INSTANCE_SIGNATURE=os.environ[REQUIRED[4]])
   bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],stdout=subprocess.PIPE,text=True)
   env['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip();env['QA_MEDIA_ART']=(root/'missing-art.png').as_uri();env.pop('DISPLAY',None)
   python='python3'
   service=subprocess.Popen([python,str(Path(__file__).parent/'fixtures/mpris_player.py'),tmp+'/actions'],env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
   assert service.stdout.readline().strip()=='MPRIS_QA_READY'
   qs=os.environ[REQUIRED[1]]
   with (out/'qml.log').open('w') as log:p=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
   def ipc(*args):
    assert p.poll() is None,(out/'qml.log').read_text()
    r=subprocess.run([qs,'-p',tmp,'ipc','call','mediaQA',*args],env=env,capture_output=True,text=True,timeout=20)
    if r.returncode:raise RuntimeError(r.stderr+r.stdout)
    return r.stdout
   def wait(predicate):
    for _ in range(150):
     try:
      s=json.loads(ipc('state'))
      if predicate(s):return s
     except (RuntimeError,ValueError,subprocess.TimeoutExpired):pass
     time.sleep(.1)
    raise AssertionError((out/'qml.log').read_text()[-5000:])
   def capture(name):
    time.sleep(.4);subprocess.run(['hyprctl','dismissnotify','-1'],env=env,capture_output=True)
    subprocess.run(['grim','-l','1',str(out/(name+'.png'))],env=env,check=True)
   def resize(w,h):
    command='for _,w in ipairs(hl.get_windows()) do if w.title=="Media Polish Review" then hl.dispatch(hl.dsp.window.float({action="enable",window="address:"..w.address}));hl.dispatch(hl.dsp.window.resize({x='+str(w)+',y='+str(h)+',window="address:"..w.address})) end end'
    subprocess.run(['hyprctl','eval',command],env=env,capture_output=True,check=True)
   try:
    wait(lambda s:s['has'] and s['loaded']);resize(560,290);capture('media-playing');ipc('pause');wait(lambda s:not s['playing']);capture('media-paused');self.assertFalse(json.loads(ipc('state'))['mediaReady']);started=time.monotonic();ipc('pause');time.sleep(1);self.assertFalse(json.loads(ipc('state'))['mediaReady']);wait(lambda s:s['mediaReady']);self.assertGreaterEqual(time.monotonic()-started,1.8)
    native=json.loads(ipc('state'))['nativeArtwork'];native_by_name={row['name']:row for row in native}
    for prefix in ['compact-media','orb-media']:
     self.assertEqual(native_by_name[prefix+'-art']['status'],3,native);self.assertEqual(native_by_name[prefix+'-fallback']['asset'],'music',native);self.assertTrue(native_by_name[prefix+'-fallback']['pngReady'],native)
    (out/'native-artwork-state.json').write_text(json.dumps(native,indent=2)+'\n')
    for button,method in [('player-next-track','Next'),('player-previous-track','Previous')]:
     def action_count():return sum(json.loads(line)['method']==method for line in (root/'actions').read_text().splitlines())
     before=action_count();ipc('skip',button);deadline=time.monotonic()+5
     while action_count()!=before+1:
      self.assertLess(time.monotonic(),deadline);time.sleep(.05)
     time.sleep(.5);self.assertEqual(action_count(),before+1)
    ipc('marquee');time.sleep(1.4);marquee=json.loads(ipc('marqueeState'));self.assertLess(marquee['x'],0);self.assertGreater(marquee['width'],marquee['viewport']);capture('title-marquee')
    for name,size in [('calendar',(620,260)),('batteries',(560,300)),('empty',(560,250)),('icons',(400,220)),('focus',(380,220)),('queue',(380,570))]:
     ipc('page',name);wait(lambda s:s['loaded']);resize(*size)
     if name=='queue':wait(lambda s:s['queue'].get('supported') and len(s['queue'].get('items',[]))==2)
     capture(name)
     if name=='queue':
      artwork=json.loads(ipc('state'))['artwork'];fallbacks=[row for row in artwork if row['visible'] and row['name'].endswith('fallback')];self.assertEqual([row['name'] for row in fallbacks],['queue-artwork-fallback'],artwork);self.assertTrue(all(row['asset']=='music' and row['pngReady'] for row in fallbacks),artwork)
      # The player steps past a broken cover to the bundled picture.
      self.assertTrue(any(row['name']=='media-small-art' and row['visible'] and row['status']==1 for row in artwork),artwork)
      ipc('jumpQueue');wait(lambda s:s['queue'].get('current','').endswith('/second'));actions=[json.loads(row) for row in (root/'actions').read_text().splitlines()];self.assertTrue(any(row['method']=='GoTo' and row['params']==['/org/mpris/MediaPlayer2/track/second'] for row in actions),actions);capture('queue-selected-track')
     if name=='icons':(out/'icon-info.json').write_text(ipc('iconInfo'))
    for mode,content in [('mini','player'),('player','player'),('expanded','player'),('player','queue'),('player','lyrics'),('player','outputs')]:
     ipc('floating',mode,content);wait(lambda s:s['playerOpen']);capture('floating-'+mode+'-'+content)
    ipc('floating','player','player');wait(lambda s:s['floatingContent']=='player');time.sleep(.2)
    ipc('tap','player-queue-button');wait(lambda s:s['floatingContent']=='queue');ipc('tap','player-queue-button');wait(lambda s:s['floatingContent']=='player')
    ipc('tap','floating-lyrics-button');wait(lambda s:s['floatingContent']=='lyrics');ipc('floating','player','player');wait(lambda s:s['floatingContent']=='player');ipc('tap','player-output-button');wait(lambda s:s['floatingContent']=='outputs')
    artwork_records=[]
    for portrait in [False,True]:
     resize(*( (380,570) if portrait else (560,290) ))
     prefix='media-cover' if portrait else 'media-small'
     def art_state(status,fallback):
      state=json.loads(ipc('state'));rows={row['name']:row for row in state['artwork']}
      return state if rows.get(prefix+'-art',{}).get('status')==status and rows.get(prefix+'-fallback',{}).get('visible')==fallback and (not fallback or rows[prefix+'-fallback']['pngReady']) else None
     # A picture that cannot be opened is dropped, leaving no picture at all.
     for key,url,status in [('empty','',0),('missing',(root/'missing-art.png').as_uri(),0)]:
      ipc('artworkCase',url,str(portrait).lower());wait(lambda s:art_state(status,True));capture(prefix+'-'+key);self.assertTrue(art_state(status,True),key);artwork_records.append(json.loads(ipc('state'))['artwork'])
     route='/portrait.png' if portrait else '/small.png';url='http://127.0.0.1:'+str(art_server.server_address[1])+route
     ipc('artworkCase',url,str(portrait).lower());wait(lambda s:art_state(2,True));capture(prefix+'-loading');gates[route].set();wait(lambda s:art_state(1,False));capture(prefix+'-loaded');artwork_records.append(json.loads(ipc('state'))['artwork'])
    (out/'artwork-states.json').write_text(json.dumps(artwork_records,indent=2)+'\n')
    log=(out/'qml.log').read_text()
    for error in ['ReferenceError:','TypeError:','is not a type','Cannot assign','Binding loop']:self.assertNotIn(error,log,log[-6000:])
   finally:
    for gate in gates.values():gate.set()
    art_server.shutdown();art_server.server_close()
    for stream in [service.stdout,bus.stdout]:stream.close()
    for proc in [p,service,bus]:
     if proc.poll() is None:proc.terminate();proc.wait(timeout=5)
if __name__=='__main__':unittest.main()
