#!/usr/bin/env python3
"""Remux favorite clips into long recording takes, preventing decoder loop seeks."""
import argparse,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--hero',type=Path,required=True);p.add_argument('--color',type=Path,required=True);p.add_argument('--blue',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
for key in ['hero','color','blue']:
 source=getattr(a,key).resolve();target=out/(key+'.mp4');assert source!=target and not target.exists(),'Use a new output directory'
 subprocess.run(['nice','-n','15','ffmpeg','-hide_banner','-loglevel','error','-stream_loop','-1','-i',str(source),'-t','120','-c','copy','-movflags','+faststart',str(target)],check=True)
print('Recording aliases ready. Sources unchanged; no frame interpolation or re-encoding.')
