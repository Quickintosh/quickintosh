#!/usr/bin/env python3
"""Install the versioned, sanitized presentation profile into a NEW private HOME."""
import argparse,json,shutil
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--home',type=Path,required=True);p.add_argument('--theme',type=Path,required=True);p.add_argument('--ardia-icon',type=Path,required=True);a=p.parse_args()
home=a.home.resolve();assert home.is_relative_to('/tmp') and home!=Path('/tmp'),'Private HOME required'
root=home/'.config/quickintosh';assert not root.exists(),'Profile already exists'
repo=Path(__file__).resolve().parents[2];profile=Path(__file__).parent/'studio/profile';root.mkdir(parents=True)
replacements={'@THEME@':a.theme.resolve().as_uri(),'@ARDIA_ICON@':a.ardia_icon.resolve().as_uri(),'@LOGO@':str(repo/'website/assets/quickintosh.png')}
for source in profile.glob('*.json'):
 rel={'island.json':'rosa/island.json','bar.json':'rosa/bar.json','config.json':'rosa/config.json','dock-state.json':'dock/dock-state.json'}.get(source.name,source.name)
 text=source.read_text()
 for old,new in replacements.items():text=text.replace(old,new)
 target=root/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(json.loads(text),indent=2)+'\n')
for name in ['Desktop','Downloads','Pictures','Videos']: (home/name).mkdir(exist_ok=True)
shutil.copyfile(repo/'website/assets/quickintosh.png',home/'Downloads/Quickintosh.png')
(home/'Downloads/Welcome.md').write_text('# Welcome to Quickintosh\n\nYour desktop, ready for the next thing.\n')
print('Private visual profile prepared. No user documents or notification history copied.')
