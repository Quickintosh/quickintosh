pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
Singleton {
    id: root
    property bool opened: false
    property string pending: ""
    property var socketRequest: null
    property int serial: 0
    property var channel: null
    property var owner: ({closeRequested: () => root.dismiss()})
    function present(mode) {
        MenuCoordinator.close()
        StatusMenuState.activate(owner)
        run('open',mode)
    }
    function dismiss() {
        StatusMenuState.release(owner)
        // Also cancels a cold start that has not mapped a surface yet.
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
        const request = [@PYTHON@,'-S',Quickshell.shellDir+'/intelligence/control.py',action,'--mode',mode]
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
    Connections {
        target: MenuCoordinator
        function onOpening() {
            if (root.opened || StatusMenuState.activeMenu===root.owner) root.dismiss()
        }
    }
    FileView {
        id: state
        path: (Quickshell.env('XDG_RUNTIME_DIR') || '/tmp/quickintosh-'+Quickshell.env('UID'))+'/quickintosh-intelligence/popup-state.json'
        watchChanges: true
        onFileChanged: reload()
        onLoaded: {
            try {
                const data=JSON.parse(text())
                root.opened=!!data.visible
                if (root.opened) {
                    // Do not steal ownership back from a panel that opened
                    // while the native process was still mapping.
                    if (StatusMenuState.activeMenu && StatusMenuState.activeMenu!==root.owner) root.dismiss()
                    else StatusMenuState.activate(root.owner)
                } else StatusMenuState.release(root.owner)
            } catch (_) {root.opened=false;StatusMenuState.release(root.owner)}
        }
    }
    Component.onDestruction: dismiss()
}
