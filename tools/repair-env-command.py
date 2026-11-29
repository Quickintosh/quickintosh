#!/usr/bin/env python3
"""Restore env when a sourced shell setup file accidentally shadows the command."""
from pathlib import Path
import os

def repair(home, executable='/run/current-system/sw/bin/env'):
    home=Path(home);source=home/'.local/bin/env'
    if source.is_symlink():return False
    data=source.read_bytes()
    if not data.startswith(b'#!/bin/sh\n# add binaries to PATH'):
        raise ValueError('Unknown env override; no files changed')
    target=home/'.config/shell/environment.sh'
    if target.exists() and target.read_bytes()!=data:
        raise ValueError('Shell environment destination already contains different data')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(data);target.chmod(0o600)
    for name in ['.zshrc','.profile','.zprofile','.zshenv','.bashrc','.bash_profile']:
        path=home/name
        if not path.is_file():continue
        original=path.read_text();updated=original.replace('$HOME/.local/bin/env','$HOME/.config/shell/environment.sh').replace('~/.local/bin/env','~/.config/shell/environment.sh').replace(str(source),str(target))
        if original!=updated:path.write_text(updated)
    temporary=source.with_name('env.repair-tmp');temporary.symlink_to(executable);os.replace(temporary,source)
    return True

if __name__=='__main__':
    print('env command repaired' if repair(Path.home()) else 'env command already restored')
