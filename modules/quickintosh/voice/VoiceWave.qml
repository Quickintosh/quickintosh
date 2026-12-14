import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Pipewire
import qs.rosa.services

Row {
    id: wave
    spacing: 1.5
    readonly property bool live: visible && VoiceCalls.active && !VoiceCalls.incoming
    readonly property var people: live ? (VoiceCalls.call?.participants || []) : []
    readonly property bool sending: live && !VoiceCalls.selfMuted && !VoiceCalls.selfDeaf
    readonly property bool receiving: live && !VoiceCalls.selfDeaf
    // Track only the call streams. Never substitute the desktop mix or default mic.
    readonly property var streams: live ? Pipewire.nodes.values.filter(n =>
        n.isStream && n.audio && /webrtc voiceengine|discord|equibop|vesktop/i.test(n.name)) : []
    PwObjectTracker { objects: wave.streams }
    function stream(name) {
        const matches = streams.filter(n => n.properties["media.name"] === name)
        const client = VoiceCalls.call?.client
        const expected = ({stable:"discord", canary:"discordcanary", ptb:"discordptb", equibop:"equibop"})[client]
        if (!expected) return matches.length === 1 && !client ? matches[0] : null
        const selected = matches.filter(n => {
            const binary = String(n.properties["application.process.binary"] || "").toLowerCase()
            return binary.replace(/^\./, "").replace(/-wrapped$/, "") === expected
        })
        return selected.length === 1 ? selected[0] : null
    }
    readonly property var playback: receiving ? stream("playStream") : null
    readonly property var capture: sending ? stream("recStream") : null
    readonly property var inputLink: capture ? Pipewire.linkGroups.values.find(g => g.target === capture) : null
    PwNodePeakMonitor {
        id: remote
        node: wave.playback?.audio.channels.length === 2 ? wave.playback : null
        enabled: node !== null
    }
    // The Qt peak monitor does not support Audio/Source/Virtual (EasyEffects).
    // Recreate the passive tap whenever the call changes input devices.
    readonly property string inputName: inputLink?.source?.name || ""
    Process {
        id: local
        property real peak: -1
        command: ["@VOICE_PYTHON@", Quickshell.shellDir + "/rosa/voice_peak.py", startedName]
        stdout: SplitParser { onRead: line => local.peak = Number(line) }
        onExited: {
            peak = -1
            if (wave.inputName && wave.inputName !== startedName) startInput.restart()
        }
        property string startedName: ""
    }
    onInputNameChanged: {
        startInput.stop()
        local.peak = -1
        if (local.running) local.running = false
        if (inputName) startInput.restart()
    }
    Timer {
        id: startInput
        interval: 80
        onTriggered: {
            if (!wave.inputName || local.running) return
            local.startedName = wave.inputName
            local.running = true
        }
    }
    property var samples: Array(14).fill(0)
    function level(meter, self) {
        if (!(self ? sending : receiving)) return 0
        if (self ? meter.peak < 0 : !meter.node || !meter.channels.length)
            return people.some(p => !!p.self === self && p.speaking && !p.muted) ? 0.6 : 0
        return Math.min(1, Math.sqrt(Math.max(0, meter.peak - 0.004)) * 1.15)
    }
    onLiveChanged: if (!live) samples = Array(14).fill(0)
    onSendingChanged: if (!sending) samples = samples.slice(0,7).concat(Array(7).fill(0))
    onReceivingChanged: if (!receiving) samples = Array(7).fill(0).concat(samples.slice(7))
    Timer {
        interval: 64
        running: wave.live
        repeat: true
        onTriggered: {
            const a = wave.level(remote, false), b = wave.level(local, true)
            const prev = wave.samples
            if (!a && !b && !prev.some(x => x > 0)) return
            wave.samples = [a, ...prev.slice(0,6), ...prev.slice(8), b]
        }
    }
    Repeater {
        model: 14
        Rectangle {
            required property int index
            readonly property real value: wave.samples[index]
            width: 2
            height: 2 + Math.max(0, wave.height - 2) * value
            anchors.verticalCenter: parent.verticalCenter
            radius: 1
            color: index < 7 ? "#30d158" : "#ffd60a"
            opacity: 0.42 + 0.58 * Math.min(1, value * 3)
            Behavior on height { NumberAnimation { duration: 58 } }
        }
    }
}
