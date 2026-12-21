"""End-to-end check of QuickGaming loaded from the assembled shell."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

home = Path.home()
out = Path(sys.argv[1])
ui = home/"ui"
root = Path("/source")
protected = bool(os.getenv("HYPRLAND_INSTANCE_SIGNATURE"))
assert os.getenv("QUICKINTOSH_ISOLATED") == os.getenv("QI_SHELL_FIXTURE") == "1"
assert os.environ["WLR_BACKENDS"] == "headless" and not os.getenv("DISPLAY")
assert home.is_relative_to("/tmp") and not Path("/home/pg").exists()
assert os.environ["WAYLAND_DISPLAY"] == ("wayland-2" if protected else "wayland-1")
assert Path(os.environ["XDG_RUNTIME_DIR"]) == home/"run" and out.is_relative_to("/results")
assert (home/"run"/os.environ["WAYLAND_DISPLAY"]).is_socket()

# The probe uses the same page transitions and launch requests as an input event.
# No fake readiness, D-Bus response, compositor registration or program identity.
probe = """
    IpcHandler {
        target: "verification"
        function state(): string {
            const game=quickGaming, library=game.browser, panel=game.overlay
            return JSON.stringify({
                ready: appRoot.bootReady && !appRoot.startupCovered, desktop: appRoot.desktopVisible,
                hidden: !bootDesktop.item && !bootDock.item && !desktopWindows.item &&
                        !osdLoader.item && !quickNoteLoader.item && !rosaIsland.enabled,
                windows: !!desktopWindows.item, dock: !!bootDock.item,
                osd: !!osdLoader.item, island: rosaIsland.enabled, shelf: ShelfState.ready,
                queue: Object.keys(ShelfState.queueObservers).length, position: MprisState.positionWatchers,
                player: MprisState.hasPlayer, paused: !MprisState.isPlaying,
                locked: lockScreen.locked, active: game.immersive, isolated: game.isolated,
                performance: GameMode.enabled, manual: GameMode.manual,
                panelSamples:ResourcesState.panelWatchers, dashboard:ResourcesState.desktopSampling,
                fresh:ResourcesState.panelCpuReady && ResourcesState.panelMemoryReady,
                desktopTasks:ShelfState.desktopTasks, focusProbe:PrivacyPresentation.observing,
                signing:game.community.signingIn, named:!!game.community.person.name, page:Controllers.page, route:Controllers.route, section:panel?.section || "",
                // The console gradient stays visible when glass effects are
                // disabled. The separate solid flag is an accessibility choice.
                cover:!!panel?.artReady, selection:library?.release?.uid || "", panelGame:panel?.backdrop?.uid || "",
                console:!!panel?.immersive && panel.width===panel.Window.window?.width &&
                        panel.height===panel.Window.window?.height,
                plain: Theme.plainSurfaces && Theme.gameMode, tracks:panel?.subview?.tracks?.length || 0,
                windowIds:game.windows.map(w=>w.appId), overlay:!!panel, title:game.currentGame, playing:game.gameVisible, focused:game.gameFocused, fullscreen:!!game.gameHandle?.fullscreen, pending:game.starting,
                opening:game.opening, error:game.error || game.session.failed || !!library?.failed,
                choice:game.choosing, quiet:game.quietLaunch,
                artOnly:game.openingScene?.caption==="" && !!game.openingScene?.settled,
                pad:Controllers.enabled && !Controllers.locked,
                game:library?.games?.some(g=>g.uid==="manual:0") && !library.busy && !game.startingConsole && game.session.prepared || false,
                reading:NotifService.readingInGame, popups:NotifService.popupModel.count,
                unread:NotifService.unreadCount, messages:NotifService.trackedCount,
                closed:!appRoot.ccOpened && !appRoot.spotlightOpened && !appRoot.notifCenterOpened
            })
        }
        function act(name:string): void {
            if (name==="exit") quickGaming.leaveGame("")
            if (name==="back") {
                if(quickGaming.overlay) quickGaming.overlay.back()
                else quickGaming.back()
            }
            if (name==="player") {
                if(!quickGaming.community.person.name) quickGaming.community.post("update",{key:"name",value:"Alex"})
                else quickGaming.socialView.navigate(0)
            }
            if (name==="slowLaunch") quickGaming.checkHandoff()
            if (name==="quiet") SettingsPreferences.accessibility.gamingOpening=false
            if (name==="animated") SettingsPreferences.accessibility.gamingOpening=true
            if (name==="cancelLaunch") Controllers.dispatch(1,1)
            if (name==="steam") {
                const page=quickGaming.browser
                page.launch(page.games.find(g=>g.uid==="steam:291550"),true)
            }
            if (name==="launch") {
                const page=quickGaming.browser
                page.launch(page.games.find(g=>g.uid==="manual:0"),true)
            }
            if (name==="inbox" || name==="music" || name==="tools") quickGaming.overlay.openSection(name)
            if (name==="resume") quickGaming.resume()
        }
    }
"""
ui.mkdir()
for item in root.iterdir():
    if item.name!="shell.qml":
        (ui/item.name).symlink_to(item)
shell = (root/"shell.qml").read_text()
assert shell.count("id: appRoot") == 1
(ui/"shell.qml").write_text(shell.replace("id: appRoot", "id: appRoot\n"+probe))
config = home/".config/quickintosh"
(config/"core").mkdir(parents=True)
(config/"rosa").mkdir()
(home/"run/quickintosh-startup-lock").touch()
(config/"shell-config.json").write_text(json.dumps({
    "appearance":{"mode":"dark"}, "general":{"language":"pt_BR"},
    "lockscreen":{"lockAtStartup":False}, "topbar":{"notchVisible":True},
    "dockAppearance":{"enable":True}, "session":{"gameMode":False}
}))
(config/"core/settings-preferences.json").write_text(json.dumps({
    "accessibility":{"controllerNavigation":True, "gamingAlerts":False, "gamingOpening":True}
}))
(config/"rosa/island.json").write_text(json.dumps({"style":{"enabled":True,"sfx":False}}))
(home/"title.qml").write_text("""import Quickshell
import Quickshell.Io
import QtQuick
ShellRoot {
    IpcHandler { target:"title"; function done():void { Qt.quit() } }
    FloatingWindow { visible:true; color:"#338855"; implicitWidth:800;implicitHeight:560; title:"Private game" }
}
""")
(config/"games.json").write_text(json.dumps({"version":1,"manual":{"0":{
    # Sway exports only the native app ID. The protected Hyprland path
    # must recognise the process via the launch token alone.
    "application":"" if protected else "org.quickshell",
    # The wrapper exits successfully before its game client maps.
    "name":"Private game","argv":[sys.executable,"-c",
        "import subprocess,sys;subprocess.Popen(sys.argv[1:],close_fds=True)",
        sys.executable,"-c","import os,sys,time;time.sleep(.65);os.execv(sys.argv[1],sys.argv[1:])",
        shutil.which("qs"),"-p",str(home/"title.qml")],
    "cover":str(ui/"assets/wallpapers/daniel-leone.jpg")
}}}))
if protected:
    # Sandbox only. A store client exits, then two separate processes map
    # windows with a gap longer than the old 1.2 second close timeout.
    apps=home/".local/share/Steam/steamapps"
    (apps/"common/Brawlhalla").mkdir(parents=True)
    (apps/"appmanifest_291550.acf").write_text(
        '"appid" "291550" "installdir" "Brawlhalla" "StateFlags" "4" "name" "Test Steam game"')
    (home/"splash.qml").write_text((home/"title.qml").read_text().replace(
        "ShellRoot {", "ShellRoot { Timer {running:true; interval:900; onTriggered:Qt.quit()}"))
    client=home/"steam"
    client.write_text("""#!/bin/sh
test "$1" = steam://rungameid/291550 || exit 1
test -f "$HOME/start-player" || exit 0
export SteamAppId=291550
(qs -p "$HOME/splash.qml"; sleep 2; exec qs -p "$HOME/title.qml") </dev/null >/dev/null 2>&1 &
""")
    client.chmod(0o700)
    os.environ["PATH"]=str(home)+":"+os.environ["PATH"]
procs = []
main = None

def start(key, *args, **extra):
    with (out/(key+".log")).open("w") as log:
        proc = subprocess.Popen(args, stdout=log, stderr=log, env=dict(os.environ, **extra))
    procs.append(proc)
    return proc

def ipc(target, *args, path=ui/"shell.qml"):
    return subprocess.check_output(["qs","-p",str(path),"ipc","call",target,*args],
                                   text=True, stderr=subprocess.DEVNULL, timeout=8).strip()

def state():
    return json.loads(ipc("verification","state").splitlines()[-1])

def wait(label, check, seconds=35):
    end = time.monotonic()+seconds
    last = None
    while time.monotonic()<end:
        if main.poll() is not None:
            raise AssertionError(("shell exited", main.returncode, label))
        try:
            last=state()
            if check(last):
                print("PASS",label,flush=True)
                return last
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, json.JSONDecodeError, IndexError):
            pass
        time.sleep(.24)
    raise AssertionError((label,last))

def shot(name):
    time.sleep(.48)
    subprocess.run(["grim",str(out/(name+".png"))],check=True,timeout=12)

def enter():
    ipc("rice","gaming")
    view=wait("QuickGaming opens",lambda s:s["active"] and s["game"] and s["page"]=="library" and
              s["performance"] and s["closed"] and s["hidden"] and not s["shelf"] and not s["desktop"])
    if view["signing"]:
        if not view["named"]:
            ipc("verification","act","player")
            wait("player created",lambda s:s["named"])
        ipc("verification","act","player")
        wait("player chosen",lambda s:not s["signing"])
    assert view["isolated"]==protected and not view["manual"] and not view["error"],view
    assert not view["desktopTasks"] and not view["dashboard"] and not view["focusProbe"] and not view["panelSamples"],view

def leave():
    ipc("verification","act","exit")
    wait("desktop restored",lambda s:s["desktop"] and s["windows"] and s["dock"] and s["osd"] and
         s["island"] and s["shelf"] and s["desktopTasks"] and s["focusProbe"]==protected and
         not s["panelSamples"] and not s["fresh"] and not s["active"] and not s["performance"] and not s["page"] and s["closed"])

try:
    os.environ["DBUS_SESSION_BUS_ADDRESS"]="unix:path=/tmp/qi-review-shell"
    bus=start("session-bus","dbus-daemon","--session","--nofork","--address="+os.environ["DBUS_SESSION_BUS_ADDRESS"])
    for _ in range(120):
        if Path("/tmp/qi-review-shell").is_socket():
            break
        time.sleep(.1)
    assert bus.poll() is None and Path("/tmp/qi-review-shell").is_socket()
    start("pipewire","pipewire")
    worker = re.search(r"id:worker;command:\['([^']+)'",(root/"services/ShelfState.qml").read_text())[1]
    start("mpris",worker,"/checks/fixtures/mpris_player.py",str(out/"actions.jsonl"),
          QA_MEDIA_ART=(ui/"assets/wallpapers/jonatan.jpg").as_uri(),
          QA_MEDIA_ART_SECOND=(ui/"assets/wallpapers/daniel-leone.jpg").as_uri(),
          QA_MEDIA_IDENTITY="Quickintosh",QA_MEDIA_GAMING="1")
    main=start("application","qs","-p",str(ui/"shell.qml"))
    view=wait("desktop ready",lambda s:s["ready"] and s["desktop"] and s["windows"] and s["dock"] and
              s["player"] and s["shelf"] and s["pad"],60)
    assert view["island"] and not view["manual"] and not view["performance"],view
    assert view["desktopTasks"] and view["focusProbe"]==protected and not view["panelSamples"],view
    ipc("rice","controlCenter")
    wait("prior panel open",lambda s:not s["closed"])
    enter()
    shot("home")
    selected=state()["selection"]
    assert selected
    ipc("rice","gamingOverlay")
    idle=state()
    assert not idle["overlay"] and idle["selection"]==selected and idle["page"]=="library",idle
    ipc("verification","act","launch")
    wait("game",lambda s:s["title"]=="Private game" and s["playing"] and not s["opening"] and s["hidden"])
    shot("game")
    ipc("rice","gamingOverlay")
    wait("full-screen panel over game",lambda s:s["overlay"] and s["console"] and s["plain"] and
         s["playing"] and s["panelGame"]=="manual:0")
    ipc("verification","act","tools")
    wait("live CPU and memory",lambda s:s["section"]=="tools" and s["panelSamples"]==1 and
         not s["dashboard"] and s["fresh"])
    shot("tools")
    ipc("verification","act","back")
    wait("probes suspended",lambda s:not s["panelSamples"] and not s["fresh"] and not s["section"])
    for i in range(2):
        ipc("verification","act","music")
        wait("live track list",lambda s:s["tracks"]==8 and s["queue"]==1 and s["position"]==1 and not s["reading"] and not s["desktopTasks"] and not s["panelSamples"])
        shot(f"music-{i}")
        ipc("verification","act","back")
        wait("queue released",lambda s:not s["shelf"] and not s["queue"] and not s["position"])
        if not state()["overlay"]:
            ipc("rice","gamingOverlay")
            wait("reopen",lambda s:s["overlay"])
    assert not state()["reading"]
    before = state()["messages"]
    subprocess.run(["notify-send","-a","QuickGaming","Test message","Details"],check=True,timeout=8)
    wait("silent delivery",lambda s:s["messages"]==before+1 and not s["popups"] and s["unread"])
    ipc("verification","act","inbox")
    wait("read in game",lambda s:s["reading"] and not s["unread"] and not s["popups"])
    shot("inbox")
    ipc("verification","act","back")
    if state()["overlay"]:
        ipc("verification","act","back")
    wait("back to game",lambda s:s["playing"] and not s["overlay"] and not s["reading"] and not s["page"])

    ipc("rice","gamingOverlay")
    wait("direct input panel",lambda s:s["overlay"] and s["playing"] and s["route"]=="direct")
    ipc("verification","act","resume")
    wait("resume",lambda s:s["playing"] and not s["page"])
    ipc("title","done",path=home/"title.qml")
    wait("return after game closed",lambda s:s["active"] and s["game"] and not s["playing"] and not s["title"])
    leave()
    shot("restored")
    enter()
    leave()
    if protected:
        enter()
        ipc("verification","act","steam")
        wait("cancel available",lambda s:s["opening"] and not s["pending"] and s["route"]=="navigate")
        ipc("verification","act","slowLaunch")
        wait("artwork without waiting dialog",lambda s:s["artOnly"] and s["opening"] and not s["choice"])
        shot("launch-art")
        ipc("verification","act","cancelLaunch")
        wait("launch cancelled",lambda s:s["game"] and not s["opening"] and not s["title"])
        ipc("verification","act","quiet")
        ipc("verification","act","steam")
        wait("library stays visible",lambda s:s["opening"] and s["quiet"] and not s["pending"] and s["game"] and not s["choice"])
        ipc("verification","act","cancelLaunch")
        wait("quiet launch cancelled",lambda s:s["game"] and not s["opening"] and not s["title"])
        ipc("verification","act","animated")
        (home/"start-player").touch()
        ipc("verification","act","steam")
        wait("Steam splash",lambda s:s["playing"] and not s["opening"])
        wait("window handoff",lambda s:not s["playing"] and s["opening"] and s["title"])
        wait("Steam game focused fullscreen",lambda s:s["playing"] and s["focused"] and s["fullscreen"] and not s["opening"] and s["title"]=="Test Steam game")
        ipc("title","done",path=home/"title.qml")
    print("PASS shell handoff", "protected" if protected else "headless")
finally:
    for proc in reversed(procs):
        if proc.poll() is None:
            proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
