#!/usr/bin/env python3
"""Refresh real native Control Center media in an existing private studio."""
import argparse,json,signal,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--env-file',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--qs',required=True);p.add_argument('--wallpaper',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
e=json.loads(a.env_file.read_text());assert Path(e['HOME']).is_relative_to('/tmp') and Path(e['XDG_RUNTIME_DIR']).is_relative_to('/tmp') and e['DBUS_SESSION_BUS_ADDRESS'].startswith('unix:path=/tmp/')
a.output.mkdir(parents=True,exist_ok=True)
def ipc(target,*args,source=None):subprocess.run([a.qs,'-p',str(source or a.source),'ipc','call',target,*map(str,args)],env=e,check=True,capture_output=True,timeout=15)
ipc('presentation','init');ipc('shelf','close');ipc('presentation','panel','close');ipc('presentationWallpaper','set',str(a.wallpaper),source=a.source/'presentation-wallpaper.qml');time.sleep(2)
ipc('presentation','theme','light');ipc('presentation','panel','control');time.sleep(1.2)
with (a.output/'record.log').open('w') as log:
 rec=subprocess.Popen(['wf-recorder','-o','PRESENT','--no-damage','-r','60','-c','h264_vaapi','-d','/dev/dri/renderD128','-p','qp=20','-f',str(a.output/'control-source.mp4')],env=e,stdout=log,stderr=log)
 try:time.sleep(8)
 finally:rec.send_signal(signal.SIGINT);rec.wait(timeout=15)
 assert rec.returncode==0
for mode in ['light','dark']:
 ipc('presentation','theme',mode);time.sleep(.7);subprocess.run(['grim','-o','PRESENT',str(a.output/(mode+'.png'))],env=e,check=True)
ipc('presentation','panel','close')
