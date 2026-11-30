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
import "mac" as Mac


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
    // MacShell/Tahoe sizes the complete login stack from a 1200 px reference.
    // Keep the lock controls proportional on laptop and scaled displays.
    readonly property real layoutScale: Math.max(0.6, height / 1200)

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
            anchors.bottomMargin: Math.round(78 * root.layoutScale)
            spacing: 10 * root.layoutScale

            Item {
                id: avatarWrap
                anchors.horizontalCenter: parent.horizontalCenter
                width: 70 * root.layoutScale
                height: width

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

                        sourceSize: Qt.size(width * (root.screen?.devicePixelRatio ?? 1), height * (root.screen?.devicePixelRatio ?? 1))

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
                            font.pixelSize: 28 * root.layoutScale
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
                font.pixelSize: 15 * root.layoutScale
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
                width: (passInput.text.length > 0 || engaged ? 236 : 210) * root.layoutScale
                height: 36 * root.layoutScale
                property bool engaged: false
                property bool submitPressed: false
                readonly property bool pressed: submitPressed || root.context.unlockInProgress || goButtonMouse.pressed
                transform: [
                    Translate { id: passShake; x: 0 },
                    Scale {
                        origin.x: passField.width / 2
                        origin.y: passField.height / 2
                        xScale: passField.pressed ? 1.045 : 1
                        yScale: passField.pressed ? 0.86 : 1
                        Behavior on xScale { NumberAnimation { duration: root.reduceMotion ? 1 : (passField.pressed ? 140 : 420); easing.type: Easing.OutQuint } }
                        Behavior on yScale { NumberAnimation { duration: root.reduceMotion ? 1 : (passField.pressed ? 140 : 420); easing.type: Easing.OutQuint } }
                    }
                ]
                Behavior on width { NumberAnimation { duration: root.reduceMotion ? 1 : 450; easing.type: Easing.OutQuint } }
                property point hoverPoint: Qt.point(width / 2, 0)

                HoverHandler {
                    id: passHover
                    cursorShape: Qt.IBeamCursor
                    onPointChanged: passField.hoverPoint = Qt.point(point.position.x, point.position.y)
                }

                ListModel { id: passwordDots }
                function syncDots() {
                    const want = passInput.text.length
                    let alive = 0
                    for (let i = 0; i < passwordDots.count; ++i)
                        if (!passwordDots.get(i).dying) ++alive
                    while (alive < want) { passwordDots.append({ dying: false }); ++alive }
                    for (let i = passwordDots.count - 1; i >= 0 && alive > want; --i) {
                        if (!passwordDots.get(i).dying) {
                            passwordDots.setProperty(i, "dying", true)
                            --alive
                        }
                    }
                }

                CFClippingRect {
                    id: pill
                    anchors.fill: parent
                    radius: height / 2

                    Glass {
                        anchors.fill: parent
                        src: lockBackdrop.blurSource
                        frame: content
                        cornerR: pill.radius
                        thickness: 18
                        strength: 1.0
                        tint: 0.50
                        rim: 0.5
                        shadowAmt: 0.4
                        dark: true
                    }

                    TextInput {
                        id: passInput
                        anchors.fill: parent
                        anchors.leftMargin: 16 * root.layoutScale
                        anchors.rightMargin: 34 * root.layoutScale
                        verticalAlignment: Text.AlignVCenter
                        color: "#ffffff"
                        font.family: "SF Pro Display"
                        font.pixelSize: 14 * root.layoutScale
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

                        Keys.onPressed: event => {
                            passField.engaged = true
                            if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter)
                                passField.submitPressed = true
                        }
                        Keys.onReleased: event => {
                            if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter)
                                passField.submitPressed = false
                        }

                        onTextChanged: {
                            if (text.length > 0) passField.engaged = true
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
                            function onFailed() { passField.engaged = true; wiggleAnim.restart(); passGlowPulse.restart() }
                            function onUnlocking() { passField.submitPressed = false }
                        }

                        Text {
                            anchors.fill: parent
                            opacity: passInput.text.length === 0 ? 1 : 0
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                            text: qsTr("Enter Password")
                            color: Qt.rgba(1, 1, 1, 0.68)
                            font.family: "SF Pro Display"
                            font.pixelSize: 14 * root.layoutScale
                            renderType: Text.NativeRendering
                            enabled: false
                            Behavior on opacity { NumberAnimation { duration: root.reduceMotion ? 1 : 140; easing.type: Easing.OutCubic } }
                        }

                        Item {
                            id: dotsViewport
                            anchors.left: parent.left
                            anchors.leftMargin: 16 * root.layoutScale
                            anchors.right: goButton.left
                            anchors.rightMargin: 8 * root.layoutScale
                            anchors.verticalCenter: parent.verticalCenter
                            height: 12 * root.layoutScale
                            clip: true
                            visible: passInput.text.length > 0
                            Row {
                                id: dotsRow
                                anchors.verticalCenter: parent.verticalCenter
                                x: Math.min(0, parent.width - width)
                                Behavior on x { NumberAnimation { duration: root.reduceMotion ? 1 : 220; easing.type: Easing.OutCubic } }
                                Repeater {
                                    model: passwordDots
                                    delegate: Item {
                                        required property int index
                                        required property bool dying
                                        readonly property real step: 12 * root.layoutScale
                                        property real grow: 0
                                        width: step * grow
                                        height: 12 * root.layoutScale
                                        Component.onCompleted: grow = 1
                                        onDyingChanged: if (dying) { grow = 0; dotGone.start() }
                                        Behavior on grow { NumberAnimation { duration: root.reduceMotion ? 1 : (dying ? 200 : 240); easing.type: Easing.OutCubic } }
                                        Rectangle {
                                            x: 2.5 * root.layoutScale
                                            anchors.verticalCenter: parent.verticalCenter
                                            width: 7 * root.layoutScale
                                            height: width
                                            radius: width / 2
                                            color: "white"
                                            opacity: parent.grow
                                            scale: 0.35 + 0.65 * parent.grow
                                        }
                                        Timer {
                                            id: dotGone
                                            interval: 230
                                            onTriggered: {
                                                for (let i = passwordDots.count - 1; i >= 0; --i) {
                                                    if (passwordDots.get(i).dying) { passwordDots.remove(i); break }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }

                    }

                    Item {
                        id: goButton
                        anchors.right: parent.right
                        anchors.rightMargin: 6 * root.layoutScale
                        anchors.verticalCenter: parent.verticalCenter
                        width: 24 * root.layoutScale
                        height: width
                        readonly property bool shown: passInput.text.length > 0 || root.context.unlockInProgress
                        opacity: shown ? 1 : 0
                        scale: shown ? 1 : 0.4
                        visible: opacity > 0.01
                        Behavior on opacity { NumberAnimation { duration: root.reduceMotion ? 1 : 200; easing.type: Easing.OutCubic } }
                        Behavior on scale { NumberAnimation { duration: root.reduceMotion ? 1 : 340; easing.type: Easing.OutQuint } }

                        Rectangle {
                            anchors.fill: parent
                            radius: width / 2
                            color: Qt.rgba(1, 1, 1, goButtonMouse.pressed ? 0.42 : 0.26)
                            visible: !root.context.unlockInProgress
                            Behavior on color { ColorAnimation { duration: 120 } }
                        }
                        Canvas {
                            anchors.fill: parent
                            visible: !root.context.unlockInProgress
                            onPaint: {
                                const c = getContext("2d"); c.reset()
                                c.strokeStyle = "white"; c.lineWidth = Math.max(1.6, width * 0.085)
                                c.lineCap = "round"; c.lineJoin = "round"
                                c.beginPath(); c.moveTo(width * 0.28, height * 0.5); c.lineTo(width * 0.72, height * 0.5); c.stroke()
                                c.beginPath(); c.moveTo(width * 0.53, height * 0.31); c.lineTo(width * 0.72, height * 0.5); c.lineTo(width * 0.53, height * 0.69); c.stroke()
                            }
                            onWidthChanged: requestPaint()
                        }
                        Canvas {
                            id: authSpinner
                            anchors.fill: parent
                            visible: root.context.unlockInProgress
                            onPaint: {
                                const c = getContext("2d"); c.reset()
                                c.strokeStyle = "white"; c.lineWidth = Math.max(1.6, width * 0.09); c.lineCap = "round"
                                c.beginPath(); c.arc(width / 2, height / 2, width * 0.36, 0, Math.PI * 1.4); c.stroke()
                            }
                            onWidthChanged: requestPaint()
                            RotationAnimator on rotation {
                                from: 0; to: 360; duration: 800; loops: Animation.Infinite
                                running: root.context.unlockInProgress && !root.reduceMotion
                            }
                        }
                        MouseArea {
                            id: goButtonMouse
                            anchors.fill: parent
                            enabled: goButton.visible && !root.context.unlockInProgress
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.context.tryUnlock()
                        }
                    }
                }

                Item {
                    id: passGlow
                    anchors.fill: parent
                    opacity: 0
                    Rectangle {
                        anchors.fill: parent
                        radius: height / 2
                        color: "transparent"
                        border.width: 1.5
                        border.color: "white"
                        opacity: passGlow.opacity * 0.9
                        layer.enabled: true
                        layer.effect: MultiEffect {
                            shadowEnabled: true
                            shadowColor: Qt.rgba(1, 1, 1, 0.55)
                            shadowBlur: 0.8
                            shadowScale: 1.04
                        }
                    }
                    SequentialAnimation on opacity {
                        id: passGlowPulse
                        running: false
                        NumberAnimation { to: 1; duration: root.reduceMotion ? 1 : 280; easing.type: Easing.OutCubic }
                        PauseAnimation { duration: 220 }
                        NumberAnimation { to: 0; duration: root.reduceMotion ? 1 : 500; easing.type: Easing.InOutCubic }
                    }
                }

                Mac.ContourGlow {
                    cornerR: passField.height / 2
                    hovered: passHover.hovered || passField.pressed
                    boost: passField.pressed ? 1.6 : 1.0
                    at: passField.hoverPoint
                    glowColor: "white"
                }

                SequentialAnimation {
                    id: wiggleAnim
                    loops: 1
                    running: false

                    PropertyAction { target: passShake; property: "x"; value: 0 }
                    NumberAnimation { target: passShake; property: "x"; to: root.reduceMotion ? 0 : -16 * root.layoutScale; duration: root.reduceMotion ? 1 : 55; easing.type: Easing.OutQuint }
                    NumberAnimation { target: passShake; property: "x"; to: root.reduceMotion ? 0 : 14 * root.layoutScale; duration: root.reduceMotion ? 1 : 80; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: passShake; property: "x"; to: root.reduceMotion ? 0 : -10 * root.layoutScale; duration: root.reduceMotion ? 1 : 75; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: passShake; property: "x"; to: root.reduceMotion ? 0 : 7 * root.layoutScale; duration: root.reduceMotion ? 1 : 70; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: passShake; property: "x"; to: root.reduceMotion ? 0 : -3 * root.layoutScale; duration: root.reduceMotion ? 1 : 65; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: passShake; property: "x"; to: 0; duration: root.reduceMotion ? 1 : 90; easing.type: Easing.OutQuint }
                }
            }

            Text {
                id: subtitleLabel
                anchors.horizontalCenter: parent.horizontalCenter
                width: passField.width + 16 * root.layoutScale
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
                opacity: passField.engaged || root.context.unlockInProgress || root.context.lockMessage.length > 0 || root.context.showFailure ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
                color: root.context.showFailure
                    ? "#ffb4ab"
                    : Qt.rgba(1, 1, 1, 0.65)
                font.family: "SF Pro Display"
                font.weight: Font.DemiBold
                font.pixelSize: 12 * root.layoutScale
                renderType: Text.NativeRendering
            }
        }
    }
}
