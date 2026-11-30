#!/usr/bin/env python3
"""Decode every focused showcase loop and retain frame-audit evidence."""
import subprocess,json
from pathlib import Path
root=Path(__file__).resolve().parents[2];dst=root/'docs/presentation/showcase-frame-audits';dst.mkdir(parents=True,exist_ok=True)
keys=['control-glass','control-dark','music-expanded','widget-editor','widget-catalog','weather','focus','notes','audio','clipboard','file-tray','drop-actions','transform','notifications','desktop-light','desktop-dark']+['state-'+k for k in ['power','timer','focus','volume','download','download-done','bt','vpn','notif','music']]
summary=[]
for key in keys:
 subprocess.run(['python3',str(Path(__file__).with_name('audit_frames.py')),str(root/'website/assets'/(key+'.mp4')),'--report',str(dst/(key+'.json'))],check=True,stdout=subprocess.DEVNULL)
 data=json.loads((dst/(key+'.json')).read_text());summary.append({k:data[k] for k in ['video','decodedFrames','identicalReducedFrames','longestIdenticalRunMs']});print(key,flush=True)
(root/'docs/presentation/showcase-frame-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
