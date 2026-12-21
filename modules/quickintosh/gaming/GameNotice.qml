pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.services
import qs.components
import qs.ui.topbar.statusarea.notifcenter

// No keyboard, no pointer region, no message body, no artwork or audio.
PanelWindow {
    id: banner
    required property var coordinator
    property string sender: ""
    property int count: 0
    readonly property bool eligible: coordinator.immersive && !coordinator.locked && !Controllers.locked &&
        !SettingsPreferences.locked && SettingsPreferences.accessibility.gamingAlerts && SettingsPreferences.accessibility.gamingNoticeDesktop &&
        !NotifService.dndEnabled && !Controllers.page && !coordinator.choosing && !coordinator.opening &&
        coordinator.gameVisible && !coordinator.statusTitle && !coordinator.capture.hideBanners
    readonly property real factor: SettingsPreferences.accessibility.textScale
    screen: Quickshell.screens.find(s=>s.name===(coordinator?.monitor || Hyprland.focusedMonitor?.name)) || Quickshell.screens[0]
    visible: eligible && (lifetime.running || pill.opacity>0)
    color: "transparent"
    readonly property int corner:SettingsPreferences.accessibility.gamingNoticePosition
    anchors { right:corner%2===0; left:corner%2===1; top:corner<2; bottom:corner>=2 }
    readonly property int inset:26+GamePresentation.safeInset(screen)
    margins { top:inset; bottom:inset; left:inset; right:inset }
    implicitWidth: Math.min((screen?.width || 800)-2*inset,Math.round(342*factor))
    implicitHeight: Math.round(72*factor)
    mask: Region {}
    exclusiveZone: -1
    WlrLayershell.namespace: "quickintosh:gaming"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    onEligibleChanged: if (!eligible) {lifetime.stop();sender="";count=0}
    Timer {id:lifetime;interval:SettingsPreferences.accessibility.gamingNoticeDuration}
    Connections {
        target: NotifService
        enabled: banner.eligible
        function onGamingAlert(sender) {
            if (!banner.eligible) return
            banner.count=lifetime.running && banner.sender===sender ? banner.count+1 : 1
            banner.sender=sender
            lifetime.restart()
        }
    }
    Rectangle {
        id: pill
        width: parent.width
        height: parent.height
        radius: 23*banner.factor
        opacity: lifetime.running ? 1 : 0
        color: "#15161a"
        border.color: "#40ffffff"
        x: (1-opacity)*18
        Behavior on opacity {NumberAnimation {duration:GameMotion.duration(155);easing.type:Easing.OutCubic}}
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 19*banner.factor
            anchors.rightMargin: anchors.leftMargin
            spacing: 13*banner.factor
            GalleryPngIcon {iconName:"bell";size:Math.round(22*banner.factor);foreground:"white"}
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Text {
                    Layout.fillWidth: true
                    text: SettingsPreferences.canPreview() && banner.sender ? banner.sender : "QuickGaming"
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                    color: "white"
                    font.family: "SF Pro Text"
                    font.pixelSize: 16*banner.factor
                    font.weight: Font.DemiBold
                }
                Text {
                    Layout.fillWidth: true
                    text: banner.count>1 ? I18n.tr("%1 new notifications").arg(banner.count) : I18n.tr("New notification")
                    elide: Text.ElideRight
                    color: "#c5c7ce"
                    font.family: "SF Pro Text"
                    font.pixelSize: 14*banner.factor
                }
            }
        }
    }
}
