#!/usr/bin/env python3
"""A window that reports which part of it changed looks the same as one that is drawn whole.

After each change the screen is compared with the same content after a frame that was reported whole, at
an ordinary and a fractional scale. What was reported too small would leave the old picture there.
"""
import argparse,io,json,os,re,signal,subprocess,tempfile,time
from pathlib import Path
from PIL import Image,ImageChops

QML='''import QtQuick
import QtQuick.Effects
import QtQuick.Shapes
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickintosh.Render
ShellRoot {
 PanelWindow {
  id:panel; anchors{left:true;right:true;top:true;bottom:true} exclusionMode:ExclusionMode.Ignore; color:"#305070"
  WlrLayershell.layer:WlrLayer.Bottom; WlrLayershell.namespace:"damage-test"
  Item { id:clock; x:101; y:67; width:133; height:133
   Rectangle { id:face; anchors.fill:parent; radius:66; color:"#eeeeee"
    Rectangle { id:hand; x:64; y:20; width:5; height:50; color:"red"; transformOrigin:Item.Bottom }
    Text { id:label; anchors.centerIn:parent; text:"10:08"; font.pixelSize:31; color:"black" }
    Rectangle { id:badge; x:110; y:-20; width:47; height:47; radius:23; color:"orange"; visible:false }
   }
   DamageArea { item:face }
  }
  Rectangle { id:card; x:509; y:333; width:211; height:97; radius:18; color:"#203040"
   Rectangle { id:bar; x:15; y:40; width:40; height:9; radius:4; color:"lime" }
   DamageArea { item:card }
  }
  // These draw outside of their own items.
  Item { id:effects; x:120; y:480; width:300; height:90
   Text { id:shaded; x:8; y:12; text:"Shadow"; font.pixelSize:44; color:"white"
    layer.enabled:true; layer.effect:MultiEffect { shadowEnabled:true; shadowColor:"#ff000000"; shadowBlur:.9; shadowVerticalOffset:34; shadowHorizontalOffset:-22 } }
   Rectangle { id:lit; x:215; y:20; width:60; height:50; radius:12; color:"white"
    RectangularShadow { id:glow; z:-1; anchors.fill:parent; radius:12; blur:44; spread:9; offset.x:28; color:"#ffff2020" } }
   DamageArea { item:effects }
  }
  Item { id:drawing; x:800; y:560; width:40; height:40
   Shape { anchors.fill:parent; ShapePath { id:line; property real reach:20; strokeWidth:9; strokeColor:"cyan"; startX:0; startY:0; PathLine { x:line.reach; y:-line.reach } } }
   DamageArea { item:drawing }
  }
  Rectangle { id:elsewhere; x:700; y:40; width:30; height:30; color:"#305070" }
  Item { id:nothing; width:1; height:1 }
 }
 // What is blurred shows the change further away than it happened.
 PanelWindow {
  anchors{left:true;top:true} margins{left:190;top:120} implicitWidth:260; implicitHeight:120; exclusionMode:ExclusionMode.Ignore; color:"#60ffffff"
  WlrLayershell.layer:WlrLayer.Top; WlrLayershell.namespace:"quickshell:traymenu"
 }
 readonly property var steps:[
  ()=>{hand.rotation=33}, ()=>{hand.rotation=181}, ()=>{label.text="23:59"}, ()=>{badge.visible=true}, ()=>{badge.y=-41},
  ()=>{face.scale=1.21}, ()=>{badge.visible=false}, ()=>{face.scale=.7}, ()=>{hand.color="blue";bar.width=151}, ()=>{card.opacity=.35},
  ()=>{clock.x=161}, ()=>{hand.rotation=77}, ()=>{elsewhere.color="yellow"}, ()=>{face.opacity=0}, ()=>{face.opacity=1;card.visible=false},
  ()=>{shaded.text="Shade"}, ()=>{glow.color="#ff20ff20"}, ()=>{lit.scale=.8}, ()=>{line.reach=90}, ()=>{line.reach=10}, ()=>{shaded.visible=false} ]
 IpcHandler { target:"test"
  function count():int{return steps.length}
  function step(index:int):void{steps[index]()}
  function whole():void{nothing.x=nothing.x?0:1}
 }
}
'''

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--environment',required=True);ap.add_argument('--source',required=True);a=ap.parse_args()
    e=os.environ|json.load(open(a.environment));qs=os.environ.get('QUICKINTOSH_TEST_QS') or e.get('QUICKINTOSH_TEST_QS') or 'qs'
    monitor=json.loads(subprocess.run(['hyprctl','monitors','-j'],env=e,check=True,capture_output=True,text=True).stdout)[0]['name']
    # The compositor's own messages at its start move.
    subprocess.run(['hyprctl','dismissnotify'],env=e,check=True,capture_output=True)
    subprocess.run(['hyprctl','eval','hl.layer_rule({name="damage-test",match={namespace="^quickshell:traymenu$"},no_anim=true,blur=true})'],env=e,check=True,capture_output=True)
    with tempfile.TemporaryDirectory() as home:
        for scale in (1,1.25):
            subprocess.run(['hyprctl','eval',f'hl.monitor({{output="{monitor}",mode="1280x800@60",position="0x0",scale={scale}}})'],env=e,check=True,capture_output=True)
            config=Path(home,str(scale));config.mkdir();(config/'shell.qml').write_text(QML);log=config/'log'
            with log.open('w') as out:
                shell=subprocess.Popen([qs,'-p',config],env=e|{'HOME':home,'WAYLAND_DEBUG':'client'},stdout=out,stderr=out,start_new_session=True)
                try:
                    def ipc(*words):
                        run=subprocess.run([qs,'-p',config,'ipc','call','test',*map(str,words)],env=e|{'HOME':home},capture_output=True,text=True,timeout=10)
                        if run.returncode:raise RuntimeError(run.stdout+run.stderr)
                        return run.stdout.strip()
                    def screen():
                        time.sleep(.25)
                        return Image.open(io.BytesIO(subprocess.run(['grim','-o',monitor,'-'],env=e,check=True,capture_output=True,timeout=10).stdout)).convert('RGB')
                    end=time.monotonic()+15
                    while True:
                        try:count=int(ipc('count'));break
                        except (RuntimeError,ValueError):
                            if time.monotonic()>end or shell.poll() is not None:raise AssertionError('the test shell did not start:\n'+log.read_text()[-2000:])
                            time.sleep(.2)
                    time.sleep(.5);ipc('whole');before=screen();whole_steps=[]
                    for step in range(count):
                        mark=log.stat().st_size;ipc('step',step);changed=screen()
                        reported=[tuple(map(int,m)) for m in re.findall(r'damage_buffer\((\d+), (\d+), (\d+), (\d+)\)',log.read_text()[mark:])]
                        if not reported or any(width>=1280 for _,_,width,_ in reported):whole_steps.append(step)
                        ipc('whole');whole=screen()
                        assert ImageChops.difference(before,changed).getbbox(),f'scale {scale}: step {step} changed nothing'
                        # Qt draws in another order after some changes, which rounds the edge of a corner differently.
                        stale=ImageChops.difference(changed,whole).convert('RGB').point(lambda level:level>2 and 255).getbbox()
                        assert not stale,f'scale {scale}: step {step} left an old picture at {stale}, reported {reported}'
                        before=whole
                    # These move an area, change something outside of all, and take an area away.
                    assert whole_steps==[10,12,14],f'scale {scale}: the steps {whole_steps} were reported whole'
                finally:
                    if shell.poll() is None:os.killpg(shell.pid,signal.SIGTERM);shell.wait(10)
    print('PASS every partial frame equals the whole one at both scales')

if __name__=='__main__':main()
