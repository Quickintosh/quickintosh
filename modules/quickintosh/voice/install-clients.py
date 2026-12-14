"""Install the metadata addon in existing mods, preserving their complete contents.
No client is restarted. Equibop uses its supported state.equicordDir setting.
"""
from pathlib import Path
import fcntl,json,os,sys,shutil,struct,time,subprocess,tempfile
BASE=Path(__file__).parent
ADDON='\n'+(BASE/'discord-bridge.js').read_text()
MARKER='__quickintoshVoiceBridge'
BACKUP=Path.home()/'.local/state/nixos-rice/voice-backup'/time.strftime('%Y%m%d-%H%M%S')

def install_companion(source, destination):
    data=source.read_bytes()
    if destination.is_file() and destination.read_bytes()==data:return False
    with tempfile.NamedTemporaryFile(dir=destination.parent,prefix=destination.name+'.',delete=False) as stream:
        temporary=Path(stream.name)
        stream.write(data)
    try:
        temporary.chmod(0o600)
        os.replace(temporary,destination)
    finally:temporary.unlink(missing_ok=True)
    return True


def backup(path):
    target=BACKUP/path.relative_to(Path.home()) if path.is_relative_to(Path.home()) else BACKUP/'system'/path.relative_to('/')
    target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)

def append(path):
    text=path.read_text()
    if MARKER in text:
        start=text.find('\n/* Quickintosh voice metadata only.')
        if start < 0: raise RuntimeError('Existing voice addon has an unfamiliar layout')
        updated=text[:start]+ADDON
        if updated==text: return False
    else: updated=text+ADDON
    backup(path);path.write_text(updated);return True

def unpack(archive,dest):
    with archive.open('rb') as f:
        head=f.read(16); _,size,_,length=struct.unpack('<4I',head)
        header=json.loads(f.read(length)); start=8+size
        def walk(files,parent):
            for name,entry in files.items():
                if name in ('.','..') or '/' in name or '\\' in name: raise ValueError('Unsafe archive entry')
                target=parent/name
                if 'files' in entry: target.mkdir(parents=True,exist_ok=True);walk(entry['files'],target)
                elif 'link' in entry: raise ValueError('Linked archive entries are unsupported')
                else:
                    target.parent.mkdir(parents=True,exist_ok=True)
                    if entry.get('unpacked'): shutil.copy2(Path(str(archive)+'.unpacked')/target.relative_to(dest),target)
                    else:
                        f.seek(start+int(entry['offset'])); target.write_bytes(f.read(entry['size']))
        walk(header['files'],dest)

def pack_archive(source, destination):
    """Use the pinned public CLI, not a private client's node_modules layout."""
    configured = os.environ.get('QUICKINTOSH_ASAR')
    executable = configured or shutil.which('asar')
    if not executable:
        try:
            installation = json.loads((Path.home()/'.local/state/quickintosh-arch/installation.json').read_text())
            candidate = Path(installation['bundle'])/'runtime/bin/asar'
            if candidate.is_file() and os.access(candidate, os.X_OK):
                executable = str(candidate)
        except (OSError, ValueError, KeyError, TypeError):
            pass
    if executable:
        subprocess.run([executable, 'pack', str(source), str(destination)], check=True)
        return
    # Backward compatibility for installations predating the bundled CLI.
    modules=Path.home()/'Shade/ShadeSelfbot/node_modules/.pnpm'
    legacy=next(modules.glob('@electron+asar*/node_modules/@electron/asar/lib/asar.js'),None)
    if legacy is None:
        raise RuntimeError('Electron ASAR packager is unavailable; update the Quickintosh bundle')
    js="import(process.argv[1]).then(asar=>asar.createPackage(process.argv[2],process.argv[3]))"
    subprocess.run(['node','--input-type=module','-e',js,str(legacy),str(source),str(destination)],check=True)

def official_clients(remove=False):
    """The official updater installs a separate desktop-core module per version.
    Keep its export intact and load only the metadata companion beside it.
    """
    import re
    home=Path.home().resolve()
    for client in ('discord','discordptb','discordcanary'):
        root=home/'.config'/client
        candidates=set(root.glob('*/modules/discord_desktop_core/index.js'))
        candidates.update(root.glob('*/modules/discord_desktop_core-*/discord_desktop_core/index.js'))
        for entry in sorted(candidates):
            if entry.is_symlink() or not entry.resolve().is_relative_to(home):
                raise RuntimeError('Redirected Discord desktop-core entry is unsupported')
            manifest=entry.with_name('package.json')
            if manifest.is_symlink() or not manifest.is_file():continue
            package=json.loads(manifest.read_text())
            if package.get('name')!='discord_desktop_core' or not entry.with_name('core.asar').exists():continue
            original=entry.read_text()
            marker='\n// quickintosh-voice-companion\n'
            base=original.split(marker)[0]
            if not re.fullmatch(r'''\s*(?:['"]use strict['"];?\s*)?module\.exports\s*=\s*require\(\s*(['"])\./core\.asar\1\s*\)\s*;?\s*''',base):
                raise RuntimeError('Unrecognized Discord desktop-core bootstrap; existing modifications retained')
            addon=home/'.local/share/quickintosh/discord-voice';addon.mkdir(parents=True,exist_ok=True)
            updated=base+marker+'require('+json.dumps(str(addon/'main-hook.cjs'))+');\n'
            if remove:
                if marker not in original:continue
                if original!=updated:raise RuntimeError('Changed client files retained')
                updated=base
            else:
                for name in ('main-hook.cjs','discord-bridge.js','electron-menu.cjs'):install_companion(BASE/name,addon/name)
            if original==updated:continue
            expected=entry.stat();backup(entry)
            with tempfile.NamedTemporaryFile(dir=entry.parent,prefix='.voice-core-',delete=False) as stream:
                temporary=Path(stream.name);stream.write(updated.encode())
            try:
                temporary.chmod(expected.st_mode & 0o777)
                current=entry.stat()
                if (current.st_ino,current.st_size,current.st_mtime_ns)!=(expected.st_ino,expected.st_size,expected.st_mtime_ns):
                    raise RuntimeError('Discord desktop-core is updating; repair deferred')
                temporary.replace(entry)
            finally:temporary.unlink(missing_ok=True)
            print('Companion removed' if remove else 'Official Discord desktop-core: companion installed (next client start)')

def managed_clients():
    # Discover only currently running managed Discord installs, without reading args/environment.
    resources=set()
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit(): continue
        try: exe=(proc/'exe').resolve(strict=True)
        except (OSError,RuntimeError): continue
        if '/clients/' not in str(exe) or 'Discord' not in exe.name: continue
        directory=exe.parent/'resources'
        if (directory/'bootstrap/manifest.json').exists(): resources.add(directory)
    for archive in (Path.home()/'.local/share').glob('*/clients/*/resources/app.asar'):
        if (archive.parent/'bootstrap/manifest.json').exists():resources.add(archive.parent)
    if not resources: return
    addon=Path.home()/'.local/share/quickintosh/discord-voice'
    addon.mkdir(parents=True,exist_ok=True)
    for name in ('main-hook.cjs','discord-bridge.js','electron-menu.cjs'): install_companion(BASE/name,addon/name)
    for directory in resources:
        archive=directory/'app.asar'
        with archive.open('rb') as stream:
            _,size,_,length=struct.unpack('<4I',stream.read(16));header=json.loads(stream.read(length))
            entry=header['files'].get('index.js',{})
            if 'offset' in entry:
                stream.seek(8+size+int(entry['offset']));code=stream.read(entry['size']).decode()
                if 'quickintosh-voice-companion' in code:continue
        expected=archive.stat()
        with tempfile.TemporaryDirectory(prefix='quickintosh-discord-') as temp:
            temp=Path(temp); unpack(archive,temp/'app')
            index=temp/'app/index.js';code=index.read_text()
            if 'quickintosh-voice-companion' in code: continue
            if not code.startswith('// Selfbot managed integration v1'):
                raise RuntimeError('Unrecognized managed client entry point; not modified')
            index.write_text(code+'\n// quickintosh-voice-companion\nrequire('+json.dumps(str(addon/'main-hook.cjs'))+');\n')
            output=temp/'app.asar'
            pack_archive(temp/'app',output)
            current=archive.stat()
            if (current.st_ino,current.st_size,current.st_mtime_ns)!=(expected.st_ino,expected.st_size,expected.st_mtime_ns):
                raise RuntimeError('Discord is still updating; repair deferred')
            backup(archive)
            replacement=archive.with_suffix('.voice.tmp');shutil.copy2(output,replacement);replacement.replace(archive)
        print('Shade managed client: companion installed, original bootstrap retained (restart required)')

def install_menu(directory):
    patcher=directory/'patcher.js'
    if not patcher.is_file():
        try:
            entry=json.loads((directory/'package.json').read_text()).get('main','')
            if entry in ('main.js','index.js'):patcher=directory/entry
        except (OSError,ValueError,TypeError):pass
    if not patcher.is_file() or not os.access(patcher,os.W_OK):return False
    companion=directory/'quickintosh-electron-menu.cjs';install_companion(BASE/'electron-menu.cjs',companion)
    marker='// quickintosh-native-menu'
    text=patcher.read_text()
    if marker not in text:
        backup(patcher);patcher.write_text(text+'\n'+marker+'\n;require("./quickintosh-electron-menu.cjs")(require("electron"));\n')
    return True

def main():
    global BACKUP
    if os.environ.get('QUICKINTOSH_PORTABLE') == '1':
        from portable_client import select_profile
        root = select_profile()
        BACKUP = root/'.local/state/voice-backup'/str(time.time_ns())
        remove = sys.argv[1:] == ['--remove']
        official_clients(remove)
        if remove:
            for name in ('main-hook.cjs','discord-bridge.js','electron-menu.cjs'):
                path = root/'.local/share/quickintosh/discord-voice'/name
                if path.is_file() and not path.is_symlink() and path.read_bytes()==(BASE/name).read_bytes():
                    path.unlink()
        return
    if '--remove' in sys.argv:
        raise RuntimeError('Removal requires the portable profile')
    official_clients()
    managed_clients()
    for base in ('discord','discordcanary','discordptb','vesktop','equibop','Vencord','Equicord'):
        directory=Path.home()/'.config'/base
        for relative in ('','dist','desktop','Equicord','Equicord/desktop','Vencord','Vencord/dist'):
            install_menu(directory/relative)
        state=directory/'state.json'
        try:
            settings=json.loads(state.read_text())
            for key in ('vencordDir','equicordDir'):
                if settings.get(key):
                    custom=Path(settings[key]).expanduser()
                    if custom.is_relative_to(Path.home()):
                        for relative in ('','desktop','equibop','vesktop'):install_menu(custom/relative)
        except (OSError,ValueError,TypeError):pass
    desktop=Path('/etc/equicord/desktop/renderer.js')
    if desktop.exists() and os.access(desktop,os.W_OK):
        install_menu(desktop.parent)
        append(desktop);print('Discord mod: addon installed (client reload required)')
    else: print('Discord mod: managed by Nix; addon applied at the next system activation')
    config=Path.home()/'.config/equibop'; state=config/'state.json'
    if not state.exists(): return
    data=json.loads(state.read_text()); current=Path(data.get('equicordDir',''))/'equibop'
    dest=Path.home()/'.local/share/quickintosh/discord-mod/equibop'
    if current.is_dir() and (current/'renderer.js').exists():
        # Keep the currently chosen build including all existing user plugins.
        dest=current
    elif not (dest/'renderer.js').exists():
        unpack(config/'sessionData/equicord.asar',dest)
    append(dest/'renderer.js')
    install_menu(dest)
    if data.get('equicordDir')!=str(dest.parent):
        backup(state);data['equicordDir']=str(dest.parent)
        temp=state.with_suffix('.voice.tmp');temp.write_text(json.dumps(data,indent=2));temp.replace(state)
    print('Equibop mod: addon installed (client restart required)')
if __name__=='__main__':
    state=Path.home()/('.local/state/quickintosh' if os.environ.get('QUICKINTOSH_PORTABLE')=='1' else '.local/state/nixos-rice')
    state.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (state/'voice-install.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        main()
