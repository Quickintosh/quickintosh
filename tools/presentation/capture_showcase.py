#!/usr/bin/env python3
"""Capture expanded real product demonstrations in the private native studio."""
import argparse,json,subprocess,time,signal,base64
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--env-file',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--wallpapers',type=Path,required=True);p.add_argument('--qs',required=True);p.add_argument('--nested',action='store_true');a=p.parse_args();e=json.loads(a.env_file.read_text());assert Path(e['HOME']).is_relative_to('/tmp') and Path(e['XDG_RUNTIME_DIR']).is_relative_to('/tmp');out=a.output;out.mkdir(parents=True,exist_ok=True);rows=json.loads((out/'showcase-timeline.json').read_text()) if (out/'showcase-timeline.json').exists() else []
def run(args):return subprocess.run(args,env=e,check=True,capture_output=True,text=True,timeout=20).stdout
def ipc(target,*args,source=None):return run([a.qs,'-p',str(source or a.source),'ipc','call',target,*map(str,args)])
def bg(key):ipc('presentationWallpaper','set',str(a.wallpapers/(key+'.mp4')),source=a.source/'presentation-wallpaper.qml');time.sleep(2)
def clean():
 for target,args in [('presentation',['init']),('shelf',['close']),('presentation',['clearEvent']),('presentation',['panel','close']),('presentation',['floatPlayer','false']),('presentation',['clearPreview']),('presentation',['basket','false']),('presentation',['transform','false']),('presentation',['editing','false'])]:ipc(target,*args)
def record(name,actions,crop,wallpaper='blue',duration=4 if a.nested else 7,poster=2.7 if a.nested else 3):
 if any(r['name']==name for r in rows):return
 clean()
 if a.nested and name=='file-tray':
  paths=[str(Path(e['HOME'])/'Downloads'/item) for item in ['Quickintosh.png','Welcome.md']]
  ipc('shelf','addFiles',base64.b64encode(json.dumps(paths).encode()).decode())
  time.sleep(.9);ipc('shelf','close')
 bg(wallpaper)
 if not a.nested:
  for value in ['false','true']:ipc('wallpaperVideo','monitor',value,source=a.source/'presentation-wallpaper.qml')
 file=out/(name+'.mp4');log=open(out/(name+'.log'),'w');rec=subprocess.Popen(['wf-recorder','-o','WAYLAND-1' if a.nested else 'PRESENT','--no-damage','-r','60','-c','h264_vaapi','-d','/dev/dri/renderD128','-p','qp=20','-f',str(file)],env=e,stdout=log,stderr=log,start_new_session=True)
 try:
  time.sleep(.5)
  for target,args,delay in actions:ipc(target,*args);time.sleep(delay)
  time.sleep(duration)
 finally:rec.send_signal(signal.SIGINT);rec.wait(timeout=15);log.close()
 assert rec.returncode==0
 measurement={} if a.nested else json.loads(ipc('wallpaperVideo','state',source=a.source/'presentation-wallpaper.qml'))
 rows.append({'name':name,'crop':crop,'wallpaper':wallpaper,'measurement':measurement});(out/'showcase-timeline.json').write_text(json.dumps(rows,indent=2));print(name,flush=True)
 subprocess.run(['nice','-n','15','ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(poster),'-i',str(file),'-frames:v','1','-threads','2',str(out/(name+'.png'))],check=True)
# Coordinates are real compositor crops, never rebuilt interface.
if a.nested:
 for kind in ['power','timer','focus','volume','download','download-done','bt','vpn','notif','music']:
  args=['clearEvent'] if kind=='music' else ['event',kind,str(kind in ['power','bt','vpn']).lower()]
  record('state-'+kind,[('presentation',args,0)], [610,0,700,250], duration=3.3,poster=1.1 if kind=='volume' else 2)
record('control-glass',[('presentation',['theme','light'],.5),('presentation',['panel','control'],.8)], [1480,20,440,580], 'hero' if a.nested else 'blue')
record('control-dark',[('presentation',['theme','dark'],.5),('presentation',['panel','control'],.8)], [1480,20,440,580], 'blue' if a.nested else 'hero')
record('music-expanded',[('shelf',['open','3'],.8)], [540,0,840,420])
record('widget-editor',[('shelf',['open','0'],.8),('presentation',['editing','true'],.8)], [330,0,1260,430])
record('widget-catalog',[('shelf',['open','8'],.8)], [400,0,1120,470])
record('weather',[('shelf',['open','1'],.8)], [550,0,820,500])
record('focus',[('presentation',['detail','focus'],.8)], [550,0,820,420])
record('notes',[('presentation',['detail','notes'],.8)], [550,0,820,420])
record('audio',[('shelf',['open','10'],.8)], [550,0,820,500])
record('clipboard',[('shelf',['open','7'],.8)], [270,0,1380,500])
record('file-tray',[('shelf',['open','6'],.8)], [540,0,840,420])
if a.nested:
 record('quick-look-demo',[('presentation',['preview',str(Path(e['HOME'])/'Downloads/Quickintosh.png')],.8)], [0,0,1920,1080],'color')
record('drop-actions',[('presentation',['basket','true'],.8)], [0,0,380,380],'color')
record('transform',[('presentation',['transform','true'],1.2)], [1460,330,460,750],'color')
record('notifications',[('presentation',['event','notif','true'],.8)], [610,0,700,310])
record('desktop-light',[('presentation',['theme','light'],.8),('presentation',['panel','control'],.8)], [0,0,1920,1080],'hero' if a.nested else 'blue')
record('desktop-dark',[('presentation',['theme','dark'],.8),('presentation',['panel','control'],.8)], [0,0,1920,1080],'blue' if a.nested else 'hero')
if a.nested:
 record('floating-player',[('presentation',['floatPlayer','true'],1.1)],[0,0,1920,1080],'color')
clean();print('Expanded capture complete')
