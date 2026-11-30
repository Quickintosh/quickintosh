#!/usr/bin/env python3
"""Build the canonical Astro site and mirror deployable output without touching captures."""
from pathlib import Path
import shutil
import subprocess
ROOT = Path(__file__).resolve().parents[2]
subprocess.run(['npm','--prefix',str(ROOT/'site'),'run','build'],check=True)
web = ROOT/'website'
for p in list(web.iterdir()):
    if p.name == 'assets':
        continue
    if p.is_dir(): shutil.rmtree(p)
    else: p.unlink()
for p in (ROOT/'site/dist').iterdir():
    if p.name == 'assets': continue
    if p.is_dir(): shutil.copytree(p,web/p.name)
    else: shutil.copy2(p,web/p.name)
print('Built site/dist and website; original capture assets preserved.')
