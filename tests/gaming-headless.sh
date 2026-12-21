#!/usr/bin/env bash
# Usage: tests/gaming-headless.sh <arch-bundle> <shell-source> <output-directory> [en|pt_BR|es]
set -euo pipefail
if [[ $1 != --private ]]; then
    bundle=$(realpath "$1")
    source_tree=$(realpath "$2")
    out=$(realpath -m "$3")
    mkdir -p -m700 "$out"
    tmp=/tmp
    if [[ ${QI_VOLATILE:-0} == 1 ]]; then
        [[ -d /dev/shm && -w /dev/shm && $(stat -f -c %T /dev/shm) == tmpfs ]]
        tmp=/dev/shm
    fi
    home=$(mktemp -d "$tmp/qi-review-gaming-XXXXXXXX")
    cleanup_home() {
        # The session bus may be completing its last write during shutdown.
        for attempt in 1 2 3; do
            if rm -rf -- "$home"; then return; fi
            sleep .2
        done
        return 1
    }
    trap cleanup_home EXIT
    mkdir -m700 "$home/run" "$home/ui"
    mkdir -p "$home/.config/quickintosh"
    case ${4:-en} in en|pt_BR|es) ;; *) exit 2 ;; esac
    printf '{"general":{"language":"%s"}}\n' "${4:-en}" >"$home/.config/quickintosh/shell-config.json"
    ln -s "$source_tree"/* "$home/ui/"
    chmod u+w "$home/ui"
    if [[ -n ${QI_PRODUCTS:-} ]]; then
        # Only preseed the disposable HOME. No connection triggers a download.
        pack="$home/.cache/quickintosh/controller-photos/1"
        mkdir -p "$pack"
        cp "$QI_PRODUCTS"/{index.json,*.webp} "$pack/"
    fi
    if [[ -n ${QI_COVERS:-} ]]; then
        # Optional local demonstration photos. Unit tests and the shell never
        # fetch media. Use the same isolated files for all three languages.
        mkdir "$home/covers"
        for art in 0 3 5 8 11; do cp "$QI_COVERS/$art.webp" "$home/covers/"; done
    fi
    if [[ ${QI_SURFACES:-} == *quickSearch* ]]; then
        repo=$(realpath "$(dirname "$0")/..")
        mkdir -p "$home/.local/share/applications" "$home/bin"
        cat >"$home/bin/quickintosh" <<'LAUNCHER'
#!/usr/bin/env bash
set -eu
[[ "$WLR_BACKENDS" == headless && "$XDG_RUNTIME_DIR" == "$HOME/run" && "$*" == "ipc call rice gaming" ]]
exec qs -p "$HOME/ui/check.qml" "$@"
LAUNCHER
        chmod 700 "$home/bin/quickintosh"
        sed -e "s|@quickintosh@|$home/bin/quickintosh|" -e "s|@leaf@|$source_tree/components/logo/quickintosh.png|" \
            "$repo/modules/quickintosh/gaming/org.quickintosh.QuickGaming.desktop.in" >"$home/.local/share/applications/org.quickintosh.QuickGaming.desktop"
    fi
    python3 - "$home" <<'PYTHON'
import json,sys,os,shutil,time
from pathlib import Path
home=Path(sys.argv[1])
shell=home/".config/quickintosh/shell-config.json"
options=json.loads(shell.read_text())
theme=os.getenv("QI_THEME","dark")
assert theme in ("dark","light")
options["appearance"]={"mode":theme}
if "saveCapture" in os.getenv("QI_SURFACES",""):
    options["capture"]={"autoSave":True,"screenshotCursor":False,"feedback":"off","filenameTemplate":"GamingCheck.png","directory":str(home/"Desktop")}
shell.write_text(json.dumps(options))
prefs=home/".config/quickintosh/core/settings-preferences.json"
prefs.parent.mkdir(exist_ok=True)
size=float(os.getenv("QI_FONT","1"))
assert .8<=size<=1.5
prefs.write_text(json.dumps({"accessibility":{
    "controllerNavigation":bool(os.getenv("QI_SURFACES")) and "guideIdle" not in os.getenv("QI_SURFACES",""),
    "gamingVideos":os.getenv("QI_VIDEOS")=="1",
    "textScale":size,
    "reduceMotion":os.getenv("QI_NO_MOTION")=="1",
    "increaseContrast":os.getenv("QI_CONTRAST")=="1",
    "reduceTransparency":os.getenv("QI_SOLID")=="1"}}))
state=home/".local/state/quickintosh"
state.mkdir(parents=True)
assets=home/"ui/assets"
manual={}
for index,(title,cover) in enumerate([("Alpine Echo","wallpapers/daniel-leone.jpg"),("Borealis","wallpapers/jonatan.jpg"),("Cirrus","weather-backgrounds/rain.webp"),("Drift",""),("Eclipse",""),("Fjord",""),("Archive","")]):
    manual[str(index)]={"name":title,"argv":[shutil.which("true")],"media":title=="Archive",
                        "cover":str(assets/cover) if cover else ""}
if (home/"covers").is_dir():
    for i,art in enumerate((0,5,8,11,3)):
        manual[str(i)]["cover"]=str(home/f"covers/{art}.webp")
if os.getenv("QI_GAME_ART"):
    # Isolated art direction checks with a private set of local images. These
    # entries can only execute true. No accounts, clients or games are opened.
    src=Path(os.environ["QI_GAME_ART"]).resolve()
    examples=json.loads((src/"games.json").read_text())
    sequence=os.getenv("QI_EXAMPLES","").split() or list(examples)
    manual={}
    for index,key in enumerate(sequence):
        assert key.isdigit()
        item=examples[key]
        manual[str(index)]={"name":item["name"],"argv":[shutil.which("true")],
            **{kind:str(src/key/(kind+ext)) for kind,ext in
               (("cover",".jpg"),("banner",".jpg"),("logo",".png"),("capsule",".jpg"))
               if (src/key/(kind+ext)).is_file()}}
if os.getenv("QI_GAME_CACHE"):
    src=Path(os.environ["QI_GAME_CACHE"]).resolve()
    shutil.copytree(src,home/".cache/quickintosh/game-art/1")
    manual={}
    for i,key in enumerate(os.environ["QI_EXAMPLES"].split()):
        assert key.isdigit()
        item=json.loads((src/key/"index.json").read_text())
        manual[str(i)]={"name":item["name"],"steamId":key,"argv":[shutil.which("true")]}
if "tuneGEList" in os.getenv("QI_SURFACES",""):
    (home/"sample.exe").touch()
    manual["0"].update(argv=[str(home/"sample.exe")],launch={"runtime":"proton","versionId":"d"*24})
    for name in ("GE-Proton10-8","GE-Proton9-27"):
        player=home/".local/share/umu/compatibilitytools"/name/"proton"
        player.parent.mkdir(parents=True)
        player.touch(mode=0o755)
if "chooseMedia" in os.getenv("QI_SURFACES",""):
    manual["6"]={"name":"Archive","argv":[shutil.which("true")],"media":True}
if "navHubMovie" in os.getenv("QI_SURFACES",""):
    (home/"Pictures/Wallpapers").mkdir(parents=True,exist_ok=True)
    (home/"Pictures/Wallpapers/Loop.mp4").symlink_to(assets/"wallpapers/1760340810.mp4")
if "navHubPick" in os.getenv("QI_SURFACES",""):
    shutil.copyfile(assets/"wallpapers/jonatan.jpg",home/"Central #01.jpg")
if "socialHome" in os.getenv("QI_SURFACES",""):
    (home/"example-data").mkdir()
    shutil.copyfile(assets/"wallpapers/jonatan.jpg",home/"test-photo.jpg")
    (home/"example-data"/"testfile").write_bytes(b"first")
    (home/"example-awards.json").write_text(json.dumps({"achievements":[
        {"name":"Horizonte","achieved":1,"description":"Exemplo importado do arquivo local."},
        {"name":"Mirante","achieved":0},{"name":"Uma nova trilha","achieved":0}]}))
if "albumOpen" in os.getenv("QI_SURFACES",""):
    import wave
    directory=home/"Music"
    directory.mkdir()
    for name in ("Blue Valley","Distant Lights","One More Turn","Slow Motion"):
        file=directory/("Waves - "+name+".wav")
        with wave.open(str(file),"wb") as f:
            f.setparams((1,2,16000,0,"NONE","not compressed"))
            f.writeframes(bytes(16000*2*62))
        file.with_suffix(".lrc").write_text("[00:00.00]Na curva do caminho\\n[00:03.00]O vento vem do mar\\n[00:06.00]Um dia tão bonito\\n[00:10.00]Ainda vai voltar\\n[00:14.00]A tarde se despede\\n[00:18.00]No azul que vem de lá".replace("\\n","\n"))
    shutil.copyfile(assets/"wallpapers/daniel-leone.jpg",directory/"cover.jpg")
if "shopOpen" in os.getenv("QI_SURFACES",""):
    (home/"quick-test.json").write_text(json.dumps({"name":"Quickintosh","downloads":[
        {"title":manual["0"]["name"],"steamId":manual["0"].get("steamId","383870"),
         "uris":["https://downloads.example.invalid/quick.zip"],"fileSize":"2.1 GB"}]}))
    (home/"steam-test.json").write_text(json.dumps({"response":{"games":[
        {"name":manual["0"]["name"],"appid":int(manual["0"].get("steamId","383870"))}]}}))
def local_film():
    # Independent of accounts and downloaded game art.
    import subprocess
    image=home/"motion.mp4"
    if not image.exists():
        subprocess.run(["ffmpeg","-v","error","-nostdin","-f","lavfi","-i",
                        "testsrc2=size=640x360:rate=24:duration=3","-threads","1",
                        "-c:v","libx264","-preset","ultrafast",str(image)],check=True)
    return image
if "videoFrame" in os.getenv("QI_SURFACES",""):
    manual["0"]["video"]=str(local_film())
if any(case in os.getenv("QI_SURFACES","") for case in ("attachLive","deskGame","streamPick")):
    manual["0"]["application"]="org.example.LiveGame"
    cache=home/".cache/quickintosh/game-art/1"/manual["0"].get("steamId","-")
    image=next(iter(sorted(cache.glob("still*.webp"))),assets/"wallpapers/daniel-leone.jpg")
    if "musicPanelWhite" in os.getenv("QI_SURFACES",""):
        # Exercise a bright fullscreen surface with no game data or artwork.
        import subprocess
        image=home/"white.png"
        subprocess.run(["ffmpeg","-loglevel","error","-nostdin","-f","lavfi","-i",
                        "color=c=white:s=1280x720","-frames:v","1","-threads","1",str(image)],check=True)
    if "liveMotion" in os.getenv("QI_SURFACES",""):
        image=next(cache.glob("video-*.webm"),None)
        if image is None: image=local_film()
    (home/"live.webp").symlink_to(image)
    if "anotherGame" in os.getenv("QI_SURFACES",""):
        cache=home/".cache/quickintosh/game-art/1"/manual["1"].get("steamId","-")
        image=next(cache.glob("still*.webp"),assets/"wallpapers/jonatan.jpg")
        manual["1"].update(application="org.example.OtherGame",argv=[shutil.which("mpv"),"--no-config",
            "--vo=wlshm","--wayland-app-id=org.example.OtherGame","--fullscreen","--no-audio","--no-osc",
            "--no-input-default-bindings","--image-display-duration=inf",str(image)])
if "launchScene" in os.getenv("QI_SURFACES",""):
    manual["0"]["argv"]=[shutil.which("sleep"),"8"]
if "launchFailed" in os.getenv("QI_SURFACES",""):
    manual["1"]["argv"]=[shutil.which("false")]
if "deskExtra" in os.getenv("QI_SURFACES",""):
    manual["1"]["application"]="org.example.OtherGame"
(home/".config/quickintosh/games.json").write_text(json.dumps({"version":1,"manual":manual}))
(state/"games.json").write_text(json.dumps({"version":1,"recent":{"manual:"+str(i):int(time.time())-86400*(i+1) for i in range(len(manual) if os.getenv("QI_GAME_ART") or os.getenv("QI_GAME_CACHE") else 6)},"favorites":["manual:1","manual:4"]}))
surfaces=os.getenv("QI_SURFACES","").split()
if "navEmptyFavorites" in surfaces:
    (state/"games.json").write_text(json.dumps({"version":1,"favorites":[],"recent":{"manual:0":int(time.time())}}))
if "navWelcome" in surfaces or "navLoadError" in surfaces:
    # No titles or store accounts. Keep the detector isolated from games
    # installed globally by the host distribution, including system desktop files.
    (home/".config/quickintosh/games.json").write_text("{" if "navLoadError" in surfaces else '{"version":1}')
    (state/"games.json").write_text('{"version":1,"recent":{}}')
(home/"original-recent.json").write_text(json.dumps(json.loads((state/"games.json").read_text())["recent"]))
PYTHON
    if [[ ${QI_SURFACES:-} == *navWelcome* || ${QI_SURFACES:-} == *navLoadError* ]]; then
        unlink "$home/ui/tahoedock"
        mkdir "$home/ui/tahoedock"
        ln -s "$source_tree"/tahoedock/* "$home/ui/tahoedock/"
        # Python resolves script symlinks before computing its import path.
        unlink "$home/ui/tahoedock/games.py"
        cp "$source_tree/tahoedock/games.py" "$home/ui/tahoedock/games.py"
        mv "$home/ui/tahoedock/app_catalog.py" "$home/ui/tahoedock/system_catalog.py"
        cat >"$home/ui/tahoedock/app_catalog.py" <<'ISOLATED'
from system_catalog import AppCatalog as Catalog
from pathlib import Path
class AppCatalog(Catalog):
    def __init__(self, roots=None):
        super().__init__([Path.home()/".local/share"])
ISOLATED
    fi
    if [[ ${QI_SURFACES:-} == *tuneGEList* ]]; then
        unlink "$home/ui/tahoedock"
        mkdir "$home/ui/tahoedock"
        ln -s "$source_tree"/tahoedock/* "$home/ui/tahoedock/"
        mv "$home/ui/tahoedock/proton.py" "$home/ui/tahoedock/proton_worker.py"
        cp "$(dirname "$0")/fixtures/proton_local.py" "$home/ui/tahoedock/proton.py"
    fi
    if [[ ${QI_SURFACES:-} == *cloudVersions* ]]; then
        cp "$(dirname "$0")/fixtures/stream_window.py" "$home/"
        env -i HOME="$home" PATH="$PATH" QUICKINTOSH_ISOLATED=1 python3 -B "$(dirname "$0")/fixtures/cloud_gallery.py"
    fi
    if [[ ${QI_SURFACES:-} == *socialContacts* ]]; then
        # A fictitious offline contact in the temporary test database. No
        # address, saved Tox identity, external requests or peer connections.
        env -i HOME="$home" PATH="$PATH" QUICKINTOSH_ISOLATED=1 python3 -B - "$home/ui/tahoedock" <<'PLAYER'
import json,sys
sys.path.insert(0,sys.argv[1])
import game_records,game_social
db=game_records.database()
s=game_social.Social(db,lambda **event:None)
s.update("name","Rio")
key="A"*64
with db:
    db.execute("INSERT INTO friends(owner,public,alias,relation,activity) VALUES (?,?,?,'friend',?)",
               (s.selected,key,"Maya",json.dumps({"name":"Maya","avatar":"sun","bio":"Nos vemos na trilha."})))
s.conversation=key
s.store_chat(key,"Vamos jogar mais tarde?",False)
s.store_chat(key,"Depois das oito!",True)
s.conversation=""
s.store_chat(key,"Fechado. Me avisa quando entrar.",False)
s.close()
db.close()
PLAYER
    fi
    if [[ ${QI_SURFACES:-} == *clipsBrowse* ]]; then
        env -i HOME="$home" PATH="$PATH" QUICKINTOSH_ISOLATED=1 python3 -B "$(dirname "$0")/fixtures/clip_gallery.py" "$home/ui"
    fi
    if [[ ${QI_SURFACES:-} == *draftGallery* ]]; then
        env -i HOME="$home" PATH="$PATH" QUICKINTOSH_ISOLATED=1 python3 -B - "$home/ui/tahoedock" <<'RECOVERY'
from pathlib import Path
import subprocess,sys
sys.path.insert(0,sys.argv[1])
import video_store as video
cache=Path.home()/".cache/quickintosh/game-capture"
cache.mkdir(parents=True,mode=0o700)
sample=cache/"run1-0000000.ts"
subprocess.run(["ffmpeg","-v","error","-nostdin","-y","-f","lavfi","-i","color=c=midnightblue:s=320x180:d=1",
                "-c:v","libx264","-threads","1","-f","mpegts",str(sample)],check=True)
for name in ("Noite","Trilha"):
    draft=video.Draft.create(cache,name)
    draft.append(sample,1)
    draft.close()
sample.unlink()
RECOVERY
    fi
    if [[ ${QI_SURFACES:-} == *awardLive* || ${QI_SURFACES:-} == *musicPanelScene* ]]; then
        env -i HOME="$home" PATH="$PATH" QUICKINTOSH_ISOLATED=1 python3 -B - "$home/ui/tahoedock" "${QI_SURFACES:-}" <<'AWARDS'
import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import game_records,game_social
db=game_records.database()
s=game_social.Social(db,lambda **event:None)
home=Path.home()
file=home/"local-test.json"
folder=home/"game-data"
folder.mkdir()
(folder/"current").write_text("one")
file.write_text(json.dumps([dict(name="Horizonte",id="sun",achieved=0)]))
manual=json.loads((home/".config/quickintosh/games.json").read_text())["manual"]["0"]
game=dict(name=manual["name"],uid="manual:0",steamId=manual.get("steamId",""))
if "musicPanelScene" in sys.argv[2]:
    file.write_text(json.dumps([dict(name="Example "+str(i),id=str(i),achieved=int(i<=57)) for i in range(1,90)]))
    game_records.request(db,dict(op="watch",game=game,path=str(file)))
else:
    for op,path in [("watch",file),("folder",folder),("auto",folder)]:
        game_records.request(db,dict(op=op,game=game,path=str(path)))
s.close()
db.close()
AWARDS
    fi
    case ${QI_MODE:-1100x720} in *[!0-9x]*) exit 2 ;; esac
    case ${QI_SCALE:-1} in 0.75|1|1.25|1.5|2) ;; *) exit 2 ;; esac
    if [[ -n ${QI_VIRTUAL:-} ]]; then QI_VIRTUAL=$(realpath "$QI_VIRTUAL"); fi
    if [[ -n ${QI_IDLE:-} ]]; then
        case $QI_IDLE in baseline|current|connected) ;; *) exit 2 ;; esac
        test -z "${QI_SURFACES:-}"
        if [[ $QI_IDLE == connected ]]; then test -x "${QI_VIRTUAL:-}"; else test -z "${QI_VIRTUAL:-}"; fi
        cp "$(dirname "$0")"/gaming-idle-shell.{qml,py} "$home/"
        echo "$QI_IDLE" >"$home/idle"
    fi
    if [[ ${QI_SURFACES:-} == *measure* ]]; then
        cp "$(dirname "$0")/gaming-frames.py" "$home/"
    fi
    if [[ ${QI_SURFACES:-} == *shopTransfer* ]]; then
        cp "$(dirname "$0")/fixtures/shop_local.py" "$home/"
        if [[ $QI_SURFACES == *shopTransferList* || $QI_SURFACES == *shopTransferOverlay* ]];then
            cp "$(dirname "$0")/fixtures/queue_gallery.py" "$home/"
        fi
    fi
    if [[ ${QI_SURFACES:-} == *boardHome* ]]; then
        py=$(sed -n 's|.*command:\["\([^"]*\)".*tahoedock/game_social.py.*|\1|p' "$source_tree/GameCommunity.qml")
        env -i HOME="$home" PATH="$PATH" QUICKINTOSH_ISOLATED=1 "$py" -B "$(dirname "$0")/fixtures/social_gallery.py" "$home/ui"
    fi
    if [[ ${QI_SURFACES:-} == *tuneMusic* ]]; then
        py=$(sed -n 's|.*command:\["\([^"]*\)".*tahoedock/music_library.py.*|\1|p' "$source_tree/GameAudio.qml")
        env -i HOME="$home" PATH="$PATH" QUICKINTOSH_ISOLATED=1 "$py" -B "$(dirname "$0")/fixtures/music_collection.py" \
            "$home/ui" "${QI_ALBUMS:?}"
    fi
    if [[ ${QI_SURFACES:-} == *prefOutputs* ]]; then
        mkdir -pm700 "$home/display-tools"
        install -m700 "$(dirname "$0")/fixtures/gaming_display.py" "$home/display-tools/hyprctl"
    fi
    if [[ ${QI_SURFACES:-} == *radioOpen* || ${QI_SURFACES:-} == *joinSearch* ]]; then
        cp "$(dirname "$0")/fixtures/gaming_network.py" "$home/"
        mkdir -p "$home/radio-tools"
        install -m700 "$(dirname "$0")/fixtures/gaming-nmcli.sh" "$home/radio-tools/nmcli"
        sed -n 's|.*command:\["\([^"]*\)".*game_network.py.*|\1|p' "$source_tree/GameConnections.qml" >"$home/radio-python"
    fi
    if [[ ${QI_SURFACES:-} == *musicPanel* ]]; then
        cp "$(dirname "$0")/fixtures/mpris_player.py" "$home/"
        if [[ ${QI_SURFACES:-} == *musicPanelScene* ]]; then
            mkdir "$home/albums"
            for album in midnight currents depression discovery; do
                cp "${QI_ALBUMS:?}/$album.jpg" "$home/albums/"
            done
        fi
        # The source tree's media worker already ships Gio.
        sed -n "s|.*id:worker;command:\\['\\([^']*\\)'.*|\\1|p" "$source_tree/services/ShelfState.qml" |head -1 >"$home/music-python"
    fi
    if [[ -n ${QI_SURFACES:-} ]]; then cp "$(dirname "$0")/gaming-surfaces.qml" "$home/ui/"; fi
    if [[ ${QI_SURFACES:-} == *anotherGame* || ${QI_SURFACES:-} == *deskGame* || ${QI_SURFACES:-} == *streamPick* || ${QI_SURFACES:-} == *keyNavMove* ]]; then cp "$(dirname "$0")/fixtures/gaming_seat.py" "$home/"; fi
    render=(WLR_RENDERER=pixman LIBGL_ALWAYS_SOFTWARE=1)
    if [[ ${QI_RENDER:-} == gles2 ]]; then
        render=(WLR_RENDERER=gles2 QSG_INFO=1)
    fi
    env -i QUICKINTOSH_ISOLATED=1 QI_SURFACES="${QI_SURFACES:-}" QI_VIRTUAL="${QI_VIRTUAL:-}" QI_MODE="${QI_MODE:-1100x720}" QI_SCALE="${QI_SCALE:-1}" QI_EXTENDED="${QI_EXTENDED:-0}" QI_TEST_LANG="${4:-en}" QI_COMPILE="${QI_COMPILE:-0}" QI_FAST_CHECK="${QI_FAST_CHECK:-0}" QI_SHOTS="${QI_SHOTS:-1}" QI_SHOTS_FOR="${QI_SHOTS_FOR:-}" QI_RECORD="${QI_RECORD:-1}" \
        HOME="$home" XDG_RUNTIME_DIR="$home/run" PATH="$bundle/runtime/bin:$PATH" \
        USER=test LANG=C.UTF-8 TMPDIR="$home" DBUS_SYSTEM_BUS_ADDRESS=unix:path="$home/no-system" \
        WLR_BACKENDS=headless "${render[@]}" QT_QPA_PLATFORM=wayland \
        dbus-run-session -- bash "$0" --private "$bundle" "$out"
    exit
fi
bundle=$2 out=$3
cd "$HOME"
echo "output * mode $QI_MODE scale $QI_SCALE" >sway.conf
echo 'for_window [app_id="org.quickintosh.Settings"] floating enable, move position center' >>sway.conf
if [[ -d covers ]];then echo 'default_border none' >>sway.conf;fi
if [[ $QI_SURFACES == *anotherGame* || $QI_SURFACES == *deskGame* || $QI_SURFACES == *streamPick* ]];then
    # The production compositor keeps each game on its own workspace.
    echo 'seat seat0 fallback true' >>sway.conf
    echo 'focus_on_window_activation focus' >>sway.conf
    echo 'assign [app_id="org.example.OtherGame"] workspace 2' >>sway.conf
    echo 'for_window [app_id="org.example.OtherGame"] focus' >>sway.conf
fi
mkdir -p .config/quickintosh/core
if [[ $QI_SURFACES == *tuneApps* ]]; then
    mkdir -p .local/share/applications
    cat > .local/share/applications/QuickGamingExample.desktop <<EOF
[Desktop Entry]
Name=River demo
Type=Application
Exec=$(type -P true)
Categories=Utility;
EOF
fi
if [[ $QI_SURFACES == *chooseMedia* ]]; then
    mkdir -p .local/share/applications
    cat > .local/share/applications/QuickintoshPlayer.desktop <<EOF
[Desktop Entry]
Name=Quickintosh Video
Type=Application
Exec=$(type -P true)
Categories=AudioVideo;Player;
EOF
fi
if [[ $QI_SURFACES == *audioList* || $QI_SURFACES == *prefSound* || $QI_SURFACES == *videoSoundOn* || $QI_SURFACES == *blueAudio* ]]; then
    mkdir -p .config/pipewire/pipewire.conf.d
    cat >.config/pipewire/pipewire.conf.d/virtual.conf <<'AUDIO'
context.spa-libs = { audiotestsrc = audiotestsrc/libspa-audiotestsrc }
context.objects = [
 { factory = adapter args = {
    factory.name = support.null-audio-sink node.name = virtual-headphones
    node.description = "Studio Headphones" media.class = Audio/Sink audio.position = [ FL FR ]
 } }
 { factory = adapter args = {
    factory.name = support.null-audio-sink node.name = virtual-speakers
    node.description = "Living Room" media.class = Audio/Sink audio.position = [ FL FR ]
 } }
 { factory = adapter args = {
    factory.name = audiotestsrc node.name = virtual-microphone
    node.description = "Studio Microphone" media.class = Audio/Source audio.position = [ FL FR ]
 } }
]
AUDIO
    if [[ $QI_SURFACES == *blueAudio* ]]; then
        cat >.config/pipewire/pipewire.conf.d/blue.conf <<'AUDIO'
context.objects = [
 { factory = adapter args = {
    factory.name = support.null-audio-sink node.name = bluez_output.02_00_00_00_10_02.1
    node.description = "Studio" media.class = Audio/Sink priority.session = 1 audio.position = [ FL FR ]
 } }
 { factory = adapter args = {
    factory.name = audiotestsrc node.name = bluez_input.02_00_00_00_10_02.0
    node.description = "Studio" media.class = Audio/Source priority.session = 1 audio.position = [ FL FR ]
 } }
 { factory = adapter args = {
    factory.name = support.null-audio-sink node.name = bluez_output.02_00_00_00_10_02A.1
    node.description = "Studio" media.class = Audio/Sink priority.session = 3 audio.position = [ FL FR ]
 } }
]
AUDIO
    fi
fi
pipewire >"$out/pipewire.log" 2>&1 &
audio=$!
if [[ $QI_SURFACES == *audioList* || $QI_SURFACES == *prefSound* || $QI_SURFACES == *videoSoundOn* || $QI_SURFACES == *blueAudio* ]]; then
    for i in {1..100}; do [[ -S $XDG_RUNTIME_DIR/pipewire-0 ]] && break; sleep .1; done
    test -S "$XDG_RUNTIME_DIR/pipewire-0"
    wireplumber -p policy >"$out/policy.log" 2>&1 &
    policy=$!
fi
sway -c "$HOME/sway.conf" >"$out/sway.log" 2>&1 &
pid=$!
stop_recorder() {
    [[ -n ${recorder:-} ]] || return 0
    # A cold encoder can still be setting up signal handlers after the
    # transition. Never block teardown of the private display on an encoder.
    local child=$recorder attempt
    unset recorder
    for attempt in {1..50}; do
        if ! kill -0 "$child" 2>/dev/null; then wait "$child"; return; fi
        if (( attempt == 1 || attempt == 16 )); then kill -INT "$child" 2>/dev/null || true; fi
        sleep .1
    done
    kill -KILL "$child" 2>/dev/null || true
    wait "$child" 2>/dev/null || true
    echo "Private recording did not finalize in time" >&2
    return 1
}
stop_private_processes() {
    # Only children of this private test shell. Let Qt save preferences while
    # the temporary HOME, Wayland display and session bus are still available.
    local child
    stop_recorder || true
    if [[ -f "$HOME/stream_window.py" ]];then echo close >"$HOME/stream-state";fi
    for child in ${network_pid:-} ${network_bus_pid:-} ${shop_pid:-} ${seat_pid:-} ${desktop_pid:-} ${live_pid:-} ${settings:-} ${shell:-} ${music_pid:-} ${bus_pid:-} ${fixture_pid:-} ${tone_pid:-} ${pulse_pid:-} ${policy:-} "$audio" "$pid"; do
        kill "$child" 2>/dev/null || true
        wait "$child" 2>/dev/null || true
    done
}
trap stop_private_processes EXIT
if [[ -s radio-python ]]; then
    [[ $WLR_BACKENDS == headless && $XDG_RUNTIME_DIR == "$HOME/run" && ( $HOME == /tmp/qi-review-gaming-* || $HOME == /dev/shm/qi-review-gaming-* ) ]]
    export PATH="$HOME/radio-tools:$PATH" DBUS_SYSTEM_BUS_ADDRESS="unix:path=$HOME/radio-bus"
    dbus-daemon --session --nofork --address="$DBUS_SYSTEM_BUS_ADDRESS" >"$out/radio-bus.log" 2>&1 &
    network_bus_pid=$!
    for i in {1..100}; do [[ -S $HOME/radio-bus ]] && break; sleep .05; done
    "$(cat radio-python)" -B gaming_network.py >"$out/radio.log" 2>&1 &
    network_pid=$!
    for i in {1..100}; do [[ -f radio-ready ]] && break; sleep .05; done
    test -f radio-ready || { cat "$out/radio.log";exit 1; }
fi
if [[ $QI_SURFACES == *videoPicker* ]]; then mkdir -p "$HOME/Vídeos de teste"; fi
if [[ $QI_SURFACES == *videoSoundOn* || $QI_SURFACES == *prefMixer* ]]; then
    [[ $WLR_BACKENDS == headless && $XDG_RUNTIME_DIR == "$HOME/run" ]]
    pipewire-pulse >"$out/pulse.log" 2>&1 &
    pulse_pid=$!
    for i in {1..120};do [[ -S "$XDG_RUNTIME_DIR/pulse/native" ]] && break;sleep .05;done
    test -S "$XDG_RUNTIME_DIR/pulse/native"
    export PULSE_SERVER="unix:$XDG_RUNTIME_DIR/pulse/native"
    for i in {1..120};do pactl list short sinks | grep -q virtual-speakers && break;sleep .05;done
    pactl set-default-sink virtual-speakers
    if [[ $QI_SURFACES == *prefMicMute* ]];then
        pactl list short sources >"$out/sources.log"
        pactl set-default-source virtual-microphone
    fi
    ffmpeg -nostdin -loglevel error -f lavfi -i "sine=f=440:d=150" -ac 2 -ar 48000 -threads 1 "$HOME/audio-test.wav"
    paplay --client-name="Studio" --device=virtual-speakers "$HOME/audio-test.wav" >"$out/tone.log" 2>&1 &
    tone_pid=$!
fi
if [[ $QI_SURFACES == *shopTransfer* ]]; then
    command -v aria2c >/dev/null
    python3 -B "$HOME/shop_local.py" &
    shop_pid=$!
    for i in {1..80};do [[ -s shop-url ]] && break;sleep .05;done
    test -s shop-url
    export QI_QUEUE_LINK="$(cat shop-url)"
    if [[ -f queue_gallery.py ]];then python3 -B queue_gallery.py;fi
fi
export WAYLAND_DISPLAY=wayland-1
for i in {1..100}; do [[ -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]] && break; sleep .1; done
test -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY"
if [[ -f $HOME/gaming_seat.py ]];then
    seat_args=()
    if [[ $QI_SURFACES == *streamPick* || $QI_SURFACES == *keyNavMove* ]];then seat_args+=(--keyboard);fi
    python3 -B "$HOME/gaming_seat.py" "${seat_args[@]}" &
    seat_pid=$!
fi
if [[ $QI_SURFACES == *prefOutputs* ]]; then
    [[ $WLR_BACKENDS == headless && $XDG_RUNTIME_DIR == "$HOME/run" && -z ${HYPRLAND_INSTANCE_SIGNATURE:-} ]]
    export PATH="$HOME/display-tools:$PATH"
    [[ $(type -P hyprctl) == "$HOME/display-tools/hyprctl" ]]
fi
if [[ $QI_SURFACES == *saveCapture* ]]; then
    # Translate just the two read-only geometry queries on this Sway display.
    # The capture worker, grim, Wayland clipboard and PNG encoder stay real.
    mkdir -p "$HOME/bin"
    cat >"$HOME/bin/hyprctl" <<'GEOMETRY'
#!/usr/bin/env bash
[[ $WLR_BACKENDS == headless && $WAYLAND_DISPLAY == wayland-1 && $XDG_RUNTIME_DIR == "$HOME/run" ]] || exit 2
case "$*" in
    'monitors -j') printf '[{"name":"HEADLESS-1","x":0,"y":0,"focused":true,"width":%d,"height":%d,"scale":%s}]\n' "${QI_MODE%x*}" "${QI_MODE#*x}" "$QI_SCALE" ;;
    'cursorpos -j') echo '{"x":1,"y":1}' ;;
    '-j --batch activewindow;monitors') echo '{}[]' ;;
    'activewindow -j'|'-j activewindow') echo '{}' ;;
    'clients -j'|'-j clients') echo '[]' ;;
    *) exit 1 ;;
esac
GEOMETRY
    chmod 700 "$HOME/bin/hyprctl"
    export PATH="$HOME/bin:$PATH"
fi
if [[ -d "$HOME/stream-tools" ]]; then export PATH="$HOME/stream-tools:$PATH"; fi
source <(grep -E "^export (QML_IMPORT_PATH|QT_PLUGIN_PATH)=" "$bundle/runtime/bin/quickintosh")
if [[ -n $QI_VIRTUAL ]]; then
    touch "$XDG_RUNTIME_DIR/fixture"
    args=(--ui)
    if [[ -f gaming-frames.py ]]; then args+=(--measure);fi
    if [[ $QI_SURFACES != *guideIdle* ]]; then
        "$QI_VIRTUAL" "${args[@]}" >"$out/virtual.log" 2>&1 &
        fixture_pid=$!
        for i in {1..100}; do [[ -S "$XDG_RUNTIME_DIR/qi-pads-wayland-1" ]] && break; sleep .1; done
        test -S "$XDG_RUNTIME_DIR/qi-pads-wayland-1"
    fi
fi
cat >ui/check.qml <<'QML'
import Quickshell
import Quickshell.Io
import QtQuick
import qs.services
import qs.ui.topbar.statusarea.spotlight as Spotlight
ShellRoot {
    id: probeRoot
    property bool requestedPlay:false
    property string editedName:""
    property bool enabledManaged:false
    property bool fallbackStarted:false
    property double priorRecent:0
    Component.onCompleted: {
        for (const filename of ["shell.qml","settings.qml","ui/widgets/types/ControllerBatteries.qml"]) {
            const component = Qt.createComponent(Qt.resolvedUrl(filename))
            if (component.status !== Component.Ready) console.error(filename, component.errorString())
        }
    }
    Gaming { id: gaming; active: true; locked: false }
    Spotlight.SpotlightCategoryGrid {
        id: launchpad
        width: 360; height: 240
        items: [{name:"A",_category:"a"},{name:"B",_category:"b"}]
        categoryOrder: ["a","b"]
        mode: "apps"
        fontFamily: "Sans"
        fontFamilyMedium: "Sans"
    }
    IpcHandler {
        target: "probe"
        function open(page: string): string {
            if (!Controllers.connected || !I18n.ready || I18n.lang !== Quickshell.env("QI_TEST_LANG")) return "waiting"
            if (page==="fixture" && Quickshell.env("QI_VIRTUAL")) {
                if(!gaming.padPanel || Controllers.pad?.origin!=="SDL Virtual" || !Controllers.pressed[0] || !(Controllers.axes[0]>.3)) return "waiting"
                if(gaming.padPanel.section!=="test") {gaming.padPanel.select(Controllers.deviceId);gaming.padPanel.open("test")}
                return page
            }
            if(page==="multi") {
                if(Controllers.devices.length!==4) return "waiting"
                gaming.padPanel.section="overview"
                return page
            }
            if(page==="settings") {
                Controllers.open("")
                return "settings"
            }
            if(["device","buttons","advanced","feedback","profiles","navigation","access","setup","lighting","motion"].includes(page)) {
                if(!gaming.padPanel || !Controllers.pad) return "waiting"
                gaming.padPanel.open(page)
                return page
            }
            if (page === "fixture") {
                Controllers.backendDevices = [{id:100,player:1,name:"SDL Virtual Gamepad",family:"Xbox",battery:72,
                    buttons:[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14],axes:[0,1,2,3,4,5],threshold:58,connection:""}]
                Controllers.read(JSON.stringify({version:1,type:"telemetry",id:100,axes:[.4,-.8,0,0,.6,0],adjusted:[.35,-.74,0,0,.6,0],gyro:[],touch:[]}))
                Controllers.read(JSON.stringify({version:1,type:"input",button:0,down:true,id:100}))
                gaming.padPanel.select(Controllers.deviceId)
                gaming.padPanel.open("test")
                return Controllers.pressed[0] ? "fixture" : "failed"
            }
            if (page==="details") {
                if (!gaming.browser || gaming.browser.busy) return "waiting"
                if (!gaming.browser.editing) {
                    probeRoot.editedName=gaming.browser.release?.name || ""
                    Controllers.action(6,1)
                    return "waiting"
                }
                return gaming.browser.editor.game?.uid==="manual:0" && !!probeRoot.editedName &&
                    gaming.browser.editor.game?.name===probeRoot.editedName?"details":"failed"
            }
            if(page==="mapping") {
                if(!gaming.browser?.editing) return "waiting"
                if(!probeRoot.enabledManaged) {
                    probeRoot.enabledManaged=true
                    const editor=gaming.browser.editor
                    editor.switchSection(2)
                    editor.routePanel.managed=true
                    editor.routePanel.selected="button:South"
                    editor.routePanel.put("key:Space")
                    editor.focusById("output")
                    if (editor.sheet.selected?.id!=="output")return "failed"
                }
                return page
            }
            if(page==="testplay") {
                if(!gaming.browser || gaming.browser.busy) return "waiting"
                if(!probeRoot.requestedPlay) {
                    probeRoot.requestedPlay=true
                    if(gaming.browser.game?.uid!=="manual:0") return "failed"
                    Controllers.action(0,1)
                }
                if(gaming.browser?.blocked) return page
                return "waiting"
            }
            if(page==="returned") {
                if(!probeRoot.fallbackStarted) {
                    probeRoot.priorRecent=gaming.browser.game.recent
                    probeRoot.fallbackStarted=true
                    Controllers.action(0,1)
                    return "waiting"
                }
                if(gaming.starting || !gaming.browser || gaming.browser.busy) return "waiting"
                return !gaming.browser.failed && !gaming.browser.blocked && gaming.browser.game?.uid==="manual:0" &&
                    gaming.browser.tab===1 && gaming.browser.game?.recent===probeRoot.priorRecent ? page:"waiting"
            }
            if (page==="save") {
                if (gaming.browser.busy) return "waiting"
                if (gaming.browser.editing) {
                    if (gaming.browser.editor.failed) return "failed"
                    Controllers.action(6,1)
                    Controllers.action(0,1)
                    return "waiting"
                }
                return gaming.browser.game?.uid==="manual:0" && gaming.browser.game?.name===probeRoot.editedName ? "save":"failed"
            }
            if (page==="allgames") {
                if (gaming.browser.editing) Controllers.action(1,1)
                if (gaming.browser.tab===0) Controllers.action(10,1)
                return gaming.browser.tab===1 && gaming.browser.filtered.length>=7 ? "allgames":"failed"
            }
            if (page === "keyboard") {
                Controllers.action(3,1)
                Controllers.action(0,1)
                return gaming.keyboard && gaming.search === "A" ? "keyboard" : "failed"
            }
            if (page === "preferences") {
                if(!gaming.padPanel || !Controllers.pad) return "waiting"
                gaming.padPanel.open("general")
                return "preferences"
            }
            if (page === "locked") {
                launchpad.navigatePad(14)
                launchpad.navigatePad(14)
                if (launchpad.padIndex!==1) return "failed"
                launchpad.navigatePad(10)
                if (launchpad.activeCategory!=="a") return "failed"
                gaming.locked = true
                Controllers.open("library")
                return Controllers.page === "" ? "locked" : "failed"
            }
            Controllers.open(page)
            return Controllers.page
        }
    }
}
QML
if [[ -n $QI_SURFACES ]]; then
    mkdir -p .config/quickintosh/rosa
    echo '{"style":{"enabled":true,"where":"all","srcPeri":true,"autoWide":false,"dwellMs":12000,"sfx":false}}' >.config/quickintosh/rosa/island.json
    mv ui/gaming-surfaces.qml ui/check.qml
    unlink ui/services
    mkdir ui/services
    ln -s "$(dirname "$(readlink ui/Gaming.qml)")"/services/* ui/services/
    if [[ $QI_SURFACES == *guideIdle* ]]; then
        test -x "$QI_VIRTUAL"
        sed -i 's|^        command: \[".*/[^"]*"\]$|        command: [Quickshell.env("QI_VIRTUAL"),"--ui"]|' ui/services/Controllers.qml
    fi
    sed -i 's/readonly property var registry: ControllerPower/property var testRegistry: null\n    readonly property var registry: testRegistry || ControllerPower/' ui/services/Controllers.qml
fi
if [[ -f idle ]]; then
    if [[ $(cat idle) == baseline ]]; then
        sed '/BEGIN GAMING/,/END GAMING/d' gaming-idle-shell.qml >ui/check.qml
    else
        cp gaming-idle-shell.qml ui/check.qml
        if [[ $(cat idle) == connected ]]; then echo + >>"$XDG_RUNTIME_DIR/fixture";fi
    fi
fi
if [[ -f music-python ]]; then
    [[ ( $HOME = /tmp/qi-review-gaming-* || $HOME = /dev/shm/qi-review-gaming-* ) && $XDG_RUNTIME_DIR = "$HOME/run" && $WLR_BACKENDS = headless ]]
    export DBUS_SESSION_BUS_ADDRESS="unix:path=$HOME/music-bus"
    dbus-daemon --session --nofork --address="$DBUS_SESSION_BUS_ADDRESS" >"$out/music-bus.log" 2>&1 &
    bus_pid=$!
    for i in {1..60}; do [[ -S "$HOME/music-bus" ]] && break; sleep .1; done
    test -S "$HOME/music-bus"
    : >"$out/music.log"
    QA_MEDIA_ART="file://$HOME/ui/assets/wallpapers/jonatan.jpg" \
        QA_MEDIA_ART_SECOND="file://$HOME/ui/assets/wallpapers/daniel-leone.jpg" \
        QA_MEDIA_IDENTITY="Quickintosh" QA_MEDIA_GAMING=1 \
        "$(cat music-python)" mpris_player.py "$out/actions.jsonl" >"$out/music.log" 2>&1 &
    music_pid=$!
    for i in {1..100}; do grep -q MPRIS_QA_READY "$out/music.log" && break; sleep .1; done
    grep -q MPRIS_QA_READY "$out/music.log" || { cat "$out/music.log";exit 1; }
fi
timeout 240 qs -p "$HOME/ui/check.qml" >"$out/qs.log" 2>&1 &
shell=$!
if [[ -f idle ]]; then
    count=0
    if [[ $(cat idle) == connected ]]; then count=1;fi
    for i in {1..100};do
        kill -0 "$shell"
        state=$(qs -p "$HOME/ui/check.qml" ipc call probe status 2>/dev/null || true)
        if [[ $state =~ ^[1-9][0-9]*,$count$ ]]; then break;fi
        [[ $state != unexpected ]]
        sleep .25
    done
    [[ $i -lt 100 ]]
    python3 gaming-idle-shell.py "$(cat idle)" "${state%,*}" |tee "$out/stats.json"
    if grep -E 'ERROR|CRITICAL|ReferenceError|TypeError|Binding loop' "$out/qs.log"; then exit 1; fi
    exit
fi
if [[ $QI_COMPILE == 1 ]]; then
    for i in {1..100}; do
        kill -0 "$shell"
        if grep -q "Configuration Loaded" "$out/qs.log"; then break; fi
        sleep .15
    done
    [[ $i -lt 100 ]]
    if grep -E "ERROR|CRITICAL|ReferenceError|TypeError|Binding loop" "$out/qs.log";then exit 1;fi
    exit
fi
screens=(library details)
if [[ $QI_EXTENDED == 1 ]]; then screens+=(mapping save testplay returned); else screens+=(save); fi
screens+=(allgames keyboard controllers fixture preferences)
if [[ $QI_EXTENDED == 1 ]]; then
    screens+=(device buttons feedback lighting motion profiles navigation access advanced setup)
    if [[ -n $QI_VIRTUAL ]]; then screens+=(multi settings); fi
fi
screens+=(overlay locked)
if [[ -n $QI_SURFACES ]]; then read -ra screens <<< "$QI_SURFACES"; fi
fixture_keys() {
    local command
    for command in "$@";do echo "$command" >>"$XDG_RUNTIME_DIR/fixture"; sleep .24;done
}
capture_step() {
    [[ $QI_SHOTS == 1 || " $QI_SHOTS_FOR " == *" $1 "* ]]
}
for screen in "${screens[@]}"; do
    case $screen in
        cardAsk)
            if [[ $QI_RECORD == 1 ]]; then
                [[ $WLR_BACKENDS == headless && $WAYLAND_DISPLAY == wayland-1 && $XDG_RUNTIME_DIR == "$HOME/run" ]]
                wf-recorder -o HEADLESS-1 --no-dmabuf -D -r 30 -c libx264 -x yuv420p -p threads=2 -p preset=ultrafast -p crf=17 -f "$out/cards.mkv" >"$out/recorder.log" 2>&1 &
                recorder=$!
                sleep 1.46
                kill -0 "$recorder"
            fi
            ;;
        streamPlay) echo playing > "$HOME/stream-state" ;;
        streamBlocked|streamReopen)
            echo playing > "$HOME/stream-state"
            echo G >> "$XDG_RUNTIME_DIR/fixture"
            sleep 1.6
            echo H >> "$XDG_RUNTIME_DIR/fixture"
            ;;
        streamStale) touch "$HOME/stream-hold-metrics" ;;
        streamFresh) unlink "$HOME/stream-hold-metrics" ;;
        streamMenu|streamAgain)
            echo released > "$HOME/stream-state"
            ;;
        streamDrop) echo drop > "$HOME/stream-state" ;;
        streamLeft)
            echo '<' >> "$XDG_RUNTIME_DIR/fixture";sleep .17;echo '.' >> "$XDG_RUNTIME_DIR/fixture"
            ;;
        streamShelf|streamResume)
            echo a >> "$XDG_RUNTIME_DIR/fixture";sleep .16;echo b >> "$XDG_RUNTIME_DIR/fixture"
            ;;
        streamDone) echo close > "$HOME/stream-state" ;;
        attachLive|deskGame)
            [[ $WLR_BACKENDS == headless && $WAYLAND_DISPLAY == wayland-1 && $XDG_RUNTIME_DIR == "$HOME/run" ]]
            presentation=(--fullscreen)
            if [[ $screen == deskGame ]];then presentation=();fi
            mpv --no-config --vo=wlshm --wayland-app-id=org.example.LiveGame "${presentation[@]}" --no-audio --no-osc --no-input-default-bindings --loop-file=inf --image-display-duration=inf --vd-lavc-threads=1 "$HOME/live.webp" >"$out/live.log" 2>&1 &
            live_pid=$!
            ;;
        deskExtra)
            [[ $WLR_BACKENDS == headless && $WAYLAND_DISPLAY == wayland-1 && $XDG_RUNTIME_DIR == "$HOME/run" ]]
            mpv --no-config --vo=wlshm --wayland-app-id=org.example.OtherGame --no-audio --no-osc --no-input-default-bindings --image-display-duration=inf "$HOME/live.webp" >"$out/sheet.log" 2>&1 &
            desktop_pid=$!
            ;;
        deskExtraGone)
            kill "$desktop_pid"
            wait "$desktop_pid" || true
            unset desktop_pid
            ;;
        deskApp)
            [[ $WLR_BACKENDS == headless && $WAYLAND_DISPLAY == wayland-1 && $XDG_RUNTIME_DIR == "$HOME/run" ]]
            mpv --no-config --vo=wlshm --wayland-app-id=org.example.Spreadsheet --no-audio --no-osc --no-input-default-bindings --image-display-duration=inf "$HOME/live.webp" >"$out/sheet.log" 2>&1 &
            desktop_pid=$!
            ;;
        deskLibrary)
            [[ $WLR_BACKENDS == headless && $XDG_RUNTIME_DIR == "$HOME/run" && $WAYLAND_DISPLAY == wayland-1 ]]
            kill -0 "$live_pid" && kill -0 "$desktop_pid"
            ;;
        awardLive)
            printf '[{"name":"Horizonte","id":"sun","achieved":1}]' >"$HOME/award-update"
            mv "$HOME/award-update" "$HOME/local-test.json"
            ;;
        awardNoCopy|awardCopied)
            [[ $HOME == /tmp/qi-review-gaming-* || $HOME == /dev/shm/qi-review-gaming-* ]]
            if [[ $screen == awardNoCopy ]];then
                test ! -d "$HOME/.local/state/quickintosh/players/backups"
                printf 'two' >"$HOME/game-data/current"
            fi
            ;;
        prefMixerGone)
            # End only the tone we started inside this private PipeWire graph.
            kill "$tone_pid"
            wait "$tone_pid" || true
            unset tone_pid
            ;;
        attachEnded)
            kill "$live_pid"
            wait "$live_pid" || true
            unset live_pid
            ;;
        socialChanged)
            [[ $HOME == /tmp/qi-review-gaming-* || $HOME == /dev/shm/qi-review-gaming-* ]]
            printf '%s\n' '[{"name":"Horizonte","achieved":1},{"name":"Mirante","achieved":1},{"name":"Uma nova trilha","achieved":0}]' >"$HOME/next-awards.json"
            mv "$HOME/next-awards.json" "$HOME/example-awards.json"
            ;;
        mailBatch)
            for n in {1..7}; do notify-send -a Quickintosh -t 0 "Notification $n" "Local test"; done
            ;;
        mailShift|mailNew|mailArrive|mailDuring)
            notify-send -a Quickintosh -t 0 "Latest notification" "$screen"
            ;;
        keysSilence|inboxPanel)
            notify-send -a Quickintosh -t 0 "Captura salva" "A imagem foi salva na pasta Capturas."
            notify-send -a Música -t 0 "Sua playlist está pronta" "Ouça as faixas salvas mesmo sem conexão."
            notify-send -a QuickGaming -t 0 "Download concluído" "O jogo está disponível na biblioteca."
            ;;
        musicDone)
            if [[ $QI_SURFACES == *mappedNext* ]]; then
                for action in Next Previous;do [[ $(grep -c "\"method\": \"$action\"" "$out/actions.jsonl") == 2 ]];done
            fi
            for action in Next Previous GoTo RemoveTrack; do grep -q "\"method\": \"$action\"" "$out/actions.jsonl"; done
            grep -qE '"method": "(SetPosition|Seek)"' "$out/actions.jsonl"
            ;;
        shortcuts|compactPad|timingPad) fixture_keys + ;;
        liveAxes) fixture_keys t a ;;
        guideIdle)
            for i in {1..150};do [[ -S "$XDG_RUNTIME_DIR/qi-pads-wayland-1" ]] && break;sleep .1;done
            test -S "$XDG_RUNTIME_DIR/qi-pads-wayland-1"
            sleep .65
            fixture_keys +
            ;;
        guide) fixture_keys G H ;;
        guideHold|quickSearchLaunch)
            [[ $WLR_BACKENDS == headless && $WAYLAND_DISPLAY == wayland-1 && $XDG_RUNTIME_DIR == "$HOME/run" ]]
            if [[ $QI_RECORD == 1 ]]; then
                wf-recorder -o HEADLESS-1 --no-dmabuf -D -r 30 -c libx264 -x yuv420p -p threads=2 -p preset=ultrafast -p crf=17 -f "$out/intro.mkv" >"$out/recorder.log" 2>&1 &
                recorder=$!
                sleep .35
            fi
            if [[ $screen == guideHold ]]; then fixture_keys G; sleep .94; fixture_keys H; fi
            ;;
        padEvents|diagHistory) fixture_keys x z ;;
        stickDevice|stickGeneral|stickSetup|stickNext) fixture_keys a b ;;
        stickDown|stickSample) fixture_keys y n ;;
        stickUp) fixture_keys i n ;;
        stickScroll) fixture_keys j k ;;
        stickJump) fixture_keys P Q ;;
        stickBack|stickRoot|stickExit|identifyShort) fixture_keys B C ;;
        padUiDevice|padUiLayout|padUiTest|padUiTriggers|padUiFeedback|padUiPreset|padUiDesktop|padUiReview|padUiSave|padUiEdit|padUiKeep|padUiWrite) fixture_keys a b ;;
        sensorRead|sensorMeasure|sensorRetry|sensorDone) fixture_keys a b ;;
        sensorLive) fixture_keys t K ;;
        sensorReject) fixture_keys g ;;
        sensorDevice|sensorReturn|sensorCancel) fixture_keys B C ;;
        axisLeft|axisZones|axisLT) fixture_keys a b ;;
        axisLive) fixture_keys i m ;;
        axisRest) fixture_keys n o ;;
        axisTriggerIncomplete) fixture_keys P Q ;;
        axisPulse|axisTriggerPulse) fixture_keys a b ;;
        axisFeedback) fixture_keys R S ;;
        axisDiscard) fixture_keys B C ;;
        padUiSetup) fixture_keys Y Z ;;
        tuneProfileBack|padUiDiscard|padUiMap|padUiBack|padUiHome|padUiClose) fixture_keys B C ;;
        padUiBind|padUiResume) fixture_keys a b ;;
        deckGesture) fixture_keys d u a b ;;
        deckGestureBack) fixture_keys B C ;;
        padUiPreview)
            # Find the semantic action on both the prior manager and the
            # expanded action list. The actual commit is an SDL button.
            for i in {1..12}; do
                if [[ $(qs -p "$HOME/ui/check.qml" ipc call probe open padUiContext) == padUiContext ]]; then break; fi
                fixture_keys d u
            done
            fixture_keys a b ;;
        padUiButtons) fixture_keys d u a b ;;
        joinIdentify) fixture_keys x z ;;
        joinClose|joinHome) fixture_keys B C ;;
        joinRoot) fixture_keys R S ;;
        deckShow) fixture_keys + + + ;;
        deckSwap|deckModels|deckDetails|deckEdit|deckChoose|deckFormat|deckGeneral|deckPlayerList) fixture_keys a b ;;
        deckOrder|deckSetup) fixture_keys Y Z ;;
        deckButtons) fixture_keys d u a b ;;
        deckSense) fixture_keys x z x z ;;
        deckModelsNext|deckModelsLast|deckAxis|deckFeedback|deckProfiles|deckPair) fixture_keys R S ;;
        deckTransferBack|deckModelsCancel|deckOrderBack|deckReturn|deckEditBack|deckDevice|deckSetupBack|deckDiscard|deckCancel|deckListBack|deckParent|deckHome|deckClose) fixture_keys B C ;;
        deckUnplug) fixture_keys - ;;
        keepButton|keepHotplug) fixture_keys + ;;
        keepOrder) fixture_keys - ;;
        dropFocused) fixture_keys - ;;
        calibrateButtons) fixture_keys a b Y Z B C d u ;;
        stickBackHeld|identifyHold|listenHold) fixture_keys B; sleep 1.2; fixture_keys C ;;
        identifyDpad) fixture_keys d; sleep 1.2; fixture_keys u ;;
        stickGuide) fixture_keys G H ;;
        rawStart|wizardStart) fixture_keys r ;;
        wizardPair) fixture_keys 1 0 3 2 ;;
        wizardHat) fixture_keys 5 4 ;;
        wizardCancel) fixture_keys 3 2 ;;
        wizardSave) fixture_keys 1 0 ;;
        rawA|rawUndo) fixture_keys 1 0 ;;
        rawB|rawBack) fixture_keys 3 2 ;;
        rawHat) fixture_keys 5 4 ;;
        rawAxis) fixture_keys 7 6 ;;
        righttab) fixture_keys R S ;;
        gamekeys) fixture_keys Y Z a b ;;
    esac
    if [[ $screen == fixture && -n $QI_VIRTUAL ]]; then
        for command in + t a; do echo "$command" >>"$XDG_RUNTIME_DIR/fixture"; sleep .3; done
    fi
    if [[ $screen == multi ]]; then
        for command in b + + +; do echo "$command" >>"$XDG_RUNTIME_DIR/fixture"; sleep .35; done
    fi
    retries=50
    if [[ $screen == prefAutoRevert || $screen == padUiExpired ]]; then retries=96;fi
    for ((i=1;i<=retries;i++)); do
        kill -0 "$shell"
        # Lazy QML components can fail after the shell has started. Report
        # the actual parser error instead of retrying a page that cannot load.
        if (( i == 3 )) && grep -Eq 'qs:@/qs/.*\.qml:[0-9]+:[0-9]+: Type .* unavailable' "$out/qs.log"; then
            grep -E 'qs:@/qs/.*\.qml:[0-9]+:[0-9]+:' "$out/qs.log" | tail -n 10
            exit 1
        fi
        state=$(qs -p "$HOME/ui/check.qml" ipc call probe open "$screen" 2>/dev/null || true)
        if [[ $state == "$screen" ]]; then
            break
        fi
        sleep .25
    done
    if [[ $state != "$screen" ]]; then
        echo "Timeout $screen $state"
        if [[ ( $screen == two* || $screen == desk* ) && $WLR_BACKENDS == headless && $XDG_RUNTIME_DIR == "$HOME/run" ]]; then
            sock=$(find "$HOME/run" -maxdepth 1 -name 'sway-ipc*.sock' -type s -print -quit)
            if [[ -S "$sock" ]];then swaymsg -s "$sock" -t get_tree -r >"$out/tree.json";fi
        fi
        exit 1
    fi
    echo "PASS $screen"
    if [[ $screen == liveMotion ]];then sleep 5.6;fi
    if [[ $screen == clipsExported ]];then
        copy=$(find "$HOME" -maxdepth 1 -type f -name 'QG-*.mp4' -print -quit)
        [[ -n $copy ]]
        cmp "$copy" "$HOME/Videos/QuickGaming/$(basename "$copy")"
    fi
    if [[ $screen == videoQuit ]];then
        target="$HOME/Videos/QuickGaming"
        count=2
        if [[ $QI_SURFACES == *videoSoundOn* ]];then target="$HOME/Vídeos de teste";count=1;fi
        [[ $(find "$target" -name '*.mp4' -type f |wc -l) == "$count" ]]
        for movie in "$target"/*.mp4;do
            audio_codec=$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of csv=p=0 "$movie")
            if [[ $QI_SURFACES == *videoSoundOn* ]];then
                [[ $audio_codec == aac ]]
                ffmpeg -nostdin -hide_banner -threads 1 -i "$movie" -vn -af volumedetect -f null - 2>"$out/volume.log"
                awk '/max_volume:/{ok=($(NF-1)>-60)} END{exit !ok}' "$out/volume.log"
            else
                [[ -z $audio_codec ]]
            fi
            ffprobe -v error -show_entries format=duration -of csv=p=0 "$movie" >>"$out/video-durations"
            ffmpeg -nostdin -v error -threads 1 -i "$movie" -f null -
        done
    fi
    if [[ $screen == twoList || $screen == twoLeave || $screen == deskLibrary || $screen == attachLibrary && $QI_SURFACES == *anotherGame* ]];then
        # Qt needs a recent wl_seat to send wlr-foreign-toplevel activation.
        [[ $WLR_BACKENDS == headless && $XDG_RUNTIME_DIR == "$HOME/run" && ( $HOME == /tmp/qi-review-gaming-* || $HOME == /dev/shm/qi-review-gaming-* ) ]]
        sock=$(find "$HOME/run" -maxdepth 1 -name 'sway-ipc*.sock' -type s -print -quit)
        [[ -S $sock ]]
        swaymsg -s "$sock" 'seat seat0 cursor set 4 4' >/dev/null
    fi
    if [[ $QI_RECORD == 1 && ( $screen == guideHold || $screen == quickSearchLaunch ) ]]; then
        sleep .6
        stop_recorder
        test -s "$out/intro.mkv"
    fi
    if [[ $screen == card* && -n ${recorder:-} ]];then
        case $screen in
            cardAsk) sleep .94 ;;
            cardBrowse) sleep .50 ;;
            cardOther) sleep 1.48 ;;
            cardBack) sleep 1.02 ;;
            cardAgain) sleep .65;stop_recorder;test -s "$out/cards.mkv" ;;
        esac
        if capture_step "$screen";then grim "$out/$screen.png";fi
        continue
    fi
    if [[ $screen == recordOpening && $QI_RECORD == 1 ]]; then
        # Explicit QA only, strictly bound to this private headless server.
        [[ $WLR_BACKENDS == headless && $XDG_RUNTIME_DIR == "$HOME/run" && $WAYLAND_DISPLAY == wayland-1 ]]
        sleep .65
        wf-recorder --no-dmabuf -o HEADLESS-1 -r 30 -c libx264 -x yuv420p -p preset=ultrafast -p crf=16 -f "$out/opening.mkv" >"$out/recorder.log" 2>&1 &
        recorder=$!
        sleep 1.15
        kill -0 "$recorder"
        continue
    fi
    if [[ $screen == launchReturn && -n ${recorder:-} ]]; then
        sleep 1.1
        stop_recorder
        test -s "$out/opening.mkv"
    fi
    if [[ $screen == attachLive || $screen == attachAgain || $screen == twoOther || $screen == twoGames ]];then
        if capture_step "$screen"; then
            sleep .45
            grim "$out/$screen.png"
        fi
        kill -0 "$live_pid"
        continue
    fi
    if [[ $screen == returned || $screen == missingWindow || $screen == launchReturn ||
          $screen == waitReturn || $screen == launchFailed || $screen == deskExtraReady ]];then
        # A request, launcher, timeout or pre-existing window must never change recency.
        python3 - <<'PYTHON'
from pathlib import Path
import json
opened=json.loads((Path.home()/".local/state/quickintosh/games.json").read_text())["recent"]
assert opened == json.loads((Path.home()/"original-recent.json").read_text()), opened
PYTHON
    fi
    if [[ $screen == twoLeave || $screen == twoRecovered || $screen == twoAfterClose ]];then
        # Only the second title was launched from this console. Attaching
        # or switching back to the first must preserve its previous date.
        python3 - <<'PYTHON'
from pathlib import Path
import json,time
opened=json.loads((Path.home()/".local/state/quickintosh/games.json").read_text())["recent"]
before=json.loads((Path.home()/"original-recent.json").read_text())
assert opened.pop("manual:1")>time.time()-600
before.pop("manual:1",None)
assert opened == before, opened
PYTHON
    fi
    if [[ $screen == deskLibrary || $screen == deskWarning ]];then
        python3 - <<'PYTHON'
from pathlib import Path
import json,sqlite3
root=Path.home()/".local/state/quickintosh"
assert json.loads((root/"games.json").read_text())["recent"]==json.loads((Path.home()/"original-recent.json").read_text())
with sqlite3.connect(f'file:{root}/players/profiles.sqlite?mode=ro',uri=True) as db:
    assert not db.execute("select 1 from playtime where seconds>0").fetchall()
PYTHON
    fi
    if [[ $screen == draftDone ]];then
        [[ $(find "$HOME/Videos/QuickGaming" -name '*.mp4' -type f |wc -l) == 1 ]]
        [[ $(find "$HOME/.cache/quickintosh/game-capture" -name '*.ts' -type f |wc -l) == 0 ]]
        ffmpeg -v error -nostdin -threads 1 -i "$HOME/Videos/QuickGaming/"*.mp4 -f null -
    fi
    if [[ $screen == awardCopied ]];then
        [[ $(find "$HOME/.local/state/quickintosh/players/backups" -name current -type f |wc -l) == 1 ]]
        [[ $(cat "$HOME"/.local/state/quickintosh/players/backups/*/*/current) == two ]]
    fi
    if [[ $screen == socialRemove ]];then
        test -s "$HOME/example-awards.json"
        [[ $(cat "$HOME/example-data/testfile") == first ]]
    fi
    if [[ $screen == socialBackup ]];then printf 'second' >"$HOME/example-data/testfile";fi
    if [[ $screen == socialRestored ]];then [[ $(cat "$HOME/example-data/testfile") == first ]];fi
    if [[ $screen == prefRevert || $screen == prefAutoRevert || $screen == prefConfirmRate ]];then
        test ! -f display-rejected
        test ! -f "$HOME/.config/quickintosh/displays/pending.json"
        if [[ $screen == prefConfirmRate ]];then
            [[ $(cat console-test-mode) == '1920x1080@60.00' ]]
            test -s "$HOME/.config/quickintosh/displays/saved.json"
            cp modes.log "$out/modes.log"
            [[ $(wc -l <modes.log) == 5 ]]
        else
            [[ $(cat console-test-mode) == '1920x1080@120.00' ]]
            test ! -f "$HOME/.config/quickintosh/displays/saved.json"
        fi
    fi
    if [[ $screen == joinDone ]]; then
        test ! -f blue.rejected
        cp blue.actions "$out/blue.actions"
        [[ $(grep -xc 'Pair /org/bluez/hci0/dev_02_00_00_00_10_01' blue.actions) == 1 ]]
        [[ $(grep -xc 'Connect /org/bluez/hci0/dev_02_00_00_00_10_01' blue.actions) == 1 ]]
        [[ $(grep -xc 'Disconnect /org/bluez/hci0/dev_02_00_00_00_10_01' blue.actions) == 1 ]]
        # The first search starts with no SDL device and is cancelled.
        [[ $(grep -c '^StartDiscovery ' blue.actions) == 2 ]]
        [[ $(grep -c '^StopDiscovery ' blue.actions) == 2 ]]
    fi
    if [[ $screen == blueReturn ]]; then
        test ! -f blue.rejected
        cp blue.actions "$out/blue.actions"
        [[ $(grep -c '^Pair ' blue.actions) == 1 ]]
        [[ $(grep -c '^Connect ' blue.actions) == 2 ]]
        [[ $(grep -c '^Disconnect ' blue.actions) == 1 ]]
        [[ $(grep -c '^StartDiscovery ' blue.actions) == 1 ]]
        if [[ $QI_SURFACES == *blueRemoved* ]]; then
            [[ $(grep -c '^RemoveDevice ' blue.actions) == 1 ]]
        fi
        [[ $(grep -c '^StopDiscovery ' blue.actions) == 1 ]]
    fi
    if [[ $screen == radioRemoved ]]; then
        test ! -f network.rejected && test -f forgotten && test -f limited && test -f manual
        [[ $(grep -xc Delete network.actions) == 1 ]]
        [[ $(grep -xc CheckConnectivity network.actions) == 1 ]]
        cp network.actions "$out/radio.actions"
    fi
    if [[ $screen == radioVerified ]]; then
        test ! -f network.rejected && test -f connected
        [[ $(grep -xc CheckpointCreate network.actions) == 2 ]]
        [[ $(grep -xc CheckpointRollback network.actions) == 1 ]]
        [[ $(grep -xc CheckpointDestroy network.actions) == 1 ]]
        [[ $(grep -xc AddAndActivateConnection2 network.actions) == 2 ]]
        if grep -qE 'aaaaaaaa|AAAAAAAA' "$out/qs.log" "$out/radio.log"; then exit 1; fi
        cp network.actions "$out/radio.actions"
    fi
    if [[ $screen == shopExtract ]];then test -f served-range;fi
    if [[ $screen == guideIdle ]]; then continue;fi
    if [[ $screen == quickDesktop && $QI_SURFACES == *navLoadError* ]]; then
        [[ $(<"$HOME/.config/quickintosh/games.json") == "{" ]]
    fi
    if [[ $screen == locked || $screen == quickDesktop ]]; then break; fi
    if [[ $screen == save ]]; then continue; fi
    if [[ $screen == measure ]]; then
        python3 gaming-frames.py "$XDG_RUNTIME_DIR" "$out/qs.log" 100 |tee "$out/frames.json"
    fi
    if [[ $screen == saveCapture ]]; then
        test -s "$HOME/Desktop/GamingCheck.png"
        cp "$HOME/Desktop/GamingCheck.png" "$out/from-overlay.png"
        grim "$out/after-overlay.png"
        # Compare decoded pixels independently of PNG compression.
        magick "$out/from-overlay.png" -depth 8 "$HOME/button.rgb"
        magick "$out/after-overlay.png" -depth 8 "$HOME/reference.rgb"
        test -s "$HOME/button.rgb"
        cmp "$HOME/button.rgb" "$HOME/reference.rgb"
        continue
    fi
    if [[ $screen == audioList || $screen == audioChanged ]]; then
        wpctl status >"$out/$screen.status"
    fi
    if [[ $screen == settings ]]; then
        QUICKINTOSH_PAGE=controllers timeout 60 qs -p "$HOME/ui/settings.qml" >"$out/settings.log" 2>&1 &
        settings=$!
        for i in {1..120}; do
            if qs -p "$HOME/ui/settings.qml" ipc call settingsWindow state 2>/dev/null |grep -q '"page":"controllers"'; then break;fi
            sleep .25
        done
        [[ $i -lt 120 ]]
        sleep 2
        if capture_step settings; then grim "$out/settings.png"; fi
        if [[ -n $QI_SURFACES ]]; then
            fixture_keys B C Y Z a b
            sleep .3
            state=$(qs -p "$HOME/ui/settings.qml" ipc call settingsWindow state)
            echo "Settings $state"
            if capture_step settings-search; then grim "$out/settings-search.png"; fi
            [[ $state == *'"search":"A"'* ]]
            fixture_keys B C B C
        fi
        qs -p "$HOME/ui/settings.qml" ipc call settingsWindow menu close
        kill "$settings" 2>/dev/null || true
        wait "$settings" 2>/dev/null || true
        unset settings
        if grep -E 'ERROR|CRITICAL|ReferenceError|TypeError|@Controller[A-Za-z]+.qml|@Pad[A-Z][A-Za-z]+.qml' "$out/settings.log";then exit 1;fi
        continue
    fi
    if ! capture_step "$screen"; then
        # Allow an input release and page transition before the next command.
        sleep .22
        continue
    fi
    if [[ $QI_FAST_CHECK == 1 ]];then sleep .48;else sleep 2;fi
    grim "$out/$screen.png"
    if [[ $(stat -c %s "$out/$screen.png") -lt 5000 ]]; then
        sleep 3
        grim "$out/$screen.png"
        [[ $(stat -c %s "$out/$screen.png") -gt 5000 ]]
    fi
done
if grep -E 'ERROR|CRITICAL|ReferenceError|TypeError|Cannot open: .*assets/(control-gallery|icons/notch)/|Binding loop detected|@RawCalibration.qml|@Calibration.qml|@Gaming.qml|@Game[A-Za-z]+.qml|@Controller[A-Za-z]+.qml|@SpatialFocus.qml|@Pad[A-Z][A-Za-z]+.qml|@services/Controllers.qml' "$out/qs.log"; then exit 1; fi
