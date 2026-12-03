#!/usr/bin/env python3
"""Update routing for an explicitly selected Quickintosh session without a system rebuild."""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--pam-service', default='quickintosh-lock')
    parser.add_argument('--pam-fprint-service', default='quickintosh-lock-fprint')
    args = parser.parse_args()
    package = args.package.resolve()
    if not (package / 'bin/quickintosh').is_file():
        parser.error('package must contain bin/quickintosh')
    if not (Path('/etc/pam.d') / args.pam_service).is_file() or '/' in args.pam_service:
        parser.error('the password PAM service must already be installed by the system administrator')
    root = Path(__file__).resolve().parents[1]
    home = Path.home()
    state = Path(os.environ.get('XDG_STATE_HOME', home / '.local/state')) / 'quickintosh'
    runtime = state / 'session-runtime'
    private = state / 'session-router'
    private.mkdir(parents=True, exist_ok=True)
    runtime.mkdir(parents=True, exist_ok=True)
    (private / 'bin').mkdir(exist_ok=True)
    for source, name in [(root / 'modules/rice/rice-shell.py', 'rice-shell.py'),
                         (root / 'modules/rice/browser_bind.py', 'browser_bind.py'),
                         (root / 'modules/rice/legacy_glass.py', 'legacy_glass.py'),
                         (root / 'modules/quickintosh/appearance-polish/brightness.py', 'brightness.py')]:
        shutil.copy2(source, private / name)
    manifest = json.loads(Path('/etc/nixos-rice/shells.json').read_text())
    manifest['shells']['quickintosh'] = {'label': 'Quickintosh', 'version': 'session-package'}
    (private / 'shells.json').write_text(json.dumps(manifest, indent=2) + '\n')
    (runtime / 'active-shell').write_text('quickintosh\n')
    launcher = private / 'bin/quickintosh'
    if launcher.is_symlink():
        launcher.unlink()
    launcher.symlink_to(package / 'bin/quickintosh')
    config = Path(os.environ.get('XDG_CONFIG_HOME', home / '.config'))
    dropin = config / 'systemd/user/quickintosh-session.service.d/project-repo.conf'
    dropin.parent.mkdir(parents=True, exist_ok=True)
    # systemd ExecStart uses quoted words, not shell expansion.
    environment = {
        'RICE_SHELL_STATE_DIR': str(runtime),
        'RICE_SHELL_MANIFEST': str(private / 'shells.json'),
        'QUICKINTOSH_PAM_SERVICE': args.pam_service,
    }
    if '/' not in args.pam_fprint_service and (Path('/etc/pam.d') / args.pam_fprint_service).is_file():
        environment['QUICKINTOSH_PAM_FPRINT_SERVICE'] = args.pam_fprint_service
    dropin.write_text('[Service]\nExecStart=\nExecStart=' + json.dumps(str(package / 'bin/quickintosh')) +
                      ' --no-duplicate\n' + ''.join('Environment=' + json.dumps(k + '=' + v) + '\n' for k, v in environment.items()))
    wrapper = '#!' + shutil.which('sh') + '\nset -eu\n'
    for key, value in {**environment, 'QUICKINTOSH_BIN': str(private / 'bin')}.items():
        wrapper += 'export ' + key + '=' + shlex.quote(value) + '\n'
    wrapper += 'exec ' + shlex.quote(sys.executable) + ' ' + shlex.quote(str(private / 'rice-shell.py')) + ' "$@"\n'
    userbin = home / '.local/bin'
    userbin.mkdir(parents=True, exist_ok=True)
    target = userbin / 'rice-shell'
    if target.exists() or target.is_symlink():
        backup = private / 'rice-shell.previous'
        if not backup.exists():
            shutil.copyfile(target, backup)
        target.unlink()
    target.write_text(wrapper)
    target.chmod(0o755)
    # Old development launchers in ~/.local/bin take precedence over the Nix
    # profile. Replace them with the selected, rooted package's real commands.
    command_backups = private / 'previous-commands'
    command_backups.mkdir(exist_ok=True)
    for command in sorted((package / 'bin').iterdir()):
        if not command.name.startswith('quickintosh') or not command.is_file():
            continue
        destination = userbin / command.name
        if destination.is_symlink() and destination.resolve() == command.resolve():
            continue
        backup = command_backups / command.name
        if destination.exists() or destination.is_symlink():
            if not backup.exists() and not backup.is_symlink():
                if destination.is_symlink():
                    backup.symlink_to(os.readlink(destination))
                else:
                    shutil.copy2(destination, backup)
            destination.unlink()
        destination.symlink_to(command)
    sys.path.insert(0, str(root / 'modules/rice'))
    from legacy_glass import repair as repair_glass
    repair_glass()
    from browser_bind import repair
    repair(target)
    hypr = config / 'hypr/hyprland.lua'
    if hypr.is_file():
        before = hypr.read_text()
        after = re.sub(r'hl\.dsp\.global\("[^":]+:(spotlight|launchpad|clipboard|screenshot-region|lock)"\)',
                       lambda match: 'hl.dsp.global("quickintosh:' + match[1] + '")', before)
        after = after.replace('hl.bind(m .. " + SHIFT + F5", hl.dsp.exec_cmd(rice .. " restart"), { description = "Restart active shell" })',
                              'hl.bind(m .. " + SHIFT + F5", hl.dsp.global("quickintosh:reload"), { description = "Reload active shell" })')
        after = re.sub(r'^shellBind\([^\n]*, "(?:screen-toolkit|ocr|annotate-fullscreen)",[^\n]*\)\n',
                       '', after, flags=re.MULTILINE)
        if after != before:
            backup = private / 'hyprland.lua.previous'
            if not backup.exists():
                backup.write_text(before)
            hypr.write_text(after)
    print('Installed session router and service configuration. Reload systemd, restart the shell, then reload Hyprland.')


if __name__ == '__main__':
    main()
