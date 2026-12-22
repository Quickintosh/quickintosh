#!/usr/bin/env python3
"""Arch activation: an isolated, backed-up user installation of the pinned Nix bundle."""
import contextlib, fcntl, argparse, datetime, hashlib, json, os, platform, re, shlex, shutil, subprocess, sys, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
NIX = ['nix', '--extra-experimental-features', 'nix-command flakes']

GRAPHICAL_TARGET = ('[Unit]\nDescription=Quickintosh graphical session\n'
                    'BindsTo=graphical-session.target\nAfter=graphical-session.target\nWants=quickintosh-update.timer\n')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None

def read_os(path=Path('/etc/os-release')):
    return dict(line.split('=', 1) for line in path.read_text().splitlines() if '=' in line and not line.startswith('#'))

def doctor(home, require_arch=True):
    osinfo = read_os()
    arch = 'arch' in (osinfo.get('ID', '')+' '+osinfo.get('ID_LIKE', '')).replace('"', '').split()
    checks = {'arch_linux': arch, 'x86_64': platform.machine() == 'x86_64',
              'nix': bool(shutil.which('nix')), 'python3': bool(shutil.which('python3')),
              'dbus_session': bool(os.environ.get('DBUS_SESSION_BUS_ADDRESS')),
              'pam_lock': Path('/etc/pam.d/quickintosh-lock').is_file(),
              'system_portal': bool(shutil.which('xdg-desktop-portal') or Path('/usr/lib/xdg-desktop-portal').exists()),
              'pipewire_session': bool(os.environ.get('XDG_RUNTIME_DIR') and Path(os.environ['XDG_RUNTIME_DIR'],'pipewire-0').exists())}
    checks['services']={name:subprocess.run(['systemctl','is-active','--quiet',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0 for name in ['NetworkManager','bluetooth','upower']} if shutil.which('systemctl') else {}
    fatal = ['x86_64','nix','python3'] + (['arch_linux'] if require_arch else [])
    print(json.dumps({'checks': checks, 'home': str(home), 'fatal_missing': [k for k in fatal if not checks[k]],
                      'note': 'D-Bus, PipeWire, PAM and GPU need checking in the real login session.'}, indent=2))
    return not any(not checks[k] for k in fatal)

class Activation:
    def __init__(self, home, platform_id=None):
        self.platform_id = platform_id
        self.home = home.resolve()
        self.root = self.home/'.local/share/quickintosh'
        self.state = self.home/'.local/state/quickintosh-arch'
        self.record = self.state/'installation.json'
        self.data = json.loads(self.record.read_text()) if self.record.exists() else {'files': {}}
        if platform_id and self.data.get('files') and self.data.get('platform') != platform_id:
            raise ValueError('An older installation is present. Keep it intact or uninstall it before migrating.')
        self.stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        self.backup = self.state/'backups'/self.stamp

    def save(self):
        self.state.mkdir(parents=True, exist_ok=True)
        temporary = self.record.with_suffix('.tmp')
        temporary.write_text(json.dumps(self.data,separators=(",",":"))+'\n'); temporary.chmod(0o600); temporary.replace(self.record)

    def put(self, path, content, executable=False):
        """Remember the original once; updates never overwrite that first backup."""
        if not path.is_relative_to(self.home): raise ValueError('User activation cannot write outside home')
        key = str(path)
        mode = 0o755 if executable else 0o644
        payload = content.encode('utf-8')
        checksum = hashlib.sha256(payload).hexdigest()
        if key not in self.data['files']:
            original = None
            if path.is_symlink(): original = {'link': os.readlink(path)}
            elif path.exists():
                if not path.is_file(): raise ValueError('Refusing non-file target: '+key)
                self.backup.mkdir(parents=True,exist_ok=True)
                dest = self.backup/str(len(self.data['files']))
                shutil.copy2(path,dest); original = {'backup':str(dest)}
            self.data['files'][key] = {'original':original}
        elif path.exists() or path.is_symlink():
            if path.is_symlink() or digest(path) != self.data['files'][key].get('sha256'):
                raise ValueError('Managed file was edited; preserve/reconcile it before updating: '+key)
            if checksum == self.data['files'][key]['sha256'] and (path.stat().st_mode & 0o7777) == mode:
                return
        if getattr(self,'undo',None) is not None and key not in self.undo:
            self.undo[key] = {'link':os.readlink(path)} if path.is_symlink() else {'data':path.read_bytes(),'mode':path.stat().st_mode & 0o777} if path.exists() else None
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.quickintosh-', delete=False) as stream:
            tmp = Path(stream.name)
            try:
                stream.write(payload)
                stream.flush()
                os.fchmod(stream.fileno(), mode)
                tmp.replace(path)
            finally:
                tmp.unlink(missing_ok=True)
        self.data['files'][key]['sha256'] = checksum
        self.save()

    def install_portal_service(self, python):
        # The host xdg-desktop-portal-hyprland unit already declares BusName.
        # Wait for readiness without claiming that name twice in systemd.
        gdbus = Path(python).with_name('gdbus')
        self.put(self.home/'.config/systemd/user/quickintosh-portal-hyprland.service',
                 '[Unit]\nDescription=Quickintosh matched portal backend\n'
                 'PartOf=quickintosh-graphical-session.target\nAfter=quickintosh-graphical-session.target\n'
                 'ConditionEnvironment=WAYLAND_DISPLAY\n'
                 '[Service]\nType=exec\nRestart=on-failure\nRestartSec=1s\n'
                 f'ExecStart="{python}" "{self.root}/launcher.py" xdg-desktop-portal-hyprland\n'
                 f'ExecStartPost="{gdbus}" wait --session --timeout=10 org.freedesktop.impl.portal.desktop.hyprland\n')

    def prune(self, current, failed=False):
        """Only release installer-owned links. A build link may be the sole Nix GC root."""
        stamp = r'[0-9]{8}-[0-9]{6}-[0-9]{6}'
        for group in ('generations', 'builds'):
            parent = self.root/group
            if parent.is_symlink() or not parent.is_dir():
                continue
            for folder in parent.iterdir():
                if folder.is_symlink() or not folder.is_dir():
                    continue
                if group == 'generations':
                    if not re.fullmatch(stamp, folder.name):
                        continue
                    # Rollback removes only this attempt. Success retires its predecessors.
                    if (folder.name == self.stamp) != failed:
                        continue
                else:
                    if failed or folder == current:
                        continue
                    if not re.fullmatch(stamp + r'|quickintosh\.[a-zA-Z0-9]{8}|updates-[a-f0-9]{8}\.[a-zA-Z0-9]{6}', folder.name):
                        continue
                for name in ('bundle','graphics','ardia','discord','optimized-bundle'):
                    link = folder/name
                    if not link.is_symlink() or str(link) in self.data.values():
                        continue
                    if link.readlink().parent == Path('/nix/store') or group == 'generations':
                        link.unlink()
                if group == 'builds' and folder.name.startswith('quickintosh.'):
                    (folder/'install.log').unlink(missing_ok=True)
                with contextlib.suppress(OSError):
                    folder.rmdir()

    def activate(self, bundle, graphics=None, finalize=None, *, source=None):
        previous=json.loads(json.dumps(self.data)); self.undo={}
        try:
            source = source or bundle
            self.data['build'] = str(source)
            self._activate(bundle,graphics)
            if finalize:finalize()
        except (Exception, KeyboardInterrupt):
            for name,value in reversed(list(self.undo.items())):
                path=Path(name);path.unlink(missing_ok=True)
                if value:
                    if 'link' in value:path.symlink_to(value['link'])
                    else:path.write_bytes(value['data']);path.chmod(value['mode'])
            self.data=previous;self.save()
            with contextlib.suppress(OSError):
                self.prune(None, failed=True)
                if self.backup.is_dir() and not self.backup.is_symlink():
                    for item in self.backup.iterdir():
                        if item.name.isdecimal():
                            item.unlink()
                    self.backup.rmdir()
            raise
        finally:self.undo=None
        if source.parent.parent == self.root/'builds' and source.is_symlink():
            try:
                self.prune(source.parent)
            except OSError as error:
                print('Cleanup deferred:', error, file=sys.stderr)

    def _activate(self, bundle, graphics=None):
        if any(c.isspace() or c in '\'"`$;\\' for c in str(self.home)):raise ValueError('Home path contains unsupported shell characters')
        bundle=bundle.resolve(strict=True)
        for required in ['runtime/bin/quickintosh','runtime/bin/Hyprland','hypr/hyprland.lua','scripts','config/shells.json']:
            if not (bundle/required).exists(): raise ValueError('Incomplete bundle: '+required)
        # Freeze a generation: updates don't mutate the previous generation.
        generation=self.root/'generations'/self.stamp
        generation.mkdir(parents=True)
        (generation/'bundle').symlink_to(bundle)
        if graphics: (generation/'graphics').symlink_to(graphics.resolve(strict=True))
        # Append the native bridge to the current LADSPA search path. The
        # service reads this on its next launch. Never restart a live server.
        bridge=bundle/'shell/settingsapp/windows/ladspa'
        if (bridge/'quickintosh-vst.so').is_file():
            paths=os.environ.get('LADSPA_PATH') or (
                '/usr/local/lib/ladspa:/usr/lib/ladspa:/usr/lib64/ladspa:'
                '/run/current-system/sw/lib/ladspa:%h/.nix-profile/lib/ladspa:%h/.ladspa')
            if not any(c in paths for c in ('\n','\r','"',chr(92))):
                paths=paths.replace('%h/',str(self.home)+'/').replace('%','%%')
                self.put(self.home/'.config/systemd/user/pipewire.service.d/60-quickintosh-audio.conf',
                         '[Service]\nEnvironment="LADSPA_PATH='+str(bridge.resolve())+':'+paths+'"\n')
        localbin=self.home/'.local/bin'
        privatebin=self.root/'bin'
        configdir=self.home/'.config/quickintosh/hypr'
        scriptdir=self.root/'scripts'
        for file in (bundle/'scripts').iterdir():
            if file.is_file():
                text=file.read_text().replace('/home/demo',str(self.home)).replace('/home/pg',str(self.home))
                text=text.replace(str(self.home)+'/scripts/',str(scriptdir)+'/').replace(str(self.home)+'/.config/hypr/',str(configdir)+'/')
                text=text.replace('/run/current-system/sw/bin/',str(bundle/'runtime/bin')+'/')
                self.put(scriptdir/file.name,text,True)
        for file in (bundle/'hypr').rglob('*.lua'):
            text=file.read_text().replace('/home/demo',str(self.home)).replace('/home/pg',str(self.home))
            text=text.replace(str(self.home)+'/scripts/',str(scriptdir)+'/')
            text=text.replace(str(self.home)+'/.config/hypr/',str(configdir)+'/')
            text=text.replace('/.local/state/nixos-rice/active-shell','/.local/state/quickintosh-arch/rice/active-shell')
            text=re.sub(r'os\.getenv\("HOME"\)\s*\.\.\s*"(/\.config/hypr/[^" ]*)"',lambda m:json.dumps(str(configdir)+'/'+m[1].split('/.config/hypr/',1)[1]),text)
            text=text.replace('/run/current-system/sw/bin/',str(privatebin)+'/')
            text=text.replace('    hl.exec_cmd("systemctl --user start nixos-fake-graphical-session.target")','    hl.exec_cmd('+json.dumps(str(privatebin/'quickintosh-session-ready'))+')')
            if self.platform_id:
                text=text.replace('os.getenv("HOME") .. "/.local/bin/rice-shell"', 'rice')
                text=text.replace('touch /tmp/borders-off-global','touch '+str(self.state/'borders-off-global'))
            if file.name=='hyprland.lua':
                text='hl.env("LD_LIBRARY_PATH", os.getenv("QUICKINTOSH_ORIGINAL_LD_LIBRARY_PATH") or "")\n'+text
            self.put(configdir/file.relative_to(bundle/'hypr'),text)
        # Session state lives separately from any existing rice-shell installation.
        self.put(self.root/'shells.json',(bundle/'config/shells.json').read_text().replace('"default":"noctalia"','"default":"quickintosh"'))
        self.put(self.root/'rices.json',(bundle/'config/rices.json').read_text())
        self.put(self.root/'launcher.py',(REPO/'arch/launcher.py').read_text(),True)
        updater = REPO/'arch/update.py'
        if updater.is_file():
            self.put(self.root/'update.py',updater.read_text(),True)
        commands=['quickintosh','quickintosh-finder','quickintosh-quicklook',
                  'rice-shell','rice-file-manager','quickintosh-desktop-profile','quickintosh-session','quickintosh-doctor','quickintosh-auth-check',
                  'quickintosh-session-ready','quickintosh-cloud','quickintosh-discord-install','kitty','playerctl','hyprctl','noctalia-legacy','noctalia','caelestia','eqsh']
        python = str(bundle/'runtime/bin/python3') if self.platform_id else '/usr/bin/python3'
        script='#!/bin/sh\nexec '+shlex.quote(python)+' '+shlex.quote(str(self.root/'launcher.py'))+' '
        for command in commands:
            wrapper=script+shlex.quote(command)+' "$@"\n'
            # Hyprland probes run several times per second. The private CLI
            # only needs the inherited compositor socket, not a GUI launcher.
            if command=='hyprctl' and self.platform_id:
                wrapper='#!/bin/sh\nexec '+shlex.quote(str(bundle/'runtime/bin/hyprctl'))+' "$@"\n'
            close=bundle/'runtime/bin/quickintosh-close'
            if command=='rice-shell' and self.platform_id and close.is_file():
                wrapper=wrapper.replace('#!/bin/sh\n', '#!/bin/sh\n'
                    'if [ "$#" = 1 ] && [ "$1" = toggle ]; then\n'
                    '  '+shlex.quote(str(close))+' && exit 0\n'
                    '  result=$?; [ "$result" = 1 ] || exit "$result"\n'
                    'fi\n')
            self.put(privatebin/command,wrapper,True)
        if self.platform_id:
            # The isolated launcher holds this flock before starting Hyprland.
            # Skip legacy autostart for this session only, including restarts.
            hostbin = '/run/current-system/sw/bin' if self.platform_id == 'nixos' else '/usr/bin'
            self.put(self.home/'.config/systemd/user/quickintosh-session.service.d/90-quickintosh-isolated.conf',
                     f'[Service]\nExecCondition={hostbin}/flock -n %t/quickintosh-session.lock {hostbin}/true\n')
            self.put(localbin/'start-quickintosh',script+'quickintosh-session "$@"\n',True)
        for command in commands:
            if self.platform_id: continue
            if command in ['kitty','playerctl','hyprctl','noctalia-legacy','noctalia','caelestia','eqsh']: continue
            self.put(localbin/command,script+shlex.quote(command)+' "$@"\n',True)
        repair=bundle/'discord-repair'
        if repair.is_dir():
            destination=self.root/'discord-repair'
            for name in ('guard.py','install-clients.py','main-hook.cjs','electron-menu.cjs','discord-bridge.js'):
                self.put(destination/name,(repair/name).read_text())
            interpreter=shlex.quote(str(bundle/'runtime/bin/python3'))
            for command,entry,owner in [('quickintosh-discord-watch','guard.py','export QI_DISCORD_WATCH_OWNER=1\n'),
                                         ('quickintosh-discord-repair','install-clients.py','')]:
                self.put(localbin/command,'#!/bin/sh\nexport PATH='+shlex.quote(str(bundle/'runtime/bin'))+':"$PATH"\n'+owner+
                         'exec '+interpreter+' '+shlex.quote(str(destination/entry))+' "$@"\n',True)
            # The shell starts its own repair guard for single-command installs.
            # Keep the legacy global units limited to legacy installs.
            for unit in (() if self.platform_id else (repair/'systemd').glob('*.service')):
                self.put(self.home/'.config/systemd/user'/unit.name,unit.read_text())
            for target in (() if self.platform_id else ('default.target','graphical-session.target')):
                self.put(self.home/'.config/systemd/user'/(target+'.d')/'quickintosh-discord.conf',
                         '[Unit]\nWants=quickintosh-discord-watch.service\n')
        if not self.platform_id:
            self._legacy_desktop_files(bundle,localbin)
        # Per-session portal selection is read only under XDG_CURRENT_DESKTOP=Quickintosh.
        finder_service=bundle/'runtime/share/dbus-1/services/org.quickintosh.FinderPortal.service'
        if finder_service.exists():
            self.put(self.home/'.local/share/dbus-1/services/org.quickintosh.FinderPortal.service',finder_service.read_text())
        finder_portal=bundle/'runtime/share/xdg-desktop-portal/portals/quickintosh-finder.portal'
        if finder_portal.is_file():
            self.put(self.home/'.local/share/xdg-desktop-portal/portals/quickintosh-finder.portal',finder_portal.read_text())
        backend='hyprland'
        if self.platform_id:
            descriptor=bundle/'runtime/share/xdg-desktop-portal/portals/hyprland.portal'
            if descriptor.is_file():
                backend='quickintosh-hyprland'
                self.put(self.home/'.local/share/xdg-desktop-portal/portals/quickintosh-hyprland.portal',
                         descriptor.read_text().replace('UseIn=Hyprland;', 'UseIn=Quickintosh;'))
        self.put(self.home/'.config/systemd/user/quickintosh-graphical-session.target',GRAPHICAL_TARGET)
        updater = shlex.quote(str(privatebin/'quickintosh'))
        self.put(self.home/'.config/systemd/user/quickintosh-update.service',
                 '[Unit]\nDescription=Prepare Quickintosh updates\n'
                 '[Service]\nType=oneshot\nNice=10\nCPUWeight=20\nIOWeight=20\nCPUQuota=200%\nIOSchedulingClass=idle\n'
                 'ExecStart='+updater+' update auto\n')
        self.put(self.home/'.config/systemd/user/quickintosh-update.timer',
                 '[Unit]\nDescription=Check Quickintosh updates\nPartOf=quickintosh-graphical-session.target\n'
                 '[Timer]\nOnStartupSec=5min\nOnUnitActiveSec=6h\nRandomizedDelaySec=2min\n'
                 '[Install]\nWantedBy=quickintosh-graphical-session.target\n')
        self.install_portal_service(python)
        active=self.state/'rice/active-shell'
        if not active.exists():self.put(active,'quickintosh\n')
        self.put(self.home/'.config/xdg-desktop-portal/quickintosh-portals.conf',f'[preferred]\ndefault={backend};gtk;\norg.freedesktop.impl.portal.FileChooser=quickintosh-finder;gtk;\n')
        self.put(self.home/'.local/share/wayland-sessions/quickintosh.desktop',
                 '[Desktop Entry]\nName=Quickintosh\nComment=Isolated Quickintosh desktop\nType=Application\nDesktopNames=Quickintosh;Hyprland\nExec='+shlex.quote(str(localbin/('start-quickintosh' if self.platform_id else 'quickintosh-session')))+'\n')
        self.data.update(bundle=str(generation/'bundle'),graphics=str(generation/'graphics') if graphics else '',
                         home=str(self.home),repo=str(REPO),config=str(configdir/'hyprland.lua'),version=1)
        if self.platform_id:
            self.data['platform']=self.platform_id
            self.data['ardia']=os.environ.get('QUICKINTOSH_ARDIA_PACKAGE','')
            self.data['discord']=os.environ.get('QUICKINTOSH_DISCORD_PACKAGE','')
        self.save()
        if not self.platform_id:
            print('Installed. Start ~/.local/bin/quickintosh-session from a TTY.')

    def _legacy_desktop_files(self,bundle,localbin):
        for file in (bundle/'runtime/share/applications').glob('quickintosh-*.desktop'):
            text=file.read_text()
            for original,command in [('quickintosh-finder','quickintosh-finder'),('quickintosh-quicklook','quickintosh-quicklook')]:
                if original in text:
                    text='\n'.join('Exec='+shlex.quote(str(localbin/command))+' %U' if line.startswith('Exec=') else line for line in text.splitlines())+'\n'
            self.put(self.home/'.local/share/applications'/file.name,text)
        emoji_fonts=bundle/'runtime/share/fonts/truetype/apple-color-emoji'
        if emoji_fonts.is_dir():
            self.put(self.home/'.config/fontconfig/conf.d/56-quickintosh-emoji.conf',
                     '<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd"><fontconfig><dir>'+str(emoji_fonts)+'</dir><alias binding="strong"><family>emoji</family><prefer><family>Apple Color Emoji</family></prefer></alias><match target="pattern"><test name="family" compare="eq"><string>Noto Color Emoji</string></test><edit name="family" mode="prepend" binding="strong"><string>Apple Color Emoji</string></edit></match></fontconfig>')
        self.put(self.home/'.local/share/dbus-1/services/org.gnome.Nautilus.service',
                 '[D-BUS Service]\nName=org.gnome.Nautilus\nExec='+str(localbin/'quickintosh-finder')+' --gapplication-service\n')
    def uninstall(self):
        preserved=[]
        for name,entry in reversed(list(self.data['files'].items())):
            path=Path(name)
            if not path.is_relative_to(self.home):raise ValueError('Invalid saved target')
            if path.exists() and digest(path)!=entry.get('sha256'):
                preserved.append(name);continue
            original=entry['original']
            path.unlink(missing_ok=True)
            if original:
                if 'link' in original:path.symlink_to(original['link'])
                else:shutil.copy2(original['backup'],path)
        self.data['files']={k:v for k,v in self.data['files'].items() if k in preserved};self.save()
        print(json.dumps({'restored':not preserved,'edited_files_preserved':preserved,
                          'note':'User preferences, backups, Nix generations and system packages are retained.'},indent=2))

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['doctor','install','uninstall','register-session'])
    parser.add_argument('--graphics',choices=['mesa','nvidia','none'],default='mesa')
    parser.add_argument('--bundle',type=Path,help='Use an already built #arch bundle')
    args=parser.parse_args(argv)
    if os.geteuid()==0:parser.error('Run as the regular desktop user, not root. Only system-setup.sh uses sudo.')
    home=Path.home();activation=Activation(home)
    if args.command=='doctor':return 0 if doctor(home) else 1
    if args.command=='uninstall':
        if os.environ.get('XDG_CURRENT_DESKTOP','').startswith('Quickintosh'):parser.error('Leave the Quickintosh session before uninstalling')
        activation.uninstall();return 0
    if args.command=='register-session':
        source=home/'.local/share/wayland-sessions/quickintosh.desktop'
        if not source.is_file():parser.error('Install first')
        target='/usr/share/wayland-sessions/quickintosh-'+str(os.getuid())+'.desktop'
        subprocess.run(['sudo','install','-b','-Dm644',str(source),target],check=True)
        print('Login entry installed: '+target+'; remove with sudo rm '+target);return 0
    if not doctor(home):return 1
    if not Path('/etc/pam.d/quickintosh-lock').is_file():raise ValueError('Install host PAM prerequisites first: sudo bash arch/system-setup.sh')
    builds=activation.root/'builds'
    builds.mkdir(parents=True, exist_ok=True)
    with (builds/'install.lock').open('a') as guard:
        fcntl.flock(guard,fcntl.LOCK_EX | fcntl.LOCK_NB)
        generation=builds/activation.stamp
        generation.mkdir()
        try:
            return build_and_activate(activation, generation, args)
        except BaseException:
            if activation.record.exists() and str(generation) in activation.record.read_text():
                raise
            for link in (generation/'bundle', generation/'graphics'):
                if link.is_symlink():
                    link.unlink()
            with contextlib.suppress(OSError):
                generation.rmdir()
            raise

def build_and_activate(activation, generation, args):
    bundle=args.bundle
    if not bundle:
        bundle=generation/'bundle'
        subprocess.run(NIX+['build',str(REPO)+'#arch','--out-link',str(bundle)],check=True)
    graphics=None
    if args.graphics!='none':
        graphics=generation/'graphics'
        # The same wrapper serves Mesa and the host's NVIDIA driver.
        command=NIX+['build',str(REPO)+'#arch-mesa','--out-link',str(graphics)]
        subprocess.run(command,check=True)
    activation.activate(bundle,graphics)
    return 0
if __name__=='__main__':
    try:sys.exit(main())
    except (OSError,ValueError,subprocess.CalledProcessError) as e:print('Quickintosh install: '+str(e),file=sys.stderr);sys.exit(1)
