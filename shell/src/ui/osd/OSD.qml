import qs.startup as Startup
import qs.services as RenderPolicy
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Services.Pipewire
import qs.components.glass
import qs.components
import qs.services

Scope {
    id: root

    property real brtValue:    BrightnessController.value
    property real kbdBrtValue: 0.0
    property bool blocked:        false
    Presence{id:osdPresence;wanted:root._visible;exitDuration:Math.min(140,ShellMotion.fade())}
    Timer{interval:1000;running:true;onTriggered:_panelLoader.active=true}
    property bool batteryShowing: false

    property string _brtPath:     ""
    property string _kbdPath:     ""
    property string _kbdMaxPath:  ""
    property bool   _kbdFound:    false

    property bool _ready:    false
    property bool _brtReady: false
    property bool _kbdReady: false

    property bool   _visible:      false
    property string _currentType:  ""
    property real   _currentValue: 0.0
    property string _currentLabel: ""
    property color  _currentFill:  "#F5A623"
    property string _currentIconL: ""
    property string _currentIconH: ""
    property int    _currentSteps: 10

    readonly property real liveValue: {
        if (_currentType === "volume") {
            var sink = Pipewire.defaultAudioSink
            if (!sink || !sink.audio) return 0
            return sink.audio.muted ? 0 : sink.audio.volume
        }
        if (_currentType === "brightness") return brtValue
        if (_currentType === "kbdbrt") return kbdBrtValue
        return _currentValue
    }
    readonly property int livePercent: Math.round(Math.max(0, liveValue) * 100)

    property real _lastKbdValue: -1.0
    property real _lastBrtValue: -1.0

    Timer {
        id: _bootGuard
        interval: 1200
        repeat:   false
        running:  true
        onTriggered: root._ready = true
    }

    Timer {
        id: _brtBootGuard
        interval: 1200
        repeat:   false
        running:  true
        onTriggered: root._brtReady = true
    }

    PwObjectTracker {
        objects: Pipewire.defaultAudioSink ? [Pipewire.defaultAudioSink] : []
    }

    Connections {
        target: Pipewire.defaultAudioSink ? Pipewire.defaultAudioSink.audio : null
        function onVolumeChanged() {
            if (!root._ready || root.blocked || root.batteryShowing || AudioFeedback.suppressed) return
            var sink = Pipewire.defaultAudioSink
            if (sink && sink.audio && sink.audio.muted && sink.audio.volume > 0) {
                sink.audio.muted = false
                return
            }
            root._showVolume()
        }
        function onMutedChanged() {
            if (!root._ready || root.blocked || root.batteryShowing || AudioFeedback.suppressed) return
            root._showVolume()
        }
    }

    onBlockedChanged:if(blocked){root._visible=false;_hideTimer.stop()}
    Connections{target:AudioFeedback;function onSuppressedChanged(){if(AudioFeedback.suppressed && root._currentType==="volume"){root._visible=false;_hideTimer.stop()}}}
    function _showVolume() {
        if(AudioFeedback.suppressed)return
        var sink = Pipewire.defaultAudioSink
        var desc = sink && sink.properties ? sink.properties["node.description"] || "" : ""
        var muted = sink && sink.audio ? sink.audio.muted : false
        var vol   = sink && sink.audio ? sink.audio.volume : 0
        _currentType  = "volume"
        _currentValue = muted ? 0.0 : vol
        _currentLabel = desc || (sink ? sink.name : "") || "Volume"
        _currentFill  = "#ffffff"
        _currentIconL = "volume/audio-volume-1.svg"
        _currentIconH = "volume/audio-volume-3.svg"
        _currentSteps = 10
        _trigger()
    }

    onBrtValueChanged: {
        if (!root._brtReady || root.blocked || root.batteryShowing) return
        _currentType  = "brightness"
        _currentValue = root.brtValue
        _currentLabel = I18n.tr("Luminosité")
        _currentFill  = Theme.accent
        _currentIconL = "sun-small.svg"
        _currentIconH = "sun-huge.svg"
        _currentSteps = 10
        _trigger()
    }

    onKbdBrtValueChanged: {
        if (!root._kbdReady || root.blocked || root.batteryShowing) return
        _currentType  = "kbdbrt"
        _currentValue = root.kbdBrtValue
        _currentLabel = I18n.tr("Luminosité clavier")
        _currentFill  = "#FFD60A"
        _currentIconL = "brightness/display-brightness-off-symbolic.svg"
        _currentIconH = "brightness/display-brightness-symbolic.svg"
        _currentSteps = 3
        _trigger()
    }

    function _trigger() {
        _hideTimer.restart()
        _panelLoader.active = true
        _visible = true
    }

    Process {
        id: _kbdInitProc
        command: ["sh", "-c", "name=$(ls /sys/class/leds/ | grep -i kbd | head -1); [ -n \"$name\" ] && echo \"$name\" && [ -e \"/sys/class/leds/$name/brightness_hw_changed\" ] && echo key"]
        stdout: StdioCollector {
            onStreamFinished: {
                const lines = text.trim().split("\n")
                if (lines[0] === "") return
                const folder = "/sys/class/leds/" + lines[0]
                root._kbdNotifies = lines[1] === "key"
                root._kbdMaxPath  = folder + "/max_brightness"
                root._kbdPath     = folder + "/brightness"
                root._kbdFound    = true
            }
        }
    }

    property bool _kbdNotifies: false
    property real _kbdMax: 0
    function _readKbd() {
        const v = parseFloat(_kbdValue.text()) / root._kbdMax
        if (!(root._kbdMax > 0) || isNaN(v)) return
        if (root._lastKbdValue < 0) {
            root._lastKbdValue = v
            root.kbdBrtValue = v
        } else if (Math.abs(v - root._lastKbdValue) > 0.01) {
            root._kbdReady = true
            root._lastKbdValue = v
            root.kbdBrtValue = v
        }
    }

    FileView {
        path: root._kbdMaxPath
        printErrors: false
        onLoaded: { root._kbdMax = parseFloat(text()) || 0; root._readKbd() }
    }

    FileView {
        id: _kbdValue
        path: root._kbdPath
        printErrors: false
        watchChanges: true
        onFileChanged: reload()
        onLoaded: root._readKbd()
    }

    // Reading this file fails until the key is first used; only its changes matter.
    FileView {
        path: root._kbdNotifies ? root._kbdPath.replace(/brightness$/, "brightness_hw_changed") : ""
        preload: false
        printErrors: false
        watchChanges: true
        onFileChanged: _kbdValue.reload()
    }

    Timer {
        id: _kbdPoll
        interval: 300
        repeat:   true
        running:  root._kbdFound && !root._kbdNotifies
        onTriggered: _kbdValue.reload()
    }

    Component.onCompleted: {
        BrightnessController.refresh()
        _kbdInitProc.running = true
    }

    Timer {
        id: _hideTimer
        interval: 2400
        repeat:   false
        onTriggered: root._visible = false
    }

    Timer {
        id: _unloadTimer
        interval: 250
        repeat:   false
        onTriggered: {} // Keep the compiled, unmapped scene ready for the next key.
    }

    on_VisibleChanged: {
        if (!_visible) _unloadTimer.restart()
    }

    Loader {
        id: _panelLoader
        active: false
        asynchronous: !root._visible
        sourceComponent: Component {
            PanelWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

                visible:osdPresence.present
                screen: {
                    var focused = Hyprland.focusedMonitor
                    if (focused) {
                        var s = Quickshell.screens.find(function(sc) {
                            return sc.name === focused.name
                        })
                        if (s) return s
                    }
                    return Quickshell.screens[0]
                }

                WlrLayershell.namespace:     "quickshell:osd"
                WlrLayershell.layer:         WlrLayer.Top
                WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
                color:         "transparent"
                exclusiveZone: -1
                mask:          Region {}

                anchors {
                    top:   true
                    right: true
                }

                implicitWidth:  372
                implicitHeight: 112

                GlassBackdrop { id: glassBackdrop; element: "osd" }

                Item {
                    id: pill
                    width:  352
                    height: 72
                    anchors.top:         parent.top
                    anchors.right:       parent.right
                    anchors.topMargin:   40
                    anchors.rightMargin: 12

                    opacity: root._visible ? 1.0 : 0.0
                    scale:   root._visible ? 1.0 : 0.94

                    Behavior on opacity {
                        NumberAnimation {
                            duration: Math.min(120,ShellMotion.fade())
                            easing.type: Easing.OutCubic
                        }
                    }
                    Behavior on scale {
                        NumberAnimation {
                            duration: Math.min(120,ShellMotion.fade())
                            easing.type: Easing.OutBack
                            easing.overshoot: 0.25
                        }
                    }

                    transformOrigin: Item.TopRight

                    property bool armed: false
                    Timer {
                        interval: 50
                        running:  true
                        onTriggered: pill.armed = true
                    }

                    BoxGlass {
                        anchors.fill: parent
                        backdrop:     glassBackdrop
                        radius:       24
                        color:        "#30000000"
                        light:        "#55ffffff"
                        rimSize:      0.014
                        rimStrength:  1.1
                    }

                    Item {
                        id: contentArea
                        anchors {
                            fill:         parent
                            leftMargin:   14
                            rightMargin:  14
                            topMargin:    9
                            bottomMargin: 9
                        }

                        CFText {
                            id: _label
                            anchors.top:  parent.top
                            anchors.left: parent.left
                            text:           root._currentLabel
                            font.pixelSize: 13
                            font.weight:    Font.Bold
                            color: Theme.ink(parent, false)
                        }

                        CFText {
                            anchors.top:   parent.top
                            anchors.right: parent.right
                            visible:root._currentType!=="volume"
                            text:           root.livePercent + " %"
                            font.pixelSize: 13
                            color: Qt.rgba(1, 1, 1, 0.65)
                        }

                        Item {
                            id: sliderRow
                            anchors.top:       _label.bottom
                            anchors.left:      parent.left
                            anchors.right:     parent.right
                            anchors.topMargin: 7
                            height: 16

                            CFVI {
                                id: iconLeft
                                anchors.left:           parent.left
                                anchors.verticalCenter: parent.verticalCenter
                                icon:  root._currentIconL
                                size:  14
                                color: "#bbffffff"
                            }

                            CFVI {
                                id: iconRight
                                anchors.right:          parent.right
                                anchors.verticalCenter: parent.verticalCenter
                                icon:  root._currentIconH
                                size:  18
                                color: "#ffffffff"
                            }

                            Item {
                                id: trackArea
                                anchors.left:           iconLeft.right
                                anchors.right:          iconRight.left
                                anchors.leftMargin:     8
                                anchors.rightMargin:    8
                                anchors.verticalCenter: parent.verticalCenter
                                height: 6

                                Rectangle {
                                    anchors.fill: parent
                                    radius:       3
                                    color:        Qt.rgba(1, 1, 1, 0.20)
                                }

                                property real shown: Math.max(0.0, Math.min(1.0, root.liveValue))

                                Behavior on shown {
                                    enabled: pill.armed
                                    SmoothedAnimation { velocity: 3.0 }
                                }

                                Rectangle {
                                    anchors.left:   parent.left
                                    anchors.top:    parent.top
                                    anchors.bottom: parent.bottom
                                    radius:         3
                                    color:          root._currentFill
                                    width:          parent.width * parent.shown
                                }
                            }
                        }

                        Row {
                            id: dotsRow
                            anchors.top:         sliderRow.bottom
                            anchors.topMargin:   3
                            anchors.left:        sliderRow.left
                            anchors.leftMargin:  iconLeft.width + 8
                            anchors.right:       sliderRow.right
                            anchors.rightMargin: iconRight.width + 8
                            visible:             root._currentType !== "kbdbrt"

                            Repeater {
                                model: root._currentSteps
                                delegate: Item {
                                    required property int index
                                    width:  dotsRow.width / root._currentSteps
                                    height: 5

                                    Rectangle {
                                        anchors.centerIn: parent
                                        width:   3
                                        height:  3
                                        radius:  1.5
                                        color: (index + 1) <= Math.round(root.liveValue * root._currentSteps)
                                               ? "#ffffffff"
                                               : Qt.rgba(1, 1, 1, 0.28)

                                        Behavior on color {
                                            enabled: pill.armed
                                            ColorAnimation { duration:RenderPolicy.ShellMotion.duration(80) }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
