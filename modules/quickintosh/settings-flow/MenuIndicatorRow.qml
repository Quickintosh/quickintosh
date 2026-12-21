pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Controls.impl as Impl
import QtQuick.Layouts
import Quickshell
import qs.services
import qs.components

RowLayout {
    id: row
    required property string text
    required property string routeIcon
    required property bool checked
    property string description: ""
    property string rule: ""
    signal toggled(bool value)
    Layout.fillWidth: true
    spacing: 6
    opacity: enabled ? 1 : .5

    CheckBox {
        id: box
        Layout.fillWidth: true
        implicitHeight: Math.max(40, contentItem.implicitHeight + 10)
        padding: 0
        spacing: 8
        checked: row.checked
        onToggled: row.toggled(checked)
        Accessible.name: row.text
        Accessible.description: row.description
        background: Rectangle {
            radius: 6
            color: "transparent"
            border.width: box.visualFocus ? 2 : 0
            border.color: Theme.accent
        }
        indicator: Rectangle {
            width: 16
            height: 16
            radius: 4
            anchors.verticalCenter: parent.verticalCenter
            color: box.checked ? Theme.accent : box.hovered ? Theme.fillControl : (Theme.isLight ? "#21000000" : "#33ffffff")
            border.width: SettingsPreferences.accessibility.increaseContrast ? 1 : 0
            border.color: Theme.textSecondary
            Impl.IconImage {
                anchors.centerIn: parent
                width: 13
                height: 13
                source: "../assets/control-gallery/check.png"
                color: Theme.luma(Theme.accent) > .6 ? "#161616" : "white"
                visible: box.checked
            }
        }
        contentItem: Item {
            implicitHeight: labels.implicitHeight
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: box.indicator.width + box.spacing
                spacing: 7
                SettingsSidebarIcon {
                    Layout.preferredWidth: 20
                    Layout.preferredHeight: 20
                    source: Quickshell.shellDir + "/assets/icons/settings/" + row.routeIcon
                }
                ColumnLayout {
                    id: labels
                    Layout.fillWidth: true
                    spacing: 3
                    Text {
                        Layout.fillWidth: true
                        text: row.text
                        font.family: "SF Pro Text"
                        font.pixelSize: 13
                        color: Theme.textPrimary
                        wrapMode: Text.WordWrap
                    }
                    Text {
                        Layout.fillWidth: true
                        visible: !!text
                        text: row.description
                        font.family: "SF Pro Text"
                        font.pixelSize: 12
                        color: Theme.textSecondary
                        wrapMode: Text.WordWrap
                    }
                }
            }
        }
    }
    TahoeCombo {
        visible: !!row.rule
        enabled: row.checked
        opacity: enabled ? 1 : .45
        Layout.maximumWidth: 212
        Accessible.name: row.text
        model: [I18n.tr("Show Always"), I18n.tr("Show When Active")]
        currentIndex: row.rule && ShellConfig.options.topbar[row.rule] ? 1 : 0
        onActivated: index => ShellConfig.options.topbar[row.rule] = index === 1
    }
}
