pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Effects
import QtQuick.Shapes
import qs.services

Item {
    id: label
    required property var region
    readonly property alias button:tag
    readonly property var pad:region.pad
    readonly property int code:region.code
    readonly property bool toRight:region.annotation[0]===1
    readonly property bool face:code>=0 && code<4
    readonly property bool groupHeld:region.dpad && [11,12,13,14].some(n=>pad.held[n])
    readonly property bool marked:region.selected || region.lit || groupHeld ||
        region.dpad && (pad.selected>=11 && pad.selected<=14 || pad.hot>=11 && pad.hot<=14)
    readonly property string title:pad.description(code)
    readonly property string glyph:pad.legend(code)
    readonly property real sign:toRight ? 1:-1
    readonly property real placement: {
        if(!pad.consoleStyle)return region.annotation[1]
        // Dense and single-hand layouts can have up to nine labels on one side.
        const column=[]
        for(let n=0;n<pad.markers.count;n++) {
            const r=pad.markers.itemAt(n)
            if(r?.showLabel && r.annotation[0]===region.annotation[0])column.push(r)
        }
        column.sort((a,b)=>a.annotation[1]-b.annotation[1])
        const gap=Math.min(.112,1/Math.max(1,column.length))
        let pos=-gap/2
        for(let k=0;k<column.length;k++) {
            pos=Math.max(pos+gap,Math.min(1-(column.length-k-.5)*gap,column[k].annotation[1]))
            if(column[k]===region)return pos
        }
        return region.annotation[1]
    }
    readonly property real lineY:Math.max(tag.height/2+1,Math.min(height-tag.height/2-1,height*placement))
    readonly property real rim:Math.min((width-pad.photoWidth)/2-6,Math.max((region.single ? 435:282)*pad.unit,(width-pad.photoWidth)*.5-130*pad.unit))
    readonly property real margin:Math.max(4,Math.min(height*.11,Math.max(4,(width-pad.photoWidth)/2-tag.width-5)))
    readonly property real startX:toRight ? tag.x:tag.x+tag.width
    readonly property real endX:region.dpad ? pad.dpadX : region.cx+sign*region.width*(region.stick?.18:face?(code===2?.43:.41):.12)
    readonly property real endY:region.dpad ? pad.dpadY : region.cy+region.height*(region.stick?.22:code===2?.1:0)
    readonly property real bend:Math.min(Math.abs(endX-startX)*.55,Math.max(10,Math.abs(endY-lineY)*.92))
    readonly property bool elbow:face && !region.point[5] && !region.single
    readonly property real waypointX:elbow ? pad.photoX+pad.photoWidth*[.865,.936,.839,.932][code] : endX+sign*bend
    readonly property real waypointY:elbow ? endY+pad.photoHeight*[.121,.02,.025,0][code] : lineY
    readonly property real approachX:elbow ? Math.min(startX-12,Math.max(waypointX+5,pad.photoX+pad.photoWidth*.98)) : waypointX
    readonly property real bendY:elbow ? (code===2?pad.photoY+pad.photoHeight*(region.point[2]+.145):waypointY):lineY
    readonly property color ink:pad.consoleStyle ? "#b6cfdae7":pad.contrast ? Theme.textPrimary : Theme.isLight ? "#66707f" : "#c6ced9"
    readonly property color ring:marked ? pad.accent:ink
    readonly property color symbol:!face ? "white" :
        pad.style==="PlayStation" || pad.layout==="wheel" ? ["#85beff","#ff8481","#f9a8c8","#76e5ca"][code] :
        pad.style==="Nintendo" ? "white" : ["#65e363","#ff6558","#54bbff","#ffdf49"][code]
    // Parallel paths keep the leader readable on both black and white shells.
    component Leader: ShapePath {
        fillColor:"transparent"
        joinStyle:ShapePath.RoundJoin
        startX:label.startX;startY:label.lineY
        PathLine {x:label.elbow?label.startX-Math.min(18,(label.startX-label.approachX)/2):label.waypointX;y:label.lineY}
        PathLine {x:label.approachX;y:label.bendY}
        PathLine {x:label.elbow && label.code===2 ? label.approachX-10:label.waypointX;y:label.bendY}
        PathLine {x:label.waypointX;y:label.waypointY}
        PathLine {x:label.endX;y:label.endY}
    }
    Shape {
        anchors.fill:parent
        preferredRendererType:Shape.CurveRenderer
        Leader {strokeWidth:label.pad.contrast ? 4:2.3;strokeColor:!label.pad.consoleStyle && Theme.isLight ? "#77ffffff":"#56000000"}
        Leader {strokeWidth:label.pad.consoleStyle ? (label.marked?2.3:1.5)*label.pad.unit : label.marked || label.pad.contrast ? 1.8:1;strokeColor:label.ring}
    }
    Rectangle {
        x:label.endX-width/2;y:label.endY-height/2
        width:label.pad.consoleStyle ? (label.marked?11:7)*label.pad.unit : label.marked ? 6:4.6;height:width;radius:height/2
        color:label.marked ? label.ring : "white"
        border.color:"#880c1520"
        border.width:.8
    }
    RectangularShadow {
        visible:!label.pad.consoleStyle && !label.pad.solid
        anchors.fill:tag
        radius:tag.height/2
        blur:12
        offset.y:3
        color:Theme.isLight ? "#220d1f34":"#39000000"
    }
    Button {
        id:tag
        objectName:"controller-callout-"+label.code
        x:label.pad.consoleStyle ? (label.toRight ? label.width-label.rim : label.rim-width) : label.width/2+label.sign*(label.pad.photoWidth/2+label.margin)-(label.toRight?0:width)
        y:label.lineY-height/2
        height:label.pad.consoleStyle ? Math.min(label.height*.094,Math.max(25,Math.round(label.pad.pointSize*2.42))) : Math.min(label.height*.119,Math.max(25,Math.ceil(label.pad.pointSize*2.17)))
        width:label.pad.consoleStyle ? Math.min(label.rim,
            Math.max(134*label.pad.unit,Math.ceil(badge.width+(description.visible ? description.implicitWidth+43*label.pad.unit:16)))) :
            Math.min(Math.max(26,(label.width-label.pad.photoWidth)/2-9),
                       Math.ceil(badge.width+(description.visible?description.implicitWidth+34:12)))
        padding:0;horizontalPadding:0;verticalPadding:0
        hoverEnabled:true
        focusPolicy:Qt.NoFocus
        Accessible.name:label.title
        ToolTip.visible:hovered && (!description.visible || description.truncated)
        ToolTip.text:label.title
        ToolTip.delay:350
        onHoveredChanged:label.pad.hover(label.code,hovered)
        onClicked:label.pad.activate(label.code,false)
        onPressAndHold:label.pad.activate(label.code,true)
        background:Rectangle {
            radius:height/2
            Rectangle {
                anchors.fill:parent;anchors.margins:-5*label.pad.unit
                visible:label.pad.consoleStyle && label.marked
                radius:height/2;color:"transparent";border.color:"#dbffffff";border.width:Math.max(1.5,2*label.pad.unit)
            }
            border.color:label.marked ? label.pad.accent : label.pad.consoleStyle ? "#38ffffff" : label.pad.contrast ? Theme.textPrimary : Theme.isLight ? "#86ffffff":"#36ffffff"
            border.width:label.marked || label.pad.contrast ? 1.7:1
            gradient:Gradient {
                GradientStop {position:0;color:label.pad.consoleStyle ? (label.marked ? "#ffffff" : label.pad.solid ? "#101521" : "#b71a2231") : label.pad.solid ? Theme.window : Theme.isLight ? "#eaffffff":"#ef484b52"}
                GradientStop {position:1;color:label.pad.consoleStyle ? (label.marked ? "#ffffff" : label.pad.solid ? "#101521" : "#b71a2231") : label.pad.solid ? Theme.window : Theme.isLight ? "#d8f2f5fa":"#ef35373f"}
            }
            Rectangle {
                anchors.fill:parent;radius:height/2
                color:Qt.alpha(label.pad.accent,tag.down || label.region.down || label.groupHeld ? .26:label.marked?.105:0)
                Behavior on color { ColorAnimation {duration:ShellMotion.duration(90)} }
            }
        }
        contentItem:Item {
            Rectangle {
                id:badge
                x:!description.visible ? (parent.width-width)/2 : label.pad.consoleStyle ? Math.max(7,(parent.width-width-description.implicitWidth-12*label.pad.unit)/2) : 11
                anchors.verticalCenter:parent.verticalCenter
                height:Math.max(13,tag.height*(label.pad.consoleStyle?.63:label.face?.688:.59))
                width:label.face ? height:Math.max(height,letter.implicitWidth+9)
                radius:height/2
                color:label.pad.consoleStyle ? "#f1090d15":label.face?"#101115":"#383a40"
                border.width:label.pad.consoleStyle || Theme.isLight?0:1
                border.color:"#77ffffff"
                ControllerGlyph {
                    id:letter
                    anchors.fill:parent
                    text:label.glyph
                    pixels:Math.round(badge.height*(label.pad.consoleStyle ? (label.face?.66:.55) : label.face?.78:.70))
                    color:label.symbol
                }
            }
            Text {
                id:description
                anchors.verticalCenter:parent.verticalCenter
                x:badge.x+badge.width+(label.pad.consoleStyle ? 12*label.pad.unit:9)
                width:Math.max(0,parent.width-x-5)
                visible:label.pad.legendText
                elide:Text.ElideRight
                font.family:"SF Pro Text"
                font.pixelSize:Math.round(label.pad.pointSize)
                font.weight:label.pad.consoleStyle?Font.DemiBold:Font.Medium
                text:label.title
                color:label.pad.consoleStyle ? (label.marked ? "#101521":"white"):Theme.textPrimary
            }
        }
    }
    Rectangle {
        x:label.startX-width/2;y:label.lineY-height/2
        visible:!label.pad.consoleStyle
        width:5;height:5;radius:2.5
        color:label.ring
    }
}
