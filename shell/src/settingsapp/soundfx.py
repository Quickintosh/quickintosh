"""Device DSP via the PipeWire adapter. Never create nodes or change routes."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from windows import manager

SLOT = "audioconvert.filter-graph.74"
BANDS = (31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)
FILTERS = {"PK":"bq_peaking", "LS":"bq_lowshelf", "HS":"bq_highshelf",
           "LP":"bq_lowpass", "HP":"bq_highpass", "NO":"bq_notch", "AP":"bq_allpass"}
DEFAULT = dict(enabled=False, preamp=0, bands=[0]*10, chain=[])
BASE = Path(os.getenv("XDG_CONFIG_HOME") or Path.home()/".config")/"quickintosh"/"sound-effects"


def number(value, low, high):
    if type(value) not in (float, int) or not low <= value <= high:
        raise ValueError(f"Expected {low} … {high}")
    return value


def parse_apo(text):
    profile = dict(DEFAULT, chain=[])
    for i, line in enumerate(text.splitlines(), 1):
        line = line.partition("#")[0].strip()
        if not line:
            continue
        gain = re.fullmatch(r"Preamp:\s*([-+.\d]+)\s*dB", line, re.I)
        if gain:
            profile["preamp"] = float(gain[1])
            continue
        m = re.fullmatch(r"Filter(?:\s+\d+)?:\s*(ON|OFF)\s+(PK|LS|HS|LP|HP|NO|AP)\s+Fc\s+([.\d]+)\s*Hz(?:\s+Gain\s+([-+.\d]+)\s*dB)?(?:\s+Q\s+([.\d]+))?",line,re.I)
        if not m or (m[2].upper() in ("PK","LS","HS") and not m[4]):
            raise ValueError(f"Unsupported filter at line {i}")
        profile["chain"].append(dict(kind=m[2].upper(), enabled=m[1].upper()=="ON",
                                     freq=float(m[3]), gain=float(m[4] or 0), q=float(m[5] or .7071)))
    graph(profile)
    return profile


def graph(profile):
    bands, chain = profile["bands"], profile["chain"]
    if len(bands)!=10 or len(chain)>20 or type(profile["enabled"]) is not bool:
        raise ValueError("Invalid profile")
    mult = 10**(number(profile["preamp"], -30, 12)/20)
    stamp = hashlib.sha256(json.dumps(profile,sort_keys=True).encode()).hexdigest()[:12]
    nodes = [dict(type="builtin",name="qi_"+stamp,label="linear",control={"Mult":mult})]
    for freq, db in zip(BANDS,bands):
        if number(db,-12,12):
            nodes.append(dict(type="builtin",label="bq_peaking",control=dict(Freq=freq,Q=1.414214,Gain=db)))
    for i, effect in enumerate(chain):
        kind = effect["kind"]
        if kind in FILTERS:
            node = dict(type="builtin",label=FILTERS[kind],
                        control=dict(Freq=number(effect["freq"],10,22000), Q=number(effect["q"],.1,30),
                                     Gain=number(effect["gain"],-30,24)))
        elif kind=="vst2":
            if not profile["enabled"] or not effect.get("enabled",True):
                continue
            slot=effect["slot"]
            if type(slot) is not int or slot not in range(16):
                raise ValueError("Invalid VST2 relay slot")
            node=dict(type="ladspa",plugin="quickintosh-vst",label=f"quickintosh_vst_{slot}")
        elif kind in ("ladspa","lv2"):
            plugin = effect["plugin"]
            if kind=="ladspa" and not re.fullmatch(r"[A-Za-z0-9_+-][A-Za-z0-9_.+-]*",plugin):
                raise ValueError("Use a LADSPA library name without path or .so")
            if kind=="lv2" and not re.fullmatch(r"(?:https?://|urn:)[^\s]+",plugin):
                raise ValueError("Invalid LV2 URI")
            if not isinstance(effect["control"],dict):
                raise ValueError("Invalid JSON")
            if kind=="ladspa" and not effect["label"].strip():
                raise ValueError("Missing LADSPA label")
            control = {k:number(v,-1e8,1e8) for k,v in effect["control"].items()}
            node = dict(type=kind,plugin=plugin,control=control)
            if kind=="ladspa":
                node["label"]=effect["label"]
        else:
            raise ValueError("Unknown effect")
        if effect.get("enabled",True):
            nodes.append(dict(node,name=f"fx{i}"))
    for i,node in enumerate(nodes):
        node.setdefault("name","eq"+str(i))
    # PipeWire adapters bound both their parameter strings and property reports.
    # Split before either buffer overflows, so each stage can be verified.
    chunks=[]
    offset=0
    while offset<len(nodes):
        if len(chunks)>=7:
            raise ValueError("Too many adapter stages")
        name="qi_"+stamp+"_"+str(len(chunks))
        if nodes[offset].get("plugin")=="quickintosh-vst":
            # Native mono chains are duplicated by PipeWire. A Windows effect
            # needs both channels in the same instance, in their original order.
            plugin=nodes[offset]
            offset+=1
            part=[dict(type="builtin",label="linear",name=key,control={"Mult":1})
                  for key in (name,name+"R")]+[plugin]
            inputs=[node["name"]+":0" for node in part[:2]]
            outputs=[plugin["name"]+":"+str(c) for c in range(2)]
            links=[dict(output=inputs[c],input=outputs[c]) for c in range(2)]
        else:
            part=[]
            if offset:
                part.append(dict(type="builtin",label="linear",control={"Mult":1}))
            while offset<len(nodes) and len(part)<5 and nodes[offset].get("plugin")!="quickintosh-vst":
                part.append(nodes[offset])
                offset+=1
            part[0]["name"]=name
            inputs=[name+":0"]
            outputs=[part[-1]["name"]+":0"]
            links=[dict(output=a["name"]+":0",input=b["name"]+":0") for a,b in zip(part,part[1:])]
        data=json.dumps(dict(nodes=part,links=links,inputs=inputs,outputs=outputs),separators=(",",":"))
        if len(data)>4000:
            raise ValueError("Profile too large")
        chunks.append((data,name+":Mult"))
    return chunks if profile["enabled"] else []


def present(profile,params):
    return profile["enabled"] and all(marker in params for _,marker in graph(profile))


def devices():
    raw = subprocess.check_output(["pw-dump","-N"], timeout=4)
    for node in json.loads(raw):
        info=node.get("info") or {}
        props=info.get("props") or {}
        role=props.get("media.class")
        if role not in ("Audio/Sink","Audio/Source") or not props.get("node.name"):
            continue
        params={}
        for part in info.get("params",{}).get("Props",[]):
            items=part.get("params") or []
            params.update(zip(items[::2],items[1::2]))
        if "audioconvert.filter-graph" not in params or params.get("audioconvert.filter-graph.disable"):
            continue
        key=hashlib.sha256((role+"/"+props["node.name"]).encode()).hexdigest()
        yield (node["id"],str(props["object.serial"])), (BASE/(key+".json"),params,info["state"])


def read(path):
    return json.loads(path.read_text()) if path.exists() else DEFAULT


def apply(identity,profile,previous,force=False):
    chunks=graph(profile)
    path,params,state=dict(devices())[identity]
    if not force and present(profile,params) and len(chunks)>=len(graph(previous)):
        return params
    count=max(len(chunks),len(graph(previous)))
    for i in range(count):
        if i:
            path,params,state=dict(devices())[identity]
        data,marker=chunks[i] if i<len(chunks) else ("","")
        payload=json.dumps({"params":[SLOT+str(i),data]})
        subprocess.run(["pw-cli","set-param",str(identity[0]),"Props",payload],
                       check=True,timeout=4,stdout=subprocess.DEVNULL)
        time.sleep(.04)
    for _ in range(4):
        _,params,state=dict(devices())[identity]
        obsolete=any(int(match[1])>=len(chunks) for k in params
                     if (match:=re.fullmatch(r"qi_[0-9a-f]{12}_([0-9]):Mult",k)))
        if not obsolete and all(marker in params for _,marker in chunks):
            return params
        if state in ("idle","suspended"):
            return None
        time.sleep(.06)
    raise ValueError("PipeWire did not confirm this chain")


def handle(req):
    if req["op"]=="import":
        return dict(profile=parse_apo(req["text"]))
    if req["op"]=="restore":
        adapters=list(devices())
        manager.release_absent(BASE,{path for _,(path,_,_) in adapters})
        for identity,(path,params,_) in adapters:
            if path.exists():
                started=[]
                try:
                    profile=read(path)
                    if profile["enabled"] and (not present(profile,params) or not manager.running(profile)):
                        manager.prepare(profile,profile,path,started,restore=True)
                        apply(identity,profile,DEFAULT,force=True)
                except (OSError,ValueError,KeyError,subprocess.SubprocessError):
                    manager.stop(started)
                    continue
        return {}
    identity=(req["id"],req["serial"])
    path,params,state=dict(devices())[identity]
    profile=read(path)
    if req["op"]=="save":
        new=req["profile"]
        started=[]
        tmp=None
        attempted=False
        try:
            manager.prepare(new,profile,path,started)
            graph(new)
            with tempfile.NamedTemporaryFile(dir=BASE,mode="w",delete=False) as tmp:
                json.dump(new,tmp,allow_nan=False)
            attempted=True
            params=apply(identity,new,profile,force=bool(started))
            os.replace(tmp.name,path)
        except Exception:
            if tmp:
                Path(tmp.name).unlink(missing_ok=True)
            manager.stop(started)
            if attempted:
                apply(identity,profile,new,force=True)
            raise
        keep={v["token"] for v in manager.effects(new)}
        manager.stop(e for e in manager.effects(profile) if e.get("token") not in keep)
        profile=new
    confirmed=bool(params and present(profile,params) and manager.running(profile))
    if req["op"]=="read" and state=="running" and profile["enabled"] and not confirmed:
        return dict(profile=profile,confirmed=False,failed=True)
    return dict(profile=profile,confirmed=confirmed,windows=manager.parameters(profile),
                controls={k:v for k,v in (params or {}).items() if re.match(r"fx\d+:",k)})


if __name__=="__main__":
    try:
        req=json.load(sys.stdin)
        BASE.mkdir(parents=True,mode=0o700,exist_ok=True)
        with (BASE/".lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            result=handle(req)
    except KeyError:
        result=dict(error="Device unavailable or incompatible")
    except Exception as exc:
        result=dict(error=str(exc)[:180])
    print(json.dumps(result))
