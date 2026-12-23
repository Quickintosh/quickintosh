pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
Singleton {
    id: root
    property bool opened: false
    property bool stateReady: false
    readonly property string statePath:(Quickshell.env('XDG_RUNTIME_DIR') || '/tmp/quickintosh-'+Quickshell.env('UID'))+'/quickintosh-intelligence/popup-state.json'
    Process {
        running:true
        command:["@@activityMonitorPython@@/bin/python3",'-S',Quickshell.shellDir+'/intelligence/popup_state_init.py',root.statePath]
        onExited:root.stateReady=true
    }
    property string pending: ""
    property var socketRequest: null
    property int serial: 0
    property var channel: null
    function draft(text) {
        if (!text.trim() || draftWorker.running) return
        draftWorker.payload = JSON.stringify(text.slice(0,12000))
        draftWorker.running = true
    }
    Process {
        id: draftWorker
        property string payload
        command: ["@@activityMonitorPython@@/bin/python3",'-S',Quickshell.shellDir+'/intelligence/control.py','draft']
        stdinEnabled: true
        onStarted: { write(payload+"\n"); payload=""; stdinEnabled=false }
        onExited: { payload=""; stdinEnabled=true }
    }
    function present(mode) { run('open',mode) }
    function dismiss() {
        // Explicit shortcut/button dismissal also cancels a cold start.
        run('close','text')
    }
    function run(action,mode) {
        socketRequest={id:'shell-'+Date.now()+'-'+(++serial),action:action==='open'?'toggle':'close',mode:mode}
        if (channel && channel.connected) send()
        else {
            if (channel) channel.destroy()
            channel=socketFactory.createObject(root)
            channel.connected=true
        }
    }
    function send() {
        if (!socketRequest || !channel || !channel.connected) return
        channel.write(JSON.stringify(socketRequest)+'\n');channel.flush();socketRequest=null
    }
    function fallback(action,mode) {
        const request = ["@@activityMonitorPython@@/bin/python3",'-S',Quickshell.shellDir+'/intelligence/control.py',action,'--mode',mode]
        if (worker.running) {pending=JSON.stringify(request);return}
        worker.command=request;worker.running=true
    }
    Component {
        id: socketFactory
        Socket {
            id: socket
            path: (Quickshell.env('XDG_RUNTIME_DIR') || '/tmp/quickintosh-'+Quickshell.env('UID'))+'/quickintosh-intelligence/window.sock'
            onConnectedChanged: if (connected) root.send()
            onError: {
                if (root.channel!==socket) return
                root.channel=null
                if (root.socketRequest) {
                    const request=root.socketRequest;root.socketRequest=null
                    root.fallback(request.action==='toggle'?'open':'close',request.mode)
                }
                Qt.callLater(() => socket.destroy())
            }
        }
    }
    Process {
        id: worker
        onExited: {
            if (root.pending) {
                const request=JSON.parse(root.pending);root.pending=''
                Qt.callLater(() => {worker.command=request;worker.running=true})
            }
        }
    }
    FileView {
        id: state
        path:root.stateReady ? root.statePath:''
        watchChanges: true
        onFileChanged: reload()
        onLoaded: {
            try {
                const data=JSON.parse(text())
                root.opened=!!data.visible
            } catch (_) {root.opened=false}
        }
    }
    Component.onDestruction: dismiss()
}
