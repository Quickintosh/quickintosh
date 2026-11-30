#!/usr/bin/env python3
"""Create public demonstration clipboard entries in a private HOME only."""
from pathlib import Path
import argparse,shutil
p=argparse.ArgumentParser();p.add_argument('--home',type=Path,required=True);p.add_argument('--logo',type=Path,required=True);a=p.parse_args();home=a.home.resolve();assert home.is_relative_to('/tmp') and home!=Path('/tmp');folder=home/'.cache/quickshell/spotlight_clip';folder.mkdir(parents=True,exist_ok=True)
for name,text in [('idea','A desktop that feels like yours.'),('color','#63CFC6'),('link','https://github.com/Quickintosh/quickintosh.github.io')]: (folder/(name+'.txt')).write_text(text)
shutil.copyfile(a.logo,folder/'quickintosh.png');print('Private clipboard examples prepared.')
