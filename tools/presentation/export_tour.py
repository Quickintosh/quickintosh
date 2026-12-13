"""Encode the inspected native nested takes, without interpolation or retiming."""
from pathlib import Path
import argparse
import subprocess
import json

parser = argparse.ArgumentParser()
parser.add_argument('takes', type=Path)
parser.add_argument('destination', type=Path)
parser.add_argument('--only', nargs='+')
args = parser.parse_args()
args.destination.mkdir(exist_ok=True, parents=True)


def encode(source, output, *options):
    subprocess.run(['nice','-n','15','ffmpeg','-v','error','-y','-threads','2',
                    '-i',str(source),'-an','-filter_threads','2',*options,
                    '-threads','2',str(args.destination/output)],check=True)


for row in json.loads((args.takes/'showcase-timeline.json').read_text()):
    name = row['name']
    if args.only and name not in args.only:
        continue
    x,y,w,h = row['crop']
    video = args.takes/(name+'.mp4')
    crop = f'crop={w}:{h}:{x}:{y}'
    if name == 'desktop-dark':
        # The opening is capped at 1440 CSS pixels. Keep the full-size poster.
        encode(video,name+'.mp4','-vf','scale=1440:810:flags=lanczos,fps=60','-c:v','libx264',
               '-preset','veryfast','-crf','17','-tune','fastdecode','-movflags','+faststart')
    elif name != 'floating-player':
        encode(video,name+'.mp4','-vf',crop+',fps=60'+(',trim=end_frame=240' if name=='state-timer' else ''),'-c:v','libx264','-preset','veryfast',
               '-crf','12' if name.startswith('state-') else '18','-pix_fmt','yuv420p','-movflags','+faststart')
    poster = 'quick-look' if name == 'quick-look-demo' else name
    timestamp = {'state-power':2.8,'state-volume':1.1}.get(name,2 if name.startswith('state-') else 3)
    encode(video,poster+'.webp','-ss',str(timestamp),'-vf',crop,'-frames:v','1','-quality','94')
    print(name,flush=True)

if not args.only:
    for name in ('spotlight','applications','desktop-widgets','notification-center','settings-wallpaper','lock-screen'):
        encode(args.takes.parent/'photos-out'/(name+'.png'), name+'.webp','-frames:v','1','-quality','94')
