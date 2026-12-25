import QtQuick
import QtQuick.Controls.impl as Impl
import qs.services

ListView {
    id: strip
    required property var nav
    orientation: ListView.Horizontal
    spacing: 5
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    model: visible ? nav.filters : []
    currentIndex: model.findIndex(item => item.key === nav.filter)
    highlightMoveDuration: 0
    onCurrentIndexChanged: if (currentIndex >= 0) positionViewAtIndex(currentIndex,ListView.Contain)
    WheelHandler {
        onWheel: e => {
            const delta = e.pixelDelta.x || e.pixelDelta.y || (e.angleDelta.x || e.angleDelta.y)*.45
            strip.contentX = Math.max(0,Math.min(strip.contentWidth-strip.width,strip.contentX-delta))
            e.accepted = true
        }
    }
    delegate: Rectangle {
        id: tag
        required property var modelData
        readonly property bool chosen: strip.nav.filter === modelData.key
        width: caption.implicitWidth + (modelData.icon ? 40 : 22)
        height: 27; radius: 14
        color: Qt.alpha(chosen ? AppearanceState.wallpaperAccent : Theme.textPrimary,chosen ? .36 : hover.hovered ? .13 : .065)
        Accessible.role: Accessible.Button
        Accessible.name: caption.text
        Accessible.onPressAction: strip.nav.filter = modelData.key
        HoverHandler { id: hover }
        TapHandler { onTapped: strip.nav.filter = tag.modelData.key }
        Loader {
            active: !!tag.modelData.icon
            x: 10; anchors.verticalCenter: parent.verticalCenter
            sourceComponent: Impl.IconImage {
                width: 15; height: 15
                color: Theme.textPrimary; mipmap: true
                source: Qt.resolvedUrl("icons/"+tag.modelData.icon+".png")
            }
        }
        Text {
            id: caption
            x: tag.modelData.icon ? 29 : 11; anchors.verticalCenter: parent.verticalCenter
            text: tag.modelData.label
            color: Theme.textPrimary
            font.family: "SF Pro Text"; font.pixelSize: 12; font.weight: tag.chosen ? Font.DemiBold : Font.Medium
        }
    }
}
