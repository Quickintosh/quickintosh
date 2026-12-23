pragma ComponentBehavior: Bound
import QtQuick
import "../tahoedock/DockPolicy.js" as Policy
import QtQuick.Layouts
import Quickshell
import qs.services
import qs.tahoedock

Rectangle {
    id: preview
    objectName: "settings-dock-preview"
    Layout.fillWidth: true
    readonly property var config: ShellConfig.options.dockAppearance
    readonly property bool vertical: config.position !== "bottom"
    readonly property bool onLeft: config.position === "left"
    readonly property var sizes: Policy.metrics(config, config.iconSize*config.iconScale, Math.max(180,width*1.5),icons.length,0)
    readonly property real ratio: Math.min(.72,(width-32)/(6*sizes.size+3*sizes.gap+2*sizes.padding))
    readonly property real inset: sizes.padding*ratio
    readonly property real offset: sizes.edge*ratio
    readonly property real gap: sizes.gap*ratio
    property real edge: sizes.size*ratio
    Behavior on edge {
        enabled: preview.motion
        SmoothedAnimation { duration: 125; velocity: -1; reversingMode: SmoothedAnimation.Immediate }
    }
    readonly property real zoom: config.magnificationEnabled ? config.magnification : 1
    readonly property bool motion: !SettingsPreferences.accessibility.reduceMotion
    // Stable delegates keep the hover animation alive while icon materials change.
    readonly property var icons: ["launchpad", "system-file-manager", "kitty", "preferences-system"]
    function iconSource(name) {
        if (name === "launchpad")
            return LayeredIcons.resolve("file://" + Quickshell.shellDir + "/assets/pngs/launchpad.png", name)
        if (name === "preferences-system")
            return LayeredIcons.resolve("", name, true)
        return DockIcons.byName(name)
    }
    implicitHeight: vertical ? Math.ceil(edge*6+3*gap+2*inset+42) : Math.ceil(edge*2+2*inset+offset+30)
    radius: 14
    clip: true
    color: Theme.isLight ? '#d5e2ef' : '#141b26'
    Accessible.name: I18n.tr('Dock')
    // Keep hit testing independent of the tray that expands under the pointer.
    Item {
        id: track
        readonly property real span: (preview.edge + preview.gap) * preview.icons.length - preview.gap
        width: preview.vertical ? preview.edge : span
        height: preview.vertical ? span : preview.edge
        x: !preview.vertical ? (preview.width-width)/2 : preview.onLeft ? preview.offset+preview.inset : preview.width-width-preview.offset-preview.inset
        y: preview.vertical ? (preview.height-height)/2 : preview.height-height-preview.offset-preview.inset
        HoverHandler { id: hover; enabled: preview.config.enable; margin: 5 }
        readonly property real pointer: preview.vertical ? hover.point.position.y : hover.point.position.x
        readonly property real focusIndex: Math.max(0, Math.min(preview.icons.length-1,
            (pointer-preview.edge/2)/(preview.edge+preview.gap)))
    }
    Rectangle {
        id: tray
        visible: preview.config.enable
        x: !preview.vertical ? (preview.width-width)/2 : preview.onLeft ? preview.offset : preview.width-width-preview.offset
        y: preview.vertical ? (preview.height-height)/2 : preview.height-height-preview.offset
        width: grid.width+2*preview.inset
        height: grid.height+2*preview.inset
        radius: Math.min(20,preview.edge*.43)
        color: Theme.isLight ? '#b0ffffff' : '#c32b323b'
        border.color: Theme.isLight ? '#25000000' : '#55ffffff'
        Grid {
            id: grid
            x: preview.inset; y: preview.inset
            columns: preview.vertical ? 1 : preview.icons.length
            spacing: preview.gap
            Repeater {
                model: preview.icons
                delegate: Item {
                    id: slot
                    required property string modelData
                    required property int index
                    // A raised cosine has zero slope at the peak and at the falloff.
                    readonly property real distance: Math.min(1, Math.abs(index-track.focusIndex)/1.65)
                    property real factor: hover.hovered
                        ? 1+(preview.zoom-1)*.5*(1+Math.cos(Math.PI*distance)) : 1
                    Behavior on factor {
                        enabled: preview.motion
                        SmoothedAnimation { duration: 145; velocity: -1; reversingMode: SmoothedAnimation.Immediate }
                    }
                    width: preview.vertical ? preview.edge : picture.width
                    height: preview.vertical ? picture.height : preview.edge
                    DockOptics { id: optics; image: picture; width: preview.sizes.size; height: width }
                    Image {
                        id: picture
                        scale: optics.factor
                        transform: Translate { x: optics.dx*preview.ratio*slot.factor; y: optics.dy*preview.ratio*slot.factor }
                        objectName: 'dock-preview-icon-'+slot.index
                        source: preview.iconSource(slot.modelData)
                        fillMode: Image.PreserveAspectFit
                        sourceSize: Qt.size(192,192)
                        smooth: true
                        mipmap: true
                        width: preview.edge*slot.factor
                        height: width
                        x: preview.vertical && !preview.onLeft ? preview.edge-width : 0
                        y: preview.vertical ? 0 : preview.edge-height
                    }
                    Rectangle {
                        visible: preview.config.showIndicators && (slot.index===1 || slot.index===3)
                        width: 4; height: 4; radius: 2; color: Theme.textPrimary
                        x: preview.vertical ? (preview.onLeft ? -5 : slot.width+1) : (slot.width-width)/2
                        y: preview.vertical ? (slot.height-height)/2 : slot.height+1
                    }
                }
            }
        }
    }
    Text {
        visible: !tray.visible
        anchors.centerIn: parent
        text: I18n.tr('Dock is hidden')
        color: Theme.textSecondary
        font.pixelSize: 13
    }
}
