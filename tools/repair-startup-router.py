#!/usr/bin/env python3
"""Migrate the recognized legacy autostart to the same router as keybindings."""
from pathlib import Path
import os

def repair(home):
    home=Path(home);config=home/'.config/hypr/hyprland.lua'
    if not config.exists():return False
    text=config.read_text();old='hl.exec_cmd("/run/current-system/sw/bin/rice-shell start")'
    if old not in text:return False
    if 'local rice = "/run/current-system/sw/bin/rice-shell"' not in text:raise ValueError('Unknown Hyprland router layout; preserved')
    updated=text.replace(old,'hl.exec_cmd(rice .. " start")')
    if 'local userRice =' not in updated:
        anchor='local rice = "/run/current-system/sw/bin/rice-shell"'
        updated=updated.replace(anchor,anchor+'\nlocal userRice = os.getenv("HOME") .. "/.local/bin/rice-shell"\nlocal userRiceFile = io.open(userRice,"r")\nif userRiceFile then userRiceFile:close();rice=userRice end',1)
    temp=config.with_name('hyprland.lua.router-tmp');temp.write_text(updated);temp.chmod(0o600);os.replace(temp,config)
    return True

if __name__=='__main__':print('Startup router repaired' if repair(Path.home()) else 'Startup router already current')
