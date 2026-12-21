pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Shapes
import qs.services

Item {
    id:plot
    required property var tuning
    readonly property bool compare:tuning.level==="compare"
    readonly property bool curve:tuning.level==="curve"
    readonly property bool motors:tuning.level==="motors"
    readonly property bool bars:!curve && (tuning.triggerView || motors || !tuning.sticks.length)
    readonly property bool track:tuning.travel || tuning.level==="circles" || tuning.level==="review"
    readonly property real unit:tuning.unit
    readonly property color line:tuning.prefs.increaseContrast?"#bfffffff":"#67ffffff"
    readonly property color trace:tuning.prefs.increaseContrast?"#a8fffa":"#78e9da"
    readonly property color grid:tuning.prefs.increaseContrast?"#80ffffff":"#38ffffff"

    component Caption:Text {
        color:"white"
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(16*plot.unit)
        elide:Text.ElideRight
        horizontalAlignment:Text.AlignHCenter
        fontSizeMode:Text.Fit
        minimumPixelSize:11
    }

    Row {
        id:sticks
        height:parent.height
        x:plot.tuning.centered?(plot.width-width)/2:0
        spacing:Math.min(plot.width*.09,55*plot.unit)
        readonly property real side:Math.max(1,Math.min(plot.height*.79,(plot.width-spacing)/2))
        Repeater {
            model:plot.curve || plot.bars?[]:plot.compare?[plot.tuning.group,plot.tuning.group]:plot.tuning.sticks
            delegate:Column {
                id:gauge
                required property int index
                required property int modelData
                readonly property int offset:modelData*2
                readonly property var values:plot.compare && index?Controllers.adjusted:Controllers.axes
                readonly property bool live:values.length>offset+1
                readonly property var response:plot.tuning.tester.tuning[modelData]
                readonly property color tint:index===0?"white":plot.trace
                readonly property string label:plot.compare?I18n.tr(index?"Adjusted":"Raw"):I18n.tr(modelData?"Right":"Left")
                width:sticks.side
                anchors.verticalCenter:parent.verticalCenter
                spacing:Math.max(1,(sticks.height-sticks.side)*.31)
                Accessible.role:Accessible.StaticText
                Accessible.name:label+(live?"   X "+values[offset].toFixed(2)+"   Y "+values[offset+1].toFixed(2):"")
                Item {
                    id:disc
                    width:gauge.width
                    height:width
                    Rectangle {
                        anchors.fill:parent
                        radius:width/2
                        color:"transparent"
                        border.width:plot.tuning.prefs.increaseContrast?2:1
                        border.color:plot.line
                    }
                    Rectangle {
                        width:parent.width
                        height:1
                        anchors.centerIn:parent
                        color:plot.grid
                    }
                    Rectangle {
                        width:1
                        height:parent.height
                        anchors.centerIn:parent
                        color:plot.grid
                    }
                    Rectangle {
                        visible:!plot.tuning.calibration && gauge.response?.outer>0 && !plot.track
                        width:parent.width*(1-(gauge.response?.outer || 0)/100)
                        height:width
                        radius:width/2
                        anchors.centerIn:parent
                        color:"transparent"
                        border.color:plot.line
                    }
                    Rectangle {
                        visible:!plot.tuning.calibration && !plot.track
                        anchors.centerIn:parent
                        height:width
                        width:Math.max(2,parent.width*(gauge.response?.inner || 0)/100)
                        radius:gauge.response?.radial?width/2:Math.min(4,width/2)
                        color:"#23ffffff"
                        border.color:plot.grid
                    }
                    Repeater {
                        model:plot.track?32:0
                        delegate:Rectangle {
                            required property int index
                            readonly property real angle:(index+.5)*Math.PI/16-Math.PI
                            readonly property real measured:plot.tuning.circles[gauge.modelData]?.[index] || 0
                            readonly property real radiusFactor:measured?Math.min(1,measured):1
                            width:Math.max(2,disc.width*.043)
                            height:width
                            radius:width/2
                            color:measured?plot.trace:plot.line
                            x:(disc.width*(1+Math.cos(angle)*radiusFactor)-width)/2
                            y:(disc.height*(1+Math.sin(angle)*radiusFactor)-height)/2
                        }
                    }
                    Rectangle {
                        visible:gauge.live
                        readonly property real dx:gauge.live?gauge.values[gauge.offset]:0
                        readonly property real dy:gauge.live?gauge.values[gauge.offset+1]:0
                        readonly property real magnitude:Math.max(1,Math.hypot(dx,dy))
                        width:Math.max(4,disc.width*.108)
                        height:width
                        radius:width/2
                        border.color:"#900d1420"
                        border.width:1
                        color:gauge.tint
                        x:(disc.width*(1+dx/magnitude)-width)/2
                        y:(disc.height*(1+dy/magnitude)-height)/2
                    }
                }
                Caption {
                    width:parent.width
                    text:gauge.label
                }
            }
        }
    }

    Column {
        id:meters
        width:plot.tuning.centered?plot.width:plot.width*.83
        anchors.verticalCenter:parent.verticalCenter
        spacing:Math.min(plot.height*.19,28*plot.unit)
        Repeater {
            model:!plot.bars?[]:plot.motors?[0,1]:plot.tuning.triggers
            delegate:Item {
                id:meter
                required property int index
                required property int modelData
                readonly property int axis:modelData+2
                readonly property bool known:plot.motors || Controllers.axes.length>axis
                readonly property bool peak:plot.tuning.travel || plot.tuning.level==="review"
                readonly property real value:!known?0:plot.motors?
                    (index?(plot.tuning.device?.vibration || 0):Controllers.masterVibration)/100:
                    peak?(plot.tuning.positive[axis] || 0):Controllers.axes[axis]
                width:meters.width
                height:Math.min(plot.height*.35,43*plot.unit)
                Caption {
                    width:parent.width*.64
                    horizontalAlignment:Text.AlignLeft
                    text:plot.motors?I18n.tr(meter.index?"Profile intensity":"Global intensity"):plot.tuning.analog(meter.modelData)
                }
                Caption {
                    width:parent.width*.35
                    horizontalAlignment:Text.AlignRight
                    anchors.right:parent.right
                    text:meter.known?Math.round(meter.value*100)+"%":"—"
                }
                Rectangle {
                    width:parent.width
                    height:Math.max(3,4*plot.unit)
                    anchors.bottom:parent.bottom
                    color:plot.grid
                    radius:height/2
                    Rectangle {
                        height:parent.height
                        radius:parent.radius
                        width:parent.width*Math.max(0,Math.min(1,meter.value))
                        color:meter.index?plot.trace:"white"
                    }
                }
            }
        }
    }

    Item {
        id:chart
        visible:plot.curve
        readonly property var response:plot.curve?plot.tuning.reading:null
        width:parent.width*.74
        height:parent.height*.81
        anchors.verticalCenter:parent.verticalCenter
        // The response is evaluated on the normalized magnitude, before sign,
        // inversion or the navigation noise filter. See Response::curve.
        function output(input) {
            const c=response
            let t=Math.min(1,Math.max(0,(input*100-c.inner)/(100-c.inner-c.outer)))
            if(c.custom){
                const i=Math.min(3,Math.floor(t*4))
                const low=i?c.points[i-1]:0,high=i<3?c.points[i]:100
                t=(low+(high-low)*(t*4-i))/100
            }else if(c.exponential)t*=t
            return Math.min(1,t*c.gain/100)
        }
        function location(v){return Qt.point(v*width,(1-output(v))*height)}
        function path(){
            const points=[]
            if(!visible || !response)return points
            for(let i=0;i<=100;i++)points.push(location(i/100))
            return points
        }
        Repeater {
            model:chart.visible?5:0
            delegate:Item {
                required property int index
                anchors.fill:parent
                Rectangle {x:parent.width*parent.index/4;height:parent.height;width:1;color:plot.grid}
                Rectangle {y:parent.height*parent.index/4;width:parent.width;height:1;color:plot.grid}
            }
        }
        Shape {
            anchors.fill:parent
            visible:chart.visible
            ShapePath {
                fillColor:"transparent"
                strokeColor:plot.line
                strokeStyle:ShapePath.DashLine
                strokeWidth:1
                startX:0;startY:chart.height
                PathLine {x:chart.width;y:0}
            }
            ShapePath {
                fillColor:"transparent"
                strokeColor:plot.trace
                strokeWidth:2*plot.unit
                startX:0;startY:chart.height
                PathPolyline {path:chart.path()}
            }
        }
        Repeater {
            model:chart.visible && chart.response?.custom?3:0
            delegate:Rectangle {
                required property int index
                readonly property point pos:chart.location((chart.response.inner+(index+1)*(100-chart.response.inner-chart.response.outer)/4)/100)
                width:plot.tuning.selected?.id==="point"+index?12*plot.unit:8*plot.unit
                height:width
                radius:width/2
                color:"white"
                border.color:"#263443"
                x:pos.x-radius
                y:pos.y-radius
            }
        }
    }
}
