#!/usr/bin/env python3
"""Capture real Quickintosh in an explicitly private Hyprland (see PRODUCTION.md)."""
import argparse,json,subprocess,time,signal
from pathlib import Path
p=argparse.ArgumentParser()
for k in ['env-file','source','output','wallpapers','qs']:p.add_argument('--'+k,required=True)
p.add_argument('--fps',type=int,choices=[60,120],default=60);p.add_argument('--states-only',action='store_true');p.add_argument('--player-only',action='store_true');a=p.parse_args();env=json.loads(Path(a.env_file).read_text())
assert Path(env['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp') and Path(env['HOME']).resolve().is_relative_to('/tmp'),'Private runtime/HOME required'
assert env['DBUS_SESSION_BUS_ADDRESS'].startswith('unix:path=/tmp/') and env.get('HYPRLAND_INSTANCE_SIGNATURE'),'Private D-Bus and real Hyprland required'
# Stop cleanly if the invoking terminal/task is interrupted; never orphan a recorder.
def interrupted(signum,frame):raise KeyboardInterrupt
signal.signal(signal.SIGTERM,interrupted)
out=Path(a.output).resolve();out.mkdir(parents=True,exist_ok=True)
def run(cmd):return subprocess.run(cmd,env=env,capture_output=True,text=True,check=True,timeout=15)
s=json.loads(run(['hyprctl','-j','hyprglass','status']).stdout);assert s['versionCheck']=='match' and s['active'] and s['shaders']=='ready',s
m=json.loads(run(['hyprctl','-j','monitors']).stdout);assert len(m)==1 and m[0]['width']==1920 and m[0]['height']==1080,m
assert not run(['hyprctl','configerrors']).stdout.strip(),'Compositor config errors'
def call(target,*args):return run([a.qs,'-p',a.source,'ipc','call',target,*map(str,args)]).stdout
def reset():
 clients=json.loads(run(['hyprctl','-j','clients']).stdout)
 unexpected=[c['class'] for c in clients if c['class'] not in ['org.quickintosh.Settings','org.quickshell','org.quickintosh.QuickLook']]
 assert not unexpected,'Unexpected private studio windows: '+str(unexpected)
 for target,args in [('presentation',['init']),('shelf',['close']),('presentation',['panel','close']),('presentation',['clearEvent']),('presentation',['floatPlayer','false']),('presentation',['clearPreview'])]:call(target,*args)
def wallpaper(key):
 run([a.qs,'-p',str(Path(a.source)/'presentation-wallpaper.qml'),'ipc','call','presentationWallpaper','set',str(Path(a.wallpapers)/(key+'.mp4'))]);time.sleep(2)
 for value in ['false','true']:run([a.qs,'-p',str(Path(a.source)/'presentation-wallpaper.qml'),'ipc','call','wallpaperVideo','monitor',value])
reset();call('frames','monitor','true');wallpaper('blue');time.sleep(2);run([a.qs,'-p',str(Path(a.source)/'presentation-wallpaper.qml'),'ipc','call','wallpaperVideo','monitor','false']);run([a.qs,'-p',str(Path(a.source)/'presentation-wallpaper.qml'),'ipc','call','wallpaperVideo','monitor','true']);output=m[0]['name'];prefix='player' if a.player_only else 'states' if a.states_only else 'native';log=(out/(prefix+'-recorder.log')).open('w');rec=subprocess.Popen(['wf-recorder','-o',output,'--no-damage','-r',str(a.fps),'-c','h264_vaapi','-d','/dev/dri/renderD128','-p','qp=20','-f',str(out/(prefix+'-source.mp4'))],env=env,stdout=log,stderr=log,start_new_session=True);start=time.monotonic();rows=[]
def step(name,target,*args,hold=4,settle=1.5):
 if rec.poll() is not None:raise RuntimeError('Recorder exited: '+str(log.name))
 t=time.monotonic()-start;call(target,*args);time.sleep(settle);time.sleep(max(0,hold-settle));rows.append(dict(name=name,start=t,end=time.monotonic()-start,screenshotAt=t+settle,render=json.loads(call('frames','status')),wallpaper=json.loads(run([a.qs,'-p',str(Path(a.source)/'presentation-wallpaper.qml'),'ipc','call','wallpaperVideo','state']).stdout)));print(name,flush=True)
try:
 if a.player_only:
  wallpaper('color');step('floating-player','presentation','floatPlayer','true',hold=6);call('presentation','floatPlayer','false')
 elif a.states_only:
  for kind in ['power','timer','focus','volume','download','download-done','bt','vpn','notif']:
   step('state-'+kind,'presentation','event',kind,str(kind in ['power','bt','vpn']).lower(),settle=3 if kind=='power' else .55 if kind=='volume' else 1.5,hold=5 if kind=='power' else 4);call('presentation','clearEvent');time.sleep(.7)
  step('state-music','presentation','clearEvent')
 else:
  wallpaper('hero');step('hero','presentation','panel','close')
  wallpaper('blue');step('controls','presentation','panel','control',hold=5);call('presentation','panel','close')
  step('home','shelf','open','0',hold=5);step('files','shelf','open','6',hold=5);step('catalog','shelf','open','8');call('shelf','close')
  wallpaper('color');step('quick-look','presentation','preview',str(Path(env['HOME'])/'Downloads/Quickintosh.png'),hold=5);call('presentation','clearPreview')
  step('floating-player','presentation','floatPlayer','true',hold=5);call('presentation','floatPlayer','false')
  wallpaper('hero');step('dark-desktop','presentation','panel','close',hold=3)
  wallpaper('color');step('light-desktop','presentation','panel','control');call('presentation','panel','close')
  wallpaper('blue');step('finale','shelf','open','0',hold=5);call('shelf','close')
finally:
 if rec.poll() is None:rec.send_signal(signal.SIGINT);rec.wait(timeout=20)
 log.close();(out/(prefix+'-timeline.json')).write_text(json.dumps(rows,indent=2));reset()
assert rec.returncode==0,rec.returncode
for row in rows:
 subprocess.run(['nice','-n','15','ffmpeg','-hide_banner','-loglevel','error','-y','-threads','2','-ss',str(row['screenshotAt']),'-i',str(out/(prefix+'-source.mp4')),'-frames:v','1',str(out/(row['name']+'.png'))],check=True)
print('Native recording complete. Visual/frame audit required before publication.')
