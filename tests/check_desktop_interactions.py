"""Drag, resize, select, type and drop on the built desktop in a private 1920x1080 compositor.

What changes in what the desktop shows, selects and saves with every step must match
tests/fixtures/desktop-interactions.json. RECORD in the environment, or a missing
fixture, only writes the new recording to the review directory.
"""
import json
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile
import time

FIXTURE = Path(__file__).with_name("fixtures") / "desktop-interactions.json"
QML = """import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.ui.desktop
ShellRoot {
    id: app
    DesktopLayer {}
    PanelWindow {
        anchors { top:true; bottom:true; left:true; right:true }
        WlrLayershell.layer: WlrLayer.Background
        color:"#347975"
    }
    // Sources of drags that come from other programs.
    component Source: PanelWindow {
        id: source
        required property var offer
        implicitWidth: 60
        implicitHeight: 60
        exclusionMode: ExclusionMode.Ignore
        WlrLayershell.layer: WlrLayer.Overlay
        visible: app.sources
        color: "#804020"
        MouseArea {
            anchors.fill: parent
            drag.target: carried
            Item {
                id: carried
                Drag.dragType: Drag.Automatic
                Drag.active: parent.drag.active
                Drag.supportedActions: Qt.CopyAction
                Drag.mimeData: source.offer
            }
        }
    }
    property bool sources: false
    Source { anchors { bottom:true; right:true } offer:({"text/uri-list":"file://"+Quickshell.env("HOME")+"/Imported.txt\\r\\n"}) }
    Source { anchors { bottom:true; left:true } offer:({"text/plain":"widget:clock:s:digital:light"}) }

    function number(value) { return Math.round(value*100)/100 }
    // The desktop window holds the backdrop that it publishes for its widgets.
    function desktop() { return WidgetState.desktopBackdrop.parent }
    function shown(item) {
        const rows=[]
        for(const c of item.children) if(c.visible && c.opacity>0 && c.width>0 && c.height>0)
            rows.push([c.x,c.y,c.width,c.height,c.z,c.opacity,c.scale].map(number).join(" "))
        return rows.sort()
    }
    function focused() {
        const item=desktop().Window.window?.activeFocusItem
        return item ? [item.width,item.height].map(number).join("x")+(item.selectedText!==undefined ? " text "+item.text+" selected "+item.selectedText:"") : ""
    }
    function layers(item) { return shown(item).map(row=>row.split(" ").slice(0,5).join(" ")) }
    IpcHandler {
        target:"qa"
        function start():void {
            ShellConfig.options.general.language="en"
            ShellConfig.options.appearance.mode="dark"
            QuickLookState.enabled=true
            WidgetState.widgetMaterial="solid"
        }
        function state():string {
            const stage=desktop().children.find(c=>c.width===1912 && c.height===1036)
            const layout={}
            for(const cell of DesktopFiles.layout) layout[cell.name]=[cell.x,cell.y,cell.w,cell.h].map(number).join(" ")+(cell.isDir ? " folder":"")
            return JSON.stringify({area:[WidgetState.areaWidth,WidgetState.areaHeight],layout,stage:shown(stage),window:layers(desktop()),
                selection:DesktopFiles.selection,renaming:DesktopFiles.renaming,info:DesktopFiles.infoTarget?.name || "",
                focused:DesktopFiles.desktopFocused,keyboard:focused(),typing:WidgetState.typing,
                resizing:WidgetState.resizingId,gallery:WidgetState.galleryZone,editing:WidgetState.editingId,
                preview:QuickLookState.opened ? QuickLookState.paths.concat([QuickLookState.index]) : []})
        }
        function widgets(data:string):void { WidgetState.desktop=JSON.parse(data).items }
        function set(name:string,value:string):void { WidgetState[name]=JSON.parse(value) }
        function action(id:string,name:string):void { WidgetState.applyAction("desktop",id,name) }
        function add(x:int,y:int):void {
            const screen=Quickshell.screens[0].name
            WidgetState.addWidget("desktop","textsticker","m","neon","light",{screen,x,y,scale:.5})
        }
        function ghost(x:int,y:int,free:bool):void {
            WidgetState.galleryDrag=x<0 ? null:{type:"textsticker",size:"m",variant:"modern",theme:"dark",id:"preview",x,y,free,outside:true,screen:Quickshell.screens[0].name}
        }
        function info(name:string):void {
            const path=DesktopFiles.dir+"/"+name
            DesktopFiles.infoTarget=name ? {kind:"icon",path,name,isDir:false,size:2048,modified:new Date(2026,0,2,3,4)}:null
        }
        function preview(open:bool):void { QuickLookState.opened=open }
        function offer(on:bool):void { app.sources=on }
    }
}
"""


def main():
    source = Path(os.environ["QUICKINTOSH_TEST_SOURCE"]).resolve()
    out = Path(os.environ["QUICKINTOSH_REVIEW_DIR"])
    runtime = Path(os.environ["XDG_RUNTIME_DIR"]).resolve()
    home = Path.home().resolve()
    assert home.is_relative_to("/tmp") and runtime.is_relative_to("/tmp")
    desktop = home / "Desktop"
    (desktop / "Folder").mkdir(parents=True)
    # Objects list names like 2024 first and "constructor" is a property of every one of them.
    for name in ("Alpha.txt", "Beta.txt", "Gamma.md", "2024", "constructor", "Zeta.txt", ".hidden"):
        (desktop / name).write_text(name)
    (home / "Imported.txt").write_text("imported")
    saved = home / ".config/quickintosh/core/widgets.json"
    recording, shown = {}, {}
    with tempfile.TemporaryDirectory() as folder, (out / "desktop.log").open("w") as log:
        app = Path(folder)
        for entry in source.iterdir():
            if entry.name != "shell.qml":
                (app / entry.name).symlink_to(entry)
        (app / "shell.qml").write_text(QML)
        command = [os.environ["QUICKINTOSH_TEST_QS"], "-p", folder]
        shell = sp.Popen(command, stdout=log, stderr=log)
        pointer = sp.Popen([os.environ["QUICKINTOSH_TEST_PRIVATE_POINTER"]], stdin=sp.PIPE, stdout=sp.PIPE, text=True)

        def call(*arguments):
            return sp.check_output([*command, "ipc", "call", "qa", *map(str, arguments)], stderr=log, text=True, timeout=10).strip()

        def state():
            return json.loads(call("state"))

        def plain(text):
            """Without what differs from run to run: the time inside new names."""
            identities = {}
            return re.sub(r"w_\d+", lambda found: identities.setdefault(found[0], f"w_new{len(identities)}"), text).replace(str(home), "~")

        def record(step, wait=.9, picture=True):
            time.sleep(wait)
            found = state()
            found["files"] = sorted(entry.name for entry in desktop.iterdir())
            found["saved"] = {key: value for key, value in json.loads(saved.read_text()).items() if key in ("desktop", "iconPositions", "snapDesktopIcons", "iconSize", "showHidden")}
            # A file from elsewhere may show up before or after the desktop hears that it arrived.
            found["saved"]["iconPositions"].sort(key=lambda position: position["name"])
            found = json.loads(plain(json.dumps(found)))
            recording[step] = {name: value for name, value in found.items() if shown.get(name) != value}
            shown.update(found)
            if picture:
                sp.run(["grim", str(out / f"{len(recording):02} {step}.png")], check=True)

        def send(text):
            pointer.stdin.write(text + "\n")
            pointer.stdin.flush()
            assert pointer.stdout.readline().strip() == "ok"

        def at(x, y):
            send(f"at {x} {y}")
            time.sleep(.05)

        def press(x, y, button="", count=1):
            at(x, y)
            for _ in range(count):
                send(f"{button}down")
                time.sleep(.05)
                send(f"{button}up")
                time.sleep(.05)

        def drag(x, y, to_x, to_y, during=None, held=None):
            at(x, y)
            modifier = sp.Popen(["wtype", "-M", held, "-s", "2600", "-m", held]) if held else None
            time.sleep(.15 if held else 0)
            send("down")
            for part in range(1, 11):
                at(round(x + (to_x - x) * part / 10), round(y + (to_y - y) * part / 10))
            if during:
                record(during, .5)
            send("up")
            if modifier:
                modifier.wait(timeout=5)

        def icon(name):
            return [round(value) for value in map(float, state()["layout"][name].split()[:4])]

        def middle(name):
            x, y, width, _ = icon(name)
            return x + width // 2, y + 36

        def key(*arguments):
            sp.run(["wtype", "-s", "100", *arguments, "-s", "100"], check=True)
            time.sleep(.25)

        try:
            time.sleep(4)
            call("start")
            record("start", 1.5)
            columns = {name: icon(name) for name in state()["layout"]}
            step_y = columns["2024"][1] - columns["Folder"][1]

            press(*middle("Alpha.txt"))
            record("one icon selected")
            x, y = middle("Alpha.txt")
            drag(x, y, 960, 500, "icon over an empty place")
            record("icon in an empty place")
            x, y = middle("Beta.txt")
            drag(x, y, *middle("Alpha.txt"), "icon over another")
            record("icons changed places")
            press(200, 900)
            record("nothing selected")
            x, y, width, height = icon("Folder")
            drag(x - 30, y - 5, x + width - 30, y + 2 * step_y + 40, "selecting with the band")
            record("selected with the band")
            x, y = middle("2024")
            drag(x, y, x - 400, y + 3 * step_y, "three icons over free places")
            record("three icons moved")
            held = sp.Popen(["wtype", "-M", "ctrl", "-s", "900", "-m", "ctrl"])
            time.sleep(.2)
            press(*middle("Alpha.txt"))
            press(*middle("Folder"))
            held.wait()
            record("selection changed with Control")
            press(200, 900)
            key("-M", "ctrl", "-k", "a", "-m", "ctrl")
            record("everything selected")
            key("-k", "space")
            record("quick look at everything")
            call("preview", "false")
            press(*middle("Zeta.txt"))
            key("-k", "space")
            record("quick look at one of all")
            call("preview", "false")

            press(*middle("Zeta.txt"))
            key("-k", "F2")
            record("renaming with F2")
            key("Omega")
            record("typed a new name")
            key("-k", "Return")
            record("renamed", 1.5)
            press(*middle("Alpha.txt"))
            key("-k", "Return")
            key("Nothing")
            # The Escape shortcut of the closed menu takes the key, so only Shift+Escape gives up.
            key("-k", "Escape")
            record("renaming after Escape")
            key("-M", "shift", "-k", "Escape", "-m", "shift")
            record("gave up renaming")
            press(*middle("Alpha.txt"))
            key("-k", "F2")
            key("Clicked")
            press(200, 900)
            record("renamed by clicking elsewhere", 1.5)
            press(*middle("Gamma.md"))
            key("-M", "ctrl", "-k", "d", "-m", "ctrl")
            record("duplicated", 1.5)
            key("-M", "ctrl", "-k", "z", "-m", "ctrl")
            record("undone", 1.5)
            key("-M", "ctrl", "-M", "shift", "-k", "n", "-m", "shift", "-m", "ctrl")
            record("new folder", 1.5)
            key("-M", "shift", "-k", "Escape", "-m", "shift")
            key("-M", "ctrl", "-k", "h", "-m", "ctrl")
            record("hidden files shown")
            press(200, 900)
            key("-M", "ctrl", "-k", "h", "-m", "ctrl")
            record("hidden files gone")

            at(200, 900)
            held = sp.Popen(["wtype", "-M", "ctrl", "-s", "700", "-m", "ctrl"])
            time.sleep(.2)
            send("wheel 0 -10")
            time.sleep(.1)
            send("wheel 0 -10")
            held.wait()
            record("larger icons")
            call("set", "iconSize", 56)
            call("set", "snapDesktopIcons", "false")
            press(200, 900)
            x, y = middle("Folder")
            drag(x, y, x - 333, y + 111, "folder between the slots")
            record("folder left between the slots")
            press(*middle("Folder"), "right")
            record("menu of the folder")
            key("-k", "Escape")
            record("menu closed with Escape")
            press(200, 900)
            press(700, 900, "right")
            record("menu of the desktop")
            press(200, 900)
            call("set", "snapDesktopIcons", "true")
            record("back in the slots")
            call("set", "showDesktopIcons", "false")
            record("without icons")
            call("set", "showDesktopIcons", "true")

            call("info", "Omega.txt")
            record("information")
            press(960, 540)
            record("information stays when pressed", .3)
            press(200, 900)
            record("information closed")

            text = {"type": "textsticker", "size": "m", "textValue": "Text", "theme": "dark"}
            items = [{**text, "id": "one", "variant": "modern", "x": 160, "y": 160}, {**text, "id": "two", "variant": "typewriter", "x": 640, "y": 160}]
            call("widgets", json.dumps({"items": items}))
            record("two widgets")
            drag(300, 280, 419, 421, "widget being moved")
            record("widget on the grid")
            drag(420, 440, 800, 270, "widget over another")
            record("widget beside the other")
            drag(800, 270, 1133, 233, "widget moved freely", "ctrl")
            record("widget left where it was")
            drag(300, 640, 1200, 700)
            record("band across no icons")
            call("set", "resizingId", '"one"')
            record("handles of a widget")
            entry = next(item for item in shown["saved"]["desktop"] if item["id"] == "one")
            x, y = entry["x"] + 4, entry["y"] + 44
            drag(x + 318, y + 151, x + 390, y + 230, "widget being resized")
            record("widget resized")
            call("set", "resizingId", '"one"')
            time.sleep(.3)
            drag(x + 2, y + 100, x - 60, y + 100, "widget resized from the left")
            record("widget wider on the left")
            call("set", "resizingId", '"two"')
            time.sleep(.5)
            key("-k", "Escape")
            record("resizing after Escape")
            key("-M", "shift", "-k", "Escape", "-m", "shift")
            record("resizing left with Shift+Escape")
            press(1100, 233, "right")
            record("menu of a widget")
            press(200, 900)
            call("action", "two", "lock")
            record("locked widget")
            press(1100, 233, "right")
            record("desktop menu over a locked widget")
            press(200, 900)
            call("action", "two", "lock")

            call("set", "galleryZone", '"desktop"')
            record("widget gallery open")
            entry = next(item for item in shown["saved"]["desktop"] if item["id"] == "two")
            press(entry["x"] + 8, entry["y"] + 48)
            record("widget removed with its badge")
            call("ghost", 1300, 611, "false")
            record("widget from the gallery on the grid")
            call("ghost", 1300, 611, "true")
            record("widget from the gallery anywhere")
            call("ghost", -1, -1, "false")
            call("offer", "true")
            time.sleep(.3)
            drag(30, 1050, 1111, 777, "widget dropped as text")
            record("widget placed as text")
            call("set", "galleryZone", '""')
            press(200, 900)
            drag(1890, 1050, 1000, 300, "file from another program")
            record("file placed where it was dropped", 2)
            drag(30, 1050, 700, 700)
            record("widgets refused while the gallery is closed")
            call("offer", "false")
            call("add", 400, 500)
            record("widget that flew in", 1.6)
            call("set", "galleryZone", '"desktop"')
            time.sleep(.3)
            sp.run(["hyprctl", "dispatch", "hl.dsp.focus({workspace=2})"], check=True, stdout=log)
            record("gallery closed by another workspace")
            press(*middle("2024"))
            key("-k", "Delete")
            record("moved to the trash", 1.5)
        finally:
            pointer.kill()
            shell.terminate()
            shell.wait(timeout=10)
    steps = ",\n".join(f"{json.dumps(step)}: {json.dumps(changes, ensure_ascii=False)}" for step, changes in recording.items())
    (out / "recording.json").write_text("{\n" + steps + "\n}\n")
    errors = [line for line in (out / "desktop.log").read_text().splitlines() if re.search(r"TypeError|ReferenceError|Binding loop|Unable to assign", line)]
    assert not errors, errors[:5]
    if os.environ.get("RECORD") or not FIXTURE.exists():
        return
    expected = json.loads(FIXTURE.read_text())
    assert list(expected) == list(recording)
    for step in expected:
        assert recording[step] == expected[step], (step, recording[step], expected[step])
    print("PASS", len(recording), "steps on the desktop", flush=True)


if __name__ == "__main__":
    main()
