pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import qs.services

ListView {
    id: list
    required property string route
    required property string query
    signal chosen(var result)
    function activateCurrent() {
        if (currentIndex >= 0 && currentIndex < count) chosen(model[currentIndex])
    }
    clip: true
    spacing: 1
    cacheBuffer: 100
    reuseItems: true
    activeFocusOnTab: true
    model: query ? SettingsCatalog.search(query) : SettingsCatalog.sidebar
    onModelChanged: {
        currentIndex = query ? 0 : model.findIndex(p => p.id === SettingsCatalog.parentPage(route))
        if (query) positionViewAtBeginning()
    }
    Keys.onReturnPressed: activateCurrent()
    Keys.onEnterPressed: activateCurrent()
    Item {
        id: sidebarScrollHost
        parent: list
        anchors.fill: parent
        z: 20
    }
    ScrollBar.vertical: SettingsScrollBar {
        sidebar: true
        parent: sidebarScrollHost
        x: list.width - width
        y: 16
        height: Math.max(0, list.height - 32)
    }
    Text {
        anchors.centerIn: parent
        visible: list.count === 0 && !!list.query
        width: parent.width - 12
        wrapMode: Text.Wrap
        horizontalAlignment: Text.AlignHCenter
        text: I18n.tr("No settings found")
        color: Theme.textSecondary
        font.pixelSize: 13
    }
    delegate: AbstractButton {
        id: entry
        required property var modelData
        required property int index
        readonly property bool profile: modelData.id === 'account' && !list.query
        readonly property bool child: !!modelData.term
        readonly property bool selected: list.query ? ListView.isCurrentItem : SettingsCatalog.parentPage(list.route) === modelData.id
        readonly property color ink: selected ? (Theme.luma(Theme.accent)>.58 ? '#161616' : 'white') : Theme.textPrimary
        width: Math.max(0, list.width - 14)
        height: topPadding + Math.max(profile ? 50 : child ? 26 : 31, contentItem.implicitHeight + 6)
        padding: 0
        topPadding: index > 0 && list.model[index-1]?.group !== modelData.group ? 9 : 0
        leftPadding: child ? 34 : 6
        rightPadding: 5
        focusPolicy: Qt.NoFocus
        Accessible.name: caption.text
        onClicked: list.chosen(modelData)
        background: Rectangle {
            y: entry.topPadding
            height: entry.height - y
            width: entry.width
            radius: 8
            color: entry.selected ? Theme.accent : entry.down ? Theme.fillControl : entry.hovered ? Theme.fillHover : 'transparent'
            border.width: list.activeFocus && entry.ListView.isCurrentItem ? 2 : 0
            border.color: entry.selected ? 'white' : Theme.accent
        }
        contentItem: RowLayout {
            spacing: 7
            Item {
                visible: !entry.child
                Layout.preferredWidth: entry.profile ? 36 : AppearanceState.sidebarIconSize
                Layout.preferredHeight: width
                SettingsSidebarIcon {
                    objectName: 'settings-sidebar-icon-' + entry.modelData.id
                    visible: !entry.profile
                    anchors.fill: parent
                    source: Quickshell.shellDir+'/assets/icons/settings/'+entry.modelData.icon
                }
                ProfileAvatar {
                    visible: entry.profile && !avatar.visible
                    anchors.fill: parent
                    source: entry.profile ? Quickshell.shellDir+'/assets/icons/settings-png/account.png' : ''
                }
                ProfileAvatar {
                    id: avatar
                    anchors.fill: parent
                    visible: entry.profile && status === Image.Ready
                    source: entry.profile ? ProfileState.avatarUrl : ''
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 1
                Text {
                    id: caption
                    Layout.fillWidth: true
                    text: entry.profile ? ProfileState.displayName || I18n.tr('Your Account') : entry.child ? I18n.tr(entry.modelData.term) : entry.modelData.title
                    font.family: 'SF Pro Text'
                    font.pixelSize: entry.child ? 12 : AppearanceState.sidebarFontSize
                    font.weight: entry.profile || entry.selected || (list.query && !entry.child) ? Font.DemiBold : Font.Normal
                    color: entry.ink
                    wrapMode: Text.Wrap
                }
                Text {
                    visible: entry.profile
                    text: I18n.tr('Local Account')
                    font.pixelSize: 11
                    color: entry.selected ? entry.ink : Theme.textSecondary
                }
            }
        }
    }
}
