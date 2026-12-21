pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// A configured ceiling and its frame interval, never a synthetic FPS history.
Item {
    id:budget
    required property int limit
    required property var limits
    required property real unit
    readonly property int floorRate:limits[1] || 0
    readonly property int ceilingRate:limits[limits.length-1] || 0
    readonly property real scale:Math.min(unit,width/340,height/127)
    readonly property real position:Math.max(0,Math.min(1,(limit-floorRate)/Math.max(1,ceilingRate-floorRate)))
    readonly property bool contrast:SettingsPreferences.accessibility.increaseContrast
    component Label:Text {
        color:budget.contrast?"white":"#dbe4f6"
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(16*budget.scale)
        font.weight:Font.Medium
        textFormat:Text.PlainText
        maximumLineCount:1
        elide:Text.ElideRight
    }
    Label {
        width:parent.width
        text:I18n.tr("Configured limit")
    }
    Label {
        id:rate
        anchors.verticalCenter:parent.verticalCenter
        anchors.verticalCenterOffset:-12*budget.scale
        font.family:"SF Pro Display"
        font.pixelSize:Math.round(42*budget.scale)
        font.weight:Font.DemiBold
        color:"white"
        text:budget.limit+" FPS"
    }
    Label {
        anchors.right:parent.right
        anchors.left:rate.right
        anchors.leftMargin:6*budget.scale
        anchors.baseline:rate.baseline
        horizontalAlignment:Text.AlignRight
        text:budget.limit?I18n.tr("%1 ms per frame").arg(I18n.number(1000/budget.limit,1)):""
    }
    Rectangle {
        id:track
        anchors.horizontalCenter:parent.horizontalCenter
        y:budget.height*.72
        width:budget.width-14*budget.scale
        height:Math.max(2,3*budget.scale)
        radius:height/2
        color:budget.contrast?"#8496b5":"#59cedbf0"
        Rectangle {
            color:"white"
            height:parent.height
            width:handle.x+handle.width/2
            radius:track.radius
        }
        Repeater {
            model:budget.limits
            Rectangle {
                required property int modelData
                visible:modelData>0
                width:4*budget.scale
                height:width
                radius:width/2
                anchors.verticalCenter:parent.verticalCenter
                x:track.width*(modelData-budget.floorRate)/Math.max(1,budget.ceilingRate-budget.floorRate)-width/2
                color:"white"
            }
        }
        Rectangle {
            id:handle
            width:14*budget.scale
            height:width
            radius:width/2
            anchors.verticalCenter:parent.verticalCenter
            x:budget.position*track.width-width/2
            color:"white"
            Behavior on x {NumberAnimation {duration:GameMotion.duration(190);easing.type:Easing.OutCubic}}
        }
    }
    Label {anchors.bottom:parent.bottom;text:budget.floorRate+" FPS"}
    Label {anchors.bottom:parent.bottom;anchors.right:parent.right;text:budget.ceilingRate+" FPS"}
}
