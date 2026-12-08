"""Real MPRIS seek from a lyric click; long-text layout and shared scroll rail."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 for key in ['environment','source','output']:parser.add_argument('--'+key,type=Path,required=True)
 parser.add_argument('--overlay',type=Path)
 parser.add_argument('--words',action='store_true')
 a=parser.parse_args();source=a.source;out=a.output;out.mkdir(parents=True,exist_ok=True);env=dict(os.environ,**json.loads(a.environment.read_text()));assert env['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
 with tempfile.TemporaryDirectory(prefix='qi-review-lyrics-') as tmp:
  root=Path(tmp)
  for item in source.iterdir():
   if item.name not in ['shell.qml','island-shelf','services']:(root/item.name).symlink_to(item)
  for name in ['island-shelf','services']:
   (root/name).mkdir()
   for item in (source/name).iterdir():(root/name/item.name).symlink_to(item)
  if a.overlay:
   p=root/'island-shelf/LyricsShelf.qml';p.unlink();p.write_text(a.overlay.read_text())
  # Feed LRC through the original parser; do not contact a remote lyric provider.
  p=root/'services/LyricsState.qml';s=p.read_text();p.unlink();start=s.index('    function fetch() {');end=s.index('    function parseLrc(',start);p.write_text(s[:start]+'    function fetch() {}\n'+s[end:])
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import "island-shelf" as Shelf
ShellRoot{
 PanelWindow{id:win;anchors{top:true;left:true}implicitWidth:600;implicitHeight:420;color:'#17252e'
  Shelf.LyricsShelf{id:lyrics;anchors.fill:parent;anchors.margins:20}
  TestCase{id:pointer;when:false;name:'LyricsPointer'}
 }
 function find(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const hit=find(child,name);if(hit)return hit}return null}
 function line(index){const list=find(lyrics,'shelf-lyrics-list');return list.itemAtIndex(index)}
 IpcHandler{target:'lyricsShelfQA'
  function state():string{const list=find(lyrics,'shelf-lyrics-list'),bar=find(list,'shelf-scrollbar'),thumb=find(bar,'shelf-scroll-thumb'),item=line(list.indexAt(1,list.contentY+1));return JSON.stringify({player:MprisState.hasPlayer,canSeek:MprisState.canSeek,count:list.count,index:lyrics.lineIndex,y:list.contentY,height:list.height,contentHeight:list.contentHeight,width:list.width,lineWidth:item?.width,barX:bar.x,thumbWidth:thumb.width,thumbOpacity:thumb.opacity,position:MprisState.position,watchers:LyricsState.watchers,markup:line(lyrics.lineIndex)?.text,rich:line(lyrics.lineIndex)?.textFormat===Text.RichText})}
  function fixture(words:bool):void{function stamp(t){return String(Math.floor(t/60)).padStart(2,'0')+':'+(t%60).toFixed(2).padStart(5,'0')}const lines=[];for(let i=0;i<80;i++){const t=i*2;lines.push('['+stamp(t)+']'+(words ? '<'+stamp(t)+'>Line '+i+' <'+stamp(t+.6)+'>with a long sentence <'+stamp(t+1.2)+'>to verify wrapping and scrollbar clearance':'Line '+i+' with a long sentence to verify wrapping and scrollbar clearance'))}LyricsState.apply(JSON.stringify({syncedLyrics:lines.join('\\n')}))}
  function pause():void{if(MprisState.isPlaying)MprisState.togglePlaying()}
  function seek(time:real):void{MprisState.seek(time)}
  function hover(on:bool):void{const bar=find(lyrics,'shelf-scrollbar');pointer.mouseMove(on?bar:lyrics,on?5:1,on?20:1)}
  function scroll():void{const bar=find(lyrics,'shelf-scrollbar');pointer.mousePress(bar,5,15,Qt.LeftButton);pointer.mouseMove(bar,5,bar.height-15,200);pointer.mouseRelease(bar,5,bar.height-15,Qt.LeftButton)}
  function clickLine(index:int):void{const list=find(lyrics,'shelf-lyrics-list');list.positionViewAtIndex(index,ListView.Center);Qt.callLater(()=>{const item=line(index);pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)})}
  function clear():void{LyricsState.lines=[];LyricsState.status='ready'}
 }}''')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',XDG_CACHE_HOME=tmp+'/cache');env.pop('DISPLAY',None)
  bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);env['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip();qs=env['QUICKINTOSH_TEST_QS'];app=None;service=None
  try:
   service=subprocess.Popen([os.sys.executable,str(Path(__file__).parent/'fixtures/mpris_player.py'),str(root/'actions')],env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);assert service.stdout.readline().strip()=='MPRIS_QA_READY'
   with (out/'qml.log').open('w') as log:app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log)
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','lyricsShelfQA',*args],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(check):
    last={}
    for _ in range(100):
     try:
      last=json.loads(ipc('state'))
      if check(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(last)
   wait(lambda s:s['player'] and s['canSeek']);ipc('fixture',str(a.words).lower());state=wait(lambda s:s['count']==80 and s['lineWidth']>0);assert state['lineWidth']<=state['barX']-6,state
   ipc('hover','false');wait(lambda s:s['thumbWidth']==4);ipc('hover','true');state=wait(lambda s:s['thumbWidth']==8);subprocess.run(['grim',str(out/'lyrics-hover.png')],env=env,check=True);ipc('scroll');state=wait(lambda s:s['y']>100)
   ipc('clickLine','10');state=wait(lambda s:abs(s['position']-20)<1);actions=[json.loads(s) for s in (root/'actions').read_text().splitlines()];assert any(x['method']=='SetPosition' and x['params'][-1]==20_000_000 for x in actions),actions
   if a.words:
    ipc('pause');ipc('seek','20.2');early=wait(lambda s:s['index']==10 and s['rich'] and '#88888e' in s['markup']);subprocess.run(['grim',str(out/'words-early.png')],env=env,check=True)
    ipc('seek','21.6');late=wait(lambda s:s['index']==10 and s['rich'] and '#88888e' not in s['markup']);assert early['markup']!=late['markup'];subprocess.run(['grim',str(out/'words-late.png')],env=env,check=True)
   ipc('clear');state=wait(lambda s:s['count']==0 and s['thumbOpacity']==0);time.sleep(.3);subprocess.run(['grim',str(out/'lyrics-empty.png')],env=env,check=True)
   log=(out/'qml.log').read_text()
   for term in ['TypeError','ReferenceError','Binding loop','Failed to load configuration']:assert term not in log,log[-4000:]
   (out/'result.json').write_text(json.dumps(dict(state=state,actions=actions),indent=2));print('PASS real MPRIS lyric seek at 20s, original LRC parser, 80 wrapped rows with 6px clearance, 4→8px hover, thumb drag and empty-state rail')
  finally:
   for p in [app,service,bus]:
    if p and p.poll() is None:p.terminate();p.wait(timeout=5)

if __name__=='__main__':main()
