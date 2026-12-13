"""Generate constant 20 ms GIFs for Markdown from the published 60 Hz masters."""
from pathlib import Path
import subprocess

assets = Path(__file__).resolve().parents[2]/'website/assets'
for name, width, duration in [
    ('usage', 720, 4.5), ('preferences', 720, 6),
    ('widget-editor', 800, 3), ('music-expanded', 640, 3), ('control-glass', 400, 3)
]:
    filters = (f'trim=duration={duration},fps=50,scale={width}:-2:flags=lanczos,'
               'split[x][y];[x]palettegen[p];[y][p]paletteuse=dither=bayer:bayer_scale=4')
    subprocess.run(['nice','-n','15','ffmpeg','-v','error','-y','-threads','2',
                    '-i',str(assets/f'{name}.mp4'),'-filter_threads','2','-vf',filters,
                    '-threads','2','-loop','0',str(assets/f'{name}.gif')],check=True)
