pragma ComponentBehavior: Bound
import QtQuick
import Quickshell.Widgets

Item {
    id: badge
    property string presence: ""
    property string picture: ""
    readonly property bool hasPhoto: photo.status === Image.Ready
    height: width

    // Buttons and list delegates can supply a non-square content area.
    // Use one centered square for the crop, placeholder, border and status.
    ClippingRectangle {
        id: circle
        anchors.centerIn: parent
        anchors.alignWhenCentered: false
        width: Math.min(badge.width, badge.height)
        height: width
        radius: width / 2
        color: "transparent"
        GameSymbol {
            visible: !badge.hasPhoto
            anchors.centerIn: parent
            anchors.alignWhenCentered: false
            size: Math.round(circle.width * .86)
            iconName: "person_outline"
            foreground: "#f5f5f5"
        }
        Image {
            id: photo
            anchors.fill: parent
            source: badge.visible ? badge.picture : ""
            readonly property int pixels: Math.min(384, Math.max(64, Math.ceil(circle.width * Screen.devicePixelRatio)))
            sourceSize.width: pixels
            fillMode: Image.PreserveAspectCrop
            horizontalAlignment: Image.AlignHCenter
            verticalAlignment: Image.AlignVCenter
            asynchronous: true
            smooth: true
            mipmap: true
            visible: badge.hasPhoto
        }
    }
    Rectangle {
        anchors.fill: circle
        radius: width / 2
        color: "transparent"
        border.width: Math.max(1, width * .009)
        border.color: badge.hasPhoto ? "#38ffffff" : "#68ffffff"
    }
    Rectangle {
        visible: !!badge.presence && badge.presence !== "off"
        width: Math.round(circle.width * .26)
        height: width
        x: circle.x + circle.width * .85355 - width / 2
        y: circle.y + circle.height * .85355 - height / 2
        radius: width / 2
        border.color: "#191919"
        border.width: Math.max(1.5, width * .098)
        color: badge.presence === "available" ? "#6be1a2" : badge.presence === "away" ? "#f9c45a" : "#f67878"
    }
}
