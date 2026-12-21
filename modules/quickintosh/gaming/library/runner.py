"""Per-game launch options. Always execute argv, never command text or a shell."""
import hashlib
import os
from pathlib import Path
import re
import shutil
from urllib.parse import quote, urlencode

import proton
from stores import data_dir


TOOLS = ("wine","winecfg","umu-run","gamescope","mangohud","mangoapp","gamemoderun")
FPS = (0,30,40,45,50,60,75,90,100,120,144,165,180,240)
RESOLUTIONS = ("", "1280x720","1280x800","1600x900","1920x1080","1920x1200","2560x1440","2560x1600","3440x1440","3840x2160")
STORES = ("","egs","gog","itchio","amazon","ea","ubisoft","battlenet","humble")
FLAGS = {"protonLog":"PROTON_LOG", "wineD3D":"PROTON_USE_WINED3D","noFsync":"PROTON_NO_FSYNC"}
COMPAT = ("runtime","versionId","prefix","gameId","store","wineBinary",*FLAGS)
PERF = ("gamescope","resolution","fps","fullscreen","scale","hud","gameMode")
OPTIONS = (*COMPAT,*PERF,"environment")
# Do not pass through session, dynamic loader, credentials or shell variables.
ENV_NAMES = re.compile(r"(?:DXVK_[A-Z0-9_]+|VKD3D_[A-Z0-9_]+|MESA_[A-Z0-9_]+|RADV_PERFTEST|"
                       r"DRI_PRIME|SDL_GAMECONTROLLERCONFIG|SDL_GAMECONTROLLER_USE_BUTTON_LABELS|"
                       r"SDL_JOYSTICK_HIDAPI(?:_[A-Z0-9_]+)?|SDL_VIDEODRIVER|SDL_AUDIODRIVER|"
                       r"WINEDEBUG|WINEESYNC|WINEFSYNC|WINE_FULLSCREEN_FSR(?:_STRENGTH)?|"
                       r"WINEDLLOVERRIDES|LANG|LC_ALL|MANGOHUD_CONFIG)")


def environment(text):
    values = {}
    if not isinstance(text,str) or len(text)>8192:
        raise ValueError("Invalid environment")
    for line in text.splitlines():
        if not line.strip():
            continue
        name, sep, value = line.partition("=")
        if (not sep or name in values or not ENV_NAMES.fullmatch(name) or not value.isprintable() or
                len(values)>=48 or len(value)>2048):
            raise ValueError("Invalid environment")
        values[name]=value
    return values


def normalize(fields,source):
    values = {}
    if not isinstance(fields,dict) or set(fields)-set(OPTIONS):
        raise ValueError("Invalid launch settings")
    for key in ("gamescope","fullscreen","hud","gameMode",*FLAGS):
        if type(fields.get(key,False)) is not bool:
            raise ValueError("Invalid switch")
        if fields.get(key):
            values[key]=True
    for key,allowed in (("runtime",("native","wine","proton")),("resolution",RESOLUTIONS),
                        ("scale",("","fit","integer","fsr","nis")),("fps",FPS),("store",STORES)):
        value=fields.get(key,allowed[0])
        if type(value) is not type(allowed[0]) or value not in allowed:
            raise ValueError("Invalid launch option")
        if value!=allowed[0]:
            values[key]=value
    for key in ("prefix","wineBinary","versionId","gameId","environment"):
        value=fields.get(key,"")
        if not isinstance(value,str) or len(value)>8192 or (key!="environment" and not value.isprintable()):
            raise ValueError("Invalid launch setting")
        if value:
            values[key]=value
    environment(values.get("environment",""))
    if source not in ("manual","emulator") and values:
        raise ValueError("Launcher owns compatibility settings")
    if source!="manual" and any(k in values for k in COMPAT):
        raise ValueError("Invalid runtime")
    if any(key in values for key in ("resolution","fps","fullscreen","scale")) and not values.get("gamescope"):
        raise ValueError("Gamescope required")
    if "prefix" in values:
        path=Path(values["prefix"])
        if (not path.is_absolute() or len(path.parts)<3 or ".." in path.parts or path==Path.home() or
                (path.exists() and not path.is_dir()) or path.is_symlink()):
            raise ValueError("Invalid prefix")
        if values.get("runtime") not in ("proton","wine"):
            raise ValueError("Prefix needs a Windows runtime")
    if "wineBinary" in values:
        path=Path(values["wineBinary"])
        if (values.get("runtime")!="wine" or not path.is_absolute() or path.name not in ("wine","wine64")
                or not path.is_file() or not os.access(path,os.X_OK)):
            raise ValueError("Select a Wine binary")
    if "versionId" in values and not re.fullmatch("[a-f0-9]{24}",values["versionId"]):
        raise ValueError("Invalid Proton version")
    if "gameId" in values and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}",values["gameId"]):
        raise ValueError("Invalid UMU ID")
    if values.get("runtime")!="proton" and any(k in values for k in ("versionId","gameId","store",*FLAGS)):
        raise ValueError("Proton required")
    return values


# The editor offers common names and validates custom ones against this
# exact expression. environment() is still authoritative at save and launch.
ENV_SUGGESTIONS = ("DXVK_HUD","MANGOHUD_CONFIG","DRI_PRIME","WINEDEBUG","WINEDLLOVERRIDES",
                   "SDL_VIDEODRIVER","SDL_AUDIODRIVER","LANG","LC_ALL")


def capabilities():
    return dict(environmentPattern=ENV_NAMES.pattern,environmentNames=ENV_SUGGESTIONS,
                tools={key:bool(shutil.which(key)) for key in TOOLS}, versions=proton.inventory(),
                destinations=list(proton.destinations()), fps=FPS, resolutions=RESOLUTIONS, stores=STORES)


def prefix(uid,options):
    if options.get("prefix"):
        return Path(options["prefix"])
    name=hashlib.sha256(uid.encode()).hexdigest()[:24]
    return data_dir(Path.home())/"quickintosh/prefixes"/name/options["runtime"]


def execution(options,uid,argv,cwd,versions=None):
    """Resolve again at launch. No prefix creation or probing programs in list/edit."""
    source=uid.partition(":")[0]
    opts=normalize(options,source)
    command=list(argv)
    extras=environment(opts.get("environment",""))
    needs=[]
    runtime=opts.get("runtime","native")
    if runtime!="native":
        exe=Path(command[0])
        if exe.suffix.lower()!=".exe" or not exe.is_absolute() or not exe.is_file():
            raise ValueError("Select a Windows executable")
        cwd=cwd or str(exe.parent)
        extras["WINEPREFIX"]=str(prefix(uid,opts))
        if runtime=="wine":
            if not opts.get("wineBinary"):
                needs.append("wine")
            command=[opts.get("wineBinary","wine"),*command]
        else:
            needs.append("umu-run")
            if opts.get("versionId"):
                versions=proton.inventory() if versions is None else versions
                tool=next((item for item in versions if item["id"]==opts["versionId"]),None)
                if not tool:
                    raise ValueError("Missing Proton installation")
                extras["PROTONPATH"]=tool["path"]
            extras["GAMEID"]=opts.get("gameId","umu-default")
            if "store" in opts:
                extras["STORE"]=opts["store"]
            for key,variable in FLAGS.items():
                if opts.get(key):
                    extras[variable]="1"
            command=["umu-run",*command]
    if opts.get("gamescope"):
        needs.append("gamescope")
        args=["gamescope"]
        if opts.get("resolution"):
            width,height=opts["resolution"].split("x")
            args+=["-w",width,"-h",height]
        if opts.get("fps"):
            args+=["-r",str(opts["fps"])]
        if opts.get("fullscreen"):
            args.append("-f")
        scale=opts.get("scale")
        if scale:
            args+=["-F" if scale in ("fsr","nis") else "-S",scale]
        if opts.get("hud"):
            needs.append("mangoapp")
            args.append("--mangoapp")
        command=[*args,"--",*command]
    elif opts.get("hud"):
        needs.append("mangohud")
        command=["mangohud",*command]
    if opts.get("gameMode"):
        needs.append("gamemoderun")
        command=["gamemoderun",*command]
    missing=[key for key in needs if not shutil.which(key)]
    return command,cwd,extras,missing


def supports_arguments(uid,method):
    if method=="desktop":return False
    if uid.startswith("steam:"):return bool(re.fullmatch("steam:[1-9][0-9]{0,9}",uid))
    return uid.startswith(("heroic:","legendary:"))


def launcher_command(uid,method,argv,args):
    if not args or uid.startswith(("manual:","emulator:")):return argv
    if not isinstance(args,str) or len(args)>8192 or "\0" in args or not supports_arguments(uid,method):
        raise ValueError("Launch arguments not supported here")
    values=args.splitlines()
    if uid.startswith("steam:") and argv[-1]=="steam://rungameid/"+uid[6:]:
        return [*argv[:-1],"-applaunch",uid[6:],*values]
    if argv[0]=="legendary" and argv[1]=="launch":
        return [*argv,"--",*values]
    if uid.startswith("heroic:") and argv[-1].startswith("heroic://launch?"):
        # Heroic consumes URLSearchParams then decodeURIComponent on each arg.
        query=urlencode([("arg",quote(value,safe="")) for value in values])
        return [*argv[:-1],argv[-1]+"&"+query]
    raise ValueError("Unknown launcher")
