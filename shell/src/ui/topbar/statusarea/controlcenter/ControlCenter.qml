import qs.startup as Startup
import qs as PadUI
import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Io
import Quickshell.Bluetooth
import Quickshell.Services.Pipewire
import Quickshell.Hyprland
import qs.ui.topbar.statusarea.controlcenter.panels
import qs.ui.topbar.statusarea.notifcenter
import qs.services
import qs.components
import qs.components.glass
import qs.ui.widgets

Scope {
    id: root

    property bool opened: false
    property bool controllerExpanded: false
    signal closing()
    Binding { target: WorkspaceOverviewState; property: "tileShown"; value: root.opened && ShellConfig.ccWidgetVisible("workspacesWidget") }
    property alias wifiOpened: wifiPanel.opened
    property alias btOpened: bluetoothPanel.opened
    property alias themeOpened: themePanel.opened
    property alias playerExpanded: playerPanel.opened
    property alias timerOpened: timerPanel.opened
    property alias alarmOpened: alarmPanel.opened
    property alias stopwatchOpened: stopwatchPanel.opened
    property real themePanelHeight: 180
    readonly property var panels: [wifiPanel, bluetoothPanel, themePanel, playerPanel, timerPanel, alarmPanel, stopwatchPanel]
    readonly property bool gridCovered: panels.some(panel => panel.busy)
    readonly property bool subOpened: panels.some(panel => panel.opened && panel !== playerPanel)

    ExpandingPanel { id: wifiPanel }
    ExpandingPanel { id: bluetoothPanel }
    ExpandingPanel { id: themePanel }
    ExpandingPanel { id: playerPanel }
    ExpandingPanel { id: timerPanel }
    ExpandingPanel { id: alarmPanel }
    ExpandingPanel { id: stopwatchPanel }

    // The timer, alarm and stopwatch stay open when these close.
    function closeLargePanels() {
        wifiOpened = false
        btOpened = false
        themeOpened = false
        playerExpanded = false
    }

    readonly property int animationDur:root.opened ? ShellMotion.enter(.56):ShellMotion.exit(.55)
    readonly property int gridImplicitWidth: ControlCatalog.start(ControlCatalog.gridW)
    readonly property int _visibleGridHeight: themePanel.busy ? Math.ceil(root.themePanelHeight) : ControlCatalog.start(ControlCatalog.shownRows)

    // A control that was just removed fades out where it was.
    property var _slots: ({})
    function slotOf(uid) {
        const slot = ControlCatalog.packedLayout[uid]
        if (slot) root._slots[uid] = slot
        return root._slots[uid] || { xPos: 0, yPos: 0 }
    }

    ControlActions {
        id: ccActions
        overlayActive: root._ccLoaderActive
        onCloseRequested: {
            root.closing()
            root.finishControlCenterClose()
        }
    }

    property string _currentWs: ""
    Process {
        id: _wsGet
        command: ["hyprctl", "activeworkspace", "-j"]
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    var ws = JSON.parse(text.trim())
                    if (root._currentWs === "") {
                        root._currentWs = ws.name
                    } else if (ws.name !== root._currentWs) {
                        root._currentWs = ws.name
                        root.closeLargePanels()
                        root.closing()
                    }
                } catch(e) {}
            }
        }
    }

    Timer {
        interval: 300
        running: root.opened
        repeat: true
        triggeredOnStart: true
        onTriggered: _wsGet.running = true
    }

    readonly property string musicTitle: MprisState.trackTitle || I18n.tr("Not Playing")
    readonly property string musicArtist: MprisState.trackArtist
    readonly property bool musicPlaying: MprisState.isPlaying
    readonly property string musicArt: !MprisState.hasPlayer ? '' : MprisState.applicationArtUrl || IconResolver.forApp(MprisState.playerApplication) || IconResolver.byName(MprisState.activePlayer.desktopEntry || MprisState.activePlayer.identity.toLowerCase())

    PwObjectTracker { objects: [Pipewire.defaultAudioSink] }

    function openCalculator() {
        root.closing()
        Quickshell.execDetached(['quickintosh-calculator'])
    }

    property real tileZoom: 1.08
    property real edgeReveal: 0
    property real panelVisibility: 0
    readonly property bool _ccAnimating: settle.running || retreat.running
    ParallelAnimation {
        id: settle
        NumberAnimation { target: root; property: "tileZoom"; to: 1; duration: ShellMotion.duration(220); easing.type: Easing.OutCubic }
        NumberAnimation { target: root; property: "edgeReveal"; to: 1; duration: ShellMotion.duration(220); easing.type: Easing.InOutExpo }
        NumberAnimation { target: root; property: "panelVisibility"; to: 1; duration: ShellMotion.duration(120); easing.type: Easing.OutCubic }
    }
    ParallelAnimation {
        id: retreat
        NumberAnimation { target: root; property: "tileZoom"; to: 1.08; duration: ShellMotion.duration(150); easing.type: Easing.InCubic }
        NumberAnimation { target: root; property: "panelVisibility"; to: 0; duration: ShellMotion.duration(120); easing.type: Easing.InCubic }
        onFinished: if (!root.opened) {
            root.edgeReveal = 0
            root.finishControlCenterClose()
        }
    }
    function finishControlCenterClose(){if(!root.opened){ControlCatalog.galleryOpen=false;root._ccLoaderActive=false}}
    property bool _ccLoaderActive: false
    property bool _ccWarmed: false
    Timer { interval: 1400; running: true; onTriggered: root._ccWarmed = true }
    onOpenedChanged: {
        if (!opened) controllerExpanded=false
        if (opened) {
            BrightnessController.refresh()
            retreat.stop()
            ccActions.pendingCapture = ''
            _ccLoaderActive = true
            settle.start()
        } else {
            settle.stop()
            retreat.start()
        }
    }

    Loader {
        id:controlPanelLoader
        active: !Startup.Gate.pending && (root._ccLoaderActive || root._ccWarmed)
        asynchronous: !root.opened
        sourceComponent: Component {
            PanelWindow {
                id: ccWindow
                Binding on visible { when: Startup.Gate.pending; value: false }

                Loader {
                    id: controllerLoader
                    active: root.controllerExpanded && root.opened
                    anchors.right:parent.right
                    anchors.top:parent.top
                    anchors.rightMargin:10
                    anchors.topMargin:ccContent.y
                    width:Math.min(344,parent.width-20)
                    height:Math.max(0,Math.min(item?.implicitHeight || 0,parent.height-y-14))
                    z:40
                    focus:active
                    sourceComponent: Component {
                        PadUI.ControllerQuickPanel {
                            id: quick
                            backdrop:ccBackdrop
                            onBack:root.controllerExpanded=false
                            onClosePanel:root.closing()
                            transformOrigin:Item.TopRight
                            Component.onCompleted:reveal.start()
                            ParallelAnimation {
                                id:reveal
                                NumberAnimation { target:quick; property:"opacity";from:0;to:1;duration:ShellMotion.fade() }
                                NumberAnimation { target:quick;property:"scale";from:.96;to:1;duration:ShellMotion.spatial();easing.type:Easing.OutCubic }
                            }
                        }
                    }
                }
                visible: root._ccLoaderActive

                screen: {
                    var focused = Hyprland.focusedMonitor
                    if (focused) {
                        var s = Quickshell.screens.find(function(sc) { return sc.name === focused.name })
                        if (s) return s
                    }
                    return Quickshell.screens[0]
                }

                WlrLayershell.namespace:     "quickshell:cc"
                WlrLayershell.keyboardFocus: root.opened && (root.subOpened || root.playerExpanded || root.controllerExpanded) ? WlrKeyboardFocus.Exclusive : root.opened ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
                WlrLayershell.layer:         WlrLayer.Overlay
                color:         "transparent"
                exclusiveZone: -1

                anchors {
                    top:    true
                    right:  true
                    bottom: true
                    left:   true
                }

                mask: !root.opened ? emptyMask : ControlCatalog.galleryOpen ? editMask : menubarPassMask
                Region{id:menubarPassMask;x:0;y:32;width:ccWindow.width;height:Math.max(0,ccWindow.height-32)}
                Region { id: emptyMask }

                Region {
                    id: editMask
                    item: ccContent
                    Region { item: editPill }
                }

                GlassBackdrop { id: ccBackdrop; element: "cc";gateEnabled:false;preload:true;preloadReady:controlPanelLoader.status===Loader.Ready;hostWindow:ccWindow;warmItem:ccContent;preparationRegion:Qt.rect(Math.max(0,screenSize.width-ccContent.width-10),0,ccContent.width+10,ccContent.height+100);presentationActive:root._ccLoaderActive }

                MouseArea {
                    anchors.fill: parent
                    onClicked: padActivate()
                    function padActivate() {
                        if (root.wifiOpened || root.btOpened || root.themeOpened || root.playerExpanded) {
                            root.closeLargePanels()
                        } else if (!ControlCatalog.galleryOpen) {
                            root.closing()
                        }
                    }
                }

                Rectangle {
                    objectName: "control-phone-error"
                    anchors.top: ccContent.bottom
                    anchors.right: ccContent.right
                    anchors.topMargin: 52
                    width: ccContent.width
                    height: phoneErrorText.implicitHeight + 24
                    visible: ccActions.phoneError !== '' && root.opened
                    Accessible.role: Accessible.Button
                    Accessible.name: phoneErrorText.text
                    Accessible.description: I18n.tr('Dismiss')
                    Accessible.onPressAction: ccActions.dismissPhoneError()
                    radius: 12
                    color: Theme.isLight ? '#f5f5f7' : '#1d1d1f'
                    Text {
                        id: phoneErrorText
                        anchors.fill: parent
                        anchors.margins: 12
                        text: I18n.tr(ccActions.phoneError)
                        color: Theme.textPrimary
                        wrapMode: Text.WordWrap
                        font.pixelSize: 13
                    }
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: padActivate()
                        function padActivate() { ccActions.dismissPhoneError() }
                    }
                }
                WidgetContextMenu {
                    id: ccMenu

                    property string target: ""

                    onChosen: function(action) {
                        if (action === "remove") ControlCatalog.remove(ccMenu.target)
                    }
                }

                Item {
                    id: ccContent

                    PadUI.ControllerScope {
                        area: "controlCenter"
                        scope: ccContent.currentBack?.visible && ccContent.currentBack.content || ccContent
                        priority: 55
                        active: root.opened && ccWindow.visible && !ControlCatalog.galleryOpen && !root.controllerExpanded
                        onDismissed: { if(ccContent.currentBack?.visible)ccContent.currentBack.goBack();else root.closing() }
                        onAuxiliary:code=>{if(code===6)ControlCatalog.galleryOpen=true}
                    }
                    visible: !root.controllerExpanded
                    property var currentBack: null
                    Keys.onShortcutOverride: event => {
                        if (currentBack?.visible && event.key === Qt.Key_Escape) event.accepted = true
                    }
                    Keys.onEscapePressed: event => {
                        if (currentBack?.visible) {
                            event.accepted = true
                            if (!event.isAutoRepeat) currentBack.goBack()
                        }
                    }
                    readonly property bool themed: false
                    width:  root.gridImplicitWidth
                    height: root._visibleGridHeight
                    Behavior on height { ControlTile.Glide {} }
                    anchors.top: parent.top
                    anchors.right: parent.right
                    anchors.topMargin: controlPrivacyBadge.visible ? MenuBarMetrics.tooltipTop+26+MenuBarMetrics.panelGap:MenuBarMetrics.panelTop
                    Behavior on anchors.topMargin{NumberAnimation{duration:root.animationDur;easing.type:Easing.OutCubic}}
                    anchors.rightMargin: 10
                    opacity: root.panelVisibility
                    ControlPrivacy{
                        id:controlPrivacyBadge
                        visible:(MediaCaptureState.controlCenterActive || MediaCaptureState.locationShown) && !root.gridCovered;backdrop:ccBackdrop
                        anchors.horizontalCenter:parent.horizontalCenter;y:-(26+MenuBarMetrics.panelGap);width:Math.min(parent.width-16,implicitWidth);height:26
                    }
                    Repeater {
                        model: ControlCatalog.maxRows * ControlCatalog.gridW

                        delegate: Rectangle {
                            id: slotCell
                            required property int index
                            readonly property int cx: slotCell.index % ControlCatalog.gridW
                            readonly property int cy: Math.floor(slotCell.index / ControlCatalog.gridW)
                            readonly property bool shown: ControlCatalog.galleryOpen
                                                          && slotCell.cy < ControlCatalog.shownRows
                                                          && !ControlCatalog.occupied[ControlCatalog.key(slotCell.cx, slotCell.cy)]
                            x: ControlCatalog.start(slotCell.cx)
                            y: ControlCatalog.start(slotCell.cy)
                            width: ControlCatalog.box
                            height: ControlCatalog.box
                            radius: ControlCatalog.box / 2
                            color: "#26ffffff"
                            border.width: 1
                            border.color: "#18ffffff"
                            opacity: slotCell.shown ? 1 : 0
                            visible: opacity > 0
                            Behavior on opacity { ControlTile.Fade {} }
                        }
                    }

                    Rectangle {
                        id: dropPreview
                        readonly property var target: ControlCatalog.preview
                        property var shape: null
                        property int cellX: 0
                        property int cellY: 0
                        onTargetChanged: {
                            if (!dropPreview.target) return
                            dropPreview.shape = ControlCatalog.infoOf(dropPreview.target.type)
                            dropPreview.cellX = dropPreview.target.x
                            dropPreview.cellY = dropPreview.target.y
                        }
                        x: ControlCatalog.start(dropPreview.cellX)
                        y: ControlCatalog.start(dropPreview.cellY)
                        width: ControlCatalog.span(dropPreview.shape?.w ?? 1)
                        height: ControlCatalog.span(dropPreview.shape?.h ?? 1)
                        radius: 32
                        color: "#40ffffff"
                        border.width: 2
                        border.color: "#80ffffff"
                        opacity: dropPreview.target ? 1 : 0
                        visible: opacity > 0
                        Behavior on x {
                            enabled: dropPreview.opacity > 0.5
                            ControlTile.Glide {}
                        }
                        Behavior on y {
                            enabled: dropPreview.opacity > 0.5
                            ControlTile.Glide {}
                        }
                        Behavior on opacity { ControlTile.Fade {} }
                    }

                    DropArea {
                        anchors.fill: parent
                        keys: ["text/plain"]
                        function controlId(drag) {
                            return drag.hasText && drag.text.indexOf("cc:") === 0 ? drag.text.substring(3) : ""
                        }
                        function track(drag) {
                            var info = ControlCatalog.infoOf(controlId(drag))
                            if (!info) return
                            var left = drag.x - ControlCatalog.span(info.w) / 2
                            var top = drag.y - ControlCatalog.span(info.h) / 2
                            ControlCatalog.setPreview("", info.id, (left - ControlCatalog.boxMargin) / ControlCatalog.cell, (top - ControlCatalog.boxMargin) / ControlCatalog.cell)
                        }
                        onEntered: function(drag) {
                            drag.accepted = ControlCatalog.galleryOpen && controlId(drag) !== ""
                            if (drag.accepted) track(drag)
                        }
                        onPositionChanged: function(drag) { track(drag) }
                        onExited: ControlCatalog.clearPreview()
                        onDropped: function(drop) {
                            drop.accept(Qt.CopyAction)
                            ControlCatalog.commitPreview()
                        }
                    }

                    EditPillGlass {
                        id: editPill
                        y: ccContent.height + 10
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: _editControlsLabel.implicitWidth + 28
                        height: 28
                        radius: 14
                        backdrop: ccBackdrop
                        opacity: ControlCatalog.galleryOpen || root.gridCovered ? 0 : 1
                        enabled: !ControlCatalog.galleryOpen && !root.gridCovered
                        Behavior on opacity { ControlTile.Fade {} }

                        Text {
                            id: _editControlsLabel
                            anchors.centerIn: parent
                            text: I18n.tr("Edit Controls…")
                            color: Theme.ink(parent, false)
                            font.pixelSize: 12
                            font.weight: Font.Medium
                            font.family: "SF Pro Text"
                            renderType: TextRendering.at(Window.window?.devicePixelRatio ?? Screen.devicePixelRatio)
                        }

                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: padActivate()
                            function padActivate() { ControlCatalog.galleryOpen = true }
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        enabled: !(root.wifiOpened || root.btOpened || root.playerExpanded)
                        propagateComposedEvents: false
                        onClicked: function(e) {
                            e.accepted = true
                        }
                    }

                    component Tile: ControlTile {
                        id: gridTile
                        xPos: root.slotOf(gridTile.widgetId).xPos
                        yPos: root.slotOf(gridTile.widgetId).yPos
                        backdrop: ccBackdrop
                        covered: root.gridCovered
                        zoom: root.tileZoom
                        edgeReveal: root.edgeReveal
                        onMenuRequested: (x, y) => {
                            ccMenu.target = gridTile.widgetId
                            const p = gridTile.mapToItem(ccMenu, x, y)
                            ccMenu.openAt(p.x, p.y, [{ label: I18n.tr("Remove"), action: "remove", danger: true }])
                        }
                    }
                    component Tiles: Repeater {
                        required property string type
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType(type)
                            objectProp: "uid"
                        }
                    }
                    component PressArea: MouseArea {
                        property bool stillUnderPanel: false
                        signal activated()
                        function padActivate() { activated() }
                        anchors.fill: parent
                        onClicked: activated()
                        onPressed: if (!stillUnderPanel || !root.subOpened) parent.isPressed = true
                        onReleased: parent.isPressed = false
                        onCanceled: parent.isPressed = false
                    }
                    component Fading: Item {
                        property bool shown: false
                        visible: opacity > 0
                        opacity: shown ? 1 : 0
                        Behavior on opacity { ControlTile.Fade {} }
                    }
                    component Back: PanelBack {
                        shown: root.opened
                        onActivated: ccContent.currentBack = this
                    }

                    // Wi-Fi and Bluetooth: a click switches the radio, holding opens its panel over the grid.
                    component RadioTile: Tile {
                        id: radio
                        required property Item content
                        required property int kind
                        required property bool active
                        default property alias surface: surface.data
                        signal held()
                        Back { panel: radio.panel; content: radio.content }
                        width: radio.panel.opened ? root.gridImplicitWidth : radio.restWidth
                        height: radio.panel.opened ? radio.content.implicitHeight : radio.restHeight
                        radius: radio.panel.opened ? 12 : 32
                        leftEdge: radio.panel.opened ? 0 : radio.restLeft
                        topEdge: radio.panel.opened ? ControlCatalog.boxMargin : radio.restTop
                        z: radio.panel.busy ? 100 : 0
                        hoverFx: !radio.panel.opened
                        bare: radio.panel.opened

                        Fading {
                            anchors.fill: parent
                            shown: radio.panel.contentReady
                            CFClippingRect {
                                anchors.fill: parent
                                radius: 12
                                BoxGlass {
                                    id: surface
                                    backdrop: null
                                    anchors.fill: parent
                                    radius: 12
                                    color: "transparent"
                                    light: "transparent"
                                    MouseArea { anchors.fill: parent; preventStealing: true }
                                    Connections {
                                        target: radio.panel
                                        function onOpenedChanged() { if (!radio.panel.opened) radio.content.closeContextMenu() }
                                    }
                                }
                            }
                        }
                        Fading {
                            width: radio.restWidth
                            height: radio.restHeight
                            shown: !radio.panel.busy
                            PanelToggle {
                                id: face
                                anchors.fill: parent
                                kind: radio.kind
                                active: radio.active
                            }
                        }
                        PressArea {
                            enabled: !radio.panel.opened
                            pressAndHoldInterval: 300
                            onActivated: face.activate()
                            onPressAndHold: padContext()
                            function padContext() { radio.held() }
                        }
                    }

                    // Timer, alarm and stopwatch: a click grows the tile to two rows, with a close button.
                    component ClockTile: Tile {
                        id: clock
                        default property alias content: body.data
                        property alias face: face.data
                        property bool growsLeft: false  // From the grid's right side; when closing it is back in its column at once
                        Back { panel: clock.panel }
                        followsWidth: growsLeft && clock.panel.busy
                        leftEdge: growsLeft && clock.panel.opened && width !== restWidth ? ControlCatalog.start(4) - ControlCatalog.boxMargin - width : restLeft
                        width: clock.panel.opened ? ControlCatalog.span(4) : clock.restWidth
                        height: clock.panel.opened ? ControlCatalog.span(2) : clock.restHeight
                        radius: clock.panel.opened ? 30 : 32
                        z: clock.panel.busy ? 5 : 0

                        Item { id: face; anchors.fill: parent }
                        Fading {
                            id: body
                            anchors.fill: parent
                            anchors.margins: 14
                            shown: clock.panel.contentReady
                        }
                        PressArea {
                            enabled: !clock.panel.busy
                            onActivated: clock.panel.opened = true
                        }
                        Fading {
                            shown: clock.panel.contentReady
                            width: 26
                            height: 26
                            anchors.top: parent.top
                            anchors.right: parent.right
                            anchors.margins: 8
                            Rectangle {
                                anchors.fill: parent
                                radius: 13
                                color: closeArea.containsMouse ? "#28ffffff" : "#18ffffff"
                                CFVI {
                                    color: "#fff"
                                    anchors.centerIn: parent
                                    width: 11
                                    height: 11
                                    icon: "notch/x.svg"
                                }
                                MouseArea {
                                    id: closeArea
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: padActivate()
                                    function padActivate() { clock.panel.opened = false }
                                }
                            }
                        }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.items.filter(item => String(item.type || item.id || "").startsWith("extra_"))
                            objectProp: "uid"
                        }
                        Tile {
                            id: extra
                            readonly property string kind: ControlCatalog.typeOfUid(widgetId)
                            CFVI {
                                anchors.centerIn: parent
                                size: 25
                                icon: ControlCatalog.infoOf(extra.kind)?.icon || ""
                                color: ExtraControls.active(extra.kind) ? Theme.accent : "#ffffff"
                            }
                            PressArea {
                                enabled: ExtraControls.available(extra.kind)
                                onActivated: ExtraControls.run(extra.kind)
                            }
                        }
                    }
                    Tiles {
                        type: "stageManagerWidget"
                        Tile {
                            id: stageToggle
                            Accessible.role: Accessible.CheckBox
                            Accessible.name: "Stage Manager"
                            Accessible.checked: StageManagerState.enabled
                            Accessible.onPressAction: toggleStage()
                            function toggleStage() { StageManagerState.prefs.enabled = !StageManagerState.enabled }
                            lit: StageManagerState.enabled
                            GalleryPngIcon {
                                anchors.centerIn: parent
                                size: 32
                                iconName: "spaces"
                                foreground: StageManagerState.enabled ? Theme.accent : "#fff"
                            }
                            PressArea {
                                cursorShape: Qt.PointingHandCursor
                                onActivated: stageToggle.toggleStage()
                            }
                        }
                    }
                    Tiles {
                        type: "workspacesWidget"
                        Tile {
                            id: workspacesWidget
                            objectName: "control-workspaces"
                            columns: 2
                            Accessible.role: Accessible.Button
                            Accessible.name: I18n.tr("Show All Workspaces")
                            Accessible.description: I18n.tr("Workspace %1").arg(WorkspaceOverviewState.label)
                            Accessible.onPressAction: workspacesWidget.showAll()
                            function showAll() {
                                root.closing()
                                WorkspaceOverviewState.open()
                            }
                            Rectangle {
                                id: workspaceCircle
                                anchors.left: parent.left
                                anchors.leftMargin: 11
                                anchors.verticalCenter: parent.verticalCenter
                                width: 38; height: 38; radius: 19
                                antialiasing: true
                                color: "#ffffff"
                                GalleryPngIcon {
                                    anchors.centerIn: parent
                                    visible: WorkspaceOverviewState.gaming
                                    size: 24
                                    iconName: "game"
                                    foreground: "#5b5b60"
                                }
                                Text {
                                    objectName: "control-workspace-number"
                                    anchors.centerIn: parent
                                    visible: !WorkspaceOverviewState.gaming
                                    text: WorkspaceOverviewState.label
                                    textFormat: Text.PlainText
                                    color: "#3a3a3c"
                                    font.family: "SF Pro Text"
                                    font.pixelSize: text.length > 2 ? 13 : text.length > 1 ? 17 : 20
                                    font.weight: Font.Bold
                                }
                            }
                            Column {
                                anchors.left: workspaceCircle.right
                                anchors.leftMargin: 9
                                anchors.right: parent.right
                                anchors.rightMargin: 10
                                anchors.verticalCenter: parent.verticalCenter
                                Text {
                                    width: parent.width
                                    text: I18n.tr("Workspaces")
                                    color: "#ffffff"
                                    wrapMode: Text.WordWrap
                                    maximumLineCount: 2
                                    elide: Text.ElideRight
                                    font.family: "SF Pro Text"
                                    font.pixelSize: 13
                                    minimumPixelSize: 10
                                    fontSizeMode: Text.HorizontalFit
                                    font.weight: Font.DemiBold
                                }
                                Text {
                                    width: parent.width
                                    text: I18n.plural("%1 window", "%1 windows", WorkspaceOverviewState.windowCount).arg(WorkspaceOverviewState.windowCount)
                                    color: "#bfffffff"
                                    elide: Text.ElideRight
                                    font.family: "SF Pro Text"
                                    font.pixelSize: 11
                                }
                            }
                            PressArea {
                                cursorShape: Qt.PointingHandCursor
                                onActivated: workspacesWidget.showAll()
                            }
                        }
                    }
                    Tiles {
                        type: "wifiWidget"
                        RadioTile {
                            panel: wifiPanel
                            columns: 2
                            kind: PanelToggle.Network
                            active: NetworkManager.wifiEnabled
                            content: _wPanel
                            onHeld: {
                                root.wifiOpened = true
                                root.btOpened = false
                                root.playerExpanded = false
                            }
                            CCWifiPanel {
                                opened: root.wifiOpened
                                id: _wPanel
                                width: root.gridImplicitWidth
                                onCloseRequested: root.wifiOpened = false
                            }
                        }
                    }
                    Tiles {
                        type: "btWidget"
                        RadioTile {
                            panel: bluetoothPanel
                            kind: PanelToggle.BluetoothRadio
                            active: Bluetooth.defaultAdapter?.enabled ?? false
                            content: _btPanel
                            onHeld: {
                                root.btOpened = true
                                root.wifiOpened = false
                                root.playerExpanded = false
                            }
                            lit: active
                            Behavior on color { ColorAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }
                            CCBluetoothPanel {
                                id: _btPanel
                                panelOpen: root.btOpened
                                width: root.gridImplicitWidth
                                onCloseRequested: root.btOpened = false
                            }
                        }
                    }
                    Tiles {
                        type: "adWidget"
                        Tile {
                            GalleryPngIcon { foreground: '#ffffff'; anchors.centerIn: parent; size: 30; iconName: 'wifi_tethering' }
                            PressArea {
                                hoverEnabled: true
                                onActivated: ccActions.openPhone()
                            }
                        }
                    }
                    Tiles {
                        type: "musicWidget"
                        Tile {
                            id: musicWidget
                            panel: playerPanel
                            Back { panel: playerPanel }
                            columns: 2
                            rows: 2
                            width: playerPanel.opened ? root.gridImplicitWidth : restWidth
                            height: playerPanel.opened ? player.implicitHeight : restHeight
                            radius: playerPanel.opened ? 24 : 32
                            hoverFx: false
                            // It grows to the left: its right side stays in place.
                            followsWidth: playerPanel.busy
                            leftEdge: playerPanel.busy ? restLeft + restWidth - width : restLeft
                            topEdge: playerPanel.opened ? ControlCatalog.boxMargin : restTop
                            z: playerPanel.busy ? 100 : 0

                            Fading {
                                width: musicWidget.restWidth
                                height: musicWidget.restHeight
                                shown: !playerPanel.busy

                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: padActivate()
                                    function padActivate() { root.playerExpanded = true }
                                }

                                Image {
                                    objectName: "control-media-application-icon"
                                    x: 12; y: 12; width: 52; height: 52
                                    source: root.musicArt
                                    sourceSize: Qt.size(Math.ceil(width * Screen.devicePixelRatio * 2), Math.ceil(height * Screen.devicePixelRatio * 2))
                                    fillMode: Image.PreserveAspectFit
                                    smooth: true; mipmap: true; asynchronous: true
                                    visible: root.musicArt.length > 0
                                }
                                Rectangle {
                                    x: 12; y: 12; width: 42; height: 42; radius: 11
                                    visible: root.musicArt.length === 0
                                    color: Qt.rgba(1, 1, 1, 0.13)
                                }
                                Column {
                                    x: 12
                                    y: root.musicArt.length > 0 ? 66 : 76
                                    width: parent.width - 24
                                    spacing: 1
                                    CFText {
                                        width: parent.width
                                        text: root.musicTitle
                                        fontSizeMode: Text.HorizontalFit; minimumPixelSize: 10
                                        font.family: "SF Pro Text"
                                        font.pixelSize: 13
                                        font.weight: Font.DemiBold
                                        elide: Text.ElideRight
                                    }
                                    CFText {
                                        width: parent.width
                                        text: root.musicArtist
                                        font.family: "SF Pro Text"
                                        font.pixelSize: 12
                                        font.weight: Font.DemiBold
                                        gray: true
                                        elide: Text.ElideRight
                                    }
                                }
                                Row {
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    y: parent.height - 38
                                    spacing: 2
                                    PlayerBtn {
                                        width: 32
                                        height: 30
                                        gw: 22
                                        gh: 20
                                        kind: "prev"
                                        col: Theme.ink(parent, false)
                                        onClicked: MprisState.previous()
                                    }
                                    PlayerBtn {
                                        width: 32
                                        height: 30
                                        gw: 22
                                        gh: 22
                                        kind: root.musicPlaying ? "pause" : "play"
                                        col: Theme.ink(parent, false)
                                        onClicked: MprisState.togglePlaying()
                                    }
                                    PlayerBtn {
                                        width: 32
                                        height: 30
                                        gw: 22
                                        gh: 20
                                        kind: "next"
                                        col: Theme.ink(parent, false)
                                        onClicked: MprisState.next()
                                    }
                                }
                            }
                            Fading {
                                anchors.fill: parent
                                shown: playerPanel.contentReady
                                PlayerPanel {
                                    id: player
                                    anchors.fill: parent
                                    opened: root.playerExpanded
                                    art: root.musicArt
                                    title: root.musicTitle
                                    onCloseRequested: root.playerExpanded = false
                                    onOutputsRequested: {
                                        root.playerExpanded = false
                                        root.btOpened = true
                                    }
                                }
                            }
                        }
                    }
                    Tiles {
                        type: "focusWidget"
                        Tile {
                            columns: 2
                            PanelToggle {
                                id: focusFace
                                anchors.fill: parent
                                kind: PanelToggle.Focus
                                active: NotifService.dndEnabled
                            }
                            PressArea { onActivated: focusFace.activate() }
                        }
                    }
                    Tiles {
                        type: "stageWidget"
                        Tile {
                            GalleryPngIcon { foreground: '#ffffff'; anchors.centerIn: parent; size: 24; iconName: 'capture' }
                            PressArea {
                                hoverEnabled: true
                                onActivated: ccActions.requestCapture('region')
                            }
                        }
                    }
                    Tiles {
                        type: "mirrorWidget"
                        Tile {
                            id: mirrorButton
                            radius: width / 2
                            Accessible.role: Accessible.Button
                            Accessible.name: I18n.tr("Screen Mirroring")
                            Accessible.onPressAction: openOutputs()
                            function openOutputs() {
                                root.closing()
                                SettingsLauncher.open("displays")
                            }
                            GalleryPngIcon { anchors.centerIn: parent; size: 30; iconName: "mirror"; foreground: "white" }
                            PressArea { onActivated: mirrorButton.openOutputs() }
                        }
                    }
                    Tiles {
                        type: "shareWidget"
                        Tile {
                            GalleryPngIcon { foreground: '#ffffff'; anchors.centerIn: parent; size: 27; iconName: 'snapshot' }
                            PressArea {
                                hoverEnabled: true
                                onActivated: ccActions.requestCapture('fullscreen')
                            }
                        }
                    }
                    Tiles {
                        type: "displayWidget"
                        Tile {
                            columns: 4
                            radius: 26
                            hoverFx: false
                            PanelLevel {
                                anchors.fill: parent
                                sound: false
                                backdrop: ccBackdrop
                            }
                        }
                    }
                    Tiles {
                        type: "volumeWidget"
                        Tile {
                            columns: 4
                            radius: 26
                            hoverFx: false
                            PanelLevel {
                                anchors.fill: parent
                                sound: true
                                backdrop: ccBackdrop
                            }
                        }
                    }
                    Tiles {
                        type: "darkWidget"
                        Tile {
                            hoverFx: !root.themeOpened
                            Accessible.role: Accessible.Button
                            Accessible.name: I18n.tr("Theme")
                            GalleryPngIcon { anchors.centerIn: parent; iconName: "contrast"; size: 27; foreground: "white" }
                            PressArea {
                                enabled: !root.themeOpened
                                onActivated: {
                                    root.wifiOpened = false
                                    root.btOpened = false
                                    root.playerExpanded = false
                                    root.themeOpened = true
                                }
                            }
                        }
                    }

                    ThemeFan {
                        Back { panel: themePanel }
                        onVisibleChanged: if (!visible) themePanel.finishClosing()
                        width: root.gridImplicitWidth
                        height: implicitHeight
                        z: 120
                        open: root.themeOpened
                        Component.onCompleted: root.themePanelHeight = implicitHeight
                        onImplicitHeightChanged: root.themePanelHeight = implicitHeight
                        onBackRequested: root.themeOpened = false
                        glassBackdrop: ccBackdrop
                    }

                    Tiles {
                        type: "calcWidget"
                        Tile {
                            GalleryPngIcon { anchors.centerIn: parent; size: 29; iconName: "keypad"; foreground: "white" }
                            PressArea {
                                stillUnderPanel: true
                                onActivated: root.openCalculator()
                            }
                        }
                    }
                    Tiles {
                        type: "gameModeWidget"
                        Tile {
                            id: gameModeWidget
                            lit: GameMode.enabled
                            GalleryPngIcon { anchors.centerIn: parent; size: 30; iconName: 'game'; foreground: gameModeWidget.lit ? Theme.accent : '#ffffff' }
                            PressArea {
                                stillUnderPanel: true
                                onActivated: GameMode.toggle()
                            }
                        }
                    }
                    Tiles {
                        type: "controllersWidget"
                        Tile {
                            id: controllersWidget
                            lit: Controllers.devices.length > 0
                            PadUI.AccessoryRing {
                                anchors.centerIn: parent
                                width: parent.width - 19
                                height: width
                                accessory: Controllers.primary || ({ gamepad: true, battery: -1 })
                                ink: Controllers.primary ? Theme.accent : "white"
                                light: !!Controllers.primary
                                track: Controllers.primary ? "#24000000" : "#30ffffff"
                            }
                            Rectangle {
                                visible: controllersWidget.lit
                                width: 20; height: 20; radius: 10
                                color: Theme.accent
                                x: parent.width - width - 3; y: 3
                                Text { anchors.centerIn: parent; text: Controllers.devices.length; font.pixelSize: 12; font.weight: Font.DemiBold; color: "white" }
                            }
                            PressArea {
                                objectName: "controller-tile"
                                Accessible.role: Accessible.Button
                                Accessible.name: Controllers.devices.length + " " + I18n.tr("Connected controllers")
                                stillUnderPanel: true
                                onActivated: root.controllerExpanded=true
                            }
                        }
                    }
                    Tiles {
                        type: "keepAwakeWidget"
                        Tile {
                            lit: KeepAwake.enabled
                            CFVI {
                                anchors.centerIn: parent
                                size: 26
                                icon: "notch/coffee.svg"
                                color: KeepAwake.enabled ? Theme.accent : "#fff"
                            }
                            PressArea {
                                stillUnderPanel: true
                                onActivated: KeepAwake.toggle()
                            }
                        }
                    }
                    Tiles {
                        type: "nightShiftWidget"
                        Tile {
                            lit: NightShift.enabled
                            opacity: NightShift.available ? 1 : 0.45
                            CFVI {
                                anchors.centerIn: parent
                                size: 26
                                icon: "notch/sunset.svg"
                                color: NightShift.enabled ? Theme.accent : "#fff"
                            }
                            PressArea {
                                stillUnderPanel: true
                                onActivated: NightShift.toggle()
                            }
                        }
                    }
                    Tiles {
                        type: "hotspotWidget"
                        Tile {
                            id: hotspotWidget
                            lit: Hotspot.active || Hotspot.starting
                            opacity: Hotspot.available || Hotspot.active ? 1 : 0.45
                            objectName: "control-hotspot"
                            Accessible.role: Accessible.Button
                            Accessible.name: I18n.tr("Mobile Hotspot")
                            Accessible.description: Hotspot.summary
                            Accessible.onPressAction: hotspotWidget.activate()
                            Component.onCompleted: Hotspot.refresh()
                            function openSettings() {
                                root.closing()
                                SettingsLauncher.open("hotspot")
                            }
                            // Like Windows: a hotspot that cannot start explains why in Settings.
                            function activate() {
                                if (Hotspot.available || Hotspot.active) Hotspot.toggle()
                                else hotspotWidget.openSettings()
                            }
                            GalleryPngIcon {
                                anchors.centerIn: parent
                                size: 27
                                iconName: "hotspot"
                                foreground: hotspotWidget.lit ? Theme.accent : "#fff"
                                opacity: Hotspot.busy ? 0.55 : 1
                            }
                            // Not a PressArea: the right button counts, and a controller does not stop here.
                            MouseArea {
                                anchors.fill: parent
                                acceptedButtons: Qt.LeftButton | Qt.RightButton
                                onClicked: mouse => mouse.button === Qt.RightButton ? hotspotWidget.openSettings() : hotspotWidget.activate()
                                onPressed: if (!root.subOpened) hotspotWidget.isPressed = true
                                onReleased: hotspotWidget.isPressed = false
                                onCanceled: hotspotWidget.isPressed = false
                            }
                        }
                    }
                    Tiles {
                        type: "timerWidget"
                        ClockTile {
                            panel: timerPanel
                            face: [
                                Fading {
                                    anchors.fill: parent
                                    shown: !timerPanel.busy
                                    GalleryPngIcon {
                                        anchors.centerIn: parent
                                        size: 22
                                        iconName: 'countdown'
                                        foreground: TimerState.running || TimerState.firing ? Theme.accent : "#fff"
                                    }
                                },
                                Fading {
                                    anchors.fill: parent
                                    shown: !timerPanel.busy && (TimerState.running || TimerState.firing)
                                    Rectangle {
                                        width: 8
                                        height: 8
                                        radius: 4
                                        color: TimerState.firing ? "#ff453a" : Theme.accent
                                        anchors.top: parent.top
                                        anchors.right: parent.right
                                        anchors.margins: 10
                                    }
                                }
                            ]
                            TimerControls { anchors.fill: parent }
                        }
                    }
                    Tiles {
                        type: "alarmWidget"
                        ClockTile {
                            panel: alarmPanel
                            growsLeft: true
                            face: Fading {
                                anchors.fill: parent
                                shown: !alarmPanel.busy
                                CFVI {
                                    anchors.centerIn: parent
                                    size: 22
                                    icon: "notch/bell.svg"
                                    color: AlarmState.alarms.some(alarm => alarm.enabled) ? Theme.accent : "#fff"
                                }
                            }
                            AlarmControls { anchors.fill: parent }
                        }
                    }
                    Tiles {
                        type: "stopwatchWidget"
                        ClockTile {
                            panel: stopwatchPanel
                            growsLeft: true
                            face: Fading {
                                anchors.fill: parent
                                shown: !stopwatchPanel.busy
                                CFVI {
                                    anchors.centerIn: parent
                                    size: 22
                                    icon: "notch/watch.svg"
                                    color: StopwatchState.running || StopwatchState.accumulatedMs > 0 ? Theme.accent : "#fff"
                                }
                            }
                            StopwatchControls { anchors.fill: parent }
                        }
                    }
                }
            }
        }
    }
}
