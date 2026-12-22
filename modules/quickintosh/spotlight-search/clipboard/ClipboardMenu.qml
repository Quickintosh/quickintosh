import QtQuick
import qs.components.glass
import QtQuick.Controls.Basic
import QtQuick.Effects
import QtQuick.Controls.impl as Impl
import qs.services

Menu {
    id: menu
    required property color accent
    required property color accentInk
    required property bool globalMenu
    signal chosen(string action)
    padding: 4
    width: Math.max(94, paste.implicitWidth + 8, copy.implicitWidth + 8, remove.implicitWidth + 8)
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    function showAt(item, px, py) {
        parent = item.Overlay.overlay || item.Window.window.contentItem
        const p = item.mapToItem(parent, px, py)
        x = Math.max(6, Math.min(p.x, parent.width - width - 6))
        y = Math.max(6, Math.min(p.y, parent.height - (globalMenu ? 26 : 66) - 6))
        open()
    }
    background: BoxGlass {
        transparent: Theme.isGlass && !Theme.plainSurfaces
        highlightEnabled: false
        radius: 10
        Rectangle {
            anchors.fill: parent
            radius: parent.radius
            color: parent.transparent ? Qt.alpha(Theme.window, .18) : Theme.panel
            border.color: Theme.panelRim
        }
        layer.enabled: GraphicsInfo.api !== GraphicsInfo.Software
        layer.effect: MultiEffect { shadowEnabled: true; shadowColor: Theme.shadow; shadowVerticalOffset: 3; shadowBlur: 0.5 }
    }
    component Command: MenuItem {
        id: command
        required property string symbol
        implicitHeight: enabled ? 18 : 0
        implicitWidth: caption.implicitWidth + 32
        padding: 0
        contentItem: Item {
            Impl.IconImage {
                x: 7
                anchors.verticalCenter: parent.verticalCenter
                width: 13; height: 13
                source: "icons/" + command.symbol + ".png"
                mipmap: true
                color: caption.color
            }
            Text {
                id: caption
                x: 23
                anchors.verticalCenter: parent.verticalCenter
                text: command.text
                font.family: "SF Pro Text"
                font.pixelSize: 11
                color: command.highlighted ? menu.accentInk : Theme.textPrimary
            }
        }
        background: BoxGlass {
        transparent: Theme.isGlass && !Theme.plainSurfaces
        highlightEnabled: false radius: 6; color: command.highlighted ? menu.accent : "transparent" }
    }
    Command {
        id: paste
        visible: !menu.globalMenu
        enabled: !menu.globalMenu
        text: I18n.tr("Paste")
        symbol: "paste"
        onTriggered: menu.chosen("paste")
    }
    Command {
        id: copy
        visible: !menu.globalMenu
        enabled: !menu.globalMenu
        text: I18n.tr("Copy")
        symbol: "files"
        onTriggered: menu.chosen("copy")
    }
    MenuSeparator {
        visible: !menu.globalMenu
        implicitHeight: menu.globalMenu ? 0 : 4
        padding: 1
        contentItem: Rectangle { implicitHeight: 1; color: Theme.separator }
    }
    Command {
        id: remove
        symbol: "trash"
        text: menu.globalMenu ? I18n.tr("Clear History", "clipboard") : I18n.tr("Delete Item")
        onTriggered: menu.chosen(menu.globalMenu ? "clear" : "remove")
    }
}
