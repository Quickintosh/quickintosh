#!/usr/bin/env python3
"""Photograph Settings variants and the actual private-session lock screen."""
import argparse,json,subprocess,time,signal
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--env-file',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--qs',required=True);p.add_argument('--wallpaper',type=Path,required=True);p.add_argument('--no-lock',action='store_true');p.add_argument('--nested',action='store_true');a=p.parse_args();e=json.loads(a.env_file.read_text());assert Path(e['HOME']).is_relative_to('/tmp') and Path(e['XDG_RUNTIME_DIR']).is_relative_to('/tmp');a.output.mkdir(parents=True,exist_ok=True)
def ipc(target,*args,settings=False):return subprocess.run([a.qs,'-p',str(a.source/'settings.qml' if settings else a.source),'ipc','call',target,*args],env=e,capture_output=True,text=True,check=True).stdout
def grab(name):subprocess.run(['grim','-o','WAYLAND-1' if a.nested else 'PRESENT',str(a.output/(name+'.png'))],env=e,check=True)
subprocess.run([a.qs,'-p',str(a.source/'presentation-wallpaper.qml'),'ipc','call','presentationWallpaper','set',str(a.wallpaper)],env=e,check=True,capture_output=True);time.sleep(2)
ipc('shelf','close');ipc('presentation','panel','close');ipc('presentation','clearEvent')
if a.nested:
 assert e['DBUS_SESSION_BUS_ADDRESS'].startswith('unix:path=/tmp/')
 ipc('presentation','wallpaper',str(a.wallpaper),'true')
 ipc('presentation','theme','dark')
 images=Path(e['HOME'])/'Pictures/Wallpapers'
 images.mkdir(exist_ok=True)
 for item in ['blue','color','hero']:
  dest=images/(item+'.mp4')
  if not dest.exists():dest.symlink_to(a.wallpaper.with_name(item+'.mp4'))
 time.sleep(1)
f=open(a.output/'settings-photos.log','w');app=subprocess.Popen([a.qs,'-p',str(a.source/'settings.qml')],env=e,stdout=f,stderr=f,start_new_session=True)
try:
 time.sleep(4);s=json.loads(ipc('settingsWindow','state',settings=True));(a.output/'settings-state.json').write_text(json.dumps(s,indent=2))
 for key,name in [('appearance','settings'),('wallpaper','settings-wallpaper'),('desktop','settings-dock'),('island','settings-island'),('controlcenter','settings-controls')]:
  if a.nested and key!='wallpaper':continue
  ipc('settingsWindow','navigate' if a.nested else 'open',key,settings=True);time.sleep(2);state=json.loads(ipc('settingsWindow','state',settings=True))
  if state.get('loaded') and not state.get('loadError') and state.get('page')==key:grab(name);print(name,state.get('page'),flush=True)
finally:app.terminate();app.wait(timeout=10);f.close()
for command,name in [('spotlight','spotlight'),('launchpad','applications'),('widgets','desktop-widgets'),('notifications','notification-center')]:
 ipc('rice','closePanels')
 if command=='notifications':subprocess.run(['notify-send','Quickintosh','Your desktop, ready for the next thing.'],env=e,check=True)
 ipc('rice',command);time.sleep(2);grab(name);print(name,flush=True)
ipc('rice','closePanels')
if a.no_lock:raise SystemExit(0)
# The lock belongs to the private compositor; no unlock credentials are used.
if a.nested:
 still=a.output/'background.png'
 subprocess.run(['ffmpeg','-v','error','-threads','2','-y','-i',str(a.wallpaper.with_name('hero.mp4')),'-frames:v','1','-threads','2',str(still)],env=e,check=True)
 ipc('presentation','wallpaper',str(still),'false')
 time.sleep(2)
ipc('lock','capture',str(a.output/'lock-screen.png'));time.sleep(4);print('lock state',ipc('lock','state'),flush=True)
if not (a.output/'lock-screen.png').exists():grab('lock-screen')
print('Private lock screen captured. Close this compositor after collecting all footage.')
