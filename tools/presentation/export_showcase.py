#!/usr/bin/env python3
"""Produce focused real demo loops from reviewed native recordings."""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--takes',type=Path,required=True);p.add_argument('--states',type=Path,required=True);p.add_argument('--assets',type=Path,required=True);a=p.parse_args();dst=a.assets;dst.mkdir(parents=True,exist_ok=True)
def run(args):subprocess.run(['nice','-n','15','ffmpeg','-hide_banner','-loglevel','error','-y','-filter_threads','2',*map(str,args)],check=True)
rows=json.loads((a.takes/'showcase-timeline.json').read_text())
for row in rows:
 name=row['name'];x,y,w,h=row['crop'];vf=f'crop={w}:{h}:{x}:{y}'
 if (dst/(name+'.mp4')).exists() and (dst/(name+'.webp')).exists():continue
 run(['-i',a.takes/(name+'.mp4'),'-vf',vf,'-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',dst/(name+'.mp4')])
 run(['-i',a.takes/(name+'.png'),'-vf',vf,'-frames:v','1','-c:v','libwebp','-quality','92','-threads','2',dst/(name+'.webp')]);print(name,flush=True)
for row in json.loads((a.states/'states-timeline.json').read_text()):
 name=row['name']
 if (dst/(name+'.mp4')).exists() and (dst/(name+'.webp')).exists():continue
 run(['-ss',f"{row['start']:.6f}",'-i',a.states/'states-source.mp4','-t',row['end']-row['start'],'-vf','crop=700:250:610:0','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',dst/(name+'.mp4')]);run(['-i',a.states/(name+'.png'),'-vf','crop=700:250:610:0','-frames:v','1','-c:v','libwebp','-quality','92','-threads','2',dst/(name+'.webp')])
# GIFs are lightweight Markdown previews, MP4 loops remain 60 FPS.
for name in ['music-expanded','widget-editor','control-glass']:
 if (dst/(name+'.gif')).exists():continue
 run(['-ss','1','-i',dst/(name+'.mp4'),'-t','3','-vf','fps=15,scale=640:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse','-threads','2',dst/(name+'.gif')])
print('Focused showcase exports complete')
