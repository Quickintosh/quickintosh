"""Session-only additive sends. Closing stdin removes all owned routes."""
import json
import os
import select
import signal
import subprocess
import sys
from audio_graph import graph, links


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
        if 'quickintosh_voice' in str(props.get('node.name')) or props.get('node.virtual') in (True,'true'):
            continue
        app = props.get('application.id') or props.get('application.process.binary') or name
        key = json.dumps([app, name, pid])
        item = result.setdefault(key, dict(key=key, name=name, pid=pid, app=app,
                                          icon=props.get('application.icon-name'),
                                          binary=props.get('application.process.binary'),
                                          node=props.get('node.name'),
                                          sources=[], targets=[]))
        item['sources' if kind == 'Stream/Output/Audio' else 'targets'].append(row['id'])
    return result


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
        self.proc = subprocess.Popen(['pw-loopback','-n',self.name,'-i',props,'-o',props],
                                     stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
        self.volume = None

    def sync(self, rows, existing, sources, targets, gain):
        if self.proc.poll() is not None:
            raise RuntimeError('PipeWire loopback stopped')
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


def main():
    signal.signal(signal.SIGTERM,lambda *_:sys.exit())
    sends, config = {}, {}
    pending = b""
    try:
        while True:
            rows = graph()
            apps = streams(rows)
            dest = apps.get(config.get('target'))
            wanted = config.get('levels',{}) if dest and dest['targets'] else {}
            active = []
            existing = links(rows)
            for key in set(sends) - set(wanted):
                sends.pop(key).close()
            for key, gain in wanted.items():
                src = apps.get(key)
                if not src or not src['sources'] or src['pid']==dest['pid'] or src['app']==dest['app']:
                    if key in sends:
                        sends.pop(key).close()
                    continue
                if key not in sends:
                    sends[key] = Send()
                if sends[key].sync(rows,existing,src['sources'],dest['targets'],gain):
                    active.append(key)
            print(json.dumps(dict(apps=list(apps.values()),active=active)),flush=True)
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


if __name__=='__main__':
    main()
