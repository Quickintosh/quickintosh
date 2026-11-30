#!/usr/bin/env python3
"""Export reviewed native recordings, without temporal interpolation or UI mockups."""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--assets',type=Path,required=True);p.add_argument('--music',type=Path,required=True);a=p.parse_args();src=a.input;dst=a.assets;dst.mkdir(parents=True,exist_ok=True);parts=[];durations=[]
def run(args):subprocess.run(['nice','-n','15','ffmpeg','-hide_banner','-loglevel','error','-y','-filter_threads','2','-filter_complex_threads','2',*map(str,args)],check=True)
rows=json.loads((src/'native-timeline.json').read_text());times={r['name']:r for r in rows};player=None # Main take now includes the corrected floating player.
for row in rows:
 name=row['name'];part=src/(name+'-export.mp4');selected=player if name=='floating-player' and player else row;duration=selected['end']-selected['start'];run(['-ss',selected['start'],'-i',src/('player-source.mp4' if name=='floating-player' and player else 'native-source.mp4'),'-t',duration,'-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','20','-pix_fmt','yuv420p',part]);parts.append(part);durations.append(duration)
(src/'final-concat.txt').write_text(''.join("file '"+str(p.resolve())+"'\n" for p in parts))
duration=sum(durations)
run(['-f','concat','-safe','0','-i',src/'final-concat.txt','-i',a.music,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','160k','-af',f'afade=t=in:d=1.5,afade=t=out:st={max(0,duration-2)}:d=2','-t',duration,'-movflags','+faststart',dst/'overview.mp4'])
for name,start,end in [('island-demo',times['home']['start'],times['files']['end']),('controls-demo',times['controls']['start'],times['controls']['end']),('quick-look-demo',times['quick-look']['start'],times['quick-look']['end'])]:
 run(['-ss',start,'-i',src/'native-source.mp4','-t',end-start,'-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart',dst/(name+'.mp4')])
if (src/'states-source.mp4').exists():run(['-i',src/'states-source.mp4','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart',dst/'states-demo.mp4'])
for name,input,start,width in [('overview-preview','overview',8,800),('controls-preview','controls-demo',0,640)]:
 run(['-ss',start,'-i',dst/(input+'.mp4'),'-t','3','-vf',f'fps=15,scale={width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer','-threads','2',dst/(name+'.gif')])
# WebP is an encoding of the actual full-frame screenshots, not a reconstruction.
for name in ['hero','home','files','controls','floating-player','quick-look','settings','catalog','dark-desktop','light-desktop','finale']:
 image=src/(name+'.png')
 if not image.exists():raise RuntimeError('Missing reviewed final screenshot: '+name)
 run(['-i',image,'-frames:v','1','-c:v','libwebp','-quality','90','-threads','2',dst/(name+'.webp')])
print('Exported real native recordings, clips, GIFs and screenshots.')
