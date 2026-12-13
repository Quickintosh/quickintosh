#!/usr/bin/env python3
"""Verify all published local links and actual media metadata; no desktop access."""
import hashlib,json,re,subprocess,sys
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[2];web=ROOT/'website';errors=[];assets=[]
class Links(HTMLParser):
 def handle_starttag(self,tag,attributes):
  a=dict(attributes)
  for key in ['src','href','poster','data-source']:
   if key in a:
    value=a[key]
    if value and not value.startswith(('http:','https:','#','data:','mailto:')):
     clean=value.split('#')[0].split('?')[0]
     target=(web/clean.removeprefix('/quickintosh/')).resolve() if clean.startswith('/quickintosh/') else (web/clean.lstrip('/')).resolve()
     if not target.exists():errors.append(f'{self.path.relative_to(ROOT)}: missing {value}')
for p in web.glob('*.html'):
 parser=Links();parser.path=p;parser.feed(p.read_text());assert '<html lang=' in p.read_text()
for p in [ROOT/'README.md',*ROOT.glob('docs/presentation/*.md')]:
 for value in re.findall(r'\]\(([^)]+)\)',p.read_text()) + re.findall(r'(?:src|href)="([^"]+)"',p.read_text()):
  if not value.startswith(('https:','http:','#','mailto:')) and not (p.parent/value.split('#')[0]).resolve().exists():errors.append(f'{p.relative_to(ROOT)}: missing {value}')
for p in sorted((web/'assets').iterdir()):
 if not p.is_file():continue
 row={'file':p.name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
 if p.suffix=='.mp4':
  info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_frames:format=duration','-of','json',str(p)]));row['video']=info
  stream=info['streams'][0]
  if stream['width']<300 or stream['height']<200 or stream['width']>1920 or stream['height']>1080:errors.append(p.name+': unexpected video dimensions')
  if info['format'].get('duration') is None:errors.append(p.name+': missing duration')
 assets.append(row)
report={'schema':1,'errors':errors,'assets':assets};(ROOT/'docs/presentation/assets-manifest.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'errors':errors,'assets':len(assets)},indent=2));sys.exit(bool(errors))
