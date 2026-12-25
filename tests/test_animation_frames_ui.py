#!/usr/bin/env python3
"""An animation that starts in one window does not make the others draw again.

Counts what each window shows while one of them starts an animation several times each second. Then the same
window alone, whose animations must still run.
"""
import argparse,json,os,re,signal,subprocess,tempfile,time
from pathlib import Path

QML='''import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickintosh.Render
ShellRoot {
 property int limit:FramePacer.maximumFps
 PanelWindow {
  anchors{left:true;top:true} implicitWidth:200; implicitHeight:80; color:"black"; WlrLayershell.namespace:"moving"
  Rectangle { id:dot; width:20; height:20; color:"red"; Behavior on x { NumberAnimation { duration:120; onRunningChanged:if(!running)console.log("ENDED",dot.x) } } }
  Timer { running:true; repeat:true; interval:400; onTriggered:dot.x=dot.x>50 ? 0 : 100 }
 }
 LazyLoader { active:Quickshell.env("STILL")==="1"; component:PanelWindow {
  anchors{left:true;bottom:true} implicitWidth:220; implicitHeight:90; color:"blue"; WlrLayershell.namespace:"still"
 } }
}
'''

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--environment',required=True);ap.add_argument('--source',required=True);a=ap.parse_args()
    e=os.environ|json.load(open(a.environment));qs=os.environ.get('QUICKINTOSH_TEST_QS') or e.get('QUICKINTOSH_TEST_QS') or 'qs'
    for still in '10':
        with tempfile.TemporaryDirectory() as home:
            Path(home,'shell.qml').write_text(QML);log=Path(home,'log')
            with log.open('w') as out:
                shell=subprocess.Popen([qs,'-p',home],env=e|{'HOME':home,'WAYLAND_DEBUG':'client','QSG_RENDER_LOOP':'threaded','STILL':still},stdout=out,stderr=out,start_new_session=True)
                try:
                    end=time.monotonic()+20
                    while log.read_text(errors='replace').count('ENDED')<3:
                        assert time.monotonic()<end and shell.poll() is None,'no animation ended:\n'+log.read_text(errors='replace')[-2000:]
                        time.sleep(.1)
                    before=log.stat().st_size;time.sleep(4)
                finally:
                    if shell.poll() is None:os.killpg(shell.pid,signal.SIGTERM);shell.wait(10)
            text=log.read_text(errors='replace');names={name:surface for surface,name in re.findall(r'get_layer_surface\(new id \S+, (wl_surface#\d+), .*"(\w+)"\)',text)};later=text[before:]
            shown={name:len(re.findall(re.escape(surface)+r'\.damage',later)) for name,surface in names.items()};ended=later.count('ENDED')
            print(f'{"two windows" if still=="1" else "one window"}: frames {shown}, animations {ended}')
            assert ended>=5 and shown['moving']>=2*ended,'the animations do not run'
            assert shown.get('still',0)==0,'a window in which nothing changed was drawn again'
    print('PASS only the window that changes is drawn')

if __name__=='__main__':main()
