"""Exercise built settings and widgets on a private 1440x1000 logical display.

Use the shell, qs and review directory variables from check_wallpaper_strips.py.
Set QI_POINTER to the compiled tests/fixtures/private_pointer.c helper.
BASELINE=1 only records the comparison scenes on the previous release.
"""
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
import time

QML = """import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.ui.desktop
import qs.ui.settings.pages

ShellRoot {
    function find(item, key) {
        if (item.objectName === key) return item
        for (const child of item.children) {
            const found = find(child, key)
            if (found) return found
        }
        return null
    }
    DesktopLayer { id: desk }
    PanelWindow {
        id: backdrop
        anchors { top:true; bottom:true; left:true; right:true }
        WlrLayershell.layer: WlrLayer.Background
        color:"#172280"
        Image { anchors.fill: parent; fillMode:Image.PreserveAspectCrop
                source:Quickshell.shellDir+"/assets/wallpapers/1760340810.jpg" }
    }
    PanelWindow {
        id: win
        anchors { top:true; bottom:true; left:true; right:true }
        WlrLayershell.layer: WlrLayer.Overlay
        mask:Region { x:480; width:960; height:1000 }
        color:"transparent"
        Rectangle {
            x:480; width:960; height:1000
            color:Theme.isLight ? "#eeeeee" : "#1d1d1f"
            AppearanceControls { id: modes; x:15; y:12; width:456 }
            WallpaperPage { id: page; x:482; y:12; width:472; height:720 }
        }
    }
    IpcHandler {
        target:"review"
        function set(mode:string, lang:string, n:int):void {
            Theme.setMode(mode)
            ShellConfig.options.general.language=lang
            ShellConfig.options.appearance.scrollbarVisibility="always"
            const dir=Quickshell.shellDir+"/assets/wallpapers/"
            ShellConfig.options.wallpaper.path=dir+"1760340810.jpg"
            WallpaperLibrary.shipped=Array.from({length:n},(_,i)=>{
                const name=["1760340810.jpg","daniel-leone.jpg","jonatan.jpg","minecraft.jpg"][i%4]
                return {name:name,path:dir+name,preview:dir+name}
            })
        }
        function place(x:int,y:int):void {
            WidgetState.galleryZone="desktop"
            WidgetState.desktop=[{type:"musicsticker",size:"l",theme:"dark",variant:"card",id:"test",x:x,y:y}]
        }
        function action(name:string):void {
            if (name==="move") WidgetState.moveWidget("test",0,0,false)
            if (name==="resize") WidgetState.resizeWidgetTo("test",280,250,true,0,0)
            if (name==="add") WidgetState.addWidget("desktop","musicsticker","l","card","dark")
            if (name==="clear") WidgetState.desktop=[]
            if (name==="drop") WidgetState.addWidgetAt("desktop","musicsticker","l","card",-200,-100,"dark",true)
        }
        function widget():string {
            const slot=desk.testStage.children.find(c=>c.spec && c.spec.type==="musicsticker")
            if (!slot) return "{}"
            const badge=slot.children.find(c=>c.removeOnly)
            const pos=badge.mapToItem(null,0,0)
            return JSON.stringify({dx:badge.x,dy:badge.y,x:pos.x,y:pos.y,w:slot.width,h:slot.height,
                visible:badge.visible,diameter:badge.width,menu:MenuBarMetrics.barHeight})
        }
        function gaps():string {
            const line=find(modes,"appearance-mode-divider")
            const glass=find(modes,"appearance-glass-label")
            const captions=["auto","light","dark"].map(k=>find(modes,"appearance-caption-"+k))
            const bottom=Math.max(...captions.map(c=>c.mapToItem(modes,0,c.height).y))
            const y=line.mapToItem(modes,0,0).y
            return JSON.stringify({above:y-bottom,below:glass.mapToItem(modes,0,0).y-y-line.height,
                labels:captions.map(c=>c.text),lang:I18n.lang})
        }
        function strip(action:string):string {
            const list=find(page,"wallpaper-strip-shipped")
            if (!list) return "{}"
            const rows=find(page,"wallpaper-rows") || list.parent.parent.parent
            if(action==="center") rows.contentY=rows.originY+Math.max(0,Math.min(38,rows.contentHeight-rows.height))
            if (action==="first") list.positionViewAtBeginning()
            if (action==="last") list.positionViewAtEnd()
            const p=list.mapToItem(null,0,0)
            const viewport=rows.mapToItem(null,0,0)
            const bar=rows.ScrollBar.vertical
            const rail=bar.mapToItem(null,bar.width/2,0)
            return JSON.stringify({x:p.x+60,y:p.y+45,left:list.contentX-list.originX,top:rows.contentY-rows.originY,
               railX:rail.x,thumbY:rail.y+bar.height*(bar.position+bar.size/2),trackY:rail.y+bar.height-8,
               minY:viewport.y,maxY:viewport.y+rows.height,remaining:rows.contentHeight-rows.height,
               end:list.atXEnd,selected:page.selected?.name || "",favorites:page.prefs.favorites.length,count:list.count,step:list.tileWidth+list.spacing})
        }
    }
}
"""


def main():
    source = Path(os.environ["QUICKINTOSH_TEST_SOURCE"]).resolve()
    runtime = Path(os.environ["XDG_RUNTIME_DIR"]).resolve()
    assert Path.home().resolve().is_relative_to('/tmp') and runtime.is_relative_to('/tmp')
    display = (runtime / os.environ["WAYLAND_DISPLAY"]).resolve()
    assert display.is_relative_to(runtime) and display.is_socket()
    out = Path(os.environ["QUICKINTOSH_REVIEW_DIR"])
    out.mkdir(exist_ok=True)
    baseline = os.environ.get("BASELINE") == "1"
    with tempfile.TemporaryDirectory() as folder, (out/"ui.log").open("w") as log:
        app = Path(folder)
        for sub in (".", "ui", "ui/desktop"):
            (app/sub).mkdir(exist_ok=True)
            for f in (source/sub).iterdir():
                if f.relative_to(source).as_posix() not in ("shell.qml","ui","ui/desktop","ui/desktop/DesktopLayer.qml"):
                    (app/sub/f.name).symlink_to(f)
        desktop = Path("ui/desktop/DesktopLayer.qml")
        layer = (source/desktop).read_text()
        (app/desktop).write_text(layer.replace("    id: root", "    id: root\n    property alias testStage: stage",1))
        (app/"shell.qml").write_text(QML)
        cmd = [os.environ['QUICKINTOSH_TEST_QS'], "-p", str(app)]
        proc = sp.Popen(cmd, stdout=log, stderr=log)

        def call(*args):
            return sp.check_output(cmd+["ipc","call","review",*map(str,args)],stderr=log,text=True,timeout=6).strip()

        def read(name,*args):
            return json.loads(call(name,*args))

        def capture(name,rect):
            sp.run(["grim","-g",rect,str(out/(name+".png"))],check=True)

        try:
            time.sleep(1.6)
            call("set","dark","pt_BR",11)
            time.sleep(.45)
            call("set","dark","pt_BR",11)
            call("place",0,0)
            time.sleep(.7)
            print("corner",read("widget"),"strip",read("strip","first"),flush=True)
            capture("corner","0,0 380x390")
            capture("appearance","483,4 480x300")
            with sp.Popen([os.environ["QI_POINTER"]], stdin=sp.PIPE, stdout=sp.PIPE, text=True) as pointer:
                def send(cmd):
                    print(cmd, file=pointer.stdin, flush=True)
                    assert pointer.stdout.readline().strip()=="ok"
                def move(x,y):
                    send(f"at {round(x*1920/1440)} {round(y*1080/1000)}")
                    time.sleep(.12)
                def click(x,y):
                    move(x,y)
                    send("down")
                    time.sleep(.08)
                    send("up")
                    time.sleep(.4)
                # Fifteen is what one notch of a wheel sends.
                def wheel(delta):
                    send(f"wheel 0 {delta}")
                    time.sleep(.52)
                    return read("strip","state")
                start=read("strip","center")
                time.sleep(.2)
                start=read("strip","state")
                assert start["remaining"]>0, start
                move(start["x"],start["y"])
                crop=f'{start["x"]-73},{round(start["y"])-86} 448x242'
                capture("wall-start",crop)
                after=wheel(15)
                print("wheel",start,after,flush=True)
                capture("wall-end",crop)
                if baseline:
                    return
                assert abs(after["left"]-start["step"])<1 and after["top"]==start["top"], after
                back=wheel(-15)
                assert back["left"]==0 and back["top"]==start["top"], back
                assert wheel(-15)["top"]==start["top"]
                # The vertical scrollbar lives outside the clipped list. Both
                # the thumb and the empty track must move that list alone.
                for point in ("thumbY","trackY"):
                    move(start["railX"],start[point])
                    scrolled=wheel(15)
                    assert scrolled["top"]>start["top"] and scrolled["left"]==0, scrolled
                    returned=wheel(-15)
                    assert abs(returned["top"]-start["top"])<1, returned
                move(start["railX"],start["thumbY"])
                send("down")
                move(start["railX"],start["thumbY"]+32)
                send("up")
                time.sleep(.3)
                assert read("strip","state")["top"]>start["top"]
                read("strip","center")
                time.sleep(.2)
                move(start["x"],start["y"]-66)
                assert wheel(15)["top"]>start["top"]
                time.sleep(.6)
                read("strip","center")
                time.sleep(.2)
                move(start["x"],start["y"])
                read("strip","last")
                time.sleep(.3)
                last=wheel(15)
                assert last["end"] and last["top"]==start["top"], last
                read("strip","first")
                time.sleep(.25)
                send("wheel 15 0")
                time.sleep(.65)
                horizontal=read("strip","state")
                assert horizontal["left"]>0 and horizontal["top"]==start["top"], horizontal
                read("strip","first")
                time.sleep(.4)
                click(start["x"]+start["step"],start["y"])
                chosen=read("strip","state")
                assert chosen["selected"]=="daniel-leone.jpg", chosen
                call("set","dark","pt_BR",2)
                time.sleep(.6)
                small=read("strip","center")
                move(small["x"],small["y"])
                down=wheel(15)
                print("short strip",small,down,flush=True)
                assert down["top"]>small["top"] and down["left"]==0, down
                time.sleep(.65)
                down=read("strip","state")
                click(down["x"]+down["step"]-85,down["y"]-28)
                favorite=read("strip","state")
                assert favorite["favorites"]==down["favorites"]+1, favorite
                badge=read("widget")
                click(badge["x"]+11,badge["y"]+11)
                assert read("widget")=={}
                pointer.stdin.close()
            for mode in ("dark","light","glass"):
                for lang in ("pt_BR","en","es"):
                    call("set",mode,lang,11)
                    time.sleep(.22)
                    data=read("gaps")
                    print(mode,lang,data,flush=True)
                    assert data["lang"]==lang and min(data["above"],data["below"])>=10, data
                    if lang=="pt_BR":
                        capture("appearance-"+mode,"483,4 480x300")
            call("set","dark","pt_BR",11)
            for x,y in [(0,0),(9999,0),(0,9999),(9999,9999),(87,103),
                        (0,300),(560,0),(9999,300),(560,9999)] :
                call("place",x,y)
                time.sleep(.6)
                verify_widget(read("widget"))
            for name in ("move","resize","clear","add","clear","drop"):
                call("action",name)
                time.sleep(.5)
                if name!="clear":
                    state=read("widget")
                    verify_widget(state)
                    if name=="resize":
                        assert (state["w"],state["h"])==(280,250)
        finally:
            proc.terminate()
            proc.wait(timeout=6)


def verify_widget(data):
    assert data["visible"] and (data["dx"],data["dy"],data["diameter"])==(-7,-7,22), data
    assert data["x"]>=4 and data["y"]>=data["menu"]+4, data
    assert data["x"]+data["w"]+7<=1440 and data["y"]+data["h"]+7<=1000, data


if __name__=="__main__":
    main()
