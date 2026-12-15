import QtQuick

WheelHandler {
    id: wheel
    required property var sink
    property real remainder: 0
    target: null
    acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
    onSinkChanged: remainder = 0
    onWheel: event => {
        const audio = sink?.audio
        const delta = event.angleDelta.y
        if (!audio || !delta || !Number.isFinite(audio.volume)) return
        event.accepted = true
        if (delta * remainder < 0) remainder = 0
        remainder += delta
        const steps = Math.trunc(remainder / 120)
        if (!steps) return
        remainder -= steps * 120
        const percent = Math.round(audio.volume * 100)
        audio.volume = Math.max(0, Math.min(100, percent + steps * 5)) / 100
        if (steps > 0 && audio.muted) audio.muted = false
    }
}
