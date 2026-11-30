#!/usr/bin/env python3
"""Measure duplicate decoded frames and timestamp gaps, without interpolating."""
import argparse,json,subprocess,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('video',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_frames:format=duration','-of','json',str(a.video)]))
proc=subprocess.Popen(['nice','-n','15','ffmpeg','-hide_banner','-loglevel','error','-threads','2','-i',str(a.video),'-an','-vf','scale=160:90,format=gray','-threads','2','-f','rawvideo','pipe:1'],stdout=subprocess.PIPE)
last=None;count=duplicates=run=maximum=0;stalls=[];size=160*90
while True:
 data=bytearray()
 while len(data)<size:
  chunk=proc.stdout.read(size-len(data))
  if not chunk:break
  data.extend(chunk)
 if not data:break
 if len(data)!=size:raise RuntimeError('Partial decoded frame')
 current=hashlib.sha256(data).digest();count+=1
 if current==last:duplicates+=1;run+=1;maximum=max(maximum,run)
 else:
  if run>=5:stalls.append({'endFrame':count-1,'duplicates':run})
  run=0
 last=current
assert proc.wait()==0
if run>=5:stalls.append({'endFrame':count,'duplicates':run})
num,den=map(int,info['streams'][0]['avg_frame_rate'].split('/'));fps=num/den
report={'video':a.video.name,'metadata':info,'decodedFrames':count,'identicalReducedFrames':duplicates,'longestIdenticalRunFrames':maximum+1 if count else 0,'longestIdenticalRunMs':(maximum+1)/fps*1000,'runsOverFiveDuplicates':stalls,'limitations':'Identical low-resolution decoded frames detect freezes, not all missed UI updates. Animated wallpaper may change while another element stalls. Nominal FPS alone does not prove unique rendered frames.'}
a.report.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ['metadata','limitations']},indent=2))
