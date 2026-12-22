"""Final panel bindings after the upstream UI and theme adapters."""
from pathlib import Path
import shutil
import sys

root, arrow = map(Path, sys.argv[1:])
bar = 'ui/topbar/statusarea/'
glass = 'components/glass/'

def edit(name, old, new):
    path = root / name
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError((name, old))
    path.chmod(0o644)
    path.write_text(text.replace(old, new))

spot = bar + 'spotlight/SpotlightWindow.qml'
edit(spot, ' : panelCol.implicitHeight + 8', ''' :
                        !root.askMode && !win.selectedAction && !searchField.text && !nav.browsing && !win.showingShellOutput
                        ? 64 : panelCol.implicitHeight + 8''')
edit(spot, 'enabled: root.opened && !win.gridMode; NumberAnimation', 'enabled: root.opened && !win.gridMode && (searchField.text.length > 0 || nav.browsing); NumberAnimation')
# Retain the compiled scene, never the readiness bit from a previous mapping.
windows = glass + 'GlassWindows.qml'
edit(windows, 'onCapturingChanged:syncInventory()', '''onCapturingChanged:{
        syncInventory()
        if (!capturing) {latched=false; everLatched=false}
        else if (monitorObject && requiredSnapshot!==2147483647) restartGate(0)
    }''')
edit(windows, 'if (!root.everLatched)\n            root.latched = false', 'root.latched = false')
edit(windows,'if(root.expectedPending() || root.pending>0)', 'if(!root.capturing || GlassTracker.captureBlocked || root.expectedPending() || root.pending>0)')
# Some compositor exports stop before the first frame without emitting
# stopped(). Retry only pending Spotlight views, then use the normal backoff.
edit(windows, 'property bool capturing:true', '''property bool capturing:true
    property bool quickRecovery: false''')
edit(windows, 'id: gate', '''id: gate
                restartDelay: root.quickRecovery && view.inRegion && view.restartFailures < 3 ? 175 : 8000''')
back = glass + 'LiquidGlassBackdrop.qml'
edit(back, 'capturing:root.ready', '''capturing:root.ready
                quickRecovery:root.spotlight''')
edit(back,'readonly property bool captureSettled: warm &&', '''readonly property bool spotlight: element === "spotlight"
    readonly property bool currentInventory: !spotlight || !captureWindows ||
        GlassTracker.workspaceInventory.epoch === GlassTracker.workspaceEpoch
    readonly property bool sourcesReady: ready && warm && currentInventory &&''')
edit(back,'    readonly property string shaderDir:', '''    // Keep the last completed blur only within this presentation and workspace.
    // A newly mapped client has geometry before it has a usable capture.
    property bool presented: false
    property int renderedPasses: 0
    readonly property bool publishLive: !spotlight || (sourcesReady && renderedPasses >= 3)
    readonly property bool captureSettled: spotlight
        ? ready && !GlassTracker.captureBlocked && presented : sourcesReady
    function discardFrame() {
        presented = false
        renderedPasses = 0
        holdLimit.stop()
    }
    onMonitorNameChanged: if (spotlight) discardFrame()
    onScreenSizeChanged: if (spotlight) discardFrame()
    onSourcesReadyChanged: {
        if (!spotlight) return
        renderedPasses = 0
        if (!ready || GlassTracker.captureBlocked || !RenderingState.blurEnabled) discardFrame()
        else if (!sourcesReady && presented && !holdLimit.running) holdLimit.start()
    }
    Timer {
        id: holdLimit
        interval: 1500
        onTriggered: if (!root.publishLive) root.presented = false
    }
    Connections {
        target: GlassTracker
        enabled: root.spotlight && root.ready
        function onTransitionEpochChanged() { root.discardFrame() }
        function onCaptureBlockedChanged() { root.discardFrame() }
        function onWorkspaceEpochChanged() {
            if (root.captureWindows) Qt.callLater(GlassTracker.captureSnapshot)
        }
    }
    // Prime the scene and horizontal pass, then release the vertical pass.
    // Keep rendering even when the held output has no damage of its own.
    FrameAnimation {
        running: root.spotlight && root.sourcesReady && !GlassTracker.captureBlocked && root.renderedPasses < 3
        onTriggered: {
            if (!running) return
            if (root.renderedPasses === 0) fb.scheduleUpdate()
            else if (root.renderedPasses === 1 && RenderingState.blurEnabled) blurIntermediate.scheduleUpdate()
            else if (root.renderedPasses === 2) {
                if (RenderingState.blurEnabled) blurFinal.scheduleUpdate()
                // The first consumer must be visible for Qt to render its source.
                root.presented = true
                holdLimit.stop()
            }
            root.renderedPasses++
        }
    }
    function refreshScene() {
        fb.scheduleUpdate()
        blurIntermediate.scheduleUpdate()
        if (publishLive) blurFinal.scheduleUpdate()
    }
    readonly property string shaderDir:''')
for prefix in ('onTriggered:{', 'onTriggered: {root.warm = true;'):
    edit(back, prefix+'fb.scheduleUpdate();blurIntermediate.scheduleUpdate();blurFinal.scheduleUpdate()', prefix+'root.refreshScene()')
edit(back, 'live: root.ready && RenderingState.blurEnabled\n        sourceItem: blurV', '''live: root.ready && RenderingState.blurEnabled && root.publishLive
        sourceItem: blurV''')
edit(back,'if(ready)retained=true','if (!ready && spotlight) warm=false\n        if(ready)retained=true')
edit(glass+'GlassBackdrop.qml','onPresentationActiveChanged:syncPresentation()', '''onPresentationActiveChanged:{
        if (spotlight && !presentationActive) discardFrame()
        syncPresentation()
    }''')
edit(glass+'GlassBackdrop.qml','if (!ready && !root.captureSettled)', 'if ((root.element==="spotlight" && !root.presentationActive) || (!ready && !root.captureSettled))')
edit(glass+'PrismSurface.qml','    ShaderEffect {','''    Rectangle {
        anchors.fill: parent
        visible: surface.section==="spotlight" && !surface.searchShape && !surface.settled
        radius: surface.cornerRadius
        color: Qt.alpha(Theme.window,0.18)
    }
    ShaderEffect {''')
# Percentage precedes the horizontal battery. Preserve both independent toggles.
battery = bar+'battery/Battery.qml'
text=(root/battery).read_text()
start=text.index('    Item {')
end=text.index('    Text {',start)
edit(battery,text[start:],text[end:text.rindex('}')]+text[start:end]+'}\n')
edit(battery,'spacing: 4','spacing: 5')
edit(battery,'width:  26','width:  32')
edit(battery,'width: 26; height: 26','width: 32; height: 26')
edit(battery,'batteryVisible && charge.present','batteryVisible && charge.present && (ShellConfig.options.topbar.batteryTextVisible || ShellConfig.options.topbar.batteryIconVisible)')
# Passive observation only. Never request a location or start the provider.
shutil.copyfile(arrow,root/'assets/icons/location-active.png')
edit('services/MediaCaptureState.qml',' property var cameraApps:[]',''' property bool locationInUse:false
 readonly property bool locationShown:locationInUse && PrivacyPreferences.enabled && PrivacyPreferences.controlCenter
 Process {
  id:locationCheck
  command:["busctl","--system","--auto-start=no","--timeout=1s","get-property","org.freedesktop.GeoClue2","/org/freedesktop/GeoClue2/Manager","org.freedesktop.GeoClue2.Manager","InUse"]
  stdout:StdioCollector{onStreamFinished:root.locationInUse=text.trim()==="b true"}
  onExited:code=>{if(code!==0)root.locationInUse=false}
 }
 Timer{running:PrivacyPreferences.enabled && PrivacyPreferences.controlCenter;repeat:true;triggeredOnStart:true;interval:2500;onTriggered:if(!locationCheck.running)locationCheck.running=true}
 property var cameraApps:[]''')
area=bar+'StatusArea.qml'
edit(area,'objectName:"menubar-target-ccOpened"\n            width:16','''objectName:"menubar-target-ccOpened"
            readonly property int extra:MediaCaptureState.locationShown ? 12 : 0
            Image {
                anchors.right:parent.right; anchors.rightMargin:MenuBarMetrics.controlPadding
                anchors.verticalCenter:parent.verticalCenter
                visible:MediaCaptureState.locationShown
                source:Quickshell.shellDir+"/assets/icons/location-active.png"
                width:9;height:9;mipmap:true
                Accessible.name:I18n.tr("Location")
                layer.enabled:true
                layer.effect:MultiEffect{colorization:1;colorizationColor:TopBarStyle.colorFor(QsWindow.window?.screen ?? null,"right")}
            }
            width:extra+16''')
edit(area,'width: 16\n                height: 16\n                source: Qt.resolvedUrl(Quickshell.shellDir + "/assets/icons/settings-png/controlcenter-menubar.png")','''anchors.horizontalCenterOffset:-controlCenterButton.extra/2
                width:16;height:16
                source:Qt.resolvedUrl(Quickshell.shellDir+"/assets/icons/settings-png/controlcenter-menubar.png")''')
edit(bar+'controlcenter/ControlCenter.qml','visible:MediaCaptureState.controlCenterActive &&','visible:(MediaCaptureState.controlCenterActive || MediaCaptureState.locationShown) &&')
edit(bar+'controlcenter/ControlPrivacy.qml',' RowLayout{id:contents;', ''' RowLayout{id:contents;
  Image{visible:MediaCaptureState.locationShown;source:Quickshell.shellDir+"/assets/icons/location-active.png";Layout.preferredWidth:11;Layout.preferredHeight:11;mipmap:true}
  Text{visible:MediaCaptureState.locationShown;text:I18n.tr("Location");color:Theme.textPrimary;font.pixelSize:12}
 ''')
edit(bar+'controlcenter/ControlPrivacy.qml','Rectangle{Layout','Rectangle{visible:!!root.entry;Layout')
