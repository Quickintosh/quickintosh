"""Direct PipeWire input monitoring, pinned to the selected endpoint names."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

BASE = Path(os.getenv("XDG_CONFIG_HOME") or Path.home()/".config")/"quickintosh"/"monitoring"
OWNER = "quickintosh.monitor.input"


def snapshot():
    objects = json.loads(subprocess.check_output(["pw-dump","-N"],timeout=4))
    nodes, ports, links = {}, {}, {}
    for obj in objects:
        info = obj.get("info") or {}
        props = info.get("props") or {}
        kind = obj["type"].split(":")[-1]
        if kind == "Node" and props.get("media.class") in ("Audio/Source","Audio/Sink"):
            if props.get("node.name"):
                nodes[props["node.name"]] = (obj["id"],str(props["object.serial"]),props["media.class"])
        elif kind == "Port" and props.get("audio.channel") and not props.get("port.monitor"):
            key = props["node.id"],props["port.direction"]
            ports.setdefault(key,{})[props["audio.channel"]] = obj["id"]
        elif kind == "Link":
            links[obj["id"]] = (props.get(OWNER),(info["output-port-id"],info["input-port-id"]))
    return nodes,ports,links


def routes(source, sink, ports):
    incoming = ports.get((source,"out"),{})
    outgoing = ports.get((sink,"in"),{})
    if not incoming or not outgoing:
        return set()
    # Avoid summing full-scale channels into mono or feeding surround/LFE.
    fallback = next(iter(incoming.values())) if len(incoming)==1 else None
    pairs=set()
    for channel,port in outgoing.items():
        if channel not in ("FL","FR","MONO") and len(outgoing)>1:
            continue
        mic = incoming.get(channel, fallback)
        if mic is None and len(outgoing)==1:
            mic = incoming.get("FL")
        if mic is not None:
            pairs.add((mic,port))
    return pairs


def key(name):
    return hashlib.sha256(name.encode()).hexdigest()


def remove(link):
    subprocess.run(["pw-link","-d",str(link)],check=True,timeout=3,stdout=subprocess.DEVNULL)


def connect(source, target, graph):
    nodes,ports,links=graph
    owner=key(source)
    old={i:pair for i,(tag,pair) in links.items() if tag==owner}
    wanted=set()
    if target:
        if source not in nodes or target not in nodes:
            return False
        src,_,role=nodes[source]
        dest,_,kind=nodes[target]
        if role!="Audio/Source" or kind!="Audio/Sink":
            raise ValueError("Invalid monitoring route")
        wanted=routes(src,dest,ports)
        if not wanted:
            return False
        if any(tag!=owner and pair in wanted for tag,pair in links.values()):
            raise ValueError("An external link already monitors this input")
    for link,pair in old.items():
        if pair not in wanted:
            remove(link)
    for a,b in wanted-set(old.values()):
        subprocess.run(["pw-link","-p",json.dumps({OWNER:owner}),str(a),str(b)],
                       check=True,timeout=3,stdout=subprocess.DEVNULL)
    current={pair for tag,pair in snapshot()[2].values() if tag==owner}
    if current!=wanted:
        raise ValueError("Could not verify microphone monitoring")
    return True


def restore():
    files=list(BASE.glob("*.json"))
    if not files:
        return True
    graph=snapshot()
    ok=True
    for path in files:
        try:
            route=json.loads(path.read_text())
            source,target=route["source"],route["target"]
            if source in graph[0] and target in graph[0]:
                ok=connect(source,target,graph) and ok
        except (KeyError,ValueError,OSError,subprocess.SubprocessError):
            ok=False
    return ok


def handle(req):
    graph=snapshot()
    nodes,ports,links=graph
    source=req["source"]
    owner=key(source)
    path=BASE/(owner+".json")
    saved=json.loads(path.read_text())["target"] if path.exists() else ""
    if nodes.get(source)!=(req["id"],req["serial"],"Audio/Source"):
        raise ValueError("Device unavailable or incompatible")
    if req["op"]=="set":
        target=req["target"]
        if target and nodes.get(target)!=(req["sink"],req["sinkSerial"],"Audio/Sink"):
            raise ValueError("Output disconnected")
        try:
            if not connect(source,target,graph):
                raise ValueError("No compatible audio ports")
            if target:
                BASE.mkdir(parents=True,mode=0o700,exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=BASE,mode="w",delete=False) as tmp:
                    json.dump(dict(source=source,target=target),tmp)
                os.replace(tmp.name,path)
            else:
                path.unlink(missing_ok=True)
        except Exception:
            connect(source,saved if saved in nodes else "",snapshot())
            raise
        saved=target
        nodes,ports,links=snapshot()
    pairs=routes(nodes[source][0],nodes[saved][0],ports) if saved in nodes else set()
    current={pair for tag,pair in links.values() if tag==owner}
    return dict(target=saved,active=bool(pairs and current==pairs))


if __name__=="__main__":
    import fcntl
    request=json.load(sys.stdin)
    BASE.mkdir(parents=True,mode=0o700,exist_ok=True)
    with (BASE/".lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        try:
            if request["op"]=="restore":
                sys.exit(0 if restore() else 2)
            print(json.dumps(handle(request)))
        except (ValueError,OSError,KeyError,subprocess.SubprocessError) as exc:
            print(json.dumps(dict(error=str(exc))))
