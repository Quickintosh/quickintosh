"""Explicit read-only observations. No shell, file contents, screenshots or polling."""
import json,os,re,sys
from pathlib import Path
from time import monotonic
request=json.load(sys.stdin);state=Path(os.environ['QUICKINTOSH_INTELLIGENCE_STATE'])
features=json.loads((state/'features.json').read_text())
if not features.get('agentEnabled'):raise PermissionError('Enable project tools in Inteligence Settings')
kind=request.get('kind')
if kind=='directory':
 folder=request.get('folder');names={'desktop':('DESKTOP','Desktop'),'downloads':('DOWNLOAD','Downloads'),'documents':('DOCUMENTS','Documents')}
 if folder not in names:raise ValueError('Unsupported folder')
 key,fallback=names[folder];home=Path.home();path=home/fallback
 config=Path(os.environ.get('XDG_CONFIG_HOME',str(home/'.config')))/'user-dirs.dirs'
 try:
  match=re.search(r'^XDG_'+key+r'_DIR="([^"\n]+)"',config.read_text(),re.M)
  if match:path=Path(match[1].replace('${HOME}',str(home)).replace('$HOME',str(home)))
 except FileNotFoundError:pass
 path=path.resolve();path.relative_to(home.resolve())
 counts={'files':0,'directories':0,'other':0};started=monotonic()
 with os.scandir(path) as entries:
  for entry in entries:
   if monotonic()-started>2:raise TimeoutError('Folder observation timed out; no partial count returned')
   if entry.name.startswith('.'):continue
   try:category='files' if entry.is_file() else 'directories' if entry.is_dir() else 'other'
   except OSError:category='other'
   counts[category]+=1
 result={'kind':kind,'folder':folder,**counts,'total':sum(counts.values()),'includesHidden':False}
elif kind=='storage':
 import shutil
 usage=shutil.disk_usage(Path.home())
 result={'kind':kind,'availableBytes':usage.free,'totalBytes':usage.total}
elif kind=='user':
 import pwd
 result={'kind':kind,'user':pwd.getpwuid(os.getuid()).pw_name}
elif kind=='system':
 values={line.split(':')[0]:int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith(('MemTotal:','MemAvailable:'))}
 result={'kind':kind,'totalBytes':values['MemTotal'],'usedBytes':values['MemTotal']-values['MemAvailable']}
elif kind=='capabilities':result={'kind':kind,'capabilities':{k:bool(features.get(k)) for k in ('screen','control','systemAudio','backgroundDesktop')},'accessMode':features.get('accessMode','ask')}
else:raise ValueError('Unknown observation')
print(json.dumps(result))
