"""Migrate recognized stock shell bindings restored by older system generations."""
import json
import os
from pathlib import Path
import re
import tempfile


def migrate(text, launcher):
    pattern = r'hl\.bind\(m \.\. " \+ H", hl\.dsp\.exec_cmd\("zen"\), \{ description = "Zen browser" \}\)'
    replacement = 'hl.bind(m .. " + H", hl.dsp.exec_cmd(' + json.dumps(str(launcher) + ' browser') + '), { description = "Default browser" })'
    text = re.sub(pattern, lambda _: replacement, text)
    # Older NixOS generations restore their own config at boot. Register names
    # must agree with the running shell, not the historical project branding.
    legacy = r'(?:lickintosh|liquintosh|macshell|quikshell)'
    global_bind = r'hl\.dsp\.global\(\s*(["\'])' + legacy + r':(spotlight|launchpad|clipboard|screenshot-region|lock|reload|switcher-next|switcher-prev)\1\s*\)'
    def canonical(match):
        action = match[2]
        appid = 'quickshell' if action.startswith('switcher-') else 'quickintosh'
        return 'hl.dsp.global(' + match[1] + appid + ':' + action + match[1] + ')'
    text = re.sub(global_bind, canonical, text)
    for old in ['lickintosh','liquintosh','macshell','quikshell']:
        text = text.replace('/'+old+'/core/shortcuts.tsv','/quickintosh/core/shortcuts.tsv')
    text = text.replace('hl.bind(m .. " + SHIFT + F5", hl.dsp.exec_cmd(rice .. " restart"), { description = "Restart active shell" })',
                        'hl.bind(m .. " + SHIFT + F5", hl.dsp.global("quickintosh:reload"), { description = "Reload active shell" })')
    return text


def repair(launcher):
    config = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'hypr/hyprland.lua'
    if not config.is_file():
        return False
    before = config.read_text()
    after = migrate(before, launcher)
    if after == before:
        return False
    canonical = config.parent.parent/'quickintosh/core/shortcuts.tsv'
    if not canonical.exists():
        for old in ['lickintosh','liquintosh','macshell','quikshell']:
            previous = config.parent.parent/old/'core/shortcuts.tsv'
            if '/'+old+'/core/shortcuts.tsv' not in before or not previous.is_file():continue
            canonical.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            fd,temporary_name=tempfile.mkstemp(dir=canonical.parent,prefix='.shortcut-migration-')
            try:
                with os.fdopen(fd,'wb') as stream:stream.write(previous.read_bytes())
                try:os.link(temporary_name,canonical)
                except FileExistsError:pass  # A newer customization always wins.
            finally:Path(temporary_name).unlink(missing_ok=True)
            break
    backup = config.with_name('hyprland.lua.before-default-browser')
    if not backup.exists():
        backup.write_text(before)
    temporary = config.with_name('.hyprland.lua.browser-migration')
    temporary.write_text(after)
    temporary.chmod((config.stat().st_mode & 0o777) | 0o200)
    temporary.replace(config)
    return True


if __name__ == '__main__':
    import subprocess
    import sys
    launcher = Path.home() / '.local/bin/rice-shell'
    if not launcher.is_file():
        launcher = Path('/run/current-system/sw/bin/rice-shell')
    try:
        if repair(launcher) and os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'):
            subprocess.run(['hyprctl', 'reload'], capture_output=True, timeout=3, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        # A read-only external configuration must not prevent shell startup.
        print('Shell shortcut migration: ' + str(error), file=sys.stderr)
