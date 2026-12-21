pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects
import Quickshell
import qs.components

// Only fixed, bundled names are used, including for profile avatars.
Item {
    id:mark
    property string iconName:""
    property color foreground:"white"
    property int size:24
    // One binding resolves the source before a delegate changes icon.
    // Never pass the new name through the previous icon's asset loader.
    readonly property string asset:{
        const key=iconName
        if(key==="person_outline" || key==="keyboard" || key==="accessibility" || key==="touch")
            return "menu-actions/"+(key==="touch"?"touch_app":key)+".png"
        const vector=["users","user","user-plus","user-x","user-minus","sliders","wifi-off","type","crosshair","volume-x","volume-2","download","user-check","message-circle",
        "home","move","layers","target","circle","rotate-ccw","trending-up","disc","zap","terminal","video","monitor","file","package","cpu","more-horizontal","headphones","skip-back","skip-forward","repeat","shuffle","pause","mic","play","arrow","chevron-down","edit","list","tag","layout","plus","grid","folder-plus","check-circle","award","shield","eye","eye-off","send","copy","save","folder","heart","star","locked","globe","key",
        "book","alert-triangle","battery","trash","delete","bell-off","refresh-cw","camera","mail","slash","info","flag","inbox","radio","log-out"].includes(key)
        return vector?"notch/"+key+".svg":key
    }
    width:size
    height:size
    implicitWidth:size
    implicitHeight:size
    Accessible.ignored:true
    Image {
        visible:!!source.toString()
        anchors.fill:parent
        source:mark.asset.startsWith("notch/")?Quickshell.shellDir+"/assets/icons/"+mark.asset:""
        sourceSize:Qt.size(Math.ceil(mark.size*2),Math.ceil(mark.size*2))
        fillMode:Image.PreserveAspectFit
        layer.enabled:visible && mark.foreground!=="#ffffff"
        layer.effect:MultiEffect {colorization:1;colorizationColor:mark.foreground}
    }
    Loader {
        anchors.fill:parent
        active:mark.asset.startsWith("menu-actions/")
        sourceComponent:Image {
            source:mark.asset.startsWith("menu-actions/")?Quickshell.shellDir+"/assets/icons/"+mark.asset:""
            smooth:true
            mipmap:true
            fillMode:Image.PreserveAspectFit
            layer.enabled:true
            layer.textureSize:Qt.size(96,96)
            layer.effect:ShaderEffect {
                property var source
                property color tint:mark.foreground
                fragmentShader:Quickshell.shellDir+"/components/bar-tint.frag.qsb"
            }
        }
    }
    GalleryPngIcon {
        anchors.centerIn:parent
        visible:!!mark.asset && !mark.asset.includes("/")
        iconName:mark.asset && !mark.asset.includes("/")?mark.asset:"settings"
        size:mark.size
        foreground:mark.foreground
    }
}
