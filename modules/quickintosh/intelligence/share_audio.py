"""Session-only app sends. Closing stdin removes all owned routes."""
import ctypes
import socket
import tempfile
import time
from pathlib import Path
import json
import os
import re
import select
import signal
import subprocess
import sys
from audio_graph import graph, links


SHELL = re.compile(r'\.?quickshell(?:-wrapped)?|org\.quickshell(?:\.quickshell)?|org\.quickintosh\.Shell', re.I)


def streams(rows):
    clients = {r['id']: (r.get('info') or {}).get('props', {})
               for r in rows if r['type'].endswith(':Client')}
    result = {}
    for row in rows:
        if not row['type'].endswith(':Node'):
            continue
        props = (row.get('info') or {}).get('props', {})
        kind = props.get('media.class')
        if kind not in ('Stream/Output/Audio', 'Stream/Input/Audio'):
            continue
        client = clients.get(props.get('client.id'), {})
        props = {**client, **props}
        pid = str(props.get('application.process.id') or client.get('pipewire.sec.pid', ''))
        name = props.get('application.name') or props.get('node.name')
        if not pid.isdigit() or not name or props.get('media.role') == 'filter':
            continue
        node = str(props.get('node.name', ''))
        if ('quickintosh_voice' in node or node.startswith(('input.qi-send-', 'output.qi-send-'))
                or props.get('node.virtual') in (True, 'true')):
            continue
        binary = props.get('application.process.binary')
        # A shared runtime is not an application identity.
        fallback = name if binary in ('electron', 'python', 'python3', 'pw-cat', 'pw-play', 'pw-record') else binary
        app = props.get('application.id') or props.get('pipewire.access.portal.app_id') or fallback or name
        if any(SHELL.fullmatch(value) for value in (app, name, binary or '', node)):
            name, app = 'Quickintosh', 'org.quickintosh.Shell'
        detail = ' '.join(str(props.get(field, '')) for field in
                          ('application.id', 'application.name', 'application.process.binary', 'node.name', 'media.name')).lower()
        if 'discord_capture' in detail or 'discord-capture' in detail:
            continue
        if 'discord' in detail:
            name = 'Discord Canary' if 'canary' in detail else 'Discord PTB' if 'ptb' in detail else 'Discord'
            app = name.lower().replace(' ', '-')
        purpose = str(props.get('media.role') or 'capture').casefold()
        if 'webrtc' in detail or 'voiceengine' in detail:
            purpose = 'voice'
        key = json.dumps([app, name, pid, purpose])
        item = result.setdefault(key, dict(key=key, name=name, purpose=purpose, pid=pid, app=app,
                                          icon=props.get('application.icon-name'),
                                          binary=binary,
                                          node=props.get('node.name'),
                                          sources=[], targets=[]))
        item['sources' if kind == 'Stream/Output/Audio' else 'targets'].append(row['id'])
    return result


def source_apps(apps, dest):
    """Keep the capture tied to a process, but group playback by stable app ID."""
    sources = {}
    if not dest or not dest['targets']:
        return sources
    for app in apps.values():
        if not app['sources'] or app['pid'] == dest['pid'] or app['app'] == dest['app']:
            continue
        key = 'app:' + app['app']
        if key not in sources:
            sources[key] = dict(key=key, name=app['name'], app=app['app'], binary=app['binary'],
                                icon=app['icon'], node=app['node'], sources=[])
        sources[key]['sources'].extend(app['sources'])
    return sources


def desired_levels(sources, config):
    """Decide before creating links, including for streams that just appeared."""
    keys = set(config.get('keys', []))
    levels = config.get('levels', {})
    mode = config.get('mode')
    if mode not in ('add', 'exclude'):
        return {}
    # Only the app loopbacks are scaled. The microphone stays on its own link.
    master = min(1, max(0, config.get('master', 1)))
    return {key: master * levels.get(key, .5) for key in sources
            if ((key in keys) if key.startswith("input:") else (key in keys) == (mode == "add"))}


def connect(rows, outputs, inputs, existing):
    ports = [r for r in rows if r['type'].endswith(':Port') and r.get('info')]
    def by_node(nodes, direction):
        return [r for r in ports if r['info']['direction']==direction and
                r['info']['props'].get('node.id') in nodes]
    count = 0
    for target in by_node(inputs,'input'):
        channel = target['info']['props'].get('audio.channel')
        for source in by_node(outputs,'output'):
            ch = source['info']['props'].get('audio.channel')
            if ch != channel and 'MONO' not in (ch,channel):
                continue
            pair = (source['id'],target['id'])
            if pair not in existing:
                subprocess.run(['pw-link','-P',*map(str,pair)],timeout=2,check=True)
            count += 1
    return count


class Send:
    def __init__(self):
        self.name = 'qi-send-'+os.urandom(8).hex()
        props = 'node.autoconnect=false node.dont-reconnect=true media.role=filter'
        # This helper is single threaded. Bind the loopback to it before exec
        # so even a forced router exit cannot leave audio flowing to a call.
        owner = os.getpid()
        prctl = ctypes.CDLL(None).prctl

        def bind_lifetime():
            PR_SET_PDEATHSIG = 1
            if prctl(PR_SET_PDEATHSIG, signal.SIGTERM, 0, 0, 0) != 0 or os.getppid() != owner:
                os._exit(1)

        self.proc = subprocess.Popen(['pw-loopback','-n',self.name,'-i',props,'-o',props],
                                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     preexec_fn=bind_lifetime)
        self.volume = None

    def sync(self, rows, existing, sources, targets, gain):
        if self.proc.poll() is not None:
            raise ChildProcessError('PipeWire loopback stopped')
        nodes = {r['info']['props'].get('node.name'):r['id'] for r in rows
                 if r['type'].endswith(':Node') and r.get('info')}
        left, right = nodes.get('input.'+self.name), nodes.get('output.'+self.name)
        if left is None or right is None:
            return False
        if gain != self.volume:
            level = min(1,max(0,float(gain)))
            subprocess.run(['pw-cli','set-param',str(right),'Props',
                            f'{{ channelVolumes: [ {level} {level} ] }}'],
                           check=True,timeout=2,stdout=subprocess.DEVNULL)
            self.volume = gain
        return bool(connect(rows,sources,[left],existing) and connect(rows,[right],targets,existing))

    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(2)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()


def sync_mixes(rows, destinations, apps, config, sends):
    """One graph scan, with an independent loopback per (capture, app) pair."""
    wanted, mixes = {}, {}
    for target, policy in config.items():
        dest = destinations.get(target)
        if not dest or len(dest['targets']) != 1:
            continue
        sources = source_apps(apps, dest)
        sources.update(extra_inputs(rows, dest['targets'][0]))
        mixes[target] = dict(sources=list(sources.values()), active=[], failed=False)
        for key, gain in desired_levels(sources, policy).items():
            wanted[target, key] = sources[key]['sources'], dest['targets'], gain

    # Disconnect deselected and excluded apps before starting any new sends.
    for pair in sends.keys() - wanted.keys():
        sends.pop(pair).close()
    existing = links(rows)
    for pair, route in wanted.items():
        target, key = pair
        signature = (tuple(route[0]), tuple(route[1]))
        if pair in sends and sends[pair].signature != signature:
            sends.pop(pair).close()
        if pair not in sends:
            sends[pair] = Send()
            sends[pair].signature = signature
        try:
            if sends[pair].sync(rows, existing, *route):
                mixes[target]['active'].append(key)
        except (ChildProcessError, subprocess.SubprocessError):
            # Ports can disappear between pw-dump and pw-link. Retry only this app.
            sends.pop(pair).close()
            mixes[target]['failed'] = True
    return mixes


def main():
    signal.signal(signal.SIGTERM,lambda *_:sys.exit())
    sends, config = {}, {}
    pending = b""
    try:
        while True:
            rows = graph()
            apps = streams(rows)
            destinations = {key: app for key, app in apps.items() if app['targets']}
            config = {key: policy for key, policy in config.items() if key in destinations}
            mixes = sync_mixes(rows, destinations, apps, config, sends)
            print(json.dumps(dict(destinations=list(destinations.values()), mixes=mixes)), flush=True)
            if select.select([sys.stdin],[],[],.5 if config else 1.5)[0]:
                # Read the newest complete slider/selection update in this burst.
                line = os.read(sys.stdin.fileno(), 65536)
                if not line:
                    break
                *updates, pending = (pending + line).split(b"\n")
                if updates:
                    config = json.loads(updates[-1])
    finally:
        for send in sends.values():
            send.close()


def captures(apps):
    result = {}
    for item in apps.values():
        if not item['targets']:
            continue
        key = json.dumps([item['app'], item['purpose']])
        if key in result:
            result[key]['targets'].extend(item['targets'])
        else:
            result[key] = dict(item, key=key, targets=item['targets'][:])
    for item in result.values():
        item['connected'] = len(item['targets']) == 1
        item['ambiguous'] = not item['connected']
    return result


def extra_inputs(rows, target):
    # Exclude the microphone already linked to the call, monitor ports and
    # virtual sources fed by the call. Only explicit input opt-ins are sent.
    edges = {}
    props = {}
    for row in rows:
        info = row.get('info') or {}
        if row['type'].endswith(':Link'):
            edges.setdefault(info.get('output-node-id'), set()).add(info.get('input-node-id'))
        if row['type'].endswith(':Node'):
            props[row['id']] = info.get('props', {})
    blocked = {target}
    for node, data in props.items():
        if 'qi-send-' in str(data.get('node.name')):
            blocked.add(node)
    while True:
        more = set().union(*(edges.get(i, set()) for i in blocked)) - blocked
        if not more:
            break
        blocked.update(more)
    inputs = {}
    for node, data in props.items():
        name = data.get('node.name')
        if (data.get('media.class') not in ('Audio/Source', 'Audio/Source/Virtual')
                or not name or node in blocked or target in edges.get(node, set())
                or name.endswith('.monitor') or 'quickintosh_voice' in name):
            continue
        key = 'input:' + name
        inputs.setdefault(key, dict(key=key, name=data.get('node.description') or name,
                                    node=name, app=name, sources=[]))['sources'].append(node)
    return {k:v for k,v in inputs.items() if len(v['sources']) == 1}


def preferences(mixes):
    # Never serialize authorization, process IDs, ports or graph objects.
    result = {}
    for key, mix in mixes.items():
        saved = dict(name=mix['name'], mode=mix['mode'], master=mix['master'])
        for mode in ('add', 'exclude'):
            policy = mix[mode]
            saved[mode] = dict(levels=policy['levels'], apps={
                k:dict(key=k, name=v['name'], app=v.get('app')) for k,v in policy['apps'].items()})
        result[key] = saved
    return result


def save(path, mixes):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode='w', delete=False) as f:
        json.dump(preferences(mixes), f)
    os.replace(f.name, path)


def policies(mixes):
    result = {}
    for key, mix in mixes.items():
        if mix.get('enabled'):
            selected = mix[mix['mode']]
            result[key] = dict(mode=mix['mode'], master=mix['master'],
                               keys=list(selected['apps']), levels=selected['levels'])
    return result


def serve():
    # The owning shell holds stdin open. Settings clients can come and go.
    path = Path(os.environ.get('XDG_CONFIG_HOME', Path.home()/'.config'))/'quickintosh/audio-mixes.json'
    try:
        mixes = preferences(json.loads(path.read_text()))
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        mixes = {}
    runtime = Path(os.environ['XDG_RUNTIME_DIR'])
    address = runtime / ('quickintosh-audio-' + os.environ.get('WAYLAND_DISPLAY', 'default').split('/')[-1])
    import fcntl
    lock = address.with_suffix('.lock').open('w')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    address.unlink(missing_ok=True)
    server = socket.socket(socket.AF_UNIX)
    server.bind(str(address))
    address.chmod(0o600)
    server.listen()
    sends, clients = {}, {}
    monitor = subprocess.Popen(['pw-link', '-m', '-iol'], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    deadline = 0
    dirty = True
    revision = 0
    persisted = None
    signal.signal(signal.SIGTERM, lambda *_:sys.exit())
    try:
        while True:
            now = time.monotonic()
            if now >= deadline:
                if clients or policies(mixes):
                    rows = graph()
                    apps = streams(rows)
                    destinations = captures(apps)
                    dirty = True
                deadline = now + 10
            if dirty and (clients or sends or policies(mixes)):
                routes = sync_mixes(rows, destinations, apps, policies(mixes), sends)
                visible = destinations.copy()
                for k,v in mixes.items():
                    visible.setdefault(k, dict(key=k, name=v['name'], connected=False, targets=[]))
                packet = (json.dumps(dict(destinations=list(visible.values()), mixes=routes,
                                          preferences=mixes, revision=revision))+'\n').encode()
                for client in list(clients):
                    try:
                        client.sendall(packet)
                    except OSError:
                        clients.pop(client)
                        client.close()
                dirty = False
            if persisted and now >= persisted:
                save(path, mixes)
                persisted = None
            wait = max(0, min(deadline,persisted or deadline)-time.monotonic())
            ready = select.select([server, sys.stdin, monitor.stdout, *clients], [], [], wait)[0]
            for fd in ready:
                if fd is sys.stdin:
                    return
                if fd is server:
                    client,_ = server.accept()
                    client.settimeout(.2)
                    clients[client] = b''
                    deadline = 0
                elif fd is monitor.stdout:
                    if not os.read(fd.fileno(), 65536):
                        raise RuntimeError('PipeWire event monitor stopped')
                    deadline = min(deadline,time.monotonic()+.065)
                else:
                    try:
                        data = fd.recv(65536)
                    except OSError:
                        data = b''
                    if not data:
                        clients.pop(fd)
                        fd.close()
                        continue
                    *updates, clients[fd] = (clients[fd]+data).split(b'\n')
                    if updates:
                        request = json.loads(updates[-1])
                        mixes = request['mixes']
                        revision = request['revision']
                        dirty = True
                        persisted = time.monotonic()+.25
    finally:
        for send in sends.values():
            send.close()
        monitor.terminate()
        monitor.wait()
        address.unlink(missing_ok=True)
        if persisted:
            save(path, mixes)


if __name__ == '__main__':
    serve() if '--service' in sys.argv else main()
