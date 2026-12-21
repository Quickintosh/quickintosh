import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Io

ShellRoot {
    id: shell
    property string token: ""
    property bool cover: true
    property bool entered: false
    property string selection: ""
    GameSession {
        id: session
        onRegistered: value=>shell.token=value
        onChoiceFailed: shell.selection="failed"
        onSwitched:(operation,address,ok)=>{
            shell.selection=ok?operation+":"+address:"failed"
            if(ok && operation==="store")session.shown=[]
            if(ok && operation==="restore")session.shown=[address]
        }
        onRemembered:(address,ok)=>shell.selection=ok?"remember:"+address:"failed"
        onEnded: shell.selection="ended"
    }
    Component.onCompleted: {
        if (Quickshell.env("QUICKINTOSH_ISOLATED")!=="1" || Quickshell.env("WLR_BACKENDS")!=="headless")
            Quickshell.exit(2)
    }
    PanelWindow {
        visible: shell.entered && shell.cover
        color: "#226688"
        anchors { top:true;bottom:true;left:true;right:true }
        WlrLayershell.namespace: "quickintosh:gaming"
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
        exclusiveZone:-1
    }
    IpcHandler {
        target: "test"
        function act(action: string): string {
            if (action==="enter") {
                shell.cover=true
                shell.entered=true
                session.enter("-")
            } else if (action.startsWith("attach:")) {
                shell.cover=false
                shell.entered=true
                const args=action.split(":")
                session.enter("-",args[1],Number(args[2]))
            } else if (action==="leave") {
                session.leave()
                shell.entered=false
            } else if (action==="hide") shell.cover=false
            else if (action==="cover") shell.cover=true
            else if (action==="launch" || action==="expect") {
                shell.token=""
                session.begin({uid:"manual:check",customApplication:action==="expect",
                    applications:action==="expect"?["org.example.Expected"]:[]})
            } else if (action==="reset") session.reset()
            else if (action.startsWith("pick:"))session.select(action.slice(5))
            else if (action.startsWith("remember:")) {
                const parts=action.split(":")
                shell.selection=""
                session.send({action:"remember",address:parts[1],pid:Number(parts[2])})
            }
            else if (action.includes(":")) {
                const parts=action.split(":")
                shell.selection=""
                session.send({action:parts[0],address:parts[1]})
            }
            return JSON.stringify({ready:session.ready,prepared:session.prepared,failed:session.failed,shown:session.shown,
                pending:session.pending,choices:session.choices,token:shell.token,result:shell.selection})
        }
    }
}
