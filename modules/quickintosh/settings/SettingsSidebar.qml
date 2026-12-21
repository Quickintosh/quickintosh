pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import qs.services

ListView {
    id: list
    property real clarity: 0
    readonly property color primaryInk: Qt.tint(Theme.textPrimary, Qt.rgba(0,0,0,clarity))
    readonly property color secondaryInk: Qt.tint(Theme.textSecondary, Qt.rgba(0,0,0,.88*clarity))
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
        y: 0
        height: list.height
    }
    Text {
        anchors.centerIn: parent
        visible: list.count === 0 && !!list.query
        width: parent.width - 12
        wrapMode: Text.Wrap
        horizontalAlignment: Text.AlignHCenter
        text: I18n.tr("No settings found")
        color: list.secondaryInk
        font.pixelSize: 13
    }
    delegate: AbstractButton {
        id: entry
        required property var modelData
        required property int index
        readonly property bool profile: modelData.id === 'account' && !list.query
        readonly property bool child: !!modelData.term
        readonly property bool selected: list.query ? ListView.isCurrentItem : SettingsCatalog.parentPage(list.route) === modelData.id
        readonly property color ink: selected && !Theme.isLight ? "white" : selected ? (Theme.luma(Theme.accent)>.58 ? '#161616' : 'white') : list.primaryInk
        width: Math.max(0, list.width - 14)
        height: topPadding + Math.max(profile ? 50 : child ? 26 : 31, contentItem.implicitHeight + 6)
        padding: 0
        topPadding: index > 0 && list.model[index-1]?.group !== modelData.group ? 9 : 0
        leftPadding: child ? 34 : 6
        rightPadding: 5
        focusPolicy: Qt.NoFocus
        Accessible.name: caption.text
        hoverEnabled: true
        onClicked: list.chosen(modelData)
        background: Rectangle {
            y: entry.topPadding
            height: entry.height - y
            width: entry.width
            radius: 8
            color: entry.selected ? (Theme.isLight ? Theme.accent : Qt.tint("#323241", Qt.rgba(Theme.accent.r,Theme.accent.g,Theme.accent.b,.62))) : entry.down ? Theme.fillControl : entry.hovered ? Theme.fillHover : 'transparent'
            Behavior on color {
                enabled: !SettingsPreferences.accessibility.reduceMotion && !entry.selected
                ColorAnimation { duration: entry.down ? 80 : entry.hovered ? 120 : 150; easing.type: Easing.OutCubic }
            }
            border.width: list.activeFocus && entry.ListView.isCurrentItem ? 2 : 0
            border.color: entry.selected ? 'white' : Theme.accent
        }
        contentItem: RowLayout {
            spacing: 6
            Item {
                visible: !entry.child
                Layout.preferredWidth: entry.profile ? 36 : Math.round(AppearanceState.sidebarIconSize * .87)
                Layout.preferredHeight: width
                SettingsSidebarIcon {
                    objectName: 'settings-sidebar-icon-' + entry.modelData.id
                    visible: !entry.profile
                    anchors.fill: parent
                    source: Quickshell.shellDir+'/assets/icons/settings/'+entry.modelData.icon
                }
                Loader {
                    anchors.fill: parent
                    active: entry.profile
                    sourceComponent: AccountAvatar {}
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
                    font.weight: entry.profile || (list.query && !entry.child) ? Font.DemiBold : Font.Normal
                    color: entry.ink
                    style: !entry.selected && list.clarity > 0 ? Text.Outline : Text.Normal
                    styleColor: Qt.rgba(1,1,1,.14*list.clarity)
                    wrapMode: Text.NoWrap
                    elide: Text.ElideRight
                    fontSizeMode: Text.HorizontalFit
                    minimumPixelSize: 11
                    SettingsTip { visible: caption.truncated && entry.hovered; text: caption.text }
                }
                Text {
                    visible: entry.profile
                    text: I18n.tr('Local Account')
                    font.pixelSize: 11
                    color: entry.selected ? entry.ink : list.secondaryInk
                    style: caption.style
                    styleColor: caption.styleColor
                }
            }
        }
    }
}
