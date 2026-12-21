pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Window
import QtQuick.Effects
import Quickshell
import qs.services
import qs.components
import "PadGeometry.js" as Geometry

Item {
    id: pad
    property var device: Controllers.pad
    property bool live: true
    property bool consoleStyle:false
    readonly property real unit:Math.max(.6,Math.min(width/1366,height/498))
    property bool interactive: live
    property bool annotations: interactive
    property int selected: -1
    property string family: device?.family || "Generic"
    property string layout: Controllers.layoutFor(device,family)
    readonly property string style: Controllers.layoutFamily(layout)
    property var labels: Controllers.labelsFor(device && (device.layout || device.detectedLayout)===layout
        ? device : ({family:style,layout:layout,buttons:device?.buttons,axes:device?.axes}))
    readonly property var axes: live && visible ? Controllers.axes : []
    readonly property var held: live && visible ? Controllers.pressed : ({})
    readonly property var touches: live && visible ? Controllers.touch : []
    readonly property color accent: consoleStyle ? "white" : Theme.accent
    readonly property bool raw: device?.mapped===false
    readonly property bool padIgnore: true
    readonly property real factor: SettingsPreferences.accessibility.textScale
    readonly property bool contrast: SettingsPreferences.accessibility.increaseContrast
    readonly property bool solid: contrast || SettingsPreferences.accessibility.reduceTransparency
    readonly property string artwork: Controllers.artworkKey(layout)
    readonly property bool mini:(layout==="joyLeft" || layout==="joyRight") && !!device?.buttons?.includes(0)
                                && !!device?.axes?.includes(0) && !device?.axes?.includes(2)
    readonly property bool loaded:picture.status===Image.Ready
    readonly property bool indexed:raw || picture.status===Image.Null || picture.status===Image.Error
    readonly property bool strip:live && visible && height>=74 && (indexed || overflow.length>0)
    readonly property var overflow:!live || raw ? [] : (device?.buttons || []).filter(i=>!coordinates.some(p=>p[0]===i))
    readonly property real stripH:strip?Math.min(36,Math.max(26,height*.145)):0
    readonly property bool annotated: visible && annotations && width>=350 && height>=155 && !raw
    readonly property bool legendText: annotated && width>=Math.max(660,680*factor) && height>=Math.max(212,212*factor)
    readonly property real pointSize: consoleStyle ? Math.max(12,19*unit)*Math.min(1.28,factor) : Math.max(11,Math.min(14,height*.044))*factor
    readonly property real gutter: !annotated ? 0 : consoleStyle ? width*.250 : legendText ? Math.max(210*factor,width*.243) : Math.max(64,62*factor)
    readonly property real imageHeight: Math.max(1,height-(annotated ? (consoleStyle?height*.1325:24):live?12:0)-(indexed?stripH:0))
    readonly property real photoWidth: Math.max(1,picture.paintedWidth)
    readonly property real photoHeight: Math.max(1,picture.paintedHeight)
    readonly property real photoX:(width-photoWidth)/2
    readonly property real photoY:(height-photoHeight)/2+(annotated && !consoleStyle?5:0)-(indexed?stripH/2:0)
    readonly property var coordinates: visible && !raw && (live || interactive) ? Geometry.anchors(layout,mini) : []
    readonly property var direction: coordinates.filter(p=>p[0]>=11 && p[0]<=14)
    readonly property real dpadX:direction.length ? photoX+photoWidth*direction[0][1]:0
    readonly property real dpadY:direction.length ? photoY+photoHeight*(direction[0][2]+direction[1][2])/2:0
    property color fallbackColor:consoleStyle ? "#e5e8f5" : Theme.textSecondary
    readonly property alias photograph: picture
    readonly property alias markers: regions
    property int hot: -100
    signal picked(int button)
    signal tune(int group)
    signal touchRequested()
    implicitWidth: 420
    implicitHeight: 222
    Accessible.role: Accessible.Graphic
    Accessible.name: device?.name || I18n.tr("Game Controllers")

    function supports(code) {
        if(code===-1 || code===-2) return hasAxis(3-code)
        if(code===-3 || code===-4) return (device?.touchpads || 0)>-code-3
        if(code===20 && device?.touchpads>0) return true
        if((code===7 || code===8) && layout!=="wheel") {
            const axis=(code-7)*2
            if(hasAxis(axis) || hasAxis(axis+1)) return true
        }
        return !device?.buttons || device.buttons.includes(code)
    }
    function hasAxis(axis) { return !device?.axes || device.axes.includes(axis) }
    function value(axis) { return Math.max(-1,Math.min(1,axes[axis] || 0)) }
    function legend(code) {
        if(raw) return String(code+1)
        const ps=style==="PlayStation", nin=style==="Nintendo"
        if((code===-1 || code===-2) && layout==="gamecube")return code===-1?"L":"R"
        if(code===-1 || code===-2) return (ps ? ["L2","R2"] : nin ? ["ZL","ZR"] : ["LT","RT"])[-code-1]
        if(code===-3 || code===-4) return code===-3?"L":"R"
        if(code===15 && ["joyLeft","joyPair","switch","switch2"].includes(layout))return "▣"
        if(code<4) return labels[code]
        if(code===8 && layout==="gamecube")return "C"
        if(code===7 || code===8) return (ps ? ["L3","R3"] : ["LS","RS"])[code-7]
        if(code>=11 && code<=14) return "D-Pad"
        return Controllers.nameFor(code,device)
    }
    function description(code) {
        if(consoleStyle && !raw) {
            if(code>=0 && code<4 && style==="PlayStation" && layout!=="access")
                return I18n.tr(["Cross","Circle","Square","Triangle"][code])
            if(code===9 || code===10)return I18n.tr(code===9?"Left shoulder":"Right shoulder")
        }
        if(raw) return I18n.tr("Button")+" "+(code+1)
        if(code===-1 || code===-2) return I18n.tr(code===-1?"Left trigger":"Right trigger")
        if(code===15 && ["joyLeft","joyPair","switch","switch2"].includes(layout))return I18n.tr("Capture")
        if(code===-3 || code===-4) return I18n.tr(code===-3?"Left trackpad":"Right trackpad")
        if(code===20) return I18n.tr("Touchpad")
        if(code>=11 && code<=14) return I18n.tr("D-pad")
        if(code===7 && layout==="joystick")return I18n.tr("Joystick")
        if((code===7 || code===8) && layout==="wheel")return I18n.tr("Button")+" "+legend(code)
        if((code===9 || code===10) && layout==="arcade")return I18n.tr("Button")+" "+legend(code)
        if(code>=4 && code<=10) return I18n.tr(["Select button","Home button","Menu button","Left stick",
                                                  "Right stick","Left bumper","Right bumper"][code-4])
        return I18n.tr("Button")+" "+legend(code)
    }
    function activate(code,longPress) {
        if(!interactive || !supports(code)) return
        if(!raw) {
            if(code===-1 || code===-2) {tune(1-code);return}
            if(code===20 && device?.touchpads || code===-3 || code===-4) {
                if(!longPress || !device?.buttons?.includes(20)) {touchRequested();return}
                code=20
            }
            if((code===7 || code===8) && layout!=="wheel") {
                const axis=2*(code-7)
                if((hasAxis(axis) || hasAxis(axis+1)) && (!longPress || !device?.buttons?.includes(code))) {
                    tune(code-7)
                    return
                }
            }
        }
        if(code>=0) picked(code)
    }
    function hover(code,over) {
        if(over) hot=code
        else if(hot===code) hot=-100
    }
    onLayoutChanged:hot=-100
    onVisibleChanged:if(!visible)hot=-100
    RectangularShadow {
        visible:pad.loaded && pad.live && !pad.solid && !pad.consoleStyle && pad.photoWidth>120
        x:pad.photoX+pad.photoWidth*.07
        width:pad.photoWidth*.86
        height:Math.max(2,pad.photoHeight*.025)
        y:pad.photoY+pad.photoHeight-height-2
        radius:height/2
        blur:Math.max(9,pad.photoHeight*.07)
        spread:1
        color:Theme.isLight?"#56091525":"#a3000000"
    }
    Image {
        id:picture
        objectName:"controller-photograph"
        anchors.centerIn:parent
        anchors.verticalCenterOffset:(pad.annotated && !pad.consoleStyle?5:0)-(pad.indexed?pad.stripH/2:0)
        width:Math.max(1,pad.width-pad.gutter*2)
        height:pad.imageHeight
        source:pad.visible && pad.artwork ? ControllerPhotos.source(pad.artwork) : ""
        onStatusChanged:if(status===Image.Error)ControllerPhotos.missing(pad.artwork)
        sourceSize.width:pad.live ? (pad.layout==="joyLeft" || pad.layout==="joyRight" ? 300:1280) : Math.max(112,Math.round(pad.width*Screen.devicePixelRatio*1.5))
        fillMode:Image.PreserveAspectFit
        smooth:true
        mipmap:true
        asynchronous:true
        Accessible.ignored:true
    }
    Repeater {
        id:regions
        model:pad.loaded ? pad.coordinates : []
        delegate:PadRegion {
            required property var modelData
            pad:pad
            point:modelData
        }
    }
    GalleryPngIcon {
        visible:pad.indexed && !pad.loaded
        anchors.centerIn:parent
        anchors.verticalCenterOffset:-pad.stripH/2
        size:Math.max(14,Math.round(Math.min(pad.width*.84,pad.imageHeight*.77,114)))
        iconName:"game"
        foreground:pad.fallbackColor
    }
    Loader {
        active:pad.strip
        anchors.horizontalCenter:parent.horizontalCenter
        y:pad.indexed?pad.height-height:Math.min(pad.height-height,pad.photoY+pad.photoHeight*.812)
        width:Math.min(pad.width,pad.indexed?pad.width:Math.max(pad.photoWidth*.46,pad.width*.32))
        height:pad.stripH
        sourceComponent:PadInputs {pad:pad}
    }
}
