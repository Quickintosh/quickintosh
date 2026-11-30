#!/usr/bin/env python3
"""Run a repeatable Playwright CLI script in an already isolated browser session."""
import argparse,json,subprocess
from datetime import datetime,timezone
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--script',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--session',default='qi-story');p.add_argument('--base');a=p.parse_args()
cli=Path.home()/'.codex/skills/playwright/scripts/playwright_cli.sh'
command=['bash',str(cli)] if cli.exists() else ['npx','--yes','@playwright/cli']
source=a.script.read_text()
if a.base:
 source=source.replace("const base='http://127.0.0.1:4321/quickintosh/';", 'const base='+json.dumps(a.base)+';')
r=subprocess.run([*command,'--session',a.session,'run-code',source],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
a.output.with_suffix('.log').write_text(r.stdout)
marker='### Result\n'
if r.returncode or marker not in r.stdout:
 print(r.stdout);raise SystemExit(r.returncode or 1)
result=json.JSONDecoder().raw_decode(r.stdout.split(marker,1)[1])[0]
result['base_url']=a.base or 'http://127.0.0.1:4321/quickintosh/'
result['executed_at']=datetime.now(timezone.utc).isoformat()
a.output.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
