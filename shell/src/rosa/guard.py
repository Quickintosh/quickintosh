"""Event-driven repair: sleep in inotify, debounce updates, never restart clients."""
from pathlib import Path
import ctypes,os,re,select,signal,struct,subprocess,sys,time
BASE=Path(__file__).parent
MASK=0x8|0x80|0x100|0x200|0x400|0x800 # close-write/move/create/delete; never access

CLIENTS=('discord','discordcanary','discordptb','vesktop','equibop','Vencord','Equicord')

def targets():
    roots=set()
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            exe=(proc/'exe').resolve(strict=True)
            if '/clients/' in str(exe) and 'Discord' in exe.name:roots.add(exe.parent.parent)
        except (OSError,RuntimeError):pass
    # Persisted managed roots also catch updates while Discord is closed.
    roots.update(p for p in (Path.home()/'.local/share').glob('*/clients') if p.is_dir())
    dirs=set(roots)
    if (Path.home()/'.config').is_dir():dirs.add(Path.home()/'.config')
    for root in roots:
        for version in root.iterdir():
            if version.is_dir():
                dirs.add(version)
                if (version/'resources').is_dir():dirs.add(version/'resources')
    for p in (Path.home()/'.config').glob('*/sessionData'):
        if (p/'equicord.asar').exists():dirs.add(p)
    if Path('/etc/equicord/desktop').is_dir():dirs.add(Path('/etc/equicord/desktop'))
    for base in CLIENTS:
        root=Path.home()/'.config'/base
        if root.is_dir():dirs.add(root)
        # Watch official-updater versions before their core index is written,
        # so a module replacement is repaired even while Discord is closed.
        for version in (root.iterdir() if root.is_dir() else []):
            if not (version.name.startswith('app-') or re.fullmatch(r'\d+(?:\.\d+)+',version.name)):continue
            if version.is_dir():dirs.add(version)
            modules=version/'modules'
            if modules.is_dir():
                dirs.add(modules)
                for core in modules.glob('discord_desktop_core*'):
                    if core.is_symlink():continue
                    if core.is_dir():dirs.add(core)
                    if (core/'discord_desktop_core').is_dir():dirs.add(core/'discord_desktop_core')
        for relative in ('dist','desktop','Equicord','Equicord/desktop','Vencord','Vencord/dist'):
            if (root/relative).is_dir():dirs.add(root/relative)
        try:
            import json
            state=json.loads((root/'state.json').read_text())
            for key in ('equicordDir','vencordDir'):
                custom=Path(state.get(key,''))
                if custom.is_absolute() and custom.is_relative_to(Path.home()):
                    for relative in ('','desktop','equibop','vesktop'):
                        if (custom/relative).is_dir():dirs.add(custom/relative)
        except (OSError,ValueError,TypeError):pass
    return dirs

def signature(dirs):
    rows=[]
    for directory in dirs:
        for name in ('app.asar','equicord.asar','renderer.js','patcher.js','main.js','index.js','package.json','state.json'):
            p=directory/name
            try:
                st=p.stat();rows.append((str(p),st.st_ino,st.st_size,st.st_mtime_ns))
            except OSError:pass
    return sorted(rows)

def parent_lifetime(libc):
    """End with the shell that started this, also when it crashes. The next one starts its own."""
    parent=os.getppid()
    libc.prctl(1,signal.SIGTERM,0,0,0)
    if os.getppid()!=parent or parent==1:os.kill(os.getpid(),signal.SIGTERM)

def main():
    libc=ctypes.CDLL(None,use_errno=True)
    if os.environ.get('QI_DISCORD_WATCH_OWNER')!='1':parent_lifetime(libc)
    fd=libc.inotify_init1(os.O_NONBLOCK|os.O_CLOEXEC)
    if fd<0:raise OSError(ctypes.get_errno(),'inotify_init1')
    # The dedicated watcher supersedes the legacy shell-owned guard.
    service='quickintosh-discord-watch.service'
    if os.environ.get('QI_DISCORD_WATCH_OWNER')!='1' and any(p.exists() for p in (
            Path.home()/'.config/systemd/user'/service,Path('/etc/systemd/user')/service)):
        try:
            subprocess.run(['systemctl','--user','start','--no-block',service],check=True,
                           stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=10)
            os.close(fd);return
        except (OSError,subprocess.SubprocessError):
            # A session without a working user manager still gets shell-owned
            # repair; merely finding a unit file must never disable recovery.
            pass
    config=Path.home()/'.config'
    client_names={os.fsencode(name) for name in CLIENTS}
    watches={};last=None;deadline=time.monotonic()+2;retries=0
    try:
        while True:
            dirs=targets() if not watches else set(watches.values())
            for p in dirs-set(watches.values()):
                wd=libc.inotify_add_watch(fd,os.fsencode(p),MASK)
                if wd>=0:watches[wd]=p
            timeout=max(0,deadline-time.monotonic()) if deadline is not None else None
            ready,_,_=select.select([fd],[],[],timeout)
            if ready:
                data=os.read(fd,1024*1024);offset=0
                topology_changed=False
                while offset<len(data):
                    wd,mask,cookie,length=struct.unpack_from('iIII',data,offset);offset+=16
                    name=data[offset:offset+length].split(b'\0',1)[0];offset+=length
                    # Other apps regularly create caches and atomically save preferences
                    # under ~/.config. They must not trigger /proc scans or delay repairs.
                    if watches.get(wd)==config and name and name not in client_names:continue
                    if mask&0x8000:watches.pop(wd,None)
                    if mask&(0x40000000|0x400|0x800|0x8000|0x4000) or name==b'state.json':topology_changed=True
                    if mask&(0x40000000|0x4000) or name in (b'app.asar',b'equicord.asar',b'renderer.js',b'patcher.js',b'main.js',b'index.js',b'package.json',b'state.json'):
                        deadline=time.monotonic()+3;retries=0
                # New version directories need watches before update completes.
                if topology_changed:
                    for p in targets()-set(watches.values()):
                        wd=libc.inotify_add_watch(fd,os.fsencode(p),MASK)
                        if wd>=0:watches[wd]=p
            if deadline is None or time.monotonic()<deadline:continue
            current=signature(set(watches.values()))
            deadline=None
            if current==last:continue
            try:
                result=subprocess.run([sys.executable,str(BASE/'install-clients.py')],capture_output=True,text=True,timeout=60)
                if result.returncode:raise RuntimeError(result.stderr[-600:])
                # Events can arrive while the installer is still exiting. Only
                # acknowledge files observed before it ran. Our own atomic
                # writes then cause one idempotent verification pass.
                last=current;retries=0
            except (OSError,subprocess.TimeoutExpired,RuntimeError) as error:
                print('Discord companion repair: '+str(error),file=sys.stderr,flush=True)
                retries+=1
                if retries<=3:deadline=time.monotonic()+min(60,10*retries)
    finally:os.close(fd)

if __name__=='__main__':main()
