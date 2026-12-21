"""Local game metadata and explicit manual launch entries."""
from contextlib import contextmanager
import fcntl
import json
import os
import re
from pathlib import Path
import tempfile
import uuid

import providers
import media_store
import runner


def image_path(name):
    if not name:
        return ""
    path = Path(name)
    if (not path.is_absolute() or not path.is_file() or path.stat().st_size > 32*1024*1024
            or path.suffix.lower() not in {".jpg",".jpeg",".webp",".png",".avif"}):
        raise ValueError("Invalid artwork")
    return str(path)


@contextmanager
def update(path):
    """Serialize a change against the latest file and publish it atomically."""
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (path.parent/"games.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if path.is_symlink():
            raise ValueError("Linked library")
        if path.exists() and path.stat().st_size>1024*1024:
            raise ValueError("Oversized library")
        config = json.loads(path.read_text()) if path.exists() else {"version":1}
        if (not isinstance(config,dict) or type(config.get("version")) is not int or config.get("version")!=1
                or any(not isinstance(config.get(key,{}),dict) for key in ("manual","metadata","categories","emulators"))):
            raise ValueError("Unsupported library")
        yield config
        payload=json.dumps(config,ensure_ascii=False,indent=2).encode()
        if len(payload)>1024*1024:
            raise ValueError("Oversized library")
        tmp = tempfile.NamedTemporaryFile(dir=path.parent,delete=False)
        try:
            with tmp:
                tmp.write(payload)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp.name,path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def save(path, uid, fields):
    allowed={"includeApp","launch","name","category","cover","banner","logo","capsule","video","steamId","executable","cwd","arguments","gamescope","media","profile","managed","outputs","method","group","application","emulator","extensions"}
    if (not isinstance(fields,dict) or len(json.dumps(fields,ensure_ascii=False).encode())>32768
            or set(fields)-allowed or not isinstance(uid,str) or len(uid)>400 or not uid.isprintable() and uid):
        raise ValueError("Invalid entry")
    for key in ("name","category","cover","banner","logo","capsule","video","steamId","executable","cwd","arguments","extensions"):
        if not isinstance(fields.get(key,""),str) or "\0" in fields.get(key,""):
            raise ValueError("Invalid field")
    if any(type(fields.get(key,False)) is not bool for key in ("gamescope","media","managed","emulator","includeApp")):
        raise ValueError("Invalid flag")
    emulator=fields.get("emulator",False)
    if emulator and ((uid and not uid.startswith("emulator:")) or fields.get("gamescope")):
        raise ValueError("Invalid library")
    if not emulator and fields.get("extensions"):
        raise ValueError("Invalid extensions")
    profile=fields.get("profile","")
    if not isinstance(profile,str) or not re.fullmatch(r"[\w.-]{0,64}",profile):
        raise ValueError("Invalid profile")
    outputs=fields.get("outputs",{})
    managed=fields.get("managed",False)
    if not isinstance(outputs,dict) or (managed or outputs) and uid and not uid.startswith(("manual:","emulator:")):
        raise ValueError("Unsupported controller route")
    if outputs:
        import plumber
        plumber.rules(outputs)
    method=fields.get("method","default")
    if method not in ("default","desktop","native","flatpak","legendary"):
        raise ValueError("Unknown launch method")
    source = "emulator" if emulator else uid.partition(":")[0] or "manual"
    options = fields.get("launch",{})
    if fields.get("gamescope"):
        options={**options,"gamescope":True}
    options=runner.normalize(options,source)
    if source not in ("manual","emulator") and fields.get("arguments"):
        if not runner.supports_arguments(uid,method) or len(fields["arguments"])>8192:
            raise ValueError("Invalid launcher arguments")
    group=fields.get("group","")
    if not isinstance(group,str) or len(group)>400 or (group and (not group.isprintable() or group==uid)):
        raise ValueError("Invalid group")
    application = fields.get("application", "").strip() if isinstance(fields.get("application", ""),str) else None
    if application is None or len(application)>400 or (application and not application.isprintable()):
        raise ValueError("Invalid application")
    name=fields.get("name","").strip()
    if not name or not name.isprintable() or len(name)>180 or len(fields.get("category",""))>100:
        raise ValueError("Invalid name")
    steam_id = fields.get("steamId", "").strip()
    if steam_id and not media_store.app_id(steam_id):
        raise ValueError("Invalid Steam AppID")
    meta = {"logo":image_path(fields.get("logo")), "capsule":image_path(fields.get("capsule")),
            "video":media_store.local_video(fields.get("video")), "steamId":steam_id, "name":name, "profile":profile,"cover":image_path(fields.get("cover")),"banner":image_path(fields.get("banner")),
            "media":fields.get("media") is True,"managed":managed,"outputs":outputs,"method":method,"group":group,"application":application}
    if fields.get("includeApp"):
        if not uid.startswith("desktop:"):
            raise ValueError("Not a desktop entry")
        meta["includeApp"] = True
    meta["launch"]=options
    if source not in ("manual","emulator") and fields.get("arguments"):
        meta["arguments"]=fields["arguments"]
    with update(path) as config:
        manual=config.setdefault("manual",{})
        other=config.get("metadata",{})
        if group and (other.get(group,{}).get("group") or uid and any(isinstance(x,dict) and x.get("group")==uid for x in other.values())):
            raise ValueError("Nested group")
        if emulator or not uid or uid.startswith("manual:"):
            executable=Path(fields.get("executable",""))
            windows = options.get("runtime") in ("wine","proton")
            if (not executable.is_absolute() or not executable.is_file() or
                    (executable.suffix.lower() != ".exe" if windows else not os.access(executable,os.X_OK))):
                raise ValueError("Invalid executable")
            cwd=fields.get("cwd","")
            if cwd and not (Path(cwd).is_absolute() and Path(cwd).is_dir()):
                raise ValueError("Invalid working directory")
            argv=[str(executable),*fields.get("arguments","").splitlines()]
            if emulator:
                extensions=list(dict.fromkeys("."+text.lstrip(".").lower()
                                             for text in re.split(r"[,;\s]+",fields.get("extensions","")) if text))
                if not cwd or not 1<=len(extensions)<=32 or not all(re.fullmatch(r"\.[a-z0-9]{1,12}",x) for x in extensions):
                    raise ValueError("Invalid extensions")
                sources=config.setdefault("emulators",{})
                source=uid.split(":")[1] if uid else uuid.uuid4().hex
                if uid and source not in sources:
                    raise ValueError("Invalid game library")
                if any(isinstance(item,dict) and item.get("directory")==cwd and item.get("argv")==argv
                       and key!=source for key,item in sources.items()):
                    raise ValueError("Duplicate library")
                recipe={"name":sources[source].get("name","") if uid else name,
                        "directory":cwd,"argv":argv,"extensions":extensions}
                rows=dict(providers.emulators({"emulators":{source:recipe}}))
                if not rows or (uid and uid not in rows):
                    raise ValueError("No matching game files")
                sources[source]=recipe
                if not uid:
                    uid=min(rows,key=lambda k:rows[k][0].casefold())
                    # Library defaults apply to future files as well. Do not
                    # rename the first game to the library's name.
                    recipe.update(defaults={k:v for k,v in meta.items() if k not in ("name","group","steamId")},
                                  category=fields.get("category","").strip())
                    meta["name"]=rows[uid][0]
            else:
                if uid and uid[7:] not in manual:
                    raise ValueError("Unknown game")
                uid=uid or "manual:"+uuid.uuid4().hex
                manual[uid[7:]]={**meta,"cwd":cwd or None,"argv":argv,"gamescope":bool(options.get("gamescope"))}
        elif fields.get("executable") or not uid.startswith(("desktop:","steam:","lutris:","heroic:","bottles:","emulator:","epic:","faugus:","legendary:","cloud:")):
            raise ValueError("Invalid provider")
        config.setdefault("metadata",{})[uid]=meta
        config.setdefault("categories",{})[uid]=fields.get("category","").strip()
        return uid
