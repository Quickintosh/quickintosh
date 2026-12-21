"""Validate a matching Nix closure and activate it for the invoking desktop user."""
from contextlib import contextmanager
import fcntl
import threading
import time
import os
from pathlib import Path
import subprocess
import sys
import tempfile

START = time.monotonic()
HERE = Path(__file__).resolve().parent
NVIDIA_DRIVER = Path('/proc/driver/nvidia/version')
sys.path.insert(0, str(HERE))
import register as registration
from install import Activation
from launcher import graphics_command


def message(pt, en, es):
    return {'pt': pt, 'es': es}.get(os.environ.get('QUICKINTOSH_INSTALL_LANG'), en)


def note(text):
    print('       '+text, file=sys.stderr, flush=True)


@contextmanager
def activity(label):
    """Refresh only during non-interactive operations, never across sudo."""
    if not sys.stderr.isatty() or os.environ.get('TERM', 'dumb') == 'dumb':
        yield
        return
    stop = threading.Event()
    offset = os.environ.get('QUICKINTOSH_STAGE_SECONDS', '0')
    started = START - (int(offset) if offset.isdecimal() and len(offset) < 10 else 0)

    def refresh():
        while not stop.wait(1):
            width = os.get_terminal_size(sys.stderr.fileno()).columns - 1
            minutes, seconds = divmod(int(time.monotonic() - started), 60)
            hours, minutes = divmod(minutes, 60)
            line = f'{hours:02}:{minutes:02}:{seconds:02}  {label}'
            if width >= 12:
                print('\r' + line[:width], end='', file=sys.stderr, flush=True)

    worker = threading.Thread(target=refresh, daemon=True)
    worker.start()
    try:
        yield
    finally:
        stop.set()
        worker.join()
        width = max(0, os.get_terminal_size(sys.stderr.fileno()).columns - 1)
        print('\r' + ' ' * min(width, len(label) + 10) + '\r', end='', file=sys.stderr, flush=True)


def check_graphics(bundle, graphics, env):
    """Hyprland --version never opens a card, so try each one through the wrapper."""
    if not graphics:
        return
    libgbm = Path(graphics)/'lib/libgbm.so.1'
    if not libgbm.exists():
        if NVIDIA_DRIVER.exists():
            # Updaters from before the host-driver wrapper still build the old one.
            raise ValueError('This update needs a new NVIDIA integration. Run the Quickintosh installer again.')
        return
    command = graphics_command([str(bundle/'runtime/bin/python3'),'-I','-B',str(HERE/'gpu_check.py'),str(libgbm)],
                               {'graphics':graphics})
    probe = subprocess.run(command, env=env, timeout=60, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(probe.stdout.decode(errors='replace'), flush=True)
    if probe.returncode:
        raise ValueError('The NVIDIA card could not start with its driver. Restart the computer and try again. Details are in the log.')


def validate(bundle, graphics):
    runtime = bundle/'runtime'
    commands = ('Hyprland start-hyprland xdg-user-dirs-update hyprctl quickintosh rice-shell rice-file-manager quickintosh-finder '
                'quickintosh-quicklook quickintosh-app-store quickintosh-calculator quickintosh-activity-monitor '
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
        # Wait for the version probe through its output pipe. Keep diagnostics
        # in the installer log even when the wrapper exits unsuccessfully.
        probe = subprocess.run(cmd, env=env, timeout=60, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT)
        print(probe.stdout.decode(errors='replace'), flush=True)
        probe.check_returncode()
        check_graphics(bundle, graphics, env)


def companions(bundle):
    # Use the invoking account, never the privileged system registration process.
    home = Path.home()
    env = dict(os.environ, QUICKINTOSH_ISOLATED='1',
               PATH=str(bundle/'runtime/bin')+':'+os.environ['PATH'])
    # The installer window may leave Spotify out.
    skip_spotify = os.environ.get('QUICKINTOSH_SKIP_SPOTIFY') == '1'
    note('Discord' if skip_spotify else 'Discord · Spotify')
    if skip_spotify:
        spotify = subprocess.CompletedProcess([], 0)
    else:
        with activity('Spotify'):
            spotify = subprocess.run([bundle/'runtime/bin/python3','-I','-B',HERE/'spotify_setup.py'],
                                 env=env,stderr=subprocess.STDOUT,check=False)
    programs = {
        'Discord': [bundle/'discord-repair/install-clients.py'],
        'Spotify': [bundle/'shell/island-shelf/spotify_flatpak.py','--auto','--register',
                    home/'.local/share/quickintosh/bin/quickintosh'],
    }
    for name, args in programs.items():
        if name=='Spotify' and skip_spotify:
            continue
        if name=='Spotify' and spotify.returncode:
            note(message('Spotify pendente. Nova tentativa no próximo login.',
                         'Spotify pending. Setup will retry at the next login.',
                         'Spotify pendiente. Se reintentará al iniciar sesión.'))
            continue
        try:
            with activity(name):
                subprocess.run([bundle/'runtime/bin/python3','-B',*args],env=env,stderr=subprocess.STDOUT,check=True,timeout=180)
        except (OSError,subprocess.SubprocessError) as error:
            print(error,flush=True)
            if name=='Spotify':
                # Expected on a fresh install: the queue link needs Spotify to have run once.
                note('Spotify · '+message('Abra o Spotify uma vez para ligar a fila à ilha.',
                                          'Open Spotify once to connect its queue to the island.',
                                          'Abre Spotify una vez para conectar su cola a la isla.'))
                continue
            note(name+' · '+message('Abra o app e entre novamente no Quickintosh.',
                                    'Open the app and sign in to Quickintosh again.',
                                    'Abre la aplicación y vuelve a entrar en Quickintosh.'))


def registered(config=Path('/etc/nixos/configuration.nix'), current=Path('/run/current-system'),
               profile=Path('/nix/var/nix/profiles/system')):
    # Reinstalling an existing user bundle must not activate unrelated flake changes.
    try:
        text = registration.configuration(config).read_text()
        if registration.insert_module(text, (HERE/'session.nix').read_text()) != text:
            return False
        if current.resolve(strict=True) != profile.resolve(strict=True):
            return False
        registration.require_connect(current/'sw/bin')
        launcher = current/'sw/bin/start-quickintosh'
        return (os.access(launcher, os.X_OK) and
                '$HOME/.local/bin/start-quickintosh' in launcher.read_text() and
                (current/'etc/pam.d/quickintosh-lock').is_file())
    except (OSError, ValueError, RuntimeError):
        return False


def main(target, source, gpu=None):
    if os.geteuid() == 0 or target not in ('arch','nixos'):
        raise ValueError('Run the installer as your normal desktop user.')
    bundle = Path(source).resolve(strict=True)
    # The cross-distro installer runs this file from its setup package and registers the session itself.
    external = os.environ.get('QUICKINTOSH_REGISTER') == 'external'
    if (bundle/'arch' != HERE and not (external and str(HERE).startswith('/nix/store/'))) or not str(bundle).startswith('/nix/store/'):
        raise ValueError('Unexpected bundle location')
    if (target == 'arch') != bool(gpu):
        raise ValueError('Graphics wrapper mismatch')
    graphics = Path(gpu).resolve(strict=True) if gpu else None
    with activity(message('Validando ambiente', 'Checking desktop', 'Verificando entorno')):
        validate(bundle, graphics)
    if os.environ.get('QUICKINTOSH_ARDIA_PACKAGE'):
        if not (bundle/'geometry/lib/quickintosh-maximize-contour.so').is_file():
            raise ValueError(message('Plugin de cantos do Ardia ausente', 'Ardia corner plugin is missing', 'Falta el complemento de esquinas de Ardia'))
        ardia=Path(os.environ['QUICKINTOSH_ARDIA_PACKAGE']).resolve(strict=True)
        if (ardia.parent != Path('/nix/store') or
                not all(os.access(ardia/'bin'/name,os.X_OK) for name in ('ardia','ardia-browser')) or
                not (ardia/'share/applications/quickintosh-ardia.desktop').is_file() or
                not (ardia/'appdir/ardia.png').is_file()):
            raise ValueError('Ardia package is incomplete')
    if os.environ.get('QUICKINTOSH_DISCORD_PACKAGE'):
        discord=Path(os.environ['QUICKINTOSH_DISCORD_PACKAGE']).resolve(strict=True)
        if not str(discord).startswith('/nix/store/') or not os.access(discord/'bin/Discord',os.X_OK):
            raise ValueError('Discord package is incomplete')
    activation = Activation(Path.home(), target)
    reuse = target == 'nixos' and activation.data.get('platform') == 'nixos' and registered()
    if reuse:
        note(message('Sessão já registrada. Atualizando apenas o perfil do usuário.',
                     'Session already registered. Updating the user profile only.',
                     'Sesión registrada. Actualizando solo el perfil de usuario.'))
    elif target == 'nixos':
        note(message('Uma cópia de /etc/nixos/configuration.nix será salva.',
                     'A backup of /etc/nixos/configuration.nix will be saved.',
                     'Se guardará una copia de /etc/nixos/configuration.nix.'))
        prompt = message('Adicionar Quickintosh ao próximo boot? [s/N]',
                         'Add Quickintosh to the next boot? [y/N]',
                         '¿Añadir Quickintosh al próximo arranque? [s/N]')
        print('       '+prompt, end=' ', file=sys.stderr, flush=True)
        if sys.stdin.readline().strip().lower() not in ('s','sim','sí','si','y','yes'):
            note(message('Instalação cancelada.', 'Installation cancelled.', 'Instalación cancelada.'))
            raise SystemExit(20)
        note(message('Preparando a próxima inicialização…',
                     'Preparing the next boot…', 'Preparando el próximo arranque…'))
    else:
        note(message('Registrando a sessão…', 'Registering the session…', 'Registrando la sesión…'))
    def register():
        for file in (activation.home/'.local/bin/start-quickintosh', activation.root/'bin/rice-shell'):
            if not os.access(file, os.X_OK):
                raise ValueError('Missing launcher '+str(file))
        if external:
            return
        if reuse:
            if not registered():
                raise RuntimeError('NixOS registration changed. Run the installer again.')
            return
        if target == 'nixos':
            try:
                config = registration.configuration(Path('/etc/nixos/configuration.nix'))
            except PermissionError:
                # A root-private directory is validated again by the root helper.
                config = None
            if config is not None and config.stat().st_uid == os.geteuid():
                note(str(config))
                registration.nixos(config, activation.state/'nixos-backups')
                return
        subprocess.run(['sudo','--',bundle/'runtime/bin/python3','-I','-B',HERE/'register.py',target],check=True)
    # A login may have started while Nix was building. Hold the shared lock only
    # during activation, so the session cannot start with partially written files.
    runtime = os.environ.get('XDG_RUNTIME_DIR')
    if runtime:
        with (Path(runtime)/'quickintosh-session.lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RuntimeError('Leave Quickintosh before changing the installed generation.')
            activation.activate(bundle, graphics, finalize=register, source=Path(source))
    else:
        activation.activate(bundle, graphics, finalize=register, source=Path(source))
    companions(bundle)


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--check-registered']:
            raise SystemExit(0 if registered() else 1)
        main(*sys.argv[1:])
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
        print(e,flush=True)
        if isinstance(e,subprocess.CalledProcessError):
            note(message('Falha na etapa', 'Failed step', 'Error en el paso')+
                 ' · '+Path(e.cmd[0]).name+' ('+str(e.returncode)+')')
        else:
            note(str(e))
        raise SystemExit(1)
