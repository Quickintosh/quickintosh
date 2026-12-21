pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import qs.services

// Keep unmapped inputs factual. A raw joystick can have up to 128 buttons
// and 32 axes, in an order that cannot be inferred from a product photo.
Item {
    id: inputs
    required property var pad
    readonly property var buttons:pad.indexed ? pad.device?.buttons || [] : pad.overflow
    readonly property var axes:pad.indexed ? pad.device?.axes || [] : []
    readonly property var values:buttons.concat(axes.map(i=>-1-i))
    readonly property int pressed:Number(Object.keys(pad.held).find(i=>pad.held[i]) ?? -1)
    onPressedChanged:if(pressed>=0)bringIntoView(pressed)
    function bringIntoView(code) {
        const i=values.indexOf(code)
        if(i>=0)strip.positionViewAtIndex(i,ListView.Contain)
    }
    ListView {
        id:strip
        anchors.centerIn:parent
        width:Math.min(parent.width,Math.max(1,contentWidth))
        height:parent.height
        orientation:ListView.Horizontal
        model:inputs.values
        spacing:5
        clip:true
        boundsBehavior:Flickable.StopAtBounds
        ScrollBar.horizontal:ScrollBar {height:4}
        delegate:Button {
            id:key
            required property int modelData
            readonly property bool axis:modelData<0
            readonly property int indexValue:-modelData-1
            readonly property int destination:inputs.pad.raw?indexValue:indexValue<4?Math.floor(indexValue/2):indexValue-2
            readonly property real travel:!axis?0:Math.abs(inputs.pad.raw ? Controllers.physicalAxes[indexValue] || 0 : inputs.pad.value(indexValue))
            readonly property bool active:axis ? travel>.055 : !!inputs.pad.held[modelData]
            readonly property bool highlight:active || hovered || !axis && inputs.pad.selected===modelData
            height:strip.height-4
            width:Math.max(height,Math.ceil(contentItem.implicitWidth+16))
            hoverEnabled:inputs.pad.interactive
            focusPolicy:Qt.NoFocus
            enabled:inputs.pad.interactive
            padding:0;horizontalPadding:0;verticalPadding:0
            Accessible.name:axis ? I18n.tr("Axis")+" "+(indexValue+1) : inputs.pad.description(modelData)
            Accessible.pressed:active
            onClicked:if(axis)inputs.pad.tune(destination);else inputs.pad.activate(modelData,false)
            background:Rectangle {
                radius:height/2
                color:key.active ? inputs.pad.accent : inputs.pad.consoleStyle ? "#d6141928":Theme.isLight?"#eeffffff":"#ef383940"
                border.color:key.highlight?inputs.pad.accent:Theme.separator
                border.width:key.highlight?2:1
                Rectangle {
                    visible:key.axis
                    height:3
                    width:(parent.width-14)*key.travel
                    x:7;y:parent.height-5
                    color:"white";radius:1.5
                }
            }
            contentItem:Text {
                text:key.axis ? (inputs.pad.raw?I18n.tr("Axis")+" "+(key.indexValue+1):["LX","LY","RX","RY","LT","RT"][key.indexValue])
                          : inputs.pad.legend(key.modelData)
                horizontalAlignment:Text.AlignHCenter
                verticalAlignment:Text.AlignVCenter
                color:inputs.pad.consoleStyle ? (key.active?"#12141e":"white") : key.active?"white":Theme.textPrimary
                font.family:"SF Pro Text";font.weight:Font.DemiBold
                font.pixelSize:Math.min(14*inputs.pad.factor,key.height*.57)
            }
        }
    }
}
