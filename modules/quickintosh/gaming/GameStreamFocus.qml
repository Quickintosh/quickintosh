pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

// Playback and input are independent. Waiting in a queue does not count
// as playtime, and it must still be possible to use the QuickGaming menu.
// The input route changes only after the selected player reports that its
// pad is neutral and the exclusive Wayland layer really has keyboard focus.
// A disconnected player returns to the protected route immediately.
Scope {
    id:stream
    required property var host
    required property bool focused
    readonly property string channel:host.entry?.inputChannel || ""
    readonly property bool watching:host.active && host.immersive && host.session.prepared &&
        !host.locked && !host.leaving && !host.starting && !host.running.busy && !host.attaching &&
        host.gameVisible && !!host.entry?.streamKey && Controllers.gameId===host.entry?.uid &&
        !Controllers.locked && !Controllers.managed && !Controllers.launchPending && /^[a-f0-9]{32}$/.test(channel)
    readonly property bool current:watching && !!client.item?.connected && client.item.channel===channel &&
        client.item.path===client.item.endpoint
    readonly property bool video:current && !!client.item?.video
    readonly property bool released:current && focused && ["library","overlay"].includes(Controllers.page) &&
        !!client.item?.neutral
    readonly property var measurements:released && video ? client.item?.measured || {} : ({})
    Binding {target:Controllers;property:"streamMenu";value:stream.released}
    LazyLoader {
        id:client
        active:stream.watching
        Socket {
            id:status
            readonly property string channel:stream.channel
            property string statusLine:""
            property var measured:({})
            onStatusLineChanged:if(statusLine!=="released")measured=({})
            property Timer expire:Timer {
                interval:5200
                onTriggered:status.measured=({})
            }
            function receive(line) {
                // A metrics frame cannot ever assert focus or authorize input.
                if(!line.startsWith("metrics ")) {
                    statusLine=line
                    return
                }
                if(statusLine!=="released" || line.length>280)return
                let data
                try {data=JSON.parse(line.slice(8))} catch(_){return}
                const result={}
                for(const name of ["width","height","fps","ping","bitrate","loss","jitter"]) {
                    const n=data?.[name]
                    if(!Number.isFinite(n) || n<0 || n>20000 || (name==="loss" && n>100))continue
                    if(n===0 && ["width","height","fps"].includes(name))continue
                    result[name]=n
                }
                if(Object.keys(result).length){measured=result;expire.restart()}
            }
            readonly property bool neutral:statusLine==="released" || statusLine==="released-pending"
            readonly property bool video:statusLine==="playing" || statusLine==="released"
            readonly property string endpoint:Quickshell.env("XDG_RUNTIME_DIR")+"/quickgaming-streaming/input-"+channel
            onEndpointChanged:if(connected && path!==endpoint){statusLine="";connected=false}
            onConnectedChanged:if(!connected)statusLine=""
            function subscribe() {
                if(!stream.watching || connected)return
                statusLine=""
                path=endpoint
                connected=true
            }
            Component.onCompleted:subscribe()
            // A player's window may map before its input channel is ready.
            property Timer retry:Timer {
                interval:700
                running:stream.watching && !status.connected
                repeat:true
                onTriggered:status.subscribe()
            }
            parser:SplitParser {
                onRead:state=>status.receive(state)
            }
        }
    }
}
