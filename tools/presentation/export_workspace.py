"""Export verified 1920x1080 private takes at native speed, without interpolation."""
from pathlib import Path
import json
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
assets = root/'website/assets'
takes = Path(sys.argv[1])
dims = root/'site/src/data/dimensions.json'
sizes = json.loads(dims.read_text())
crop = 'crop=1280:880:320:100'


def encode(src, dst, vf, *options):
    subprocess.run(['nice','-n','15','ffmpeg','-v','error','-y','-threads','2',
                    '-i',str(src),'-filter_threads','2','-vf',vf,*options,
                    '-threads','2',str(assets/dst)], check=True)


for name in ['usage','preferences']:
    src = takes/f'{name}.mp4'
    encode(src, name+'.mp4', crop, '-an','-c:v','libx264','-pix_fmt','yuv420p',
           '-crf','18','-preset','fast','-movflags','+faststart')
    encode(src, name+'.webp', crop, '-ss','2.4','-frames:v','1','-quality','92')
    sizes[name] = [1280, 880]

for name in ['settings','menu-bar','drives','settings-dock','settings-island','settings-controls']:
    encode(takes/f'{name}.png', name+'.webp', crop,'-frames:v','1','-quality','94')
    sizes[name] = [1280, 880]
dims.write_text(json.dumps(sizes,indent=2)+'\n')
