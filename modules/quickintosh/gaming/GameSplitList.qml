pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import qs.services

// Controller list shared by the collection and the social directory.
// The owner keeps the selection by ID whenever an incoming update reorders it.
ListView {
    id:view
    required property real factor
    required property bool marked
    property bool preview:false
    property bool preferences:false
    property bool highlighted:marked
    property real line:74
    property string placeholder:""
    property int chosen:0
    readonly property var selection:model?.[chosen] || null
    signal picked(int i)
    signal options(int i)
    signal moved(int i)
    clip:true
    boundsBehavior:Flickable.StopAtBounds
    currentIndex:Math.min(chosen,count-1)
    highlightMoveDuration:GameMotion.duration(250)
    spacing:5*factor
    function step(delta) {
        if(count)moved((chosen+delta+count)%count)
    }
    function reveal() {
        if(currentIndex>=0 && currentIndex<count)positionViewAtIndex(currentIndex,ListView.Contain)
    }
    onHeightChanged:Qt.callLater(reveal)
    onCurrentIndexChanged:Qt.callLater(reveal)
    onCountChanged:Qt.callLater(reveal)
    Text {
        x:18*view.factor
        y:12*view.factor
        width:parent.width-2*x
        text:view.placeholder
        visible:!view.count
        color:"#d5d5e2"
        wrapMode:Text.Wrap
        font.pixelSize:Math.round(21*view.factor)
        textFormat:Text.PlainText
    }
    delegate:Rectangle {
        id:entry
        required property int index
        required property var modelData
        readonly property bool chosen:index===view.chosen
        readonly property bool focused:chosen && view.marked
        readonly property bool avatar:!!modelData.avatar
        readonly property bool picture:modelData.art!==undefined || avatar
        readonly property int inset:Math.round(17*view.factor)
        width:view.width
        height:Math.round(view.line*view.factor)
        radius:height*.22
        border.width:focused?Math.max(2,Math.round(2*view.factor)):hover.hovered?1:0
        border.color:"#fafbff"
        color:focused?(SettingsPreferences.accessibility.reduceTransparency?"#303b4e":"#15ffffff"):hover.hovered || chosen && view.highlighted?"#16ffffff":"transparent"
        Behavior on color {ColorAnimation {duration:GameMotion.duration(180)}}
        Rectangle {
            anchors.fill:parent;radius:entry.radius
            visible:entry.focused && !SettingsPreferences.accessibility.reduceTransparency
            gradient:Gradient {
                GradientStop {position:0;color:"#24ffffff"}
                GradientStop {position:.56;color:"#08ffffff"}
                GradientStop {position:1;color:"#12ffffff"}
            }
        }
        HoverHandler {id:hover;cursorShape:Qt.PointingHandCursor}
        Accessible.role:Accessible.ListItem
        Accessible.selected:focused
        opacity:modelData.disabled?.58:1
        Accessible.name:[modelData.label,modelData.detail,modelData.value].filter(Boolean).join(" · ")
        Accessible.onPressAction:view.picked(entry.index)
        TapHandler {onTapped:view.picked(entry.index);onLongPressed:view.options(entry.index)}
        TapHandler {acceptedButtons:Qt.RightButton;onTapped:view.options(entry.index)}
        Loader {
            id:leading
            x:entry.inset
            anchors.verticalCenter:parent.verticalCenter
            height:entry.picture?Math.min(parent.height*.77,72*view.factor):Math.round(23*view.factor)
            width:height
            sourceComponent:entry.avatar?person:entry.picture?art:icon
            Component {
                id:person
                GameAvatar {picture:entry.modelData.picture || "";presence:entry.modelData.presence || ""}
            }
            Component {
                id:art
                GameCover {picture:entry.modelData.art || "";symbol:entry.modelData.icon || "music";radius:Math.round(width*.21)}
            }
            Component {
                id:icon
                GameSymbol {iconName:entry.modelData.icon || "";size:Math.round(23*view.factor)}
            }
        }
        Column {
            anchors.left:leading.right
            anchors.leftMargin:entry.inset
            anchors.right:trailing.left
            anchors.rightMargin:entry.inset
            anchors.verticalCenter:parent.verticalCenter
            spacing:3*view.factor
            Text {
                text:entry.modelData.label
                width:parent.width
                color:entry.modelData.id==="removeProfile" || entry.modelData.id==="confirmRemoval"?"#ffad99":"white"
                font.pixelSize:Math.round((view.preview?20:21)*view.factor)
                font.weight:entry.focused?Font.DemiBold:Font.Medium
                textFormat:Text.PlainText
                elide:Text.ElideRight
            }
            Text {
                visible:!!text
                width:parent.width
                text:entry.modelData.detail || ""
                color:"#d6d7e2"
                font.pixelSize:Math.round(17*view.factor)
                textFormat:Text.PlainText
                elide:Text.ElideRight
            }
        }
        Row {
            id:trailing
            anchors.right:parent.right
            anchors.rightMargin:entry.inset
            anchors.verticalCenter:parent.verticalCenter
            spacing:18*view.factor
            Rectangle {
                visible:!!entry.modelData.value || entry.modelData.value===0
                width:Math.min(entry.width*.37,Math.max(height,value.implicitWidth+(entry.avatar?14*view.factor:0)))
                height:value.implicitHeight+6*view.factor
                radius:height/2
                color:entry.avatar?"#f8faff":"transparent"
                anchors.verticalCenter:parent.verticalCenter
                Text {
                    id:value
                    anchors.centerIn:parent
                    text:String(entry.modelData.value ?? "")
                    width:Math.min(implicitWidth,parent.width)
                    elide:Text.ElideRight
                    color:entry.avatar?"#12121a":"#dddde8"
                    font.weight:entry.avatar?Font.DemiBold:Font.Normal
                    font.pixelSize:Math.round(17*view.factor)
                    textFormat:Text.PlainText
                }
            }
            Rectangle {
                visible:view.preferences && entry.modelData.toggle!==undefined
                width:Math.round(48*view.factor)
                height:Math.round(27*view.factor)
                radius:height/2
                color:entry.modelData.toggle?"#36b78d":"#53606d"
                anchors.verticalCenter:parent.verticalCenter
                Rectangle {
                    width:parent.height-5*view.factor
                    height:width
                    radius:width/2
                    y:(parent.height-height)/2
                    x:entry.modelData.toggle?parent.width-y-width:y
                    color:"white"
                    Behavior on x {NumberAnimation{duration:GameMotion.duration(190);easing.type:Easing.OutCubic}}
                }
            }
            GameSymbol {
                visible:!entry.avatar && (!view.preferences || (entry.modelData.toggle===undefined && !entry.modelData.terminal))
                anchors.verticalCenter:parent.verticalCenter
                iconName:view.preview?"more-horizontal":"chevron-down"
                rotation:view.preview?0:-90
                size:Math.round(18*view.factor)
                foreground:"#c7cada"
            }
        }
    }
}
