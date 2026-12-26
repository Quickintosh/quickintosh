pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects

Item {
    id: label
    property string text: ""
    property font font
    property color color: "white"
    property int renderType: Text.QtRendering
    property int elide: Text.ElideNone
    property int horizontalAlignment: Text.AlignLeft

    property bool animateWidth: true
    property bool stretch: true
    property bool useBlur: true
    property real blurMax: 44
    property real scaleIn: 1.06
    property real scaleOut: 0.94
    property int duration: 420
    property int alignDuration: 650

    property Item current: front
    property bool initialized: false
    property real arrival: 1
    property real departure: 1
    readonly property real morphBlur: 1 - arrival
    property real alignment: horizontalAlignment === Text.AlignRight ? 1 :
                             horizontalAlignment === Text.AlignHCenter ? 0.5 : 0
    property real measuredWidth: current.naturalWidth
    implicitWidth: measuredWidth
    implicitHeight: current.implicitHeight

    Behavior on alignment {
        enabled: label.initialized
        NumberAnimation { duration: label.alignDuration; easing.type: Easing.OutQuint }
    }
    Behavior on measuredWidth {
        enabled: label.initialized && label.animateWidth
        NumberAnimation { duration: label.duration; easing.type: Easing.OutQuint }
    }

    // Only two independent curves. A replacement snapshots the current
    // presentation so that a second change can interrupt the first.
    ParallelAnimation {
        id: transition
        NumberAnimation {
            target: label; property: "arrival"; from: 0; to: 1
            duration: label.duration; easing.type: Easing.OutQuint
        }
        NumberAnimation {
            target: label; property: "departure"; from: 0; to: 1
            duration: label.duration * 0.75; easing.type: Easing.OutCubic
        }
    }
    function ratio(start, end) {
        return stretch ? Math.min(2.5, Math.max(0.35, start / Math.max(1, end))) : 1
    }
    Component.onCompleted: {
        current.caption = text
        initialized = true
    }
    onTextChanged: {
        if (!initialized || current.caption === text) return
        transition.stop()
        const previous = current
        const next = current === front ? back : front
        previous.startOpacity = previous.opacity
        previous.startBlur = previous.blurAmount
        previous.startScale = previous.scale
        previous.startWidth = previous.factor
        next.caption = text
        const desired = Math.max(1, next.naturalWidth)
        next.entryWidth = ratio(Math.max(1, previous.width * previous.factor), desired)
        previous.exitWidth = ratio(desired, previous.width)
        current = next
        transition.start()
    }

    component Caption: Text {
        font: label.font
        color: label.color
        renderType: label.renderType
        elide: label.elide
    }

    component Plane: Item {
        id: plane
        property string caption: ""
        property real startOpacity: 1
        property real startBlur: 0
        property real startScale: 1
        property real startWidth: 1
        property real entryWidth: 1
        property real exitWidth: 1
        readonly property bool selected: plane === label.current
        readonly property real naturalWidth: sharp.implicitWidth
        readonly property real factor: selected ? entryWidth + label.arrival * (1 - entryWidth)
                                               : startWidth + label.arrival * (exitWidth - startWidth)
        readonly property real blurAmount: selected ? label.morphBlur : startBlur + label.departure * (1 - startBlur)
        readonly property real blend: label.useBlur ? Math.min(blurAmount / 0.35, 1) : 0
        opacity: selected ? label.arrival : startOpacity * (1 - label.departure)
        scale: selected ? label.scaleIn + label.arrival * (1 - label.scaleIn)
                        : startScale + label.arrival * (label.scaleOut - startScale)
        implicitHeight: sharp.implicitHeight
        width: label.elide === Text.ElideNone || label.width <= 0 ? naturalWidth : Math.min(label.width, naturalWidth)
        anchors.verticalCenter: parent.verticalCenter
        x: (label.width - width) * label.alignment
        transform: Scale {
            origin.x: plane.width * label.alignment
            origin.y: plane.height / 2
            xScale: plane.factor
        }

        Caption {
            id: sharp
            anchors.fill: parent
            text: plane.caption
            horizontalAlignment: Text.AlignLeft
            opacity: 1 - plane.blend
            visible: opacity > 0.001
        }
        Item {
            readonly property int margin: Math.ceil(label.blurMax)
            anchors.fill: parent
            anchors.margins: -margin
            visible: plane.blend > 0.001
            Item {
                id: texture
                anchors.fill: parent
                visible: false
                Caption {
                    anchors.centerIn: parent
                    width: plane.width
                    height: plane.height
                    text: plane.caption
                }
            }
            MultiEffect {
                anchors.fill: parent
                source: texture
                opacity: plane.blend
                autoPaddingEnabled: false
                blurEnabled: true
                blurMax: label.blurMax
                blur: plane.blurAmount
            }
        }
    }
    Plane { id: front }
    Plane { id: back }
}
