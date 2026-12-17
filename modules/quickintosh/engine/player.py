"""One supervised Wayland renderer per output, controlled over stdin."""
from catalog import metadata, local
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import selectors
import shutil
import signal
import subprocess
import struct
import sys
import tempfile
import time

CACHE = Path(os.getenv('XDG_CACHE_HOME', Path.home()/'.cache')) / 'quickintosh/engine'
BIN = (CACHE/'package/bin').resolve()


def clean(value):
    return str(value).replace('\r', ' ').replace('\n', ' ').replace('\0','')


def properties(options):
    return [clean(key)+'='+clean(json.dumps(value) if isinstance(value,bool) else value)
            for key,value in options.get('values', {}).items() if '=' not in key]


def sandbox(binary, project, work, network):
    runtime = Path(os.environ['XDG_RUNTIME_DIR'])
    socket = runtime / os.environ['WAYLAND_DISPLAY']
    args = [str(binary/'bwrap'), '--die-with-parent','--new-session','--unshare-all']
    if network:
        args.append('--share-net')
    args += ['--clearenv','--ro-bind','/nix/store','/nix/store','--proc','/proc','--dev','/dev',
             '--tmpfs','/dev/shm','--tmpfs','/tmp','--dir','/home/isolated','--dir','/run/user/wall',
             '--setenv','HOME','/home/isolated','--setenv','XDG_RUNTIME_DIR','/run/user/wall',
             '--setenv','WAYLAND_DISPLAY','wayland-0','--setenv','XDG_SESSION_TYPE','wayland',
             '--setenv','LANG','C.UTF-8','--setenv','PATH',str(binary),
             '--ro-bind',str(socket),'/run/user/wall/wayland-0',
             '--bind',str(work),str(work),'--chdir',str(work)]
    for path in ['/run/opengl-driver','/etc/fonts','/etc/localtime','/sys/devices','/sys/class/drm',
                 '/sys/bus/pci',project['path'],project['assets']]:
        if path and Path(path).exists():
            args += ['--ro-bind',path,path]
    if project.get('dependency'):
        args += ['--ro-bind',project['base'],str(Path(project['path']).parent/project['dependency'])]
    # Legacy built-ins store slider numbers and booleans as strings. Overlay only
    # project.json inside the mount namespace, leaving Steam's files untouched.
    original = Path(project['path'])/'project.json'
    if original.is_file():
        data = json.loads(original.read_text(encoding='utf-8-sig'))
        for spec in data.get('general',{}).get('properties',{}).values():
            if not isinstance(spec,dict) or not isinstance(spec.get('value'),str):
                continue
            if spec.get('type') == 'bool' and spec['value'].lower() in ('true','false'):
                spec['value'] = spec['value'].lower() == 'true'
            if spec.get('type') == 'slider':
                try:
                    spec['value'] = float(spec['value'])
                except ValueError:
                    pass
        overlay = work/'project.json'
        overlay.write_text(json.dumps(data))
        args += ['--ro-bind',str(overlay),str(original)]
    if network:
        for path in ['/etc/resolv.conf','/etc/ssl/certs']:
            args += ['--ro-bind-try',path,path]
    args += ['--dev-bind-try','/dev/dri','/dev/dri','--setenv','LWE_WEB_STATS','1']
    return args


def native_project(project):
    # Check the current content on disk even when restoring a saved profile.
    base = Path(project['path'])
    data = metadata(base)
    if data.get('dependency') and not data.get('file'):
        dep = str(data['dependency'])
        if not dep.isdecimal():
            return False
        data = metadata(base.parent / dep)
    kind = str(data.get('type') or '').lower()
    file = str(data.get('file') or '').lower()
    return kind in ('scene','video') or (not kind and file.endswith(('.json','.mp4','.webm')))


def shared_video(project, options):
    # Only use the shell decoder when it can reproduce the requested settings.
    if project.get('renderer') != 'video' or project.get('dependency'):
        return ''
    defaults = {'volume':0, 'zoom':1, 'render-scale':1, 'scaling':'fill',
                'alignment-position':50, 'automute':True, 'reactive':False, 'values':{}}
    if any(key not in defaults or defaults[key]!=value for key,value in options.items()):
        return ''
    folder = Path(project['path'])
    path = local(folder, metadata(folder).get('file'))
    if not path or Path(path).suffix.lower() not in ('.mp4','.m4v','.mkv','.mov','.webm'):
        return ''
    return path if Path(path).stat().st_size else ''


def command(binary, project, options, screen, work, mailbox=None):
    web = project['renderer']=='web'
    if not Path(project['path']).is_dir() or clean(project['path']) != project['path']:
        raise ValueError('Missing project file')
    if not web and not native_project(project):
        raise ValueError('Project changed. Refresh the library.')
    args = sandbox(binary, project, work, options.get('internet',False)) if web else []
    args += [str(binary/'linux-wallpaperengine'),'--layer','background','--screen-root',screen,
             '--bg',project['path'],'--no-fullscreen-pause','--transition','fade',
             '--control-file',str(work/'control'),'--pause-file',str(work/'pause'),
             '--screenshot',str(work/'frame.png'),'--screenshot-delay',str(int(options.get('fps',30))*(6 if web else 3) if project['renderer'] in ('web','video') else 8),
             '--automute' if options.get('automute',True) else '--noautomute']
    if mailbox:
        # Bound GPU readbacks, even when a project runs at high refresh rates.
        args[args.index('--screenshot-delay')+1] = str(max(1,(int(options.get('fps',30))+29)//30))
        args += ['--screenshot-repeat','--screenshot-mailbox',str(mailbox)]
        if (binary.parent/'share/quickintosh-frame-demand').exists():
            args += ['--screenshot-demand',str(work/'demand')]
    if web:
        args += ['--web-frames','shm']
    if project.get('assets'):
        args += ['--assets-dir',project['assets']]
    for key, default in [('fps',30),('render-scale',1),('zoom',1),('alignment-position',50),
                         ('scaling','fill'),('volume',0)]:
        args += ['--'+key,str(options.get(key,default))]
    for key in ('mouse','parallax','particles','animations'):
        if not options.get(key,True):
            args.append('--disable-'+key)
    if not options.get('reactive',False):
        args.append('--no-audio-processing')
    for value in properties(options):
        args += ['--set-property',value]
    for key in ('object','effect'):
        for name in options.get(key,'').split(','):
            if name.strip():
                args += ['--disable-'+key,name.strip()]
    return args


def emit(**data):
    if __name__=='__main__':
        temp = status.with_suffix('.tmp')
        temp.write_text(json.dumps(dict(data,output=screen)))
        temp.replace(status)
    print(json.dumps(data),flush=True)


def parent_guard():
    # Quickshell can force-kill its Process helper during a shell reload.
    # The Linux kernel then terminates the renderer even if finally cannot run.
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(1, signal.SIGKILL, 0, 0, 0) != 0 or os.getppid() == 1:
        os._exit(125)


def stop(child):
    if child and child.poll() is None:
        child.terminate()
        try:
            child.wait(2)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


def control(work, child, lines):
    temp = work/'next'
    temp.write_text('\n'.join(lines)+'\n')
    temp.replace(work/'control')
    child.send_signal(signal.SIGUSR1)


def live_frame(path, minimum, counter_only=False):
    try:
        with path.open('rb',buffering=0) as stream:
            header = stream.read(32)
            if len(header)!=32:
                return None
            tag, version, width, height, stride, slots, number = struct.unpack('<4s5IQ',header)
            if (tag!=b'LWFM' or version!=1 or slots!=3 or stride!=width*4 or
                    not 0<width<=8192 or not 0<height<=8192 or stride*height>128*1024**2):
                return None
            if counter_only:
                return number
            if number<minimum:
                return None
            stream.seek(64+(number%3)*stride*height)
            pixels = stream.read(stride*height)
            stream.seek(24)
            if len(pixels)!=stride*height or not 0<=int.from_bytes(stream.read(8),'little')-number<2:
                return None
            from PIL import Image
            return Image.frombytes('RGB',(width,height),pixels,'raw','BGRX')
    except FileNotFoundError:
        return None


def run(screen, work):
    child = None
    project, options, pending = {}, {}, None
    desired = paused = shared = False
    attempts = 0
    deadline = 0
    mailbox = work/'glass.lwfm'
    # The engine copies frames while someone holds this lock: glass, or the
    # player until it has saved the first picture.
    demand = (work/'demand').open('w')
    asking = False
    minimum = 1
    earliest = 0
    selector = selectors.DefaultSelector()
    selector.register(sys.stdin, selectors.EVENT_READ)
    buffer = b''
    try:
        while True:
            if asking != bool(deadline):
                asking = bool(deadline)
                fcntl.flock(demand,fcntl.LOCK_SH if asking else fcntl.LOCK_UN)
            if selector.select(0 if pending and not deadline else .12 if deadline else 1):
                chunk = os.read(sys.stdin.fileno(),65536)
                if not chunk:
                    return
                buffer += chunk
                *lines,buffer = buffer.split(b'\n')
                if lines:
                    pending = json.loads(lines[-1])
                    attempts = 0
            if child and child.poll() is not None:
                emit(error='Renderer stopped',path=project['path'],ready=False)
                child = None
                deadline = 0
                attempts += 1
                if attempts > 2 and not pending:
                    return
                if not pending:
                    pending = dict(project=project, options=options, paused=desired)
                    time.sleep(attempts)
            # Only one load owns the frame file at a time. Coalesce intermediate
            # selections until that load completes, even across split pipe reads.
            if pending and not deadline:
                new = pending['project']
                opts = pending['options']
                pause = pending['paused']
                movie = shared_video(new,opts) if pending.get('shareVideo') else ''
                if movie:
                    stop(child)
                    child = None
                    mailbox.unlink(missing_ok=True)
                    if new != project or options != opts or not shared:
                        emit(path=new['path'],ready=True,video=movie,still=new.get('preview',''))
                    project,options,pending,shared = new,opts,None,True
                    continue
                shared = False
                web = new['renderer']=='web'
                same = child and project['path']==new['path']
                live = child and not web and project['renderer']!='web' and project['assets']==new['assets']
                if live and not same:
                    meta = metadata(Path(new.get('base') or new['path']))
                    live = bool(meta.get('type') and meta.get('file') and native_project(new)
                                and project['renderer']==new['renderer'] and not paused)
                restart = any(opts.get(k)!=options.get(k) for k in (opts.keys()|options.keys())-{'volume','values'})
                if not child or restart or (not live and (not same or options!=opts)):
                    emit(ready=False,path=new['path'])
                    stop(child)
                    mailbox.unlink(missing_ok=True)
                    minimum = 2
                    earliest = time.monotonic() + (5 if web else 2 if new['renderer']=='video' else .35)
                    (work/'pause').write_text('off')
                    (work/'log').write_bytes(b'')
                    with (work/'log').open('a') as log:
                        child = subprocess.Popen(command(BIN,new,opts,screen,work,mailbox),stdin=subprocess.DEVNULL,
                                                 stdout=log,stderr=log,cwd=work,start_new_session=True,
                                                 preexec_fn=parent_guard)
                    deadline = time.monotonic()+35
                    paused = False
                elif not same or options!=opts:
                    if not same:
                        minimum = (live_frame(mailbox,0,True) or 0)+2
                        earliest = time.monotonic() + (2 if new['renderer']=='video' else .8)
                        deadline = time.monotonic()+35
                    lines = [] if same else ['path='+clean(new['path'])]
                    lines += ['volume='+str(int(opts.get('volume',0))), 'fps='+str(int(opts.get('fps',30)))]
                    lines += ['property='+p for p in properties(opts)]
                    control(work,child,lines)
                project, options, pending = new, opts, None
                desired = pause
            if deadline and time.monotonic()>=earliest:
                shot = live_frame(mailbox,minimum)
                if shot and project['renderer']=='web' and 'first page content' not in (work/'log').read_text(errors='replace'):
                    shot = None
                if shot and project['renderer'] in ('web','video'):
                    lo,hi=shot.convert('L').resize((80,45)).getextrema()
                    if hi-lo<3:
                        shot = None
                if shot:
                    # Only the initial frame is persisted for theming and fallback.
                    import io
                    png = io.BytesIO()
                    shot.save(png,format='PNG',compress_level=1)
                    still = CACHE/(hashlib.sha256(png.getbuffer()).hexdigest()+'.png')
                    with tempfile.NamedTemporaryFile(dir=CACHE,delete=False) as tmp:
                        tmp.write(png.getbuffer())
                    os.replace(tmp.name,still)
                    with (CACHE/'prune.lock').open('w') as guard:
                        fcntl.flock(guard,fcntl.LOCK_EX)
                        still.touch()
                        for old in sorted(CACHE.glob('*.png'),key=lambda f:f.stat().st_mtime,reverse=True)[32:]:
                            old.unlink(missing_ok=True)
                    emit(ready=True,still=str(still),path=project['path'])
                    deadline = 0
            if deadline and time.monotonic()>deadline:
                emit(error='First frame timed out',path=project['path'],ready=False)
                stop(child)
                child = None
                deadline = 0
                if not pending:
                    return
            if child and not deadline and (work/'log').stat().st_size>2_000_000:
                (work/'log').write_bytes(b'')
            if child and not deadline and paused!=desired:
                (work/'pause').write_text('on' if desired else 'off')
                if project['renderer']=='web':
                    # The renderer is the child of bubblewrap's PID namespace supervisor.
                    pid = child.pid
                    for _ in range(3):
                        if Path(f'/proc/{pid}/exe').resolve().name in ('linux-wallpaperengine','linux-wallpaperengine.bin'):
                            os.kill(pid,signal.SIGUSR2)
                            break
                        pid = int(Path(f'/proc/{pid}/task/{pid}/children').read_text().split()[0])
                else:
                    child.send_signal(signal.SIGUSR2)
                paused = desired
    finally:
        stop(child)
        demand.close()


if __name__=='__main__':
    CACHE.mkdir(mode=0o700,parents=True,exist_ok=True)
    screen = sys.argv[1]
    from urllib.parse import quote
    status = CACHE/('status-'+quote(screen,safe='')+'.json')
    lock = (CACHE/(hashlib.sha256(screen.encode()).hexdigest()+'.lock')).open('w')
    fcntl.flock(lock,fcntl.LOCK_EX)
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(0))
    prefix = Path(lock.name).stem+'-'
    runtime = Path(os.getenv('XDG_RUNTIME_DIR',tempfile.gettempdir()))/('quickintosh-engine' if os.getenv('XDG_RUNTIME_DIR') else 'quickintosh-engine-'+str(os.getuid()))
    runtime.mkdir(mode=0o700,parents=True,exist_ok=True)
    links = {runtime/(quote(screen,safe='')+suffix):name for suffix,name in (('.lwfm','glass.lwfm'),('.demand','demand'))}
    for link in links:
        link.unlink(missing_ok=True)
    for previous in runtime.glob(prefix+'*'):
        if previous.is_dir() and not previous.is_symlink():
            shutil.rmtree(previous,ignore_errors=True)
    with tempfile.TemporaryDirectory(dir=runtime,prefix=prefix) as temp:
        try:
            for link,name in links.items():
                link.symlink_to(Path(temp)/name)
            run(screen,Path(temp))
        except (ValueError,OSError) as exc:
            emit(error=str(exc),ready=False)
        finally:
            for link in links:
                link.unlink(missing_ok=True)
