#!/usr/bin/env python3
"""Asking for the icons of many applications again must not search the theme again.

Qt remembers 100 icons. With more applications than that, each pass over their list pushed out what the
next one needed: every icon was searched in all folders of the theme, on the thread that draws the shell.
"""
import argparse,json,os,re,signal,subprocess,tempfile,time
from pathlib import Path

NAMES=260
QML='''import QtQuick
import Quickshell
import Quickshell.Io
ShellRoot { id:root
 function pass():string{let found=0;for(let i=0;i<%d;i++)if(Quickshell.iconPath("known-"+i,true))found++;return String(found)}
 IpcHandler { target:"test"
  function pass():string{return root.pass()}
  function has(name:string):string{return Quickshell.iconPath(name,true)}
 }
}
'''%NAMES
PICTURE='<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><rect width="16" height="16"/></svg>'

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--environment',required=True);ap.add_argument('--source',required=True);a=ap.parse_args()
    e=os.environ|json.load(open(a.environment));qs=os.environ.get('QUICKINTOSH_TEST_QS') or e.get('QUICKINTOSH_TEST_QS') or 'qs'
    with tempfile.TemporaryDirectory() as home:
        theme=Path(home,'share/icons/Test');folder=theme/'apps/scalable';folder.mkdir(parents=True)
        (theme/'index.theme').write_text('[Icon Theme]\nName=Test\nComment=Test\nDirectories=apps/scalable\n\n[apps/scalable]\nSize=64\nMinSize=8\nMaxSize=512\nType=Scalable\nContext=Applications\n')
        for index in range(NAMES):(folder/f'known-{index}.svg').write_text(PICTURE)
        config=Path(home,'config');config.mkdir();(config/'shell.qml').write_text(QML);log=config/'log'
        e|={'HOME':home,'XDG_DATA_HOME':home+'/share','XDG_DATA_DIRS':home+'/share','QS_ICON_THEME':'Test','QT_LOGGING_RULES':'qt.gui.icon.loader.debug=true'}
        with log.open('w') as out:
            shell=subprocess.Popen([qs,'-p',config],env=e,stdout=out,stderr=out,start_new_session=True)
            try:
                def ipc(*words):
                    run=subprocess.run([qs,'-p',config,'ipc','call','test',*words],env=e,capture_output=True,text=True,timeout=20)
                    if run.returncode:raise RuntimeError(run.stdout+run.stderr)
                    return run.stdout.strip()
                def searches(mark):return len(re.findall(r'Loading icon "known-',log.read_text(errors='replace')[mark:]))
                end=time.monotonic()+15
                while True:
                    try:found=ipc('pass');break
                    except RuntimeError:
                        assert time.monotonic()<end and shell.poll() is None,'the test shell did not start:\n'+log.read_text(errors='replace')[-2000:]
                        time.sleep(.2)
                assert found==str(NAMES),f'{found} of {NAMES} icons were found'
                assert searches(0)>=NAMES,'the messages of Qt do not show its searches'
                mark=len(log.read_text(errors='replace'));assert ipc('pass')==str(NAMES)
                assert not searches(mark),f'{searches(mark)} searches for icons that had been found'
                assert ipc('has','missing')=='' and ipc('has','known-7')!='','an icon that is not there was reported'
                # An application that is installed now brings its icon.
                (folder/'late.svg').write_text(PICTURE);assert ipc('has','late')!='','a new icon was not found'
            finally:
                if shell.poll() is None:os.killpg(shell.pid,signal.SIGTERM);shell.wait(10)
    print('PASS icons that were found are not searched again')

if __name__=='__main__':main()
