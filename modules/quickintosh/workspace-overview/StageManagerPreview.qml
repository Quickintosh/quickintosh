import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Widgets
import qs.services
import qs.components.glass

ClippingRectangle {
    id: desk
    objectName: "stage-preview"
    required property string output
    readonly property var prefs: SettingsPreferences.stageManager
    readonly property string picture: {
        const path = WallpaperSettings.pictureFor(output)
        const frame = WallpaperSettings.frames[output]
        if (frame && (WallpaperSettings.videoFor(output) || WallpaperSettings.isVideo(path))) return frame
        return path && !WallpaperSettings.isVideo(path) ? path : GlassWallpaper.stillPath
    }
    readonly property real unit: Math.min(width / 232, height / 130)
    readonly property string assets: "file://" + Quickshell.shellDir + "/assets/"
    readonly property var apps: ["icons/finder.png", "pngs/launchpad.png", "icons/settings-png/weather.png",
        "icons/settings-png/musicWidget.png", "icons/app-store.png", "icons/settings-png/general.png"]
    radius: 9
    color: Theme.panel
    component Fade: NumberAnimation { duration: ShellMotion.duration(200); easing.type: Easing.OutCubic }
    component Art: Image {
        fillMode: Image.PreserveAspectFit
        sourceSize: Qt.size(48, 48)
        width: 12 * desk.unit
        height: width
        mipmap: true
    }
    Image {
        objectName: "stage-wallpaper"
        anchors.fill: parent
        source: desk.picture && !WallpaperSettings.isVideo(desk.picture)
            ? (desk.picture.startsWith("/") ? "file://" : "") + desk.picture : ""
        sourceSize: Qt.size(512, 320)
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        cache: false
    }
    Column {
        x: (desk.prefs.recents ? 7 : -34) * desk.unit
        anchors.verticalCenter: parent.verticalCenter
        spacing: 8 * desk.unit
        opacity: desk.prefs.recents ? 1 : 0
        Behavior on opacity { Fade {} }
        Behavior on x { Fade {} }
        Repeater {
            model: 3
            Rectangle {
                required property int index
                width: 29 * desk.unit
                height: 21 * desk.unit
                radius: 3 * desk.unit
                color: Qt.tint(Theme.isLight ? "#f9f9fc" : "#28282c", Qt.alpha(AppearanceState.wallpaperAccent, .12 + index * .14))
                border.color: "#58ffffff"
                Image {
                    anchors.fill: parent
                    anchors.margins: 2 * desk.unit
                    source: desk.assets + "icons/settings-png/" + ["weather", "musicWidget", "wallpaper"][parent.index] + ".png"
                    sourceSize: Qt.size(64, 64)
                    fillMode: Image.PreserveAspectCrop
                    opacity: .75
                }
                Art {
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom
                    anchors.margins: -2 * desk.unit
                    source: desk.assets + desk.apps[index + 2]
                }
            }
        }
    }
    Column {
        anchors { right: parent.right; top: parent.top; margins: 9 * desk.unit }
        spacing: 7 * desk.unit
        opacity: desk.prefs.desktopItems ? 1 : 0
        Behavior on opacity { Fade {} }
        Art { source: desk.assets + "icons/settings-png/storage.png" }
        Art { source: desk.assets + "icons/settings-png/wallpaper.png" }
    }
    Repeater {
        model: 2
        Rectangle {
            required property int index
            width: 129 * desk.unit
            height: 80 * desk.unit
            radius: 6 * desk.unit
            x: (desk.width - width) / 2 + ((desk.prefs.recents ? 11 : 0) + (desk.prefs.together ? (index ? 8 : -8) : 0)) * desk.unit
            y: (desk.height - height) / 2 + (desk.prefs.together ? (index ? -3 : -14) : -9) * desk.unit
            opacity: index || desk.prefs.together ? 1 : 0
            Behavior on opacity { Fade {} }
            Behavior on x { Fade {} }
            Behavior on y { Fade {} }
            color: Theme.isLight ? "#f7f7fa" : "#29292e"
            border.color: Theme.panelRim
            layer.enabled: RenderingState.shadows
            layer.effect: MultiEffect {
                shadowEnabled: true
                shadowColor: "#65000000"
                shadowBlur: .35
                shadowVerticalOffset: 3
            }
            Art {
                anchors { left: parent.left; top: parent.top; margins: 3 * desk.unit }
                width: 9 * desk.unit
                source: desk.assets + "icons/settings-png/wallpaper.png"
            }
            ClippingRectangle {
                anchors { fill: parent; margins: 3 * desk.unit; topMargin: 15 * desk.unit }
                radius: 4 * desk.unit
                Image {
                    anchors.fill: parent
                    source: desk.assets + "wallpapers/" + (index ? "daniel-leone.jpg" : "jonatan.jpg")
                    sourceSize: Qt.size(280, 180)
                    fillMode: Image.PreserveAspectCrop
                }
            }
        }
    }
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 3 * desk.unit
        width: dock.width + 9 * desk.unit
        height: 18 * desk.unit
        radius: 6 * desk.unit
        color: Theme.isLight ? "#aaffffff" : "#99313136"
        border.color: "#55ffffff"
        Row {
            id: dock
            anchors.centerIn: parent
            spacing: 3 * desk.unit
            Repeater {
                model: desk.apps
                Art { required property string modelData; source: desk.assets + modelData }
            }
        }
    }
}
