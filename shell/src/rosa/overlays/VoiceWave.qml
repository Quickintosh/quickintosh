import qs.services as RenderPolicy
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Pipewire
import qs.rosa.services

Row {
    id: wave
    spacing: 1
    readonly property int bars: 16
    // The compact pill stays mounted but its parent hides during expansion.
    property bool keepAlive: false
    readonly property bool live: (visible || keepAlive) && VoiceCalls.active && !VoiceCalls.incoming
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
        command: ["@@voicePython@@/bin/python3", Quickshell.shellDir + "/rosa/voice_peak.py", startedName]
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
    property var received: Array(bars).fill(0)
    property var sent: Array(bars).fill(0)
    // Separate envelopes keep a loud microphone from suppressing the other voice.
    property real inputEnvelope: 0
    property real outputEnvelope: 0
    function compress(peak, self) {
        const signal = Number.isFinite(peak) ? Math.max(0, peak - 0.004) : 0
        const previous = self ? inputEnvelope : outputEnvelope
        // At 64 ms per sample, ease into sustained loudness and release more slowly.
        const next = previous + (signal - previous) * (signal > previous ? 0.22 : 0.10)
        const envelope = next < 0.0001 ? 0 : next
        if (self) inputEnvelope = envelope
        else outputEnvelope = envelope
        return Math.sqrt(signal / (signal + 0.18 + 0.85 * envelope))
    }
    function level(meter, self) {
        if (!(self ? sending : receiving)) return 0
        if (self ? meter.peak < 0 : !meter.node || !meter.channels.length)
            return people.some(p => !!p.self === self && p.speaking && !p.muted) ? 0.6 : 0
        return compress(meter.peak, self)
    }
    onSendingChanged: if (!sending) { inputEnvelope = 0; sent = Array(bars).fill(0) }
    onReceivingChanged: if (!receiving) { outputEnvelope = 0; received = Array(bars).fill(0) }

    function advance(incoming, outgoing) {
        // Both histories span the same columns, entering at opposite ends.
        if (incoming || received.some(x => x > 0))
            received = [incoming, ...received.slice(0, bars - 1)]
        if (outgoing || sent.some(x => x > 0))
            sent = [...sent.slice(1), outgoing]
    }
    Timer {
        interval: 64
        running: wave.live
        repeat: true
        onTriggered: wave.advance(wave.level(remote, false), wave.level(local, true))
    }
    Repeater {
        model: wave.bars
        Item {
            id: bar
            required property int index
            readonly property real position: index / (wave.bars - 1)
            // Reserve two pixels on each side of the 16 px meter. Taper both
            // ends so even a fully clipped signal has a rounded silhouette.
            readonly property real span: Math.max(0, height - 7) * (0.48 + 0.52 * Math.sin(Math.PI * position))
            width: 3
            height: wave.height

            Rectangle {
                anchors.centerIn: parent
                width: 3; height: 3; radius: 1.5
                color: bar.index < wave.bars / 2 ? "#30d158" : "#ffd60a"
                opacity: 0.34
            }
            Rectangle {
                anchors.centerIn: parent
                anchors.alignWhenCentered: false
                width: 3; radius: 1.5
                height: 3 + bar.span * wave.received[bar.index]
                color: "#30df72"
                opacity: Math.min(1, wave.received[bar.index] * 6) * 0.85 * (1 - 0.32 * bar.position)
                Behavior on height { NumberAnimation { duration:RenderPolicy.ShellMotion.duration(58) } }
            }
            Rectangle {
                anchors.centerIn: parent
                anchors.alignWhenCentered: false
                width: 3; radius: 1.5
                height: 3 + bar.span * wave.sent[bar.index]
                color: "#ffda18"
                // Keep the older green trace legible even at equal amplitudes.
                opacity: Math.min(1, wave.sent[bar.index] * 8) * (0.56 + 0.29 * bar.position)
                Behavior on height { NumberAnimation { duration:RenderPolicy.ShellMotion.duration(58) } }
            }
        }
    }
}
