import QtQuick
import qs.components.glass
import QtQuick.Controls.Basic
import QtQuick.Controls.impl as Impl
import qs.services
import "Library.js" as Library

Popup {
    id: popup
    property var commands: []
    signal chosen(string key)
    focus: true
    padding: 5
    width: Math.min(254, parent?.width || 254)
    height: Math.min(view.contentHeight + 10, (parent?.height || 480) - 48)
    closePolicy: Popup.CloseOnPressOutside | Popup.CloseOnEscape
    function show(item, px, py, options) {
        commands = options
        parent = item.Overlay.overlay
        const p = item.mapToItem(parent, px, py)
        x = Math.min(parent.width - width - 8, Math.max(8,p.x))
        y = Math.min(parent.height - height - 8, Math.max(36,p.y))
        view.currentIndex = -1
        open()
        view.forceActiveFocus()
    }
    function pick(i) {
        if (i < 0 || i >= commands.length) return
        const key = commands[i].key
        close()
        chosen(key)
    }
    background: BoxGlass {
        transparent: !Theme.plainSurfaces
        highlightEnabled: false
        radius: 15
        Rectangle {
            anchors.fill: parent
            radius: parent.radius
            color: parent.transparent ? "transparent" : Theme.panel
            border.color: parent.transparent ? "transparent" : Theme.panelRim
        }
    }
    contentItem: ListView {
        id: view
        clip: true; model: popup.commands
        keyNavigationWraps: true
        Keys.onReturnPressed: popup.pick(currentIndex)
        Keys.onEnterPressed: popup.pick(currentIndex)
        Keys.onSpacePressed: popup.pick(currentIndex)
        Keys.onEscapePressed: popup.close()
        delegate: Item {
            id: option
            required property int index
            required property var modelData
            width: view.width; height: modelData.divider ? 35 : 29
            Accessible.role: Accessible.MenuItem
            Accessible.name: modelData.label
            Accessible.onPressAction: popup.pick(index)
            Rectangle {
                visible: !!option.modelData.divider
                anchors.horizontalCenter: parent.horizontalCenter; y: 2
                height: 1; width: parent.width - 16; color: Theme.separator
            }
            Rectangle {
                anchors.bottom: parent.bottom; width: parent.width; height: 29; radius: 9
                color: option.ListView.isCurrentItem ? Qt.alpha(AppearanceState.wallpaperAccent,.38) : "transparent"
                Impl.IconImage {
                    x: 10; anchors.verticalCenter: parent.verticalCenter
                    width: 17; height: 17; mipmap: true
                    readonly property bool appsGlyph: option.modelData.icon === "apps"
                    source: appsGlyph && LayeredIcons.customApps ? LayeredIcons.appsSymbol : "icons/" + option.modelData.icon + ".png"
                    color: Library.symbolTint(Theme.textPrimary, appsGlyph, LayeredIcons.customApps)
                }
                Text {
                    x: 35; width: parent.width - 56
                    anchors.verticalCenter: parent.verticalCenter
                    font.family: "SF Pro Text"; font.pixelSize: 13
                    font.weight: option.modelData.checked ? Font.DemiBold : Font.Normal
                    text: option.modelData.label; elide: Text.ElideRight
                    color: Theme.textPrimary
                }
                Impl.IconImage {
                    visible: !!option.modelData.checked
                    anchors.right: parent.right; anchors.rightMargin: 7; anchors.verticalCenter: parent.verticalCenter
                    width: 14; height: 14; mipmap: true; source: "icons/star.png"; color: Theme.textPrimary
                }
                MouseArea {
                    anchors.fill: parent; hoverEnabled: true
                    onPositionChanged: view.currentIndex = option.index
                    onClicked: popup.pick(option.index)
                }
            }
        }
    }
}
