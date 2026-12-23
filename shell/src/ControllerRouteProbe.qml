pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

// Read-only probe. No intercept mode, profile or device is changed here.
// The launch guard checks the actual device again immediately before use.
Scope {
    id:probe
    required property bool active
    readonly property bool running:worker.running
    readonly property string status:running ? "Checking…" : result
    property string result:""
    property bool abandoned:false

    function check() {
        if(!active || running || Controllers.locked)return
        result=""
        abandoned=false
        worker.running=true
    }
    function clear() {
        abandoned=true
        if(running)worker.running=false
        result=""
    }
    onActiveChanged:if(!active)clear()
    readonly property string deviceSet:active ? Controllers.devices.map(d=>d.id+":"+d.origin).join(",") : ""
    onDeviceSetChanged:if(active && (running || result))clear()
    Process {
        id:worker
        command:["@@gamingPython@@/bin/python3",Quickshell.shellDir+"/tahoedock/plumber.py","--probe"]
        stdout:StdioCollector {
            onStreamFinished:{
                if(!probe.active || probe.abandoned)return
                try {
                    const state=JSON.parse(text)
                    probe.result=state.ready===true ? "Ready" :
                        ({ambiguous:"Multiple or missing devices",shared:"Input is shared",busy:"In use"})[state.error] || "Unavailable"
                }catch(_){probe.result="Unavailable"}
            }
        }
        onExited:if(!probe.abandoned && !probe.result)probe.result="Unavailable"
    }
    Timer {
        interval:4500
        running:worker.running
        onTriggered:{
            probe.abandoned=true
            worker.running=false
            probe.result="Unavailable"
        }
    }
}
