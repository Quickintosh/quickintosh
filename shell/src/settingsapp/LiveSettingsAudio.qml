import QtQuick
import Quickshell.Services.Pipewire

Item {
    id: root
    property bool active: false
    readonly property var sink: active ? Pipewire.defaultAudioSink : null
    readonly property var source: active ? Pipewire.defaultAudioSource : null
    readonly property var nodes: active ? Pipewire.nodes.values : []
    PwObjectTracker { objects: [root.sink, root.source].filter(node => !!node) }
    function endpoint(node) {
        return {id: node?.id || 0, volume: node?.audio ? Number(node.audio.volume) : 0,
            muted: !!node?.audio?.muted, available: !!node?.audio}
    }
    function devices(output) {
        return nodes.filter(node => node.audio && !node.isStream && (output ? node.isSink : !node.isSink))
            .map(node => ({id:node.id, name:node.description || node.nickname || node.name}))
    }
    readonly property var snapshot: ({output:endpoint(sink), input:endpoint(source), outputs:devices(true), inputs:devices(false)})
}
