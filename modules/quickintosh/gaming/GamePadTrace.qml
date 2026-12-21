pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Shapes
import qs.services

Item {
    id:trace
    required property var panel
    readonly property real unit:panel.unit
    readonly property bool contact:panel.touchPage || !panel.device?.gyro && !panel.device?.accelerometer
    readonly property var touches:contact ? Controllers.touch.filter(t=>t.pad===panel.surfaceIndex) : []
    readonly property var points:!contact && panel.reading ? panel.readings : []
    readonly property real bound:{
        let largest=panel.sensor==="gyro"?.5:10
        for(const point of points)for(const value of point)largest=Math.max(largest,Math.abs(value))
        return largest
    }
    readonly property color line:panel.prefs.increaseContrast?"#98ffffff":"#55ffffff"
    readonly property var inks:["#a4ddff","#94f4d4","#ffc299"]
    readonly property bool hasData:points.length>0
    function path(axis) {
        if(!hasData)return []
        const w=graph.width,h=graph.height
        const list=[]
        for(let i=0;i<points.length;i++){
            const x=(80-points.length+i)*w/79
            list.push(Qt.point(x,h*(.5-points[i][axis]/bound*.46)))
        }
        return list
    }
    component Legend:Text {
        color:"white"
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(15*trace.unit)
        textFormat:Text.PlainText
        elide:Text.ElideRight
        fontSizeMode:Text.Fit
        minimumPixelSize:10
    }
    Rectangle {
        id:surface
        visible:trace.contact
        anchors.centerIn:parent
        anchors.horizontalCenterOffset:trace.panel.centered?0:(width-parent.width)/2
        width:Math.min(parent.width*.92,parent.height*2.59)
        height:width/2.59
        radius:height*.15
        border.color:trace.line
        border.width:Math.max(1,trace.unit)
        color:"#19ffffff"
        Legend {
            visible:trace.touches.length===0
            anchors.centerIn:parent
            width:parent.width*.85
            text:I18n.tr("Touch the surface")
            horizontalAlignment:Text.AlignHCenter
        }
        Repeater {
            model:trace.touches
            delegate:Rectangle {
                id:finger
                required property var modelData
                readonly property real force:Number.isFinite(modelData.pressure)?Math.min(1,Math.max(0,modelData.pressure)):0
                width:surface.height*(.21+.13*force)
                height:width
                radius:width/2
                color:"#3886c5ff"
                border.color:"#a19cd1ff"
                x:Math.max(0,Math.min(1,modelData.x))*(surface.width-width)
                y:Math.max(0,Math.min(1,modelData.y))*(surface.height-height)
                Rectangle {
                    anchors.centerIn:parent
                    width:parent.width*.36;height:width;radius:width/2
                    color:"white"
                }
            }
        }
    }
    Item {
        id:graph
        visible:!trace.contact
        width:parent.width*(trace.panel.centered?1:.81)
        height:parent.height*.75
        Repeater {
            model:graph.visible?5:0
            delegate:Rectangle {
                required property int index
                width:graph.width;height:1
                y:graph.height*index/4
                color:trace.line
                opacity:index===2?.96:.35
            }
        }
        Legend {
            visible:!trace.hasData
            anchors.centerIn:parent
            width:parent.width*.95
            text:trace.panel.reading?I18n.tr("Waiting for sensor data…"):I18n.tr("Readings off")
            horizontalAlignment:Text.AlignHCenter
        }
        Repeater {
            model:graph.visible && trace.hasData?3:0
            delegate:Shape {
                id:channel
                required property int index
                anchors.fill:parent
                readonly property var samples:trace.path(index)
                Rectangle {
                    visible:channel.samples.length>0
                    width:Math.max(5,6*trace.unit);height:width;radius:width/2
                    color:trace.inks[channel.index]
                    x:(channel.samples[channel.samples.length-1]?.x || 0)-width/2
                    y:(channel.samples[channel.samples.length-1]?.y || 0)-height/2
                }
                ShapePath {
                    startX:channel.samples[0]?.x || 0
                    startY:channel.samples[0]?.y || 0
                    strokeColor:trace.inks[channel.index]
                    fillColor:"transparent"
                    strokeWidth:Math.max(1.5,2*trace.unit)
                    capStyle:ShapePath.RoundCap
                    joinStyle:ShapePath.RoundJoin
                    PathPolyline {path:channel.samples}
                }
            }
        }
        Row {
            visible:trace.hasData
            width:parent.width
            y:parent.height+Math.round(10*trace.unit)
            Repeater {
                model:["X","Y","Z"]
                delegate:Legend {
                    required property string modelData
                    required property int index
                    width:graph.width/3
                    color:trace.inks[index]
                    horizontalAlignment:index===2?Text.AlignRight:index===1?Text.AlignHCenter:Text.AlignLeft
                    text:trace.hasData?modelData+"  "+Number(trace.points[trace.points.length-1][index]).toLocaleString(Qt.locale(I18n.localeName),"f",2):""
                }
            }
        }
    }
}
