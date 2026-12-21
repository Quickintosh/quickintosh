"""Migrate recognized legacy glass rules without replacing personal Hyprland settings."""
import os
import re
from pathlib import Path


def migrate(text):
    text=text.replace('/lickintosh/settings/native-glass-config.lua', '/quickintosh/settings/native-glass-config.lua')
    old='^quickintosh-(quickshot-controls|island-dashboard|sharing-panel|status-popover)$'
    new='^quickintosh-(quickshot-controls|sharing-panel|status-popover)$'
    rule='hl.layer_rule({name="quickintosh-island-surface",match={namespace="^quickintosh-island-dashboard$"},no_anim=true,blur=true,ignore_alpha=0.004})'
    if old in text:
        text=text.replace(old,new)
        if 'name="quickintosh-island-surface"' not in text:
            text=text.replace('    if hl.plugin.hyprglass then', '    '+rule+'\n    if hl.plugin.hyprglass then',1)
    text=text.replace('glass.layer("quickintosh-island-dashboard", { mask_mode="contour", mask_threshold=0.18 })',
        'glass.preset("quickintosh-island", {inherits="pomme",blur_strength=0.65,bevel_strength=0.18,specular_strength=0.22,dark={brightness=1.0,contrast=1.0,tint_color=0},light={brightness=1.0,contrast=1.0,tint_color=0}})\n        glass.layer("quickintosh-island-dashboard", {preset="quickintosh-island",mask_mode="contour",mask_threshold=0.004,mask_feather=0.16,live_resample=true})')
    text=text.replace('glass.layer("quickshell:dock", { preset="quickintosh-dock", mask_mode="contour", mask_threshold=0.015, live_resample=true })',
        'glass.layer("quickshell:dock", { preset="quickintosh-dock", mask_mode="region", live_resample=true })')
    # Keep volume on the namespace whose geometry is handled by the bundled
    # native glass plugin. Migrate only the old managed tray exclusion.
    volume='glass.layer("quickshell:statusmenu", {preset="quickintosh-dock",mask_mode="alpha",mask_threshold=0.004,mask_feather=0.004,live_resample=true})'
    found=bool(re.search(r'glass\.layer\("quickshell:(?:statusmenu|volumemenu)"',text))
    text=re.sub(r'glass\.layer\("quickshell:volumemenu",\s*\{[^{}\n]*\}\)', '',text)
    text=re.sub(r'glass\.layer\("quickshell:statusmenu",\s*\{[^{}\n]*\}\)',lambda _:volume,text)
    if found and 'glass.layer("quickshell:statusmenu"' not in text:text+='\n'+volume+'\n'
    tray=volume.replace('quickshell:statusmenu','quickshell:traymenu')
    text=re.sub(r'glass\.layer\("quickshell:traymenu",\s*\{\s*exclude=true\s*\}\)',lambda _:tray,text)
    if found and 'glass.layer("quickshell:traymenu"' not in text:text=text.replace(volume,volume+'\n        '+tray,1)
    text=text.replace('globalmenu|statusmenu|volumemenu|cc','globalmenu|traymenu|statusmenu|cc').replace('globalmenu|statusmenu|cc','globalmenu|traymenu|statusmenu|cc')
    # Upgrade the former application-window rule to a native layer popup.
    text='\n'.join(line for line in text.split('\n') if 'name="quickintosh-inteligence-surface"' not in line)
    if 'name="quickintosh-inteligence-popup"' not in text:
        text+='\n'+'-- Inteligence is a fixed layer popup; contour masking preserves its two surfaces.\nhl.layer_rule({name="quickintosh-inteligence-popup",match={namespace="^quickintosh-inteligence$"},no_anim=true,blur=true,ignore_alpha=0.004})\nif hl.plugin.hyprglass then\n    local glass=hl.plugin.hyprglass\n    glass.preset("quickintosh-inteligence",{inherits="pomme",blur_strength=0.75,bevel_strength=0.12,specular_strength=0.18,dark={brightness=1.0,contrast=1.0,tint_color=0x00000000},light={brightness=1.0,contrast=1.0,tint_color=0x00000000}})\n    glass.layer("quickintosh-inteligence",{preset="quickintosh-inteligence",mask_mode="contour",mask_threshold=0.004,mask_feather=0.16,live_resample=true})\nend\n'+'\n'
    return text


def repair():
    config=Path(os.environ.get('XDG_CONFIG_HOME',Path.home()/'.config'))/'hypr/hyprland.lua'
    if not config.is_file():return False
    before=config.read_text();after=migrate(before)
    if after==before:return False
    backup=config.with_name('hyprland.lua.before-glass-migration')
    if not backup.exists():backup.write_text(before)
    temporary=config.with_name('.hyprland.lua.glass-migration')
    temporary.write_text(after);temporary.chmod(config.stat().st_mode & 0o777)
    temporary.replace(config)
    return True


if __name__=='__main__':
    import subprocess,sys
    try:
        if repair() and os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'):
            subprocess.run(['hyprctl','reload'],capture_output=True,timeout=3,check=False)
    except (OSError,subprocess.TimeoutExpired) as error:
        print('Glass rule migration: '+str(error),file=sys.stderr)
