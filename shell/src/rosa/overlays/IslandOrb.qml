import Quickshell.Widgets
import QtQuick
import "../../island-shelf"
import "../design"
import "../reusables"
import qs.rosa.services

Item {
    id: orb

    property real size: 22
    property color tint: Colors.accent
    property bool live: true

    width: orb.size
    height: orb.size

    Spectrum {
        anchors.centerIn: parent
        width: orb.size
        height: orb.size
        visible: orb.live
        mode: "radial"
        tint: orb.tint
        hole: 0.58
        resolution: 26
        gap: 0.34
    }

    ClippingRectangle {
        anchors.centerIn: parent
        width: Math.round(orb.size * 0.56)
        height: width
        radius: width / 2
        color: Colors.alpha(Colors.bgAlt, 0.7)

        Image {
            id:orbCoverArt;objectName:"orb-media-art"
            anchors.fill: parent
            visible: Media.art !== ""
            source: Media.art
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            smooth:true;mipmap:true
            sourceSize:Qt.size(Math.max(48,Math.ceil(width*Screen.devicePixelRatio*4)),Math.max(48,Math.ceil(height*Screen.devicePixelRatio*4)))
        }

        ShelfIcon {
            anchors.centerIn:parent
            objectName:"orb-media-fallback"
            visible:orbCoverArt.status!==Image.Ready
            icon:"notch/music.svg"
            color:orb.tint
            size:Math.max(8,parent.width*.7)
        }
    }
}
