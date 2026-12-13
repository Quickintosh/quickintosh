"""Validate a matching Nix closure and activate it for the invoking desktop user."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from install import Activation
from launcher import graphics_command


def validate(bundle, graphics):
    runtime = bundle/'runtime'
    commands = ('Hyprland start-hyprland xdg-user-dirs-update hyprctl quickintosh rice-shell rice-file-manager quickintosh-finder '
                'quickintosh-quicklook quickintosh-calculator quickintosh-activity-monitor '
                'kitty playerctl grim slurp wl-copy matugen python3 wpctl '
                'quickintosh-anima quickintosh-cloud quickintosh-intelligence quickintosh-recognize-music '
                'quickintosh-run quickintosh-mcp quickintosh-desktop-profile rclone tesseract '
                'wf-recorder ffmpeg hyprshot swappy espeak-ng zbarimg').split()
    missing = [cmd for cmd in commands if not os.access(runtime/'bin'/cmd, os.X_OK)]
    for name in ['polkit-gnome-authentication-agent-1','xdg-desktop-portal-hyprland']:
        if not any(os.access(runtime/d/name, os.X_OK) for d in ('libexec','lib')):
            missing.append(name)
    for name in ('hypr/hyprland.lua','hypr/cursor-locate.lua','hypr/remember-floating.lua',
                 'runtime/share/xdg-desktop-portal/portals/hyprland.portal',
                 'runtime/share/xdg-desktop-portal/portals/quickintosh-finder.portal',
                 'finder-theme/lib/theme-live.so', 'shell/rosa/guard.py',
                 'discord-repair/install-clients.py','shell/island-shelf/spotify_flatpak.py',
                 'shell/island-shelf/quickintosh-queue.js','shell/quickintosh-defaults/appearance.json',
                 'runtime/share/themes/MacTahoe-Dark/gtk-3.0/gtk.css',
                 'runtime/share/themes/MacTahoe-Light/gtk-3.0/gtk.css',
                 'runtime/share/icons/MacTahoe-cursors/index.theme',
                 'config/shells.json','config/rices.json','arch/launcher.py','arch/register.py'):
        if not (bundle/name).is_file():
            missing.append(name)
    if missing:
        raise ValueError('Incomplete desktop bundle · '+', '.join(missing))
    with tempfile.TemporaryDirectory() as home:
        env = dict(PATH=str(runtime/'bin')+':'+os.environ['PATH'], HOME=home,
                   XDG_RUNTIME_DIR=home, LANG='C.UTF-8', QT_QPA_PLATFORM='offscreen')
        cmd = graphics_command([str(runtime/'bin/Hyprland'),'--version'], {'graphics':graphics})
        subprocess.run(cmd, env=env, timeout=60, check=True)


def companions(bundle):
    # Use the invoking account, never the privileged system registration process.
    home = Path.home()
    env = dict(os.environ, QUICKINTOSH_ISOLATED='1',
               PATH=str(bundle/'runtime/bin')+':'+os.environ['PATH'])
    subprocess.run([bundle/'runtime/bin/python3','-I','-B',HERE/'spotify_setup.py'],env=env,check=False)
    programs = {
        'Discord': [bundle/'discord-repair/install-clients.py'],
        'Spotify': [bundle/'shell/island-shelf/spotify_flatpak.py','--auto','--register',
                    home/'.local/share/quickintosh/bin/quickintosh'],
    }
    for name, args in programs.items():
        try:
            subprocess.run([bundle/'runtime/bin/python3','-B',*args],env=env,check=True,timeout=180)
        except (OSError,subprocess.SubprocessError):
            print(name+' integration pending. Open a compatible client once and sign in to Quickintosh again.',file=sys.stderr)


def main(target, source, gpu=None):
    if os.geteuid() == 0 or target not in ('arch','nixos'):
        raise ValueError('Run the installer as your normal desktop user.')
    bundle = Path(source).resolve(strict=True)
    if bundle/'arch' != HERE or not str(bundle).startswith('/nix/store/'):
        raise ValueError('Unexpected bundle location')
    if (target == 'arch') != bool(gpu):
        raise ValueError('Graphics wrapper mismatch')
    graphics = Path(gpu).resolve(strict=True) if gpu else None
    validate(bundle, graphics)
    if os.environ.get('QUICKINTOSH_DISCORD_PACKAGE'):
        discord=Path(os.environ['QUICKINTOSH_DISCORD_PACKAGE']).resolve(strict=True)
        if not str(discord).startswith('/nix/store/') or not os.access(discord/'bin/Discord',os.X_OK):
            raise ValueError('Discord package is incomplete')
    activation = Activation(Path.home(), target)
    if target == 'nixos':
        print('Back up /etc/nixos/configuration.nix, add the Quickintosh session and prepare the next boot?')
        if input('Confirm [y/N] ').lower() not in ('s','sim','y','yes'):
            raise SystemExit('Cancelled. The desktop was not activated.')
    def register():
        for file in (activation.home/'.local/bin/start-quickintosh', activation.root/'bin/rice-shell'):
            if not os.access(file, os.X_OK):
                raise ValueError('Missing launcher '+str(file))
        subprocess.run(['sudo','--',bundle/'runtime/bin/python3','-I','-B',HERE/'register.py',target],check=True)
    activation.activate(bundle, graphics, finalize=register)
    companions(bundle)
    if target == 'nixos':
        print('Quickintosh is prepared for the next boot. Restart when convenient.')
    print('Choose Quickintosh at login or run start-quickintosh from a TTY.')


if __name__ == '__main__':
    try:
        main(*sys.argv[1:])
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
        raise SystemExit('Quickintosh · '+str(e))
