pragma ComponentBehavior: Bound
import QtQuick
import Quickshell.Widgets
import qs.ui.topbar.statusarea.notifcenter

// Only resolved local metadata is shown. Privacy settings are applied by
// the caller before either artwork or a contact reaches this component.
Item {
    id: tile
    property var contact:null
    property var game:null
    property string sender:""
    property string sourceName:""
    property string kind:""
    property string icon:"bell"
    readonly property color tint:kind==="achievement"?"#ffda91":kind==="download"?"#8ee3bd":
        kind==="message"?"#b0d7ff":kind==="failed" || kind==="saveFailed"?"#ffaca0":"#cad7f5"
    readonly property bool hasImage:!!contact || photo.status===Image.Ready || app.visible && !!app.resolvedSource
    Accessible.ignored:true
    ClippingRectangle {
        anchors.fill:parent
        color:"#14ffffff"
        radius:tile.contact?width*.5:width*.22
        Image {
            id:photo
            anchors.fill:parent
            asynchronous:true
            source:tile.game?.image || tile.game?.capsule || ""
            sourceSize:Qt.size(Math.ceil(width*2),Math.ceil(height*2))
            fillMode:Image.PreserveAspectCrop
        }
        NotifIcon {
            id:app
            visible:!!tile.sender && !tile.kind
            size:Math.round(tile.width*.9)
            anchors.centerIn:parent
            appName:visible?tile.sender:""
            icon:visible?tile.sourceName:""
        }
        Loader {
            active:!!tile.contact
            anchors.fill:parent
            sourceComponent:GameAvatar {picture:tile.contact?.picture || ""}
        }
    }
    Rectangle {
        width:tile.width*(tile.hasImage?.52:1)
        height:width
        anchors.right:parent.right
        anchors.bottom:parent.bottom
        anchors.margins:tile.hasImage?-tile.width*.075:0
        radius:tile.hasImage?width*.5:width*.22
        color:tile.hasImage?tile.tint:Qt.alpha(tile.tint,.09)
        border.width:tile.hasImage?1.5:0
        border.color:"#1b2130"
        GameSymbol {
            anchors.centerIn:parent
            iconName:tile.icon
            size:Math.round(parent.width*.52)
            foreground:tile.hasImage?"#17151b":tile.tint
        }
    }
}
