pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.components
import qs.components.glass
import qs.services
import qs.ui.topbar.statusarea.notifcenter
import "mac"


WlSessionLockSurface {
    id: root

    readonly property bool themed: false

    required property WlSessionLock lock
    required property LockContext context

    readonly property bool unlocking: unlockAnim.running
    readonly property bool controlCenterAvailable: ShellConfig.options.lockscreen.showControlCenter
    property bool controlCenterOpen: false

    LiquidGlassBackdrop {
        id: lockBackdrop
        tint: "transparent"
        wallpaperPath: root.context.wallpaperSource.toString().replace(/^file:\/\//, "")
        screenSize: Qt.size(root.width, root.height)
        windowPosition: Qt.point(0, 0)
        blurRadius: 1.0

        Component.onCompleted: GlassRegistry.register(root, lockBackdrop)
        Component.onDestruction: GlassRegistry.unregister(lockBackdrop)
    }
    readonly property bool reduceMotion: ShellConfig.options.appearance.reduceMotion

    color: "transparent"

    SystemClock {
        id: clock
        precision: SystemClock.Seconds
    }

    readonly property string timeText: Qt.formatTime(clock.date, "h:mm")
    readonly property string dateText: Qt.formatDate(clock.date, "ddd MMM d")

    function playUnlock() {
        if (unlockAnim.running) return
        unlockAnim.start()
    }

    Connections {
        target: root.context
        function onUnlocking() { root.playUnlock() }
    }

    SequentialAnimation {
        id: unlockAnim

        ParallelAnimation {
            NumberAnimation { target: content; property: "opacity"; to: 0; duration: root.reduceMotion ? 1 : root.context.unlockAnimDuration - 100; easing.type: Easing.InQuad }
            NumberAnimation { target: content; property: "scale"; to: 0.96; duration: root.reduceMotion ? 1 : root.context.unlockAnimDuration - 100; easing.type: Easing.InQuad }
            NumberAnimation { target: background; property: "opacity"; to: 0; duration: root.reduceMotion ? 1 : root.context.unlockAnimDuration; easing.type: Easing.InQuad }
        }
    }

    Item {
        id: background
        anchors.fill: parent
        opacity: 0

        Behavior on opacity {
            NumberAnimation { duration: root.reduceMotion ? 1 : 200; easing.type: Easing.OutCubic }
        }

        Image {
            id: wallpaperImage
            anchors.fill: parent
            source: root.context.wallpaperSource
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            cache: true
            smooth: true

            sourceSize: Qt.size(root.width * (root.screen?.devicePixelRatio ?? 1),
                                 root.height * (root.screen?.devicePixelRatio ?? 1))

            onStatusChanged: {
                if (status === Image.Ready) background.opacity = 1
            }

            scale: root.reduceMotion ? 1 : 1.04
            Behavior on scale {
                NumberAnimation { duration: root.reduceMotion ? 1 : 900; easing.type: Easing.OutCubic }
            }
            Component.onCompleted: {
                wallpaperImage.scale = 1
            }
        }

        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.rgba(0, 0, 0, 0.22) }
                GradientStop { position: 0.35; color: Qt.rgba(0, 0, 0, 0.0) }
                GradientStop { position: 0.72; color: Qt.rgba(0, 0, 0, 0.0) }
                GradientStop { position: 1.0; color: Qt.rgba(0, 0, 0, 0.30) }
            }
        }
    }

    Item {
        id: content
        anchors.fill: parent

        opacity: reduceMotion ? 1 : 0
        scale: reduceMotion ? 1 : 1.06

        transform: Translate {
            id: contentTranslate
            y: root.reduceMotion ? 0 : -24
            Behavior on y {
                NumberAnimation { duration: root.reduceMotion ? 1 : 480; easing.type: Easing.OutCubic }
            }
        }

        Component.onCompleted: {
            content.opacity = 1
            content.scale = 1
            contentTranslate.y = 0
        }
        Behavior on opacity {
            NumberAnimation { duration: root.reduceMotion ? 1 : 380; easing.type: Easing.OutCubic }
        }
        Behavior on scale {
            NumberAnimation { duration: root.reduceMotion ? 1 : 380; easing.type: Easing.OutCubic }
        }

        MouseArea {
            anchors.fill: parent
            enabled: root.controlCenterOpen
            onClicked: root.controlCenterOpen = false
        }

        LockStatusIndicators {
            id: statusIndicators
            anchors.top: parent.top
            anchors.right: parent.right
            anchors.topMargin: 20
            anchors.rightMargin: 24
        }

        MouseArea {
            visible: root.controlCenterAvailable
            anchors.fill: statusIndicators
            anchors.margins: -10
            cursorShape: Qt.PointingHandCursor
            onClicked: root.controlCenterOpen = !root.controlCenterOpen
        }

        LockControlCenter {
            id: lockControlCenter
            glassBackdrop: lockBackdrop
            open: root.controlCenterOpen && root.controlCenterAvailable
            anchors.top: statusIndicators.bottom
            anchors.topMargin: 14
            anchors.right: parent.right
            anchors.rightMargin: 14
        }

        Text {
            id: dateLabel
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: Math.round(parent.height * 0.075)
            text: root.dateText
            color: "#f2ffffff"
            opacity: 0.92
            font.family: "SF Pro Display"
            font.pixelSize: Math.round(25 * Math.max(0.6, parent.height / 1200))
            font.weight: Font.DemiBold
            renderType: Text.NativeRendering
            layer.enabled: true
            layer.effect: MultiEffect {
                shadowEnabled: true
                shadowColor: "#40000000"
                shadowBlur: 0.6
            }
        }

        Row {
            id: clockRow
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: dateLabel.bottom
            anchors.topMargin: 4
            spacing: 0

            layer.enabled: true

            layer.smooth: true

            readonly property var clockCfg: ShellConfig.options.lockscreen
            readonly property var clockStyle: LockClockStyle.styleAt(clockCfg.clockStyle)
            readonly property int clockWeightQt: LockClockStyle.weightFor(clockCfg.clockWeight)

            // Follow the Tahoe/MacShell lock-screen scale: the clock is a focal
            // element and should scale with display height, not stop at 92 px.
            readonly property int baseDigitSize: Math.round(172 * Math.max(0.6, root.height / 1200))
            readonly property int targetDigitSize: Math.round((clockCfg.clockLarge ? baseDigitSize : baseDigitSize * 0.58) * (1 - 0.46 * macPlayer.squash))

            property int digitSize: targetDigitSize
            onTargetDigitSizeChanged: digitSize = targetDigitSize
            Behavior on digitSize { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }

            readonly property var timeParts: root.timeText.split(":")

            readonly property color textColor: "#f2ffffff"

            Text {
                text: clockRow.timeParts[0] ?? ""
                color: clockRow.textColor
                font.family: clockRow.clockStyle.family
                font.italic: clockRow.clockStyle.italic
                font.letterSpacing: clockRow.clockStyle.spacing
                font.pixelSize: clockRow.digitSize
                font.weight: clockRow.clockWeightQt
                font.features: { "tnum": 1 }
                renderType: Text.NativeRendering
            }

            Text {
                text: ":"
                color: clockRow.textColor
                font.family: clockRow.clockStyle.family
                font.italic: clockRow.clockStyle.italic

                font.pixelSize: clockRow.digitSize
                font.weight: clockRow.clockWeightQt
                font.features: { "tnum": 1 }
                renderType: Text.NativeRendering
            }

            Text {
                text: clockRow.timeParts[1] ?? ""
                color: clockRow.textColor
                font.family: clockRow.clockStyle.family
                font.italic: clockRow.clockStyle.italic
                font.letterSpacing: clockRow.clockStyle.spacing
                font.pixelSize: clockRow.digitSize
                font.weight: clockRow.clockWeightQt
                font.features: { "tnum": 1 }
                renderType: Text.NativeRendering
            }
        }

        ShaderEffectSource {
            id: clockBackdropSource
            anchors.fill: clockRow
            sourceItem: background
            sourceRect: Qt.rect(
                clockRow.mapToItem(content, 0, 0).x,
                clockRow.mapToItem(content, 0, 0).y,
                clockRow.width,
                clockRow.height
            )
            hideSource: false
            live: true
            visible: false
        }

        MultiEffect {
            id: clockBackdropBlur
            anchors.fill: clockRow
            source: clockBackdropSource
            blurEnabled: true
            blur: 1.0
            blurMax: 64
            blurMultiplier: 1.2
            brightness: 0.15
            autoPaddingEnabled: false
            maskEnabled: true
            maskSource: clockRow

            maskThresholdMin: 0.5
            maskSpreadAtMin: 1.0
            visible: !clockGlass.glassOn
        }

        ShaderEffect {
            id: clockGlass
            anchors.fill: clockRow
            blending: true

            readonly property bool glassOn: lockBackdrop.ready && lockBackdrop.captureSettled
            visible: glassOn && clockRow.width > 0 && clockRow.height > 0

            property variant maskTex: clockRow
            property variant backTex: lockBackdrop.blurSource
            property vector2d size: Qt.vector2d(clockRow.width, clockRow.height)
            property vector2d screenOrigin: Qt.vector2d(0, 0)
            property vector2d backgroundSize: Qt.vector2d(lockBackdrop.screenSize.width, lockBackdrop.screenSize.height)
            property real ringRadius: Math.max(3, clockRow.digitSize * 0.075)
            property real thickness: clockRow.digitSize * 0.09
            property real highlightStrength: 0.55
            property real highlightWidth: Math.max(1.5, clockRow.digitSize * 0.033)
            property real saturation: 1.33
            property real lift: 0.10

            function syncOrigin() {
                var p = clockRow.mapToItem(null, 0, 0)
                if (p.x !== screenOrigin.x || p.y !== screenOrigin.y)
                    screenOrigin = Qt.vector2d(p.x, p.y)
            }

            Component.onCompleted: syncOrigin()
            onWidthChanged: syncOrigin()
            onHeightChanged: syncOrigin()

            Connections {
                target: clockGlass.Window.window
                ignoreUnknownSignals: true

                function onAfterAnimating() {
                    clockGlass.syncOrigin()
                }
            }

            vertexShader: Qt.resolvedUrl(Quickshell.shellDir + "/assets/shaders/liquidglass/GlyphGlass.vert.qsb")
            fragmentShader: Qt.resolvedUrl(Quickshell.shellDir + "/assets/shaders/liquidglass/GlyphGlass.frag.qsb")
        }

        LockNotifications {
            id: notifStack
            glassBackdrop: lockBackdrop
            suspended: root.controlCenterOpen
            width: Math.min(340 * Math.max(0.6, root.height / 1200), root.width * 0.36)
            anchors.right: parent.right
            anchors.rightMargin: 18 * Math.max(0.6, root.height / 1200)
            anchors.top: statusIndicators.bottom
            anchors.topMargin: 14 * Math.max(0.6, root.height / 1200)
        }

        Item {
            id: clockExtent
            height: clockRow.y + clockRow.height - Math.round(root.height * 0.075)
        }

        MacNowPlaying {
            id: macPlayer
            sceneParent: background
            clock: clockExtent
            login: loginArea
            isPrimary: ShellConfig.options.lockscreen.showMediaPlayer
            shown: !root.unlocking
            leaving: root.unlocking
        }

        Column {
            id: loginArea
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: Math.round(parent.height * 0.072)
            spacing: 10

            Item {
                id: avatarWrap
                anchors.horizontalCenter: parent.horizontalCenter
                width: 70
                height: 70

                CFClippingRect {
                    anchors.fill: parent
                    radius: width / 2

                    Image {
                        id: avatarImg
                        anchors.fill: parent
                        source: root.context.avatarUrl
                        fillMode: Image.PreserveAspectCrop
                        asynchronous: true
                        smooth: true
                        cache: true
                        opacity: status === Image.Ready ? 1 : 0

                        sourceSize: Qt.size(70 * (root.screen?.devicePixelRatio ?? 1), 70 * (root.screen?.devicePixelRatio ?? 1))

                        Behavior on opacity {
                            NumberAnimation { duration: root.reduceMotion ? 1 : 150; easing.type: Easing.OutCubic }
                        }
                    }

                    Rectangle {
                        anchors.fill: parent
                        opacity: avatarImg.status === Image.Ready ? 0 : 1
                        color: Qt.rgba(1, 1, 1, 0.14)

                        Behavior on opacity {
                            NumberAnimation { duration: root.reduceMotion ? 1 : 150; easing.type: Easing.OutCubic }
                        }

                        Text {
                            anchors.centerIn: parent
                            text: (Quickshell.env("USER") || "?").charAt(0).toUpperCase()
                            color: "#ffffff"
                            font.family: "SF Pro Display"
                            font.pixelSize: 28
                            font.weight: Font.DemiBold
                            renderType: Text.NativeRendering
                        }
                    }
                }

                Rectangle {
                    anchors.fill: parent
                    radius: width / 2
                    color: "transparent"
                    border.color: Qt.rgba(1, 1, 1, 0.35)
                    border.width: 1
                }
            }

            Text {
                id: accountLabel
                anchors.horizontalCenter: parent.horizontalCenter
                text: Quickshell.env("USER") || ""
                color: Qt.rgba(1, 1, 1, 0.94)
                font.family: "SF Pro Display"
                font.pixelSize: 15
                font.weight: Font.DemiBold
                renderType: Text.NativeRendering
                layer.enabled: true
                layer.effect: MultiEffect {
                    shadowEnabled: true
                    shadowColor: "#50000000"
                    shadowBlur: 0.4
                    shadowVerticalOffset: 1
                }
                opacity: root.unlocking ? 0 : 1
                Behavior on opacity { NumberAnimation { duration: root.reduceMotion ? 1 : 180; easing.type: Easing.OutCubic } }
            }

            Item {
                id: passField
                anchors.horizontalCenter: parent.horizontalCenter
                width: passInput.text.length > 0 || passInput.activeFocus ? 236 : 210
                height: 36
                scale: passInput.activeFocus ? 1.015 : 1
                transform: Translate { id: passShake; x: 0 }
                Behavior on width { NumberAnimation { duration: 360; easing.type: Easing.OutCubic } }
                Behavior on scale { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }

                ListModel { id: passwordDots }
                function syncDots() {
                    const count = passInput.text.length
                    while (passwordDots.count > count) passwordDots.remove(passwordDots.count - 1)
                    while (passwordDots.count < count) passwordDots.append({})
                }

                CFClippingRect {
                    id: pill
                    anchors.fill: parent
                    radius: height / 2

                    Rectangle {
                        anchors.fill: parent
                        radius: pill.radius
                        gradient: Gradient {
                            GradientStop { position: 0; color: "#36ffffff" }
                            GradientStop { position: 0.45; color: "#25ffffff" }
                            GradientStop { position: 1; color: "#17ffffff" }
                        }
                    }

                    BoxGlass {
                        anchors.fill: parent
                        backdrop: lockBackdrop
                        radius: pill.radius
                        color: Qt.rgba(1, 1, 1, 0.11)
                        light: Qt.rgba(1, 1, 1, passInput.activeFocus ? 0.48 : 0.34)
                        rimStrength: passInput.activeFocus ? 1.25 : 0.9
                        highlightEnabled: true
                    }

                    Rectangle {
                        anchors.fill: parent
                        radius: pill.radius
                        color: "transparent"
                        border.width: 1
                        border.color: Qt.rgba(1, 1, 1, passInput.activeFocus ? 0.52 : 0.24)
                        Behavior on border.color { ColorAnimation { duration: 180; easing.type: Easing.OutCubic } }
                    }

                    TextInput {
                        id: passInput
                        anchors.fill: parent
                        anchors.leftMargin: 18
                        anchors.rightMargin: 18
                        verticalAlignment: Text.AlignVCenter
                        color: "#ffffff"
                        font.family: "SF Pro Display"
                        font.pixelSize: 16
                        font.weight: Font.Medium
                        echoMode: TextInput.NoEcho
                        clip: true
                        renderType: Text.NativeRendering
                        cursorVisible: activeFocus && text.length === 0
                        selectionColor: Qt.rgba(1, 1, 1, 0.25)
                        inputMethodHints: Qt.ImhSensitiveData | Qt.ImhNoPredictiveText
                        enabled: !root.context.unlockInProgress

                        focus: true
                        onActiveFocusChanged: {
                            if (!activeFocus && !root.unlocking)
                                passInput.forceActiveFocus()
                        }

                        property bool _syncingFromContext: false

                        onTextChanged: {
                            passField.syncDots()
                            if (!_syncingFromContext)
                                root.context.updateText(text)
                        }
                        onAccepted: root.context.tryUnlock()

                        Connections {
                            target: root.context
                            function onCurrentTextChanged() {
                                if (passInput.text === root.context.currentText)
                                    return
                                passInput._syncingFromContext = true
                                passInput.text = root.context.currentText
                                passInput._syncingFromContext = false
                                passField.syncDots()
                            }
                            function onFailed() { wiggleAnim.restart() }
                        }

                        Text {
                            anchors.fill: parent
                            visible: passInput.text.length === 0
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                            text: qsTr("Enter Password")
                            color: Qt.rgba(1, 1, 1, 0.68)
                            font.family: "SF Pro Display"
                            font.pixelSize: 14
                            renderType: Text.NativeRendering
                            enabled: false
                        }

                        Row {
                            id: dotsRow
                            anchors.left: parent.left
                            anchors.leftMargin: 0
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 5
                            visible: passInput.text.length > 0

                            Repeater {
                                model: passwordDots
                                delegate: Item {
                                    required property int index
                                    width: 9
                                    height: 10
                                    Rectangle {
                                        id: passwordDot
                                        anchors.centerIn: parent
                                        width: 6
                                        height: 6
                                        radius: width / 2
                                        color: "white"
                                        scale: 0.25
                                        opacity: 0
                                        Component.onCompleted: appear.start()
                                        NumberAnimation {
                                            id: appear
                                            target: passwordDot
                                            properties: "scale,opacity"
                                            to: 1
                                            duration: 190
                                            easing.type: Easing.OutBack
                                        }
                                    }
                                }
                            }
                        }

                        Text {
                            anchors.right: parent.right
                            anchors.rightMargin: 14
                        anchors.verticalCenter: parent.verticalCenter
                        visible: root.context.unlockInProgress
                            text: qsTr("Checking…")
                            color: Qt.rgba(1, 1, 1, 0.72)
                            font.family: "SF Pro Display"
                            font.pixelSize: 12
                            opacity: 0.65
                            SequentialAnimation on opacity {
                                running: root.context.unlockInProgress
                                loops: Animation.Infinite
                                NumberAnimation { to: 0.92; duration: 420; easing.type: Easing.InOutSine }
                                NumberAnimation { to: 0.48; duration: 420; easing.type: Easing.InOutSine }
                            }
                        renderType: Text.NativeRendering
                        }
                    }
                }

                SequentialAnimation {
                    id: wiggleAnim
                    loops: 1
                    running: false

                    PropertyAction { target: passShake; property: "x"; value: 0 }
                    NumberAnimation { target: passShake; property: "x"; to: root.reduceMotion ? 0 : -8; duration: 60; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: passShake; property: "x"; to: root.reduceMotion ? 0 : 8; duration: 60; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: passShake; property: "x"; to: root.reduceMotion ? 0 : -5; duration: 60; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: passShake; property: "x"; to: root.reduceMotion ? 0 : 5; duration: 60; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: passShake; property: "x"; to: 0; duration: 80; easing.type: Easing.OutCubic }
                }
            }

            Text {
                id: subtitleLabel
                anchors.horizontalCenter: parent.horizontalCenter
                width: passField.width + 16
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                elide: Text.ElideRight
                text: root.context.unlockInProgress
                    ? qsTr("Checking password…")
                    : root.context.lockMessage.length > 0
                        ? root.context.lockMessage
                        : (root.context.showFailure
                        ? qsTr("Wrong Password")
                        : (root.context.fprintActive
                            ? qsTr("Scanning fingerprint…")
                            : qsTr("Touch ID or Enter Password")))
                color: root.context.showFailure
                    ? "#ffb4ab"
                    : Qt.rgba(1, 1, 1, 0.65)
                font.family: "SF Pro Display"
                font.weight: Font.DemiBold
                font.pixelSize: 11
                renderType: Text.NativeRendering
            }
        }
    }
}
