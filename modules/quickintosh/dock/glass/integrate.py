"""Flush final workspace visibility and invalidate the entire retained backdrop."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'components/glass/GlassTracker.qml';s=p.read_text();old='        onTriggered: root.fast = false';assert old in s
s=s.replace(old,'''        onTriggered: {
            root.fast = false
            // The final animation frame can be the last damaged compositor
            // frame. Refresh settled visibility even if no more frames arrive.
            root.refreshMonitorSnapshot()
            if(root.captureUsers>0 || root.inventoryUsers>0)root.captureSnapshot()
            if(root.captureUsers>0){RenderingState.updateGeometry();Hyprland.refreshToplevels()}
        }''',1);s=s.replace('    property bool fast: false','    property bool fast: false\n    property bool workspaceTextureTransition:false\n    Timer{id:workspaceTextureRelease;interval:900;onTriggered:root.workspaceTextureTransition=false}',1)
s=s.replace('root.transitionEpoch++','{root.workspaceTextureTransition=true;workspaceTextureRelease.restart();root.transitionEpoch++}',1)
# Focus changes reorder the compositor stack even when no window moves. Refresh
# immediately while glass is in use instead of waiting for the idle inventory.
focus_anchor='            if (root.geometryEvents.indexOf(n) === -1)'
assert focus_anchor in s
anchor='            var n = event.name'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
            if(n !== "activewindowv2")root.expectFocusV2=false''',1)
s=s.replace('    property bool fast: false','''    property bool fast: false
    property bool expectFocusV2: false
    function clearFocusPair() { root.expectFocusV2=false }
    function refreshFocusInventory(name) {
        // Only share a query started by the immediately preceding v1 event
        // in this dispatch. An older in-flight read still needs a follow-up.
        const paired = name === "activewindowv2" && root.expectFocusV2 && clientsQuery.running
        root.clearFocusPair()
        if (paired) {
            root.pairedInventory=true
            return
        }
        const fresh = name === "activewindow" && !clientsQuery.running
        root.refreshWindows()
        if (fresh && clientsQuery.running) {
            root.expectFocusV2=true
            Qt.callLater(root.clearFocusPair)
        }
    }''',1)
s=s.replace(focus_anchor,'''            if(n === "activewindow" || n === "activewindowv2") {
                if((root.inventoryUsers>0 || root.captureUsers>0) && !root.precisionUsers && !root.fast)
                    root.refreshFocusInventory(n)
                else if(root.captureUsers>0 || root.inventoryUsers>0)root.refreshWindows()
                if(root.captureUsers>0)RenderingState.updateGeometry()
                return
            }
'''+focus_anchor,1)
p.write_text(s)
p=root/'components/glass/GlassWindows.qml';s=p.read_text();old='&& (root.preciseGeometry ? viewport.rendered!==null && viewport.rendered.visible:root.workspaceVisible(ipc, modelData.workspace))';assert old in s
# A supported but partial/empty geometry map is not an empty desktop. Fall
# back per window to its current workspace/IPC until telemetry arrives.
s=s.replace(old,'''&& (root.preciseGeometry && viewport.rendered!==null ? viewport.rendered.visible:root.workspaceVisible(ipc, modelData.workspace))
                // Retained render telemetry may outlive its workspace animation.
                // Once settled, the live workspace is authoritative.
                && (GlassTracker.fast || root.workspaceVisible(ipc, modelData.workspace))''',1);p.write_text(s)
p=root/'components/glass/LiquidGlassBackdrop.qml';s=p.read_text();needle='    Timer {\n        id: regionTimer';assert needle in s
s=s.replace(needle,'''    // Clear the complete offscreen chain after a workspace settles. Partial
    // source damage must not retain a strip of an outgoing window.
    Connections {
        target: GlassTracker
        function onFastChanged() { if(!GlassTracker.fast && root.ready)settledUpdate.restart() }
        function onSnapshotSerialChanged() { if(!GlassTracker.fast && root.ready)settledUpdate.restart() }
    }
    Timer { id:settledUpdate;interval:0;onTriggered:{fb.scheduleUpdate();blurIntermediate.scheduleUpdate();blurFinal.scheduleUpdate()} }
''' +needle,1);p.write_text(s)

# Workspace screencopy can return a transitional black frame even while the
# compositor still reports valid rendered geometry. Keep the last complete
# per-window texture during that interval; continue moving/clipping it using
# frame-synchronized geometry. Resume the existing stream when settled.
p=root/'components/glass/GlassWindows.qml';s=p.read_text()
s=s.replace('property bool capturing:true','property bool capturing:true\n    readonly property bool workspaceTextureHold:root.capturing && GlassTracker.workspaceTextureTransition && root.preciseGeometry',1)
s=s.replace('if(root.capturing && view.windowSource && !view.sourceClosed && !view.dying)view.captureFrame()', 'if(root.capturing && !root.workspaceTextureHold && view.windowSource && !view.sourceClosed && !view.dying)view.captureFrame()')
s=s.replace('live: RenderingState.glassFps===0 && root.capturing && gate.wanted', 'live: RenderingState.glassFps===0 && root.capturing && !(root.workspaceTextureHold && view.hasContent) && gate.wanted',1)
s=s.replace('onStopped: { if (gate.wanted && !dying && !sourceClosed) view.restart() }','onStopped: { if (gate.wanted && !dying && !sourceClosed && !root.workspaceTextureHold) view.restart() }',1)
s=s.replace('    property int pending: 0', """    Connections {
        target:GlassTracker
        function onWorkspaceTextureTransitionChanged(){
            if(!GlassTracker.workspaceTextureTransition && root.capturing){
                for(let i=0;i<windowsRepeater.count;i++){
                    const item=windowsRepeater.itemAt(i)
                    if(item && item.shown && !item.sourceClosed)item.captureFrame()
                }
            }
        }
    }
    property int pending: 0""",1)
p.write_text(s)

# Like Control Center, use Prism unless an explicit compositor profile is applied.
p=root/'tahoedock/TahoeDockSurface.qml';s=p.read_text()
s=s.replace(' id:root',''' id:root
 property bool nativeDockGlassAvailable:false
 property int nativeProbeAttempts:0
 Timer{id:dockNativeRetry;interval:1500;onTriggered:if(root.requestDockGlass && !dockNativeProbe.running)dockNativeProbe.running=true}
 Connections{target:Hyprland;function onRawEvent(event){if(['workspace','workspacev2','activespecial','activespecialv2','configreloaded'].includes(event.name)){root.nativeProbeAttempts=0;dockNativeRetry.restart()}}}

 // Hyprglass compiles on first draw. Publish the region while shaders are
 // pending, then let the native renderer take over from the QML backdrop.
 readonly property bool requestDockGlass:!Theme.plainSurfaces && NativeGlassState.applied("dock")
     && SettingsPreferences.inputOverrides["native-glass:dock:enabled"] !== false
 readonly property bool nativeDockGlass:requestDockGlass && nativeDockGlassAvailable
 function retryDockGlass(){
  if(requestDockGlass && !nativeDockGlassAvailable){nativeProbeAttempts=0;dockNativeRetry.restart()}
 }
 onRequestDockGlassChanged:if(requestDockGlass)Qt.callLater(retryDockGlass)
 Process{id:dockNativeProbe;running:root.requestDockGlass;onExited:{if(!root.nativeDockGlassAvailable && ++root.nativeProbeAttempts<10)dockNativeRetry.restart()}\n command:['hyprctl','-j','hyprglass','status'];stdout:StdioCollector{onStreamFinished:{try{const status=JSON.parse(text);root.nativeDockGlassAvailable=status.active===true && status.shaders==='ready' && status.versionCheck==='match' && status.features?.layers?.active===true}catch(_){root.nativeDockGlassAvailable=false}}}}
''',1)
# Native rendering deliberately suspends the QML capture. Report the selected
# renderer independently of whether the plate is currently on screen.
anchor='glassReady:dockGlass.captureSettled,'
assert s.count(anchor)==1
s=s.replace(anchor,'''nativeGlass:root.nativeDockGlass,nativeAvailable:root.nativeDockGlassAvailable,
    glassReady:dock.shown && plate.visible && (root.nativeDockGlass
     ? dock.BackgroundEffect.blurRegion===dockBlurRegion && dockBlurRegion.width>0 && dockBlurRegion.height>0
     : dockGlass.ready && dockGlass.captureSettled),''',1)
s=s.replace('instantReveal:true;ready:!Theme.plainSurfaces && dockGlassPresence.present;', 'instantReveal:true;ready:!root.nativeDockGlass && !Theme.plainSurfaces && dockGlassPresence.present;',1)
s=s.replace('PrismSurface{anchors.fill:parent;backdrop:Theme.plainSurfaces ? null : dockGlass;cornerRadius:24}', 'PrismSurface{anchors.fill:parent;visible:!root.nativeDockGlass;backdrop:Theme.plainSurfaces || root.nativeDockGlass ? null : dockGlass;cornerRadius:24}',1)
# Both renderers supply their own rim and tint. A fixed fill would remain
# visible even with the Appearance material opacity set to zero.
anchor="Theme.surfaceFor('dock') : '#10ffffff';border.width:1"
assert s.count(anchor)==1
s=s.replace(anchor,"Theme.surfaceFor('dock') : root.nativeDockGlass ? '#08000000':'transparent';border.width:Theme.plainSurfaces ? 1 : 0",1)
p.write_text(s)

# Region geometry must follow the rendered slide, not only the plate's layout.
# Re-publish after remapping/showing and compositor configuration changes.
p=root/'tahoedock/TahoeDockSurface.qml';s=p.read_text()
anchor='  BackgroundEffect.blurRegion:Region{item:plate}'
assert anchor in s
s=s.replace(anchor,"""  BackgroundEffect.blurRegion:dockBlurRegion
  Region{
   id:dockBlurRegion
   x:Math.round(plate.x+dockSlide.x)
   y:Math.round(plate.y+dockSlide.y)
   width:plate.visible && root.requestDockGlass ? Math.ceil(plate.width):0
   height:plate.visible && root.requestDockGlass ? Math.ceil(plate.height):0
  }
  function republishGlassRegion(){dock.BackgroundEffect.blurRegion=null;Qt.callLater(()=>{dock.BackgroundEffect.blurRegion=dockBlurRegion})}
  onVisibleChanged:if(visible){republishGlassRegion();root.nativeProbeAttempts=0;dockNativeRetry.restart()}
  onScreenChanged:{republishGlassRegion();root.nativeProbeAttempts=0;dockNativeRetry.restart()}
  Connections{target:dockGlassPresence;function onPresentChanged(){if(dockGlassPresence.present){dock.republishGlassRegion();root.retryDockGlass()}}}
  Connections{target:Hyprland;function onRawEvent(event){if(event.name==='configreloaded')dock.republishGlassRegion()}}
""",1)
p.write_text(s)

# The clients IPC array follows the compositor's bottom-to-top window stack.
# Focus history is independent: focusing a floating window need not raise it.
p=root/'components/glass/GlassWindows.qml';s=p.read_text()
anchor='    property string monitorName: ""';assert anchor in s
s=s.replace(anchor,'''    readonly property var stackOrder: {
        const order={}
        GlassTracker.clientsSnapshot.forEach((client,index)=>{order[root.addressOf(client.address)]=index})
        return order
    }
'''+anchor,1)
anchor='            readonly property real rank: ipc && ipc.focusHistoryID !== undefined ? ipc.focusHistoryID : 0';assert anchor in s
s=s.replace(anchor,'''            readonly property real rank: {
                const index=root.stackOrder[root.addressOf(ipc?.address)]
                return index===undefined ? (ipc?.focusHistoryID ?? 0):-index
            }''',1)
# A valid texture can be intentionally translucent or mid-fade.
s=s.replace('view.hasContent && view.opacity>0.99','view.hasContent',1)
anchor='    function check() {\n';assert anchor in s
s=s.replace(anchor,'''    function check() {
        // A latch from a previous inventory is not proof that a new front
        // window has a texture. Never present wallpaper as its replacement.
        if(root.expectedPending() || root.pending>0){root.latched=false;return}
''',1)
p.write_text(s)
# A failed/denied screencopy must not leave the whole interface hidden forever.
# PrismSurface waits for captureSettled before sampling window textures.
p=root/'components/glass/GlassBackdrop.qml';s=p.read_text()
anchor='onTriggered: {if(root.captureSettled)root.revealed=true}';assert anchor in s
s=s.replace(anchor,'onTriggered: root.revealed=true',1);p.write_text(s)
