#!/usr/bin/env python3
"""The thread that draws the shell waits neither for the disk nor for the last frame.

Qt writes its cache of compiled shaders whenever a window closes and waits until the disk has it. On a busy disk
that held up the Dock and the menu bar. With one thread for all windows, as with NVIDIA, Qt also waited in each
window until the compositor had shown its last frame.
"""
import argparse,json,os,re,signal,subprocess,tempfile,time
from pathlib import Path

QML='''import QtQuick
import Quickshell
import Quickshell.Io
ShellRoot { id:root
 property bool shown:false
 PanelWindow { id:bar;anchors{top:true;left:true;right:true} implicitHeight:30;color:"#204060" }
 LazyLoader { active:root.shown
  PanelWindow { anchors{bottom:true;left:true} implicitWidth:200;implicitHeight:80;color:"transparent"
   Rectangle{anchors.fill:parent;radius:20;gradient:Gradient{GradientStop{position:0;color:"red"} GradientStop{position:1;color:"blue"}} Text{anchors.centerIn:parent;text:"closes"}} } }
 PopupWindow { anchor.window:bar;visible:root.shown;implicitWidth:60;implicitHeight:60;Rectangle{anchors.fill:parent;color:"green"} }
 IpcHandler { target:"test";function present(on:bool):string{root.shown=on;return "ok"} }
}
'''

def run(e,qs,loop,keep):
    with tempfile.TemporaryDirectory() as home:
        config=Path(home,'config');config.mkdir();(config/'shell.qml').write_text(QML);log=Path(home,'log');cache=Path(home,'cache')
        env=e|{'HOME':home,'XDG_CACHE_HOME':str(cache),'XDG_CONFIG_HOME':home+'/.config','XDG_STATE_HOME':home+'/state','QSG_RENDER_LOOP':loop,
            'QT_LOGGING_RULES':'qt.scenegraph.general=true;qt.rhi.general=true'}
        for name in ('QSG_INFO','QSG_NO_VSYNC','QSG_RHI_BACKEND'):env.pop(name,None)
        with log.open('w') as out:shell=subprocess.Popen([qs,'-p',config],env=env,stdout=out,stderr=out,start_new_session=True)
        text=lambda:log.read_text(errors='replace')
        def until(what,test,seconds=20):
            end=time.monotonic()+seconds
            while not test():
                assert time.monotonic()<end and shell.poll() is None,what+':\n'+text()[-3000:]
                time.sleep(.1)
        # The command prints Qt's log as well.
        def show(on):return subprocess.run([qs,'-p',config,'ipc','call','test','present',on],env=env,capture_output=True,text=True,timeout=20).stdout.splitlines()[-1:]==['ok']
        written=lambda:re.findall(r"Writing pipeline cache contents .* to '(.*)'",text())
        read=lambda:re.findall(r"seed pipeline cache .* from '(.*)'",text())
        try:
            until('the test shell did not start',lambda:show('false'));time.sleep(.6)
            for count in (1,2):
                show('true');time.sleep(.8);show('false')
                # Only the panel saves. A popup never did.
                until('the closed window did not keep its shaders',lambda:len(written())==count)
            shared=Path(written()[0]);assert set(written())=={str(shared)},written()
            assert Path(env['XDG_RUNTIME_DIR']) in shared.parents,f'a closing window wrote to {shared}'
            assert str(shared) in read(),f'the window that opened again read {read()}'
            waits='Swap interval is 0' not in text()
            assert waits==(loop=='threaded'),f'the {loop} loop '+('waits' if waits else 'does not wait')+' for the last frame'
            if keep:
                stored=cache/'quickshell/pipeline-cache'
                until('the shaders did not reach the disk',stored.exists,28);assert stored.read_bytes()==shared.read_bytes()
                before=stored.stat();show('true');time.sleep(.8);show('false');time.sleep(22)
                assert stored.stat().st_ino==before.st_ino,'the same shaders were written to the disk again'
        finally:
            if shell.poll() is None:os.killpg(shell.pid,signal.SIGTERM);shell.wait(10)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--environment',required=True);ap.add_argument('--source');ap.add_argument('--output');a=ap.parse_args()
    e=os.environ|json.load(open(a.environment));qs=os.environ.get('QUICKINTOSH_TEST_QS') or e.get('QUICKINTOSH_TEST_QS') or 'qs'
    run(e,qs,'threaded',False);run(e,qs,'basic',True)
    print('PASS closing windows and drawing frames wait for nothing')

if __name__=='__main__':main()
