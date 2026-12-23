import QtQuick
import qs.services
import QtQuick.Controls
TahoeField {
    id: control
    objectName: 'gallery-search-field'
    readonly property bool glassEnabled: RenderingState.glassEnabled && !Theme.compositorBlur && !Theme.gameMode
    rightPadding: 30
    ToolButton {
        objectName: "clear-gallery-search"
        visible: control.length > 0
        width: 26; height: 26; padding: 6
        leftInset: 3; rightInset: 3
        topInset: 3; bottomInset: 3
        anchors.right: parent.right
        anchors.rightMargin: 2
        anchors.verticalCenter: parent.verticalCenter
        Accessible.name: I18n.tr("Clear")
        contentItem: GalleryPngIcon { iconName: "cancel"; size: 14; foreground: Theme.textSecondary }
        background: Rectangle { radius: width / 2; color: parent.hovered ? Theme.fillHover : "transparent" }
        onClicked: {
            control.clear()
            control.textEdited()
            control.forceActiveFocus()
        }
    }
    background: Rectangle {
        objectName: 'gallery-search-background'
        radius: 9; antialiasing: true
        color: control.glassEnabled ? 'transparent' : Theme.isLight ? '#80ffffff' : '#272729'
        border.width: control.activeFocus ? 2 : 1
        border.color: control.activeFocus ? Qt.rgba(Theme.accent.r,Theme.accent.g,Theme.accent.b,.75) : Theme.isLight ? '#30000000' : '#35ffffff'
    }
}
