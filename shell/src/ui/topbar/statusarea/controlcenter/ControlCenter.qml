import qs.startup as Startup
import qs as PadUI
import qs.services as PadServices
import qs.services as RenderPolicy
import QtQuick
import QtQuick.Layouts
import QtQuick.VectorImage
import QtQuick.Effects
import Quickshell
import QtQuick.Controls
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
    property bool wifiOpened: false
    property bool btOpened:   false
    property bool timerOpened: false
    property bool alarmOpened: false
    property bool stopwatchOpened: false
    property real themePanelHeight: 180
    property bool themeOpened: false
    property bool themeClosing: false
    readonly property bool gridCovered: subOpened || playerExpanded || themeClosing
        || wifiClosing || btClosing || playerClosing || timerClosing || alarmClosing || stopwatchClosing
    property bool subOpened:  wifiOpened || btOpened || timerOpened || alarmOpened || stopwatchOpened || themeOpened
    property bool playerExpanded: false

    property bool wifiGrowReady:   false
    property bool wifiContentReady: false
    property bool btGrowReady:     false
    property bool btContentReady: false
    property bool playerGrowReady: false
    property bool playerContentReady: false
    property bool timerGrowReady:  false
    property bool timerContentReady: false
    property bool alarmGrowReady:  false
    property bool alarmContentReady: false
    property bool stopwatchGrowReady: false
    property bool stopwatchContentReady: false
    property bool wifiClosing:   false
    property bool btClosing:     false
    property bool playerClosing: false
    property bool timerClosing:  false
    property bool alarmClosing:  false
    property bool stopwatchClosing: false

    Timer { id: _wifiContentTimer; interval: Math.min(60, ShellMotion.spatial(0.45)); onTriggered: root.wifiContentReady = true }
    Timer { id: _wifiCloseTimer; interval: ShellMotion.spatial();  onTriggered: root.wifiClosing = false }
    Timer { id: _themeCloseTimer;   interval: ShellMotion.spatial();  onTriggered: root.themeClosing = false }
    Timer { id: _btContentTimer; interval: Math.min(60, ShellMotion.spatial(0.45)); onTriggered: root.btContentReady = true }
    Timer { id: _btCloseTimer;   interval: ShellMotion.spatial();  onTriggered: root.btClosing = false }
    Timer { id: _playerContentTimer; interval: Math.min(60, ShellMotion.spatial(0.45)); onTriggered: root.playerContentReady = true }
    Timer { id: _playerCloseTimer; interval: ShellMotion.spatial();  onTriggered: root.playerClosing = false }
    Timer { id: _timerContentTimer; interval: Math.min(60, ShellMotion.spatial(0.45)); onTriggered: root.timerContentReady = true }
    Timer { id: _timerCloseTimer;  interval: ShellMotion.spatial();  onTriggered: root.timerClosing = false }
    Timer { id: _alarmContentTimer; interval: Math.min(60, ShellMotion.spatial(0.45)); onTriggered: root.alarmContentReady = true }
    Timer { id: _alarmCloseTimer;  interval: ShellMotion.spatial();  onTriggered: root.alarmClosing = false }
    Timer { id: _stopwatchContentTimer; interval: Math.min(60, ShellMotion.spatial(0.45)); onTriggered: root.stopwatchContentReady = true }
    Timer { id: _stopwatchCloseTimer; interval: ShellMotion.spatial();  onTriggered: root.stopwatchClosing = false }

    onWifiOpenedChanged: {
        if (wifiOpened) {
            _wifiCloseTimer.stop()
            wifiClosing = false
            wifiGrowReady = true
            _wifiContentTimer.restart()
        } else {
            _wifiContentTimer.stop()
            wifiContentReady = false
            wifiGrowReady = false
            wifiClosing = true
            _wifiCloseTimer.restart()
        }
    }
    onThemeOpenedChanged: {
        if (themeOpened) {
            _themeCloseTimer.stop()
            themeClosing = false
        } else {
            themeClosing = true
            _themeCloseTimer.restart()
        }
    }
    onBtOpenedChanged: {
        if (btOpened) {
            _btCloseTimer.stop()
            btClosing = false
            btGrowReady = true
            _btContentTimer.restart()
        } else {
            _btContentTimer.stop()
            btContentReady = false
            btGrowReady = false
            btClosing = true
            _btCloseTimer.restart()
        }
    }
    onPlayerExpandedChanged: {
        if (playerExpanded) {
            _playerCloseTimer.stop()
            playerClosing = false
            playerGrowReady = true
            _playerContentTimer.restart()
        } else {
            _playerContentTimer.stop()
            playerContentReady = false
            playerGrowReady = false
            playerClosing = true
            _playerCloseTimer.restart()
        }
    }
    onTimerOpenedChanged: {
        if (timerOpened) {
            _timerCloseTimer.stop()
            timerClosing = false
            timerGrowReady = true
            _timerContentTimer.restart()
        } else {
            _timerContentTimer.stop()
            timerContentReady = false
            timerGrowReady = false
            timerClosing = true
            _timerCloseTimer.restart()
        }
    }
    onAlarmOpenedChanged: {
        if (alarmOpened) {
            _alarmCloseTimer.stop()
            alarmClosing = false
            alarmGrowReady = true
            _alarmContentTimer.restart()
        } else {
            _alarmContentTimer.stop()
            alarmContentReady = false
            alarmGrowReady = false
            alarmClosing = true
            _alarmCloseTimer.restart()
        }
    }
    onStopwatchOpenedChanged: {
        if (stopwatchOpened) {
            _stopwatchCloseTimer.stop()
            stopwatchClosing = false
            stopwatchGrowReady = true
            _stopwatchContentTimer.restart()
        } else {
            _stopwatchContentTimer.stop()
            stopwatchContentReady = false
            stopwatchGrowReady = false
            stopwatchClosing = true
            _stopwatchCloseTimer.restart()
        }
    }

    readonly property int box:        ControlCatalog.box
    readonly property int boxMargin:  ControlCatalog.boxMargin
    readonly property int gridW:      ControlCatalog.gridW
    readonly property int gridH:      8
    readonly property int animationDur:root.opened ? ShellMotion.enter(.56):ShellMotion.exit(.55)

    readonly property int gridImplicitWidth:  ((box*gridW)+(boxMargin*gridW)+boxMargin)
    readonly property int gridImplicitHeight: ((box*gridH)+(boxMargin*gridH)+boxMargin)

    readonly property var _packedLayout: ControlCatalog.packedLayout

    property var _slotMemo: ({})

    function packedX(id) {
        var p = root._packedLayout[id]
        if (p) {
            root._slotMemo[id + "x"] = p.xPos
            return p.xPos
        }
        return root._slotMemo[id + "x"] !== undefined ? root._slotMemo[id + "x"] : 0
    }
    function packedY(id) {
        var p = root._packedLayout[id]
        if (p) {
            root._slotMemo[id + "y"] = p.yPos
            return p.yPos
        }
        return root._slotMemo[id + "y"] !== undefined ? root._slotMemo[id + "y"] : 0
    }

    readonly property int _lastVisibleRow: ControlCatalog.shownRows - 1

    readonly property int _visibleGridHeight: (themeOpened || themeClosing) ? Math.ceil(root.themePanelHeight) : (box*(_lastVisibleRow+1)) + (boxMargin*(_lastVisibleRow+1)) + boxMargin

    readonly property color glassColor: "transparent"
    readonly property color textColor:  "#ffffff"
    readonly property color glassRimColor: "transparent"
    readonly property real  glassRimStrength: root.edgeReveal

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
                        root.wifiOpened = false
                        root.btOpened   = false
                        root.themeOpened = false
                        root.playerExpanded = false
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

    readonly property bool wifiOn: NetworkManager.wifiEnabled


    readonly property string musicTitle: MprisState.trackTitle || I18n.tr("Not Playing")
    readonly property string musicArtist: MprisState.trackArtist
    readonly property bool musicPlaying: MprisState.isPlaying
    readonly property string musicArt: !MprisState.hasPlayer ? '' : MprisState.applicationArtUrl || IconResolver.forApp(MprisState.playerApplication) || IconResolver.byName(MprisState.activePlayer.desktopEntry || MprisState.activePlayer.identity.toLowerCase())
    property real   musicPosition: 0
    property real   musicLength:   0

    function formatTime(s) {
        var t = Math.max(0, Math.floor(s))
        var m = Math.floor(t/60)
        var sec = t%60
        return m + ":" + (sec < 10 ? "0" : "") + sec
    }









    Process {
        id: _pPosition
        command: ["sh", "-c", "playerctl position 2>/dev/null || echo 0"]
        stdout: StdioCollector { onStreamFinished: root.musicPosition = parseFloat(text.trim()) || 0 }
    }
    Process {
        id: _pLength
        command: ["sh", "-c", "playerctl metadata mpris:length 2>/dev/null || echo 0"]
        stdout: StdioCollector { onStreamFinished: root.musicLength = (parseFloat(text.trim()) || 0) / 1000000 }
    }
    Process { id: _pSeek; command: [] }



    Timer {
        interval: 1000
        running: root.playerExpanded
        repeat: true
        triggeredOnStart: true
        onTriggered: {
            _pPosition.running = true
            _pLength.running   = true
        }
    }

    PwObjectTracker { objects: [Pipewire.defaultAudioSink] }

    property real brtValue:BrightnessController.value
    Timer{id:_brtT;interval:120;onTriggered:BrightnessController.set(root.brtValue)}
    readonly property bool focusOn: NotifService.dndEnabled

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
    Binding on visible { when: Startup.Gate.pending; value: false }

                id: ccWindow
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

                Region{id:closedInputMask;width:0;height:0}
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
                            root.wifiOpened = false
                            root.btOpened   = false
                            root.themeOpened = false
                            root.playerExpanded = false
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
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: padActivate()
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
        scope: ccContent.currentBack?.visible && ccContent.currentBack.panel || ccContent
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
                    component PanelBack: MouseArea {
                        id: back
                        required property string stateKey
                        property var panel: null
                        anchors.fill: parent
                        z: -1
                        visible: root.opened && root[stateKey] && !ControlCatalog.galleryOpen
                        acceptedButtons: Qt.RightButton

                        function goBack() {
                            if (panel && (panel._ctxNet || panel._ctxDevice)) {
                                panel.closeContextMenu()
                                return
                            }
                            if (panel && panel._passwordForSSID) {
                                const field = ccContent.Window.window.activeFocusItem
                                if (field instanceof TextInput && field.echoMode === TextInput.Password)
                                    field.clear()
                                panel._passwordForSSID = ""
                                return
                            }
                            root[stateKey] = false
                        }

                        // Left-only controls pass right clicks through. Leave those hits alone.
                        function interactive(item, x, y) {
                            for (const child of item.children) {
                                if (child === back || !child.visible || !child.enabled || child.opacity === 0)
                                    continue
                                const p = item.mapToItem(child, x, y)
                                if (!child.contains(p)) continue
                                if (child instanceof Control || child instanceof TextInput ||
                                    (child instanceof MouseArea && (child.width < width || child.height < height)) ||
                                    interactive(child, p.x, p.y)) return true
                            }
                            return false
                        }
                        onClicked: mouse => {
                            if (!interactive(parent, mouse.x, mouse.y)) goBack()
                        }
                        onVisibleChanged: if (visible) Qt.callLater(focusBack)
                        function focusBack() {
                            if (!visible) return
                            ccContent.currentBack = back
                            if (!panel?.needsKeyboard) forceActiveFocus(Qt.OtherFocusReason)
                        }
                        Keys.onShortcutOverride: event => {
                            if (event.key === Qt.Key_Escape) event.accepted = true
                        }
                        Keys.onEscapePressed: event => {
                            event.accepted = true
                            if (!event.isAutoRepeat) goBack()
                        }
                        Connections {
                            target: back.panel
                            function onNeedsKeyboardChanged() {
                                Qt.callLater(back.focusBack)
                            }
                        }
                    }

                    readonly property bool themed: false
                    width:  root.gridImplicitWidth
                    height: root._visibleGridHeight
                    Behavior on height {
                        NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                    }
                    anchors.top: parent.top
                    anchors.right: parent.right
                    anchors.topMargin: controlPrivacyBadge.visible ? MenuBarMetrics.tooltipTop+26+MenuBarMetrics.panelGap:MenuBarMetrics.panelTop
                    Behavior on anchors.topMargin{NumberAnimation{duration:root.animationDur;easing.type:Easing.OutCubic}}
                    anchors.rightMargin: 10
                    opacity: root.panelVisibility
                    ControlPrivacy{
                        id:controlPrivacyBadge
                        visible:(MediaCaptureState.controlCenterActive || MediaCaptureState.locationShown) && !(root.wifiOpened || root.wifiClosing || root.btOpened || root.btClosing || root.playerExpanded || root.playerClosing || root.themeOpened || root.themeClosing || root.timerOpened || root.timerClosing || root.alarmOpened || root.alarmClosing || root.stopwatchOpened || root.stopwatchClosing);backdrop:ccBackdrop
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
                            x: ccContent.gridX(slotCell.cx)
                            y: ccContent.gridY(slotCell.cy)
                            width: root.box
                            height: root.box
                            radius: root.box / 2
                            color: "#26ffffff"
                            border.width: 1
                            border.color: "#18ffffff"
                            opacity: slotCell.shown ? 1 : 0
                            visible: opacity > 0
                            Behavior on opacity {
                                NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                            }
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
                        x: ccContent.gridX(dropPreview.cellX)
                        y: ccContent.gridY(dropPreview.cellY)
                        width: dropPreview.shape ? dropPreview.shape.w * root.box + (dropPreview.shape.w - 1) * root.boxMargin : root.box
                        height: dropPreview.shape ? dropPreview.shape.h * root.box + (dropPreview.shape.h - 1) * root.boxMargin : root.box
                        radius: 32
                        color: "#40ffffff"
                        border.width: 2
                        border.color: "#80ffffff"
                        opacity: dropPreview.target ? 1 : 0
                        visible: opacity > 0
                        Behavior on x {
                            enabled: dropPreview.opacity > 0.5
                            NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                        }
                        Behavior on y {
                            enabled: dropPreview.opacity > 0.5
                            NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                        }
                        Behavior on opacity {
                            NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                        }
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
                            var left = drag.x - (info.w * root.box + (info.w - 1) * root.boxMargin) / 2
                            var top = drag.y - (info.h * root.box + (info.h - 1) * root.boxMargin) / 2
                            ControlCatalog.setPreview("", info.id, (left - root.boxMargin) / ControlCatalog.cell, (top - root.boxMargin) / ControlCatalog.cell)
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
                        opacity: ControlCatalog.galleryOpen || !(!(root.wifiOpened || root.wifiClosing || root.btOpened || root.btClosing || root.playerExpanded || root.playerClosing || root.themeOpened || root.themeClosing || root.timerOpened || root.timerClosing || root.alarmOpened || root.alarmClosing || root.stopwatchOpened || root.stopwatchClosing)) ? 0 : 1
                        enabled: !ControlCatalog.galleryOpen && !(root.wifiOpened || root.wifiClosing || root.btOpened || root.btClosing || root.playerExpanded || root.playerClosing || root.themeOpened || root.themeClosing || root.timerOpened || root.timerClosing || root.alarmOpened || root.alarmClosing || root.stopwatchOpened || root.stopwatchClosing)
                        Behavior on opacity {
                            NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                        }

                        Text {
                            id: _editControlsLabel
                            anchors.centerIn: parent
                            text: I18n.tr("Edit Controls…")
                            color: Theme.ink(parent, false)
                            font.pixelSize: 12
                            font.weight: Font.Medium
                            font.family: "SF Pro Text"
                            renderType: Text.NativeRendering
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

                    function gridX(x) {
                        return x*(root.box+root.boxMargin)+root.boxMargin
                    }
                    function gridY(y) {
                        return y*(root.box+root.boxMargin)+root.boxMargin
                    }

                    component BoxButton: BoxGlass {
                        transform: Scale {
                            origin.x: boxbutton.width / 2
                            origin.y: boxbutton.height / 2
                            xScale: root.tileZoom
                            yScale: root.tileZoom
                        }
                        id: boxbutton

readonly property bool padContainer:true
                        radius: 32
                        backdrop: ccBackdrop
                        property bool enabled: false
                        property bool ownsPanel: false
                        readonly property bool hideCause: root.gridCovered && !ownsPanel
                        property bool scaleCause: false
                        property bool forceTransparentRim: false
                        property bool isPressed: false
                        objectName: "control-item-"+widgetId
                        property bool growing: false
                        property bool hoverFx: true
                        property string widgetId: ""
                        readonly property bool hiddenByUser: boxbutton.widgetId !== "" && ControlCatalog.isLeaving(boxbutton.widgetId)
                        readonly property var info: ControlCatalog.infoOf(ControlCatalog.typeOfUid(boxbutton.widgetId))
                        property bool appeared: false
                        Component.onCompleted: boxbutton.appeared = true

                        opacity: (boxbutton.hideCause || boxbutton.hiddenByUser || !boxbutton.appeared) ? 0 : 1
                        visible: opacity > 0
                        scale: boxbutton.dragging ? 1.06 : (boxbutton.scaleCause ? 1.25 : (boxbutton.isPressed ? 0.97 : 1.0))
        z: boxbutton.dragging ? 100 : 0
        property bool dragging: false
        property real dragDX: 0
        property real dragDY: 0

                        transformOrigin: Item.Top

                        property int xPos: 0
                        property int yPos: 0
                        property bool overwriteX: false
                        property bool overwriteY: false
                        property int overwriteXPos: 0
                        property bool overwriteXFromRight: false
                        property int overwriteRightPos: 0
                        property int overwriteYPos: 0

                        anchors {
                            top: parent.top
                            left: parent.left
                            leftMargin: (boxbutton.overwriteXFromRight
                                            ? (boxbutton.overwriteRightPos - boxbutton.width)
                                            : (boxbutton.overwriteX ? boxbutton.overwriteXPos : ccContent.gridX(boxbutton.xPos))) + boxbutton.dragDX
                            topMargin: (boxbutton.overwriteY ? boxbutton.overwriteYPos : ccContent.gridY(boxbutton.yPos)) + boxbutton.dragDY
                        }

                        Behavior on anchors.leftMargin {
                            enabled: !boxbutton.overwriteXFromRight && !boxbutton.dragging
                            NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                        }
                        Behavior on anchors.topMargin {
                            enabled: !boxbutton.dragging
                            NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                        }
                        Behavior on opacity {
                            NumberAnimation { duration: ShellMotion.fade(0.8); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                        }
                        Behavior on scale {
                            NumberAnimation {
                                duration: (boxbutton.dragging || boxbutton.scaleCause) ? ShellMotion.spatial() : 200
                                easing.type: (boxbutton.dragging || boxbutton.scaleCause) ? Easing.BezierSpline : Easing.OutBack
                                easing.overshoot: 2.4
                                easing.bezierCurve: ShellMotion.spatialCurve
                            }
                        }
                        Behavior on width {
                            NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                        }
                        Behavior on height {
                            NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                        }
                        Behavior on radius {
                            NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                        }

                        readonly property bool editing: ControlCatalog.galleryOpen && boxbutton.widgetId !== ""

                        HoverHandler { id: tileHoverHandler }
                        Rectangle {
                            anchors.fill: parent
                            radius: Math.min(width/2,height/2,boxbutton.radius)
                            visible: !ccBackdrop.glassReady && !ccBackdrop.nativeOverride && !Theme.plainSurfaces && !boxbutton.forceTransparentRim
                            color: "#550e3558"
                            border.color: Qt.rgba(1,1,1,0.235*root.edgeReveal)
                        }
                        Rectangle {
                            anchors.fill: parent
                            radius: boxbutton.radius
                            color: boxbutton.isPressed && !boxbutton.editing ? "#c00078ff" : (boxbutton.hoverFx && !boxbutton.editing && tileHoverHandler.hovered) ? Qt.rgba(1, 1, 1, 0.07) : Qt.rgba(1, 1, 1, 0)
                            Behavior on color { ColorAnimation { duration:RenderPolicy.ShellMotion.duration(boxbutton.isPressed ? 55:150); easing.type: Easing.OutCubic } }
                        }

                        Rectangle {
                            id: removeBadge
                            x: -6
                            y: -6
                            z: 60
                            width: 22
                            height: 22
                            radius: 11
                            color: Theme.popup("#e0303034")
                            border.width: 1
                            border.color: "#50ffffff"
                            visible: boxbutton.editing
                            scale: removeArea.pressed ? 0.9 : 1

                            Rectangle {
                                anchors.centerIn: parent
                                width: 10
                                height: 2
                                radius: 1
                                color: Theme.ink(parent, false)
                            }

                            MouseArea {
                                id: removeArea
                                anchors.fill: parent
                                anchors.margins: -4
                                cursorShape: Qt.PointingHandCursor
                                onClicked: padActivate()
function padActivate() { ControlCatalog.remove(boxbutton.widgetId) }

                            }
                        }

                        MouseArea {
                            id: editOverlay
                            anchors.fill: parent
                            z: 50
                            visible: boxbutton.editing
                            enabled: boxbutton.editing
                            acceptedButtons: Qt.LeftButton | Qt.RightButton
                            onPressed: function(mouse) {
                                if (mouse.button !== Qt.RightButton) return
                                ccMenu.target = boxbutton.widgetId
                                var p = mapToItem(ccMenu, mouse.x, mouse.y)
                                ccMenu.openAt(p.x, p.y, [{ label: I18n.tr("Remove"), action: "remove", danger: true }])
                            }

                            DragHandler {
                                target: null
                                acceptedButtons: Qt.LeftButton
                                onActiveChanged: {
                                    if (active) {
                                        boxbutton.dragging = true
                                        return
                                    }
                                    boxbutton.dragging = false
                                    boxbutton.dragDX = 0
                                    boxbutton.dragDY = 0
                                    ControlCatalog.commitPreview()
                                }
                                onCentroidChanged: {
                                    if (!active) return
                                    boxbutton.dragDX = centroid.scenePosition.x - centroid.scenePressPosition.x
                                    boxbutton.dragDY = centroid.scenePosition.y - centroid.scenePressPosition.y
                                    var left = ccContent.gridX(boxbutton.xPos) + boxbutton.dragDX
                                    var top = ccContent.gridY(boxbutton.yPos) + boxbutton.dragDY
                                    var cx = left + boxbutton.width / 2
                                    var cy = top + boxbutton.height / 2
                                    var outside = cx < -ControlCatalog.cell / 2 || cx > ccContent.width + ControlCatalog.cell / 2
                                                  || cy < -ControlCatalog.cell / 2 || cy > ccContent.height + ControlCatalog.cell / 2
                                    if (outside) ControlCatalog.clearPreview()
                                    else ControlCatalog.setPreview(boxbutton.widgetId, boxbutton.info.id, (left - root.boxMargin) / ControlCatalog.cell, (top - root.boxMargin) / ControlCatalog.cell)
                                }
                            }
                        }

                        light: boxbutton.forceTransparentRim ? "transparent" : root.glassRimColor
                        rimStrength: boxbutton.forceTransparentRim ? 0 : root.glassRimStrength
                        color: boxbutton.forceTransparentRim ? "transparent" : root.glassColor
                    }

                    component CFFlatSlider: Item {
                        id: flatSlider

function padStep(dx){moved(Math.max(0,Math.min(1,value+dx*.05)))}
                        height: 16
                        property real value: 0
                        property real trackHeight: 4
                        property color fillColor: "#fff"
                        property color trackColor: Qt.rgba(1,1,1,0.25)
                        signal moved(real value)

                        property bool _active: _fsArea.pressed

                        Rectangle {
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            height: flatSlider.trackHeight
                            radius: height/2
                            color: flatSlider.trackColor
                        }
                        Rectangle {
                            anchors.left: parent.left
                            anchors.verticalCenter: parent.verticalCenter
                            width: Math.max(flatSlider.trackHeight, flatSlider.value * parent.width)
                            height: flatSlider.trackHeight
                            radius: height/2
                            color: flatSlider.fillColor
                        }
                        Rectangle {
                            id: _fsThumb
                            width: 12
                            height: 12
                            radius: 6
                            color: Theme.ink(parent, false)
                            visible: flatSlider._active
                            anchors.verticalCenter: parent.verticalCenter
                            x: Math.min(Math.max(flatSlider.value * parent.width - width/2, 0), parent.width - width)
                        }
                        MouseArea {
                            id: _fsArea
                            anchors.fill: parent
                            anchors.topMargin: -8
                            anchors.bottomMargin: -8
                            onPressed: function(e) {
                                var v = Math.min(Math.max(e.x / width, 0), 1)
                                flatSlider.value = v
                                flatSlider.moved(v)
                            }
                            onPositionChanged: function(e) {
                                if (pressed) {
                                    var v = Math.min(Math.max(e.x / width, 0), 1)
                                    flatSlider.value = v
                                    flatSlider.moved(v)
                                }
                            }
                        }
                    }

                    Repeater{
                        model:ScriptModel{values:ControlCatalog.items.filter(item=>String(item.type || item.id || '').startsWith('extra_'));objectProp:'uid'}
                        delegate:BoxButton{
                            id:extra;required property var modelData
                            widgetId:modelData.uid
                            readonly property string kind:ControlCatalog.typeOfUid(widgetId)
                            xPos:root.packedX(widgetId);yPos:root.packedY(widgetId)
                            width:root.box;height:root.box;radius:32
                            enabled:ExtraControls.active(kind)
                            CFVI{anchors.centerIn:parent;size:25;icon:ControlCatalog.infoOf(extra.kind)?.icon || '';color:ExtraControls.active(extra.kind) ? Theme.accent:'#ffffff'}
                            MouseArea{anchors.fill:parent;enabled:ExtraControls.available(extra.kind);onClicked: padActivate()
function padActivate() { ExtraControls.run(extra.kind) }
onPressed:extra.isPressed=true;onReleased:extra.isPressed=false;onCanceled:extra.isPressed=false}
                        }
                    }
                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("stageManagerWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                            id: stageToggle
                            required property var modelData
                            widgetId: modelData.uid
                            xPos: root.packedX(widgetId)
                            yPos: root.packedY(widgetId)
                            width: root.box; height: root.box; radius: 32
                            Accessible.role: Accessible.CheckBox
                            Accessible.name: "Stage Manager"
                            Accessible.checked: StageManagerState.enabled
                            function toggleStage() { StageManagerState.prefs.enabled = !StageManagerState.enabled }
                            Accessible.onPressAction: toggleStage()
                            light: StageManagerState.enabled ? "transparent" : root.glassRimColor
                            rimStrength: StageManagerState.enabled ? 0 : root.glassRimStrength
                            color: StageManagerState.enabled ? "#fff" : root.glassColor
                            GalleryPngIcon {
                                anchors.centerIn: parent
                                size: 32
                                iconName: "spaces"
                                foreground: StageManagerState.enabled ? Theme.accent : "#fff"
                            }
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: padActivate()
function padActivate() { stageToggle.toggleStage() }

                                onPressed: stageToggle.isPressed = true
                                onReleased: stageToggle.isPressed = false
                                onCanceled: stageToggle.isPressed = false
                            }
                        }
                    }
                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("workspacesWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: workspacesWidget
                                objectName: "control-workspaces"
                                widgetId: workspacesWidget.modelData.uid
                                xPos: root.packedX(workspacesWidget.widgetId)
                                yPos: root.packedY(workspacesWidget.widgetId)
                                width: root.box*2+root.boxMargin
                                height: root.box
                                radius: 32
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
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: padActivate()
function padActivate() { workspacesWidget.showAll() }

                                    onPressed: workspacesWidget.isPressed = true
                                    onReleased: workspacesWidget.isPressed = false
                                    onCanceled: workspacesWidget.isPressed = false
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("wifiWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: wifiWidget
                                ownsPanel: root.wifiOpened || root.wifiClosing
                                PanelBack { stateKey: "wifiOpened"; panel: _wPanel }
                                widgetId: wifiWidget.modelData.uid
                                xPos: root.packedX(wifiWidget.widgetId)
                                yPos: root.packedY(wifiWidget.widgetId)
                                width: root.wifiGrowReady ? root.gridImplicitWidth : root.box*2+root.boxMargin
                                height: root.wifiGrowReady ? _wPanel.implicitHeight : root.box
                                radius: root.wifiGrowReady ? 12 : 32
                                hoverFx: !root.wifiOpened
                                enabled: root.wifiOn
                                overwriteX: root.wifiGrowReady
                                overwriteY: root.wifiGrowReady
                                overwriteXPos: 0
                                overwriteYPos: root.boxMargin

                                z: (root.wifiOpened || root.wifiClosing) ? 100 : 0
                                forceTransparentRim: root.wifiOpened

                                    CFClippingRect {
                                        anchors.fill: parent
                                        radius: 12
                                        visible: opacity > 0
                                        opacity: root.wifiContentReady ? 1 : 0
                                        Behavior on opacity {
                                            NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                                        }

                                        BoxGlass {
                                            backdrop: null
                                            anchors.fill: parent
                                            radius: 12
                                            color: root.glassColor
                                            light: root.glassRimColor
                                            rimStrength: 1.3

                                            MouseArea {
                                                anchors.fill: parent
                                                preventStealing: true
                                                propagateComposedEvents: false
                                                onPressed: function(e) { e.accepted = true }
                                                onClicked: function(e) { e.accepted = true }
                                            }

                                            CCWifiPanel {
                                                opened: root.wifiOpened
                                                id: _wPanel
                                                width: root.gridImplicitWidth
                                                onCloseRequested: root.wifiOpened = false
                                                Connections {
                                                    target: root
                                                    function onWifiOpenedChanged() {
                                                        if (!root.wifiOpened) _wPanel.closeContextMenu()
                                                    }
                                                }
                                            }
                                        }
                                    }

                                    Item {
                                        width: root.box*2+root.boxMargin
                                        height: root.box
                                        anchors.left: parent.left
                                        anchors.top: parent.top
                                        visible: opacity > 0
                                        opacity: (!root.wifiOpened && !root.wifiClosing) ? 1 : 0
                                        Behavior on opacity {
                                            NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                                        }
                                        PanelToggle {
                                            id: wifiFace
                                            anchors.fill: parent
                                            kind: PanelToggle.Network
                                            active: root.wifiOn
                                        }
                                    }

                                    MouseArea {
                                        anchors.fill: parent
                                        enabled: !root.wifiOpened
                                        pressAndHoldInterval: 300
                                        onClicked: padActivate()
function padActivate() { wifiFace.activate() }

                                        onPressAndHold: padContext()
function padContext() {
                                            root.wifiOpened = true
                                            root.btOpened = false
                                            root.playerExpanded = false
                                        }
                                        onPressed: wifiWidget.isPressed = true
                                        onReleased: wifiWidget.isPressed = false
                                        onCanceled: wifiWidget.isPressed = false
                                    }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("btWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: btWidget
                                ownsPanel: root.btOpened || root.btClosing
                                PanelBack { stateKey: "btOpened"; panel: _btPanel }
                                widgetId: btWidget.modelData.uid
                                xPos: root.packedX(btWidget.widgetId)
                                yPos: root.packedY(btWidget.widgetId)
                                width: root.btGrowReady ? root.gridImplicitWidth : root.box
                                height: root.btGrowReady ? _btPanel.implicitHeight : root.box
                                radius: root.btGrowReady ? 12 : 32
                                hoverFx: !root.btOpened
                                property bool btOn: Bluetooth.defaultAdapter ? Bluetooth.defaultAdapter.enabled : false
                                enabled: btOn
                                overwriteX: root.btGrowReady
                                overwriteY: root.btGrowReady
                                overwriteXPos: 0
                                overwriteYPos: root.boxMargin

                                z: (root.btOpened || root.btClosing) ? 100 : 0
                                forceTransparentRim: root.btOpened
                                light: btWidget.forceTransparentRim ? "transparent" : (btWidget.enabled ? "transparent" : root.glassRimColor)
                                rimStrength: btWidget.forceTransparentRim ? 0 : (btWidget.enabled ? 0 : root.glassRimStrength)
                                color: btWidget.forceTransparentRim ? "transparent" : (btWidget.enabled ? "#fff" : root.glassColor)
                                Behavior on color { ColorAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }
                                Behavior on light { ColorAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }
                                Behavior on rimStrength { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }

                                    CFClippingRect {
                                        anchors.fill: parent
                                        radius: 12
                                        visible: opacity > 0
                                        opacity: root.btContentReady ? 1 : 0
                                        Behavior on opacity {
                                            NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                                        }

                                        BoxGlass {
                                            backdrop: null
                                            anchors.fill: parent
                                            radius: 12
                                            color: root.glassColor
                                            light: root.glassRimColor
                                            rimStrength: 1.3

                                            MouseArea {
                                                anchors.fill: parent
                                                preventStealing: true
                                                propagateComposedEvents: false
                                                onPressed: function(e) { e.accepted = true }
                                                onClicked: function(e) { e.accepted = true }
                                            }

                                            CCBluetoothPanel {
                                                id: _btPanel
                                                panelOpen: root.btOpened
                                                width: root.gridImplicitWidth
                                                onCloseRequested: root.btOpened = false
                                                Connections {
                                                    target: root
                                                    function onBtOpenedChanged() {
                                                        if (!root.btOpened) _btPanel.closeContextMenu()
                                                    }
                                                }
                                            }
                                        }
                                    }

                                    Item {
                                        width: root.box
                                        height: root.box
                                        anchors.left: parent.left
                                        anchors.top: parent.top
                                        visible: opacity > 0
                                        opacity: (!root.btOpened && !root.btClosing) ? 1 : 0
                                        Behavior on opacity {
                                            NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                                        }
                                    PanelToggle {
                                        id: btFace
                                        anchors.fill: parent
                                        kind: PanelToggle.BluetoothRadio
                                        active: btWidget.btOn
                                    }
                                    }

                                    MouseArea {
                                        anchors.fill: parent
                                        enabled: !root.btOpened
                                        pressAndHoldInterval: 300
                                        onClicked: padActivate()
function padActivate() { btFace.activate() }
                                        onPressAndHold: padContext()
function padContext() {
                                            root.btOpened = true
                                            root.wifiOpened = false
                                            root.playerExpanded = false
                                        }
                                        onPressed: btWidget.isPressed = true
                                        onReleased: btWidget.isPressed = false
                                        onCanceled: btWidget.isPressed = false
                                    }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("adWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: adWidget
                                widgetId: adWidget.modelData.uid
                                xPos: root.packedX(adWidget.widgetId)
                                yPos: root.packedY(adWidget.widgetId)
                                width: root.box
                                height: root.box
                                radius: 32
                                enabled: true
                                GalleryPngIcon { foreground: '#ffffff'; anchors.centerIn: parent; size: 30; iconName: 'wifi_tethering' }
                                MouseArea {
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: padActivate()
function padActivate() { ccActions.openPhone() }

                                    onPressed: adWidget.isPressed = true
                                    onReleased: adWidget.isPressed = false
                                    onCanceled: adWidget.isPressed = false
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("musicWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: musicWidget
                                ownsPanel: root.playerExpanded || root.playerClosing
                                PanelBack { stateKey: "playerExpanded" }
                                widgetId: musicWidget.modelData.uid
                                xPos: root.packedX(musicWidget.widgetId)
                                yPos: root.packedY(musicWidget.widgetId)
                                width: root.playerGrowReady ? root.gridImplicitWidth : root.box*2+root.boxMargin
                                height: root.playerGrowReady ? expCol.implicitHeight + 32 : root.box*2+root.boxMargin
                                radius: root.playerGrowReady ? 24 : 32
                                hoverFx: false
                                overwriteY: root.playerGrowReady
                                overwriteXFromRight: root.playerExpanded || root.playerClosing
                                overwriteRightPos: ccContent.gridX(root.packedX(musicWidget.widgetId)) + (root.box*2+root.boxMargin)
                                overwriteYPos: root.boxMargin
                                z: (root.playerExpanded || root.playerClosing) ? 100 : 0
                                forceTransparentRim: false

                                Item {
                                    width: root.box*2+root.boxMargin
                                    height: root.box*2+root.boxMargin
                                    anchors.left: parent.left
                                    anchors.top: parent.top
                                    visible: opacity > 0
                                    opacity: (!root.playerExpanded && !root.playerClosing) ? 1 : 0
                                    Behavior on opacity {
                                        NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                                    }

                                    MouseArea {
                                        anchors.fill: parent
                                        onClicked: padActivate()
function padActivate() {
                                            root.playerExpanded = true
                                            _pPosition.running = true
                                            _pLength.running   = true
                                        }
                                    }

                                    Image {
                                        id: artRect
                                        objectName: "control-media-application-icon"
                                        x:12; y:12; width:52; height:52
                                        source:root.musicArt
                                        sourceSize:Qt.size(Math.ceil(width*Screen.devicePixelRatio*2),Math.ceil(height*Screen.devicePixelRatio*2))
                                        fillMode:Image.PreserveAspectFit
                                        smooth:true; mipmap:true; asynchronous:true
                                        visible:root.musicArt.length>0
                                    }
                                    Rectangle {
                                        x: 12; y: 12; width: 42; height: 42; radius: 11
                                        visible: root.musicArt.length === 0
                                        color: Qt.rgba(1,1,1,0.13)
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

                                Item {
                                    anchors.fill: parent
                                    visible: opacity > 0
                                    opacity: root.playerContentReady ? 1 : 0
                                    Behavior on opacity {
                                        NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                                    }

                                    MouseArea {
                                        anchors.fill: parent
                                        preventStealing: true
                                        propagateComposedEvents: false
                                        onPressed: function(e) { e.accepted = true }
                                        onClicked: function(e) {
                                            e.accepted = true
                                            root.playerExpanded = false
                                        }
                                    }

                                    Column {
                                        id: expCol
                                        anchors.top: parent.top
                                        anchors.left: parent.left
                                        anchors.right: parent.right
                                        anchors.margins: 16
                                        spacing: 14

                                        CFClippingRect {
                                            id: expArt
                                            width: parent.width
                                            height: width
                                            radius: 20
                                            color: Qt.rgba(1,1,1,0.18)

                                            Image {
                                                anchors.fill: parent
                                                source: root.musicArt
                                                fillMode: Image.PreserveAspectCrop
                                                visible: root.musicArt !== ""
                                            }
                                            CFText {
                                                anchors.centerIn: parent
                                                text: I18n.tr("♪")
                                                font.pixelSize: 44
                                                gray: true
                                                visible: root.musicArt === ""
                                            }
                                        }

                                        Column {
                                            width: parent.width
                                            spacing: 2
                                            CFText {
                                                width: parent.width
                                                text: root.musicTitle
                                                font.pixelSize: 16
                                                font.weight: Font.Bold
                                                elide: Text.ElideRight
                                            }
                                            CFText {
                                                width: parent.width
                                                text: root.musicArtist
                                                font.pixelSize: 12
                                                gray: true
                                                elide: Text.ElideRight
                                            }
                                        }

                                        Column {
                                            width: parent.width
                                            spacing: 4

                                            CFFlatSlider {
                                                id: expSlider
                                                width: parent.width
                                                value: root.musicLength > 0 ? root.musicPosition / root.musicLength : 0
                                                onMoved: function(value) {
                                                    if (root.musicLength > 0) {
                                                        var secs = value * root.musicLength
                                                        root.musicPosition = secs
                                                        _pSeek.command = ["sh", "-c", "playerctl position " + secs.toFixed(1)]
                                                        _pSeek.running = true
                                                    }
                                                }
                                            }

                                            Item {
                                                width: parent.width
                                                height: 14
                                                CFText {
                                                    anchors.left: parent.left
                                                    text: root.formatTime(root.musicPosition)
                                                    font.pixelSize: 10
                                                    gray: true
                                                }
                                                CFText {
                                                    anchors.right: parent.right
                                                    text: root.formatTime(root.musicLength)
                                                    font.pixelSize: 10
                                                    gray: true
                                                }
                                            }
                                        }

                                        Item {
                                            width: parent.width
                                            height: 44

                                            Row {
                                                anchors.centerIn: parent
                                                spacing: 42
                                                CFVI {
                                    color:"#fff"
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    width: 30
                                                    height: 26
                                                    icon: "music/backward.svg"
                                                    MouseArea {
                                                        anchors.fill: parent
                                                        anchors.margins: -10
                                                        onClicked: padActivate()
function padActivate() {
                                                            MprisState.previous()
                                                        }
                                                    }
                                                }
                                                CFVI {
                                    color:"#fff"
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    width: 40
                                                    height: 40
                                                    icon: root.musicPlaying ? "music/pause.svg" : "music/play.svg"
                                                    MouseArea {
                                                        anchors.fill: parent
                                                        anchors.margins: -10
                                                        onClicked: padActivate()
function padActivate() {
                                                            MprisState.togglePlaying()
                                                        }
                                                    }
                                                }
                                                CFVI {
                                    color:"#fff"
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    width: 30
                                                    height: 26
                                                    icon: "music/forward.svg"
                                                    MouseArea {
                                                        anchors.fill: parent
                                                        anchors.margins: -10
                                                        onClicked: padActivate()
function padActivate() {
                                                            MprisState.next()
                                                        }
                                                    }
                                                }
                                            }
                                        }

                                        Item {
                                            width: parent.width
                                            height: 24

                                            SoundLevelIcon {
                                    anchors.left: parent.left
                                                anchors.verticalCenter: parent.verticalCenter
                                                quiet:true
                                                size: 12
                                            }
                                            CFFlatSlider {
                                                anchors.left: parent.left
                                                anchors.right: parent.right
                                                anchors.verticalCenter: parent.verticalCenter
                                                anchors.leftMargin: 22
                                                anchors.rightMargin: 22
                                                value: Pipewire.defaultAudioSink ? Pipewire.defaultAudioSink.audio.volume : 0
                                                onMoved: function(value) {
                                                    if (Pipewire.defaultAudioSink && Pipewire.defaultAudioSink.audio) {
                                                        Pipewire.defaultAudioSink.audio.volume = value
                                                    }
                                                }
                                            }
                                            SoundLevelIcon {
                                    anchors.right: parent.right
                                                anchors.verticalCenter: parent.verticalCenter
                                                quiet:false
                                                size: 16
                                            }
                                        }

                                        Item {
                                            width: parent.width
                                            height: outputPill.height

                                            Rectangle {
                                                id: outputPill
                                                anchors.horizontalCenter: parent.horizontalCenter
                                                width: pillRow.implicitWidth + 28
                                                height: 30
                                                radius: 15
                                                color: Qt.rgba(1,1,1,0.10)

                                                Row {
                                                    id: pillRow
                                                    anchors.centerIn: parent
                                                    spacing: 6
                                                    CFVI {
                                    color:"#fff"
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        icon: "bluetooth/bluetooth.svg"
                                                        size: 12
                                                    }
                                                    CFText {
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        text: (Pipewire.defaultAudioSink && Pipewire.defaultAudioSink.description) ? Pipewire.defaultAudioSink.description : I18n.tr("Sortie audio")
                                                        font.pixelSize: 11
                                                        font.weight: Font.Bold
                                                        elide: Text.ElideRight
                                                    }
                                                }
                                                MouseArea {
                                                    anchors.fill: parent
                                                    onClicked: padActivate()
function padActivate() {
                                                        root.playerExpanded = false
                                                        root.btOpened = true
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("focusWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: focusWidget
                                widgetId: focusWidget.modelData.uid
                                xPos: root.packedX(focusWidget.widgetId)
                                yPos: root.packedY(focusWidget.widgetId)
                                width: root.box*2+root.boxMargin
                                height: root.box
                                radius: 32
                                enabled: root.focusOn
                                light: focusWidget.enabled ? "transparent" : root.glassRimColor
                                rimStrength: focusWidget.enabled ? 0 : root.glassRimStrength
                                color: root.glassColor
                                PanelToggle {
                                    id: focusFace
                                    anchors.fill: parent
                                    kind: PanelToggle.Focus
                                    active: root.focusOn
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: padActivate()
function padActivate() { focusFace.activate() }
                                    onPressed: focusWidget.isPressed = true
                                    onReleased: focusWidget.isPressed = false
                                    onCanceled: focusWidget.isPressed = false
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("stageWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: stageWidget
                                widgetId: stageWidget.modelData.uid
                                xPos: root.packedX(stageWidget.widgetId)
                                yPos: root.packedY(stageWidget.widgetId)
                                width: root.box
                                height: root.box
                                radius: 32
                                GalleryPngIcon { foreground: '#ffffff'; anchors.centerIn: parent; size: 24; iconName: 'capture' }
                                MouseArea {
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: padActivate()
function padActivate() { ccActions.requestCapture('region') }

                                    onPressed: stageWidget.isPressed = true
                                    onReleased: stageWidget.isPressed = false
                                    onCanceled: stageWidget.isPressed = false
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("mirrorWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                            id: mirrorButton
                            required property var modelData
                            widgetId: modelData.uid
                            xPos: root.packedX(widgetId)
                            yPos: root.packedY(widgetId)
                            width: root.box; height: root.box; radius: width/2
                            Accessible.role: Accessible.Button
                            Accessible.name: I18n.tr("Screen Mirroring")
                            function openOutputs() {
                                root.closing()
                                SettingsLauncher.open("displays")
                            }
                            Accessible.onPressAction: openOutputs()
                            GalleryPngIcon { anchors.centerIn: parent; size: 30; iconName: "mirror"; foreground: "white" }
                            MouseArea {
                                anchors.fill: parent
                                onClicked: padActivate()
function padActivate() { mirrorButton.openOutputs() }

                                onPressed: mirrorButton.isPressed=true
                                onReleased: mirrorButton.isPressed=false
                                onCanceled: mirrorButton.isPressed=false
                            }
                        }
                    }
                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("shareWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: shareWidget
                                widgetId: shareWidget.modelData.uid
                                xPos: root.packedX(shareWidget.widgetId)
                                yPos: root.packedY(shareWidget.widgetId)
                                width: root.box
                                height: root.box
                                radius: 32
                                enabled: true
                                GalleryPngIcon { foreground: '#ffffff'; anchors.centerIn: parent; size: 27; iconName: 'snapshot' }
                                MouseArea {
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: padActivate()
function padActivate() { ccActions.requestCapture('fullscreen') }

                                    onPressed: shareWidget.isPressed = true
                                    onReleased: shareWidget.isPressed = false
                                    onCanceled: shareWidget.isPressed = false
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("displayWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: displayWidget
                                widgetId: displayWidget.modelData.uid
                                xPos: root.packedX(displayWidget.widgetId)
                                yPos: root.packedY(displayWidget.widgetId)
                                width: root.box*4+root.boxMargin*3
                                height: root.box
                                radius: 26
                                hoverFx: false

                                PanelLevel {
                                    anchors.fill: parent
                                    sound: false
                                    backdrop: ccBackdrop
                                    restricted: false
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("volumeWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: volumeWidget
                                widgetId: volumeWidget.modelData.uid
                                xPos: root.packedX(volumeWidget.widgetId)
                                yPos: root.packedY(volumeWidget.widgetId)
                                width: root.box*4+root.boxMargin*3
                                height: root.box
                                radius: 26
                                hoverFx: false

                                PanelLevel {
                                    anchors.fill: parent
                                    sound: true
                                    backdrop: ccBackdrop
                                    restricted: false
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("darkWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: themeWidget
                                widgetId: themeWidget.modelData.uid
                                xPos: root.packedX(themeWidget.widgetId)
                                yPos: root.packedY(themeWidget.widgetId)
                                width: root.box
                                height: root.box
                                hoverFx: !root.themeOpened
                                Accessible.role: Accessible.Button
                                Accessible.name: I18n.tr("Theme")
                                GalleryPngIcon { anchors.centerIn: parent; iconName:"contrast"; size:27; foreground:"white" }
                                MouseArea {
                                    anchors.fill: parent
                                    enabled: !root.themeOpened
                                    onClicked: padActivate()
function padActivate() {
                                        root.wifiOpened = false
                                        root.btOpened = false
                                        root.playerExpanded = false
                                        root.themeOpened = true
                                    }
                                    onPressed: themeWidget.isPressed = true
                                    onReleased: themeWidget.isPressed = false
                                    onCanceled: themeWidget.isPressed = false
                                }
                            }
                    }

                    ThemeFan {
                        id: themeFan
                                PanelBack { stateKey: "themeOpened" }
                        onVisibleChanged: if (!visible && root.themeClosing) {
                            _themeCloseTimer.stop()
                            root.themeClosing = false
                        }
                        width: root.gridImplicitWidth
                        height: implicitHeight
                        z: 120
                        open: root.themeOpened
                        Component.onCompleted: root.themePanelHeight = implicitHeight
                        onImplicitHeightChanged: root.themePanelHeight = implicitHeight
                        onBackRequested: root.themeOpened = false
                        glassBackdrop: ccBackdrop
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("calcWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: calcWidget
                                widgetId: calcWidget.modelData.uid
                                xPos: root.packedX(calcWidget.widgetId)
                                yPos: root.packedY(calcWidget.widgetId)
                                width: root.box
                                height: root.box
                                radius: 32
                                GalleryPngIcon {anchors.centerIn:parent;size:29;iconName:"keypad";foreground:"white"}
                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: padActivate()
function padActivate() {
                                        root.openCalculator()
                                    }
                                    onPressed: if (!root.subOpened) calcWidget.isPressed = true
                                    onReleased: calcWidget.isPressed = false
                                    onCanceled: calcWidget.isPressed = false
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("gameModeWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: gameModeWidget
                                widgetId: gameModeWidget.modelData.uid
                                xPos: root.packedX(gameModeWidget.widgetId)
                                yPos: root.packedY(gameModeWidget.widgetId)
                                width: root.box
                                height: root.box
                                radius: 32
                                enabled: GameMode.enabled
                                light: gameModeWidget.enabled ? "transparent" : root.glassRimColor
                                rimStrength: gameModeWidget.enabled ? 0 : root.glassRimStrength
                                color: gameModeWidget.enabled ? "#fff" : root.glassColor
                                GalleryPngIcon {anchors.centerIn:parent;size:30;iconName:'game';foreground:GameMode.enabled ? Theme.accent:'#ffffff'}
                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: padActivate()
function padActivate() {
                                        GameMode.toggle()
                                    }
                                    onPressed: if (!root.subOpened) gameModeWidget.isPressed = true
                                    onReleased: gameModeWidget.isPressed = false
                                    onCanceled: gameModeWidget.isPressed = false
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("controllersWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: controllersWidget
                                widgetId: controllersWidget.modelData.uid
                                xPos: root.packedX(controllersWidget.widgetId)
                                yPos: root.packedY(controllersWidget.widgetId)
                                width: root.box
                                height: root.box
                                radius: 32
                                enabled: (Controllers.devices.length > 0)
                                light: controllersWidget.enabled ? "transparent" : root.glassRimColor
                                rimStrength: controllersWidget.enabled ? 0 : root.glassRimStrength
                                color: controllersWidget.enabled ? "#fff" : root.glassColor
                                PadUI.AccessoryRing {
                                    anchors.centerIn:parent
                                    width:parent.width-19
                                    height:width
                                    accessory:Controllers.primary || ({gamepad:true,battery:-1})
                                    ink:Controllers.primary ? Theme.accent : "white"
                                    light:!!Controllers.primary
                                    track:Controllers.primary ? "#24000000" : "#30ffffff"
                                }
                                Rectangle {
                                    visible: !!Controllers.devices.length
                                    width:20;height:20;radius:10
                                    color:Theme.accent
                                    x:parent.width-width-3;y:3
                                    Text {anchors.centerIn:parent;text:Controllers.devices.length;font.pixelSize:12;font.weight:Font.DemiBold;color:"white"}
                                }
                                MouseArea {
                                    objectName:"controller-tile"
                                    Accessible.role: Accessible.Button
                                    Accessible.name: Controllers.devices.length+" "+I18n.tr("Connected controllers")
                                    anchors.fill: parent
                                    onClicked: padActivate()
function padActivate() {
                                        root.controllerExpanded=true
                                    }
                                    onPressed: if (!root.subOpened) controllersWidget.isPressed = true
                                    onReleased: controllersWidget.isPressed = false
                                    onCanceled: controllersWidget.isPressed = false
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("keepAwakeWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: keepAwakeWidget
                                widgetId: keepAwakeWidget.modelData.uid
                                xPos: root.packedX(keepAwakeWidget.widgetId)
                                yPos: root.packedY(keepAwakeWidget.widgetId)
                                width: root.box
                                height: root.box
                                radius: 32
                                enabled: KeepAwake.enabled
                                light: keepAwakeWidget.enabled ? "transparent" : root.glassRimColor
                                rimStrength: keepAwakeWidget.enabled ? 0 : root.glassRimStrength
                                color: keepAwakeWidget.enabled ? "#fff" : root.glassColor
                                CFVI {
                                    anchors.centerIn: parent
                                    size: 26
                                    icon: "notch/coffee.svg"
                                    color: KeepAwake.enabled ? Theme.accent : "#fff"
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: padActivate()
function padActivate() { KeepAwake.toggle() }

                                    onPressed: if (!root.subOpened) keepAwakeWidget.isPressed = true
                                    onReleased: keepAwakeWidget.isPressed = false
                                    onCanceled: keepAwakeWidget.isPressed = false
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("nightShiftWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: nightShiftWidget
                                widgetId: nightShiftWidget.modelData.uid
                                xPos: root.packedX(nightShiftWidget.widgetId)
                                yPos: root.packedY(nightShiftWidget.widgetId)
                                width: root.box
                                height: root.box
                                radius: 32
                                enabled: NightShift.enabled
                                light: nightShiftWidget.enabled ? "transparent" : root.glassRimColor
                                rimStrength: nightShiftWidget.enabled ? 0 : root.glassRimStrength
                                color: nightShiftWidget.enabled ? "#fff" : root.glassColor
                                opacity: NightShift.available ? 1 : 0.45
                                CFVI {
                                    anchors.centerIn: parent
                                    size: 26
                                    icon: "notch/sunset.svg"
                                    color: NightShift.enabled ? Theme.accent : "#fff"
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: padActivate()
function padActivate() { NightShift.toggle() }

                                    onPressed: if (!root.subOpened) nightShiftWidget.isPressed = true
                                    onReleased: nightShiftWidget.isPressed = false
                                    onCanceled: nightShiftWidget.isPressed = false
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("hotspotWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: hotspotWidget
                                widgetId: hotspotWidget.modelData.uid
                                xPos: root.packedX(hotspotWidget.widgetId)
                                yPos: root.packedY(hotspotWidget.widgetId)
                                width: root.box
                                height: root.box
                                radius: 32
                                enabled: Hotspot.active || Hotspot.starting
                                light: hotspotWidget.enabled ? "transparent" : root.glassRimColor
                                rimStrength: hotspotWidget.enabled ? 0 : root.glassRimStrength
                                color: hotspotWidget.enabled ? "#fff" : root.glassColor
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
                                    foreground: hotspotWidget.enabled ? Theme.accent : "#fff"
                                    opacity: Hotspot.busy ? 0.55 : 1
                                }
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

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("timerWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: timerWidget
                                ownsPanel: root.timerOpened || root.timerClosing
                                PanelBack { stateKey: "timerOpened" }
                                widgetId: timerWidget.modelData.uid
                                xPos: root.packedX(timerWidget.widgetId)
                                yPos: root.packedY(timerWidget.widgetId)
                                width: root.timerGrowReady ? (root.box*4+root.boxMargin*3) : root.box
                                height: root.timerGrowReady ? (root.box*2+root.boxMargin) : root.box
                                radius: root.timerGrowReady ? 30 : 32
                                z: root.timerOpened || root.timerClosing ? 5 : 0
                                enabled: TimerState.running || TimerState.firing

                                GalleryPngIcon {
                                    opacity: (!root.timerOpened && !root.timerClosing) ? 1 : 0
                                    visible: opacity > 0
                                    Behavior on opacity { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }
                                    anchors.centerIn: parent
                                    size: 22
                                    iconName: 'countdown'
                                    foreground: (TimerState.running || TimerState.firing) ? Theme.accent : "#fff"
                                }
                                Rectangle {
                                    opacity: (!root.timerOpened && !root.timerClosing && (TimerState.running || TimerState.firing)) ? 1 : 0
                                    visible: opacity > 0
                                    Behavior on opacity { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }
                                    width: 8
                                    height: 8
                                    radius: 4
                                    color: TimerState.firing ? "#ff453a" : Theme.accent
                                    anchors.top: parent.top
                                    anchors.right: parent.right
                                    anchors.margins: 10
                                }

                                Item {
                                    anchors.fill: parent
                                    anchors.margins: 14
                                    opacity: root.timerContentReady ? 1 : 0
                                    visible: opacity > 0
                                    Behavior on opacity { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }

                                    ColumnLayout {
                                        anchors.fill: parent
                                        spacing: 10

                                        CFText {
                                            text: I18n.tr("Minuteur")
                                            font.pixelSize: 15
                                            font.weight: Font.Bold
                                            color: Theme.ink(parent, false)
                                        }

                                        CFText {
                                            visible: TimerState.firing
                                            text: I18n.tr("Terminé")
                                            font.pixelSize: 30
                                            font.weight: Font.Bold
                                            color: "#ff453a"
                                            Layout.alignment: Qt.AlignHCenter
                                        }

                                        CFText {
                                            visible: !TimerState.firing && (TimerState.running || TimerState.remainingAtPauseMs > 0)
                                            text: TimerState.formatRemaining(TimerState.remainingMs)
                                            font.pixelSize: 30
                                            font.weight: Font.Bold
                                            color: Theme.ink(parent, false)
                                            Layout.alignment: Qt.AlignHCenter
                                        }

                                        RowLayout {
                                            visible: !TimerState.firing && !TimerState.running && TimerState.remainingAtPauseMs <= 0
                                            Layout.alignment: Qt.AlignHCenter
                                            spacing: 6

                                            Repeater {
                                                model: [1, 5, 10, 15, 30]

                                                Rectangle {
                                                    id: _presetBtn
                                                    required property int modelData
                                                    width: 44
                                                    height: 32
                                                    radius: 8
                                                    color: _presetMouse.containsMouse ? "#28ffffff" : "#18ffffff"
                                                    CFText {
                                                        anchors.centerIn: parent
                                                        text: _presetBtn.modelData + "m"
                                                        font.pixelSize: 12
                                                        color: Theme.ink(parent, false)
                                                    }
                                                    MouseArea {
                                                        id: _presetMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: padActivate()
function padActivate() { TimerState.start(_presetBtn.modelData * 60 * 1000) }

                                                    }
                                                }
                                            }
                                        }

                                        RowLayout {
                                            visible: TimerState.firing || TimerState.running || TimerState.remainingAtPauseMs > 0
                                            Layout.alignment: Qt.AlignHCenter
                                            spacing: 8

                                            Rectangle {
                                                visible: !TimerState.firing
                                                width: 90
                                                height: 32
                                                radius: 8
                                                color: _pauseMouse.containsMouse ? "#28ffffff" : "#18ffffff"
                                                CFText {
                                                    anchors.centerIn: parent
                                                    text: TimerState.running ? I18n.tr("Pause") : I18n.tr("Reprendre")
                                                    font.pixelSize: 12
                                                    color: Theme.ink(parent, false)
                                                }
                                                MouseArea {
                                                    id: _pauseMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: padActivate()
function padActivate() { TimerState.running ? TimerState.pause() : TimerState.resume() }

                                                }
                                            }

                                            Rectangle {
                                                width: 90
                                                height: 32
                                                radius: 8
                                                color: _cancelMouse.containsMouse ? "#40ff453a" : "#20ff453a"
                                                CFText {
                                                    anchors.centerIn: parent
                                                    text: TimerState.firing ? I18n.tr("OK") : I18n.tr("Annuler")
                                                    font.pixelSize: 12
                                                    color: "#ff453a"
                                                }
                                                MouseArea {
                                                    id: _cancelMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: padActivate()
function padActivate() { TimerState.firing ? TimerState.dismissFiring() : TimerState.cancel() }

                                                }
                                            }
                                        }
                                    }
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    enabled: !root.timerOpened && !root.timerClosing
                                    onClicked: padActivate()
function padActivate() { root.timerOpened = true }

                                    onPressed: timerWidget.isPressed = true
                                    onReleased: timerWidget.isPressed = false
                                    onCanceled: timerWidget.isPressed = false
                                }

                                Rectangle {
                                    opacity: root.timerContentReady ? 1 : 0
                                    visible: opacity > 0
                                    Behavior on opacity { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }
                                    width: 26
                                    height: 26
                                    radius: 13
                                    anchors.top: parent.top
                                    anchors.right: parent.right
                                    anchors.margins: 8
                                    color: _timerCloseMouse.containsMouse ? "#28ffffff" : "#18ffffff"
                                    CFVI {
                                    color:"#fff"
                                        anchors.centerIn: parent
                                        width: 11
                                        height: 11
                                        icon: "notch/x.svg"
                                    }
                                    MouseArea {
                                        id: _timerCloseMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: padActivate()
function padActivate() { root.timerOpened = false }

                                    }
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("alarmWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: alarmWidget
                                ownsPanel: root.alarmOpened || root.alarmClosing
                                PanelBack { stateKey: "alarmOpened" }
                                widgetId: alarmWidget.modelData.uid
                                xPos: root.packedX(alarmWidget.widgetId)
                                yPos: root.packedY(alarmWidget.widgetId)
                                width: root.alarmGrowReady ? (root.box*4+root.boxMargin*3) : root.box
                                height: root.alarmGrowReady ? (root.box*2+root.boxMargin) : root.box
                                radius: root.alarmGrowReady ? 30 : 32
                                z: root.alarmOpened || root.alarmClosing ? 5 : 0
                                overwriteX: root.alarmGrowReady
                                overwriteXFromRight: root.alarmGrowReady
                                overwriteRightPos: root.gridImplicitWidth - root.boxMargin
                                enabled: AlarmState.alarms.filter(function(a) { return a.enabled }).length > 0

                                CFVI {
                                    opacity: (!root.alarmOpened && !root.alarmClosing) ? 1 : 0
                                    visible: opacity > 0
                                    Behavior on opacity { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }
                                    anchors.centerIn: parent
                                    width: 22
                                    height: 22
                                    icon: "notch/bell.svg"
                                    color: alarmWidget.enabled ? Theme.accent : "#fff"
                                }

                                Item {
                                    anchors.fill: parent
                                    anchors.margins: 14
                                    opacity: root.alarmContentReady ? 1 : 0
                                    visible: opacity > 0
                                    Behavior on opacity { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }

                                    ColumnLayout {
                                        anchors.fill: parent
                                        spacing: 8

                                        RowLayout {
                                            Layout.fillWidth: true

                                            CFText {
                                                text: I18n.tr("Alarmes")
                                                font.pixelSize: 15
                                                font.weight: Font.Bold
                                                color: Theme.ink(parent, false)
                                                Layout.fillWidth: true
                                            }

                                            Rectangle {
                                                width: 26
                                                height: 26
                                                radius: 13
                                                color: _addAlarmMouse.containsMouse ? "#28ffffff" : "#18ffffff"
                                                CFVI {
                                    color:"#fff"
                                                    anchors.centerIn: parent
                                                    width: 12
                                                    height: 12
                                                    icon: "notch/plus.svg"
                                                }
                                                MouseArea {
                                                    id: _addAlarmMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: padActivate()
function padActivate() {
                                                        var now = new Date()
                                                        now.setMinutes(now.getMinutes() + 5)
                                                        AlarmState.addAlarm(now.getHours(), now.getMinutes(), "", [])
                                                    }
                                                }
                                            }
                                        }

                                        ScrollView {
                                            Layout.fillWidth: true
                                            Layout.fillHeight: true
                                            clip: true

                                            ColumnLayout {
                                                width: parent.width
                                                spacing: 4

                                                Repeater {
                                                    model: AlarmState.alarms

                                                    RowLayout {
                                                        id: _alarmRow
                                                        required property var modelData
                                                        Layout.fillWidth: true
                                                        spacing: 8

                                                        CFText {
                                                            text: (_alarmRow.modelData.hour < 10 ? "0" : "") + _alarmRow.modelData.hour + ":" + (_alarmRow.modelData.minute < 10 ? "0" : "") + _alarmRow.modelData.minute
                                                            font.pixelSize: 16
                                                            font.weight: Font.Bold
                                                            color: _alarmRow.modelData.enabled ? "#fff" : "#80ffffff"
                                                            Layout.fillWidth: true
                                                        }

                                                        Rectangle {
                                                            width: 40
                                                            height: 22
                                                            radius: 11
                                                            color: _alarmRow.modelData.enabled ? "#34c759" : "#40ffffff"
                                                            Rectangle {
                                                                width: 18
                                                                height: 18
                                                                radius: 9
                                                                color: Theme.ink(parent, false)
                                                                anchors.verticalCenter: parent.verticalCenter
                                                                x: _alarmRow.modelData.enabled ? parent.width - width - 2 : 2
                                                                Behavior on x { NumberAnimation { duration:RenderPolicy.ShellMotion.duration(150) } }
                                                            }
                                                            MouseArea {
                                                                anchors.fill: parent
                                                                cursorShape: Qt.PointingHandCursor
                                                                onClicked: padActivate()
function padActivate() { AlarmState.setAlarmEnabled(_alarmRow.modelData.id, !_alarmRow.modelData.enabled) }

                                                            }
                                                        }

                                                        Rectangle {
                                                            width: 22
                                                            height: 22
                                                            radius: 11
                                                            color: _delAlarmMouse.containsMouse ? "#40ff453a" : "transparent"
                                                            CFVI {
                                    color:"#fff"
                                                                anchors.centerIn: parent
                                                                width: 10
                                                                height: 10
                                                                icon: "notch/x.svg"
                                                            }
                                                            MouseArea {
                                                                id: _delAlarmMouse
                                                                anchors.fill: parent
                                                                hoverEnabled: true
                                                                cursorShape: Qt.PointingHandCursor
                                                                onClicked: padActivate()
function padActivate() { AlarmState.removeAlarm(_alarmRow.modelData.id) }

                                                            }
                                                        }
                                                    }
                                                }

                                                CFText {
                                                    visible: AlarmState.alarms.length === 0
                                                    text: I18n.tr("Aucune alarme")
                                                    font.pixelSize: 12
                                                    gray: true
                                                }
                                            }
                                        }
                                    }
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    enabled: !root.alarmOpened && !root.alarmClosing
                                    onClicked: padActivate()
function padActivate() { root.alarmOpened = true }

                                    onPressed: alarmWidget.isPressed = true
                                    onReleased: alarmWidget.isPressed = false
                                    onCanceled: alarmWidget.isPressed = false
                                }

                                Rectangle {
                                    opacity: root.alarmContentReady ? 1 : 0
                                    visible: opacity > 0
                                    Behavior on opacity { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }
                                    width: 26
                                    height: 26
                                    radius: 13
                                    anchors.top: parent.top
                                    anchors.right: parent.right
                                    anchors.margins: 8
                                    color: _alarmCloseMouse.containsMouse ? "#28ffffff" : "#18ffffff"
                                    CFVI {
                                    color:"#fff"
                                        anchors.centerIn: parent
                                        width: 11
                                        height: 11
                                        icon: "notch/x.svg"
                                    }
                                    MouseArea {
                                        id: _alarmCloseMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: padActivate()
function padActivate() { root.alarmOpened = false }

                                    }
                                }
                            }
                    }

                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("stopwatchWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: stopwatchWidget
                                ownsPanel: root.stopwatchOpened || root.stopwatchClosing
                                PanelBack { stateKey: "stopwatchOpened" }
                                widgetId: stopwatchWidget.modelData.uid
                                xPos: root.packedX(stopwatchWidget.widgetId)
                                yPos: root.packedY(stopwatchWidget.widgetId)
                                width: root.stopwatchGrowReady ? (root.box*4+root.boxMargin*3) : root.box
                                height: root.stopwatchGrowReady ? (root.box*2+root.boxMargin) : root.box
                                radius: root.stopwatchGrowReady ? 30 : 32
                                z: root.stopwatchOpened || root.stopwatchClosing ? 5 : 0
                                overwriteX: root.stopwatchGrowReady
                                overwriteXFromRight: root.stopwatchGrowReady
                                overwriteRightPos: root.gridImplicitWidth - root.boxMargin
                                enabled: StopwatchState.running

                                CFVI {
                                    opacity: (!root.stopwatchOpened && !root.stopwatchClosing) ? 1 : 0
                                    visible: opacity > 0
                                    Behavior on opacity { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }
                                    anchors.centerIn: parent
                                    width: 22
                                    height: 22
                                    icon: "notch/watch.svg"
                                    color: (StopwatchState.running || StopwatchState.accumulatedMs > 0) ? Theme.accent : "#fff"
                                }

                                Item {
                                    anchors.fill: parent
                                    anchors.margins: 14
                                    opacity: root.stopwatchContentReady ? 1 : 0
                                    visible: opacity > 0
                                    Behavior on opacity { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }

                                    ColumnLayout {
                                        anchors.fill: parent
                                        spacing: 10

                                        CFText {
                                            text: I18n.tr("Chronomètre")
                                            font.pixelSize: 15
                                            font.weight: Font.Bold
                                            color: Theme.ink(parent, false)
                                        }

                                        CFText {
                                            text: StopwatchState.formatElapsed(StopwatchState.elapsedMs)
                                            font.pixelSize: 30
                                            font.weight: Font.Bold
                                            color: Theme.ink(parent, false)
                                            Layout.alignment: Qt.AlignHCenter
                                        }

                                        RowLayout {
                                            Layout.alignment: Qt.AlignHCenter
                                            spacing: 8

                                            Rectangle {
                                                width: 90
                                                height: 32
                                                radius: 8
                                                color: _swToggleMouse.containsMouse ? "#28ffffff" : "#18ffffff"
                                                CFText {
                                                    anchors.centerIn: parent
                                                    text: StopwatchState.running ? I18n.tr("Arrêter") : I18n.tr("Démarrer")
                                                    font.pixelSize: 12
                                                    color: Theme.ink(parent, false)
                                                }
                                                MouseArea {
                                                    id: _swToggleMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: padActivate()
function padActivate() { StopwatchState.toggle() }

                                                }
                                            }

                                            Rectangle {
                                                width: 90
                                                height: 32
                                                radius: 8
                                                color: _swResetMouse.containsMouse ? "#40ff453a" : "#20ff453a"
                                                CFText {
                                                    anchors.centerIn: parent
                                                    width: Math.min(implicitWidth, parent.width - 16)
                                                    elide: Text.ElideRight
                                                    text: I18n.tr("Réinitialiser")
                                                    font.pixelSize: 12
                                                    color: "#ff453a"
                                                }
                                                MouseArea {
                                                    id: _swResetMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: padActivate()
function padActivate() { StopwatchState.reset() }

                                                }
                                            }
                                        }
                                    }
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    enabled: !root.stopwatchOpened && !root.stopwatchClosing
                                    onClicked: padActivate()
function padActivate() { root.stopwatchOpened = true }

                                    onPressed: stopwatchWidget.isPressed = true
                                    onReleased: stopwatchWidget.isPressed = false
                                    onCanceled: stopwatchWidget.isPressed = false
                                }

                                Rectangle {
                                    opacity: root.stopwatchContentReady ? 1 : 0
                                    visible: opacity > 0
                                    Behavior on opacity { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }
                                    width: 26
                                    height: 26
                                    radius: 13
                                    anchors.top: parent.top
                                    anchors.right: parent.right
                                    anchors.margins: 8
                                    color: _stopwatchCloseMouse.containsMouse ? "#28ffffff" : "#18ffffff"
                                    CFVI {
                                    color:"#fff"
                                        anchors.centerIn: parent
                                        width: 11
                                        height: 11
                                        icon: "notch/x.svg"
                                    }
                                    MouseArea {
                                        id: _stopwatchCloseMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: padActivate()
function padActivate() { root.stopwatchOpened = false }

                                    }
                                }
                            }
                    }
                }
            }
        }
    }
}

// Tahoe compact control details v1
