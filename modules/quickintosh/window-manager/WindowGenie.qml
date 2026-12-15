import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.services
Scope {
    id:root
    required property var request
    required property var client
    property var target:null
    property var snapshot:null
    property bool animationStarted:false
    property bool prepared:false
    property bool emitted:false
    property bool captureFinished:false
    property real progress:request?.restoring ? 1:0
    readonly property var monitor:Hyprland.monitors.values.find(m=>m.id===client?.monitor)
    readonly property var screen:Quickshell.screens.find(s=>s.name===monitor?.name) || Quickshell.screens[0]
    readonly property var frame:{const at=client?.at || [0,0],size=client?.size || [640,480];return Qt.rect(at[0]-(monitor?.x || 0),at[1]-(monitor?.y || 0),size[0],size[1])}
    readonly property real shadowRange:Math.max(0,client?.quickintoshFrame?.shadowRange || 0)
    readonly property var shadowOffset:(client?.quickintoshFrame?.shadowOffset || [0,0]).map(v=>Number.isFinite(v) && Math.abs(v)<=128 ? v:0)
    readonly property real padding:shadowRange>0 ? Math.ceil(shadowRange+Math.max(Math.abs(shadowOffset[0]),Math.abs(shadowOffset[1]))+2):0
    readonly property var renderFrame:Qt.rect(frame.x-padding,frame.y-padding,frame.width+padding*2,frame.height+padding*2)
    readonly property var destination:target ? Qt.rect(target.x-(monitor?.x || 0),target.y-(monitor?.y || 0),target.width,target.height):Qt.rect((screen?.width || 800)/2-24,(screen?.height || 600)-58,48,48)
    readonly property var captureSource:screen
    readonly property real captureRadius:client?.quickintoshFrame?.radius || 0
    signal captured(var image)
    signal hidden()
    signal done(bool restoring)
    signal failed()
    function start(){animationStarted=true;motion.start()}
    function begin(){
        if(prepared)return
        prepared=true
        if(request.restoring){captureFinished=true;start();return}
        captureFrame.grabToImage(function(result){
            if(root.captureFinished)return
            if(!result || !result.url.toString()){root.failed();return}
            root.captureFinished=true;root.snapshot=result;root.captured(result)
            // Capture is immutable before hiding the client. The overlay remains input transparent.
            root.hidden()
        })
    }
    Component.onCompleted:if(request?.restoring)Qt.callLater(begin)
    Timer{interval:1500;running:!root.captureFinished;onTriggered:{root.captureFinished=true;root.failed()}}
    PanelWindow {
        id:overlay
        screen:root.screen
        visible:!SettingsPreferences.locked
        anchors{top:true;bottom:true;left:true;right:true}
        color:'transparent';exclusionMode:ExclusionMode.Ignore
        WlrLayershell.namespace:'quickintosh:window-genie'
        WlrLayershell.layer:WlrLayer.Overlay
        WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
        mask:Region{}
        Item {
            id:captureFrame
            x:root.frame.x;y:root.frame.y;width:root.frame.width;height:root.frame.height
            clip:true;visible:!root.snapshot && !root.request?.restoring
            ScreencopyView {
                id:copy
                x:-root.frame.x;y:-root.frame.y;width:root.screen?.width || 1;height:root.screen?.height || 1
                captureSource:!root.request?.restoring && !root.snapshot ? root.captureSource:null
                live:false
                onHasContentChanged:if(hasContent)Qt.callLater(root.begin)
            }
        }
        Image{id:snapshotImage;source:root.snapshot?.url || '';visible:false;cache:false}
        ShaderEffect {
            anchors.fill:parent
            visible:!!root.snapshot && root.animationStarted
            property variant source:snapshotImage
            property vector4d windowRect:Qt.vector4d(root.renderFrame.x,root.renderFrame.y,root.renderFrame.width,root.renderFrame.height)
            property vector4d dockRect:Qt.vector4d(root.destination.x,root.destination.y,root.destination.width,root.destination.height)
            property vector4d contentRect:Qt.vector4d(root.padding,root.padding,root.frame.width,root.frame.height)
            property vector4d shadowColor:{const c=root.client?.quickintoshFrame?.shadowColor || [0,0,0,0];return Qt.vector4d(c[0],c[1],c[2],c[3])}
            property vector4d shadowParams:Qt.vector4d(root.shadowRange,root.client?.quickintoshFrame?.shadowPower || 3,root.shadowOffset[0],root.shadowOffset[1])
            property real progress:root.progress
            property real radius:root.captureRadius
            property real direction:root.target?.position==='left' ? 1:root.target?.position==='right' ? 2:0
            mesh:GridMesh{resolution:Qt.size(36,56)}
            vertexShader:Qt.resolvedUrl('genie.vert.qsb')
            fragmentShader:Qt.resolvedUrl('genie.frag.qsb')
        }
    }
    NumberAnimation {
        id:motion;target:root;property:'progress';from:root.request?.restoring ? 1:0;to:root.request?.restoring ? 0:1
        duration:root.request?.restoring ? 350:450;easing.type:Easing.Linear
        onFinished:{if(!root.emitted){root.emitted=true;root.done(!!root.request?.restoring)}}
    }
}
