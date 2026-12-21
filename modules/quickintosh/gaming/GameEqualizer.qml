pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import qs.services
import qs.components

FocusScope {
    id:equalizer
    required property var hub
    readonly property var audio:hub.audio
    readonly property var prefs:audio.prefs
    readonly property var frequencies:audio.state?.frequencies || []
    readonly property bool solid:SettingsPreferences.accessibility.reduceTransparency || SettingsPreferences.accessibility.increaseContrast
    readonly property real ratio:Math.min(width/1600,height/900)
    readonly property real unit:Math.max(.68,ratio)*Math.min(1.4,SettingsPreferences.accessibility.textScale)
    readonly property real side:width*.0575
    readonly property bool compact:width<1150*unit || height<650*unit
    readonly property var options:[
        {id:"eq",label:I18n.tr("Equalizer"),icon:"sliders",value:I18n.tr(prefs.eq?"On":"Off")},
        {id:"bands",label:I18n.tr("Adjust levels"),icon:"chart"},
        {id:"presets",label:I18n.tr("Presets"),icon:"list"},
        {id:"preset",label:I18n.tr("Save preset"),icon:"save"},
        {id:"tone:flat",label:I18n.tr("Restore"),icon:"refresh-cw"}
    ]
    property int action:0
    property int band:0
    property bool adjusting:false
    function apply(index) {
        const option=options[index]
        if(!option || audio.busy)return
        action=index
        adjusting=option.id==="bands"
        if(!adjusting)hub.press(option.id)
    }
    function change(i,db) {
        const gain=Math.max(-12,Math.min(12,Math.round(db)))
        if(prefs.gains[i]!==gain)audio.set("gain",{index:i,db:gain})
    }
    function label(index) {
        const value=frequencies[index] || 0
        return value>=1000?value/1000+"k":String(value)
    }
    function signed(gain){return (gain>0?"+":"")+gain}
    function navigate(b) {
        if(b===1){if(adjusting)adjusting=false;else hub.back();return}
        if(b===2){apply(4);return}
        if(b===3){apply(2);return}
        if(b===4){apply(3);return}
        if(b===0){if(adjusting)adjusting=false;else apply(action);return}
        if(b===9 || b===10){adjusting=true;band=b===9?0:frequencies.length-1;return}
        if(adjusting){
            if(b===13 || b===14)band=Math.max(0,Math.min(frequencies.length-1,band+(b===13?-1:1)))
            else if(b===11 || b===12)audio.set("gain",{index:band,delta:b===11?1:-1})
        } else if(b===11 || b===12)menu.step(b===11?-1:1)
        else if(b===14)apply(1)
    }
    Keys.onPressed:event=>{
        Controllers.method="keyboard"
        let b=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_F,Qt.Key_S,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,Qt.Key_O,Qt.Key_I,
               Qt.Key_Q,Qt.Key_E,Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].indexOf(event.key)
        if(event.key===Qt.Key_Space || event.key===Qt.Key_Enter)b=0
        if(event.key===Qt.Key_X)b=2
        if(event.key===Qt.Key_Y)b=3
        if(b>=0 && (!event.isAutoRepeat || b>=11))hub.navigate(b)
        event.accepted=true
    }
    GameAtmosphere {
        picture:equalizer.solid?"":equalizer.hub.current?.art || ""
        amount:.36
        base:equalizer.solid?"#080812":"#31283d"
    }
    component Caption:Text {
        property int px:19
        font.pixelSize:Math.round(px*equalizer.unit)
        font.weight:Font.Medium
        color:"white"
        textFormat:Text.PlainText
        elide:Text.ElideRight
    }
    Row {
        x:equalizer.side
        y:51*equalizer.ratio
        spacing:12*equalizer.unit
        Accessible.role:Accessible.Button
        Accessible.name:I18n.tr("Back")
        Accessible.onPressAction:equalizer.hub.back()
        TapHandler {onTapped:equalizer.hub.back()}
        GameSymbol {iconName:"chevron-down";rotation:90;size:Math.round(25*equalizer.unit);anchors.verticalCenter:parent.verticalCenter}
        Caption {px:23;text:I18n.tr("Playback");anchors.verticalCenter:parent.verticalCenter}
    }
    Caption {
        anchors.right:parent.right
        anchors.rightMargin:equalizer.side
        y:51*equalizer.ratio
        text:"QuickGaming"
    }
    Caption {
        id:title
        x:equalizer.side
        y:135*equalizer.ratio
        px:equalizer.compact?34:46
        text:I18n.tr("Equalizer")
        font.weight:Font.DemiBold
        font.letterSpacing:-equalizer.ratio
    }
    Item {
        id:body
        x:equalizer.side
        y:title.y+title.height+Math.max(18,51*equalizer.ratio)
        width:parent.width-2*x
        height:Math.max(0,footer.y-y-34*equalizer.ratio)
        Caption {
            id:heading
            px:equalizer.compact?24:28
            text:I18n.tr("Playback")
            font.weight:Font.DemiBold
        }
        GameSplitList {
            id:menu
            width:parent.width*(equalizer.compact?.348:.286)
            y:heading.height+30*equalizer.ratio
            height:Math.max(0,parent.height-y)
            line:Math.max(46,Math.min(68,height/5/equalizer.unit-6))
            model:equalizer.options
            chosen:equalizer.action
            marked:!equalizer.adjusting
            factor:equalizer.unit
            onMoved:i=>equalizer.action=i
            onPicked:i=>equalizer.apply(i)
        }
        Item {
            id:levels
            x:menu.width+Math.round(69*equalizer.ratio)
            width:parent.width-x
            height:parent.height
            Caption {
                px:equalizer.compact?24:28
                font.weight:Font.DemiBold
                text:I18n.tr("Frequency bands")
            }
            Caption {
                id:feedback
                anchors.bottom:parent.bottom
                color:equalizer.audio.error?"#ffb2ae":"#d3d6e2"
                text:equalizer.audio.error?equalizer.audio.reason(equalizer.audio.error):
                    equalizer.adjusting?equalizer.label(equalizer.band)+" Hz    ·    "+equalizer.signed(equalizer.prefs.gains[equalizer.band])+" dB":
                    I18n.tr("Changes affect music in QuickGaming only.")
                width:parent.width
                wrapMode:Text.Wrap
                maximumLineCount:2
                px:18
            }
            Item {
                id:axis
                y:heading.height+74*equalizer.ratio
                height:Math.max(10,feedback.y-y-89*equalizer.ratio)
                width:parent.width-(equalizer.compact?0:92*equalizer.unit)
                Repeater {
                    model:5
                    Rectangle {
                        required property int index
                        x:0
                        y:Math.round(axis.height*index/4)
                        width:axis.width
                        height:1
                        color:index===2?"#55ffffff":"#1fffffff"
                        Caption {
                            visible:!equalizer.compact
                            anchors.left:parent.right
                            anchors.leftMargin:14*equalizer.unit
                            anchors.verticalCenter:parent.verticalCenter
                            text:equalizer.signed(12-parent.index*6)+" dB"
                            color:"#c9cbd4"
                            px:16
                        }
                    }
                }
                Repeater {
                    model:equalizer.frequencies
                    Item {
                        id:column
                        required property int index
                        required property int modelData
                        readonly property bool selected:equalizer.adjusting && equalizer.band===index
                        readonly property int gain:equalizer.prefs.gains?.[index] || 0
                        width:axis.width/Math.max(1,equalizer.frequencies.length)
                        height:axis.height
                        x:index*width
                        opacity:equalizer.prefs.eq || selected?1:.55
                        Rectangle {
                            anchors.fill:parent
                            anchors.topMargin:-39*equalizer.ratio
                            anchors.bottomMargin:-39*equalizer.ratio
                            anchors.leftMargin:2
                            anchors.rightMargin:2
                            radius:width*.28
                            color:"#20ffffff"
                            border.width:Math.max(1,2*equalizer.ratio)
                            border.color:"white"
                            opacity:column.selected?1:0
                            Behavior on opacity {NumberAnimation{duration:GameMotion.duration(170)}}
                        }
                        Caption {
                            anchors.horizontalCenter:parent.horizontalCenter
                            anchors.bottom:parent.top
                            anchors.bottomMargin:9*equalizer.ratio
                            text:equalizer.signed(column.gain)
                            px:equalizer.compact?14:17
                        }
                        Slider {
                            id:gainControl
                            anchors.fill:parent
                            from:-12;to:12;stepSize:1
                            padding:0
                            value:column.gain
                            orientation:Qt.Vertical
                            focusPolicy:Qt.NoFocus
                            Accessible.name:column.modelData+" Hz"
                            onPressedChanged:if(pressed){equalizer.band=column.index;equalizer.adjusting=true}
                            onMoved:equalizer.change(column.index,value)
                            background:Rectangle {
                                width:Math.max(3,6*equalizer.ratio)
                                x:(gainControl.width-width)*.5
                                height:gainControl.height
                                color:"#47ffffff"
                                radius:width/2
                                Rectangle {
                                    anchors.bottom:parent.bottom
                                    width:parent.width
                                    height:gainControl.position*parent.height
                                    color:"white"
                                    radius:parent.radius
                                }
                            }
                            handle:Rectangle {
                                width:Math.min(gainControl.width*.49,Math.max(13,23*equalizer.ratio))
                                height:width
                                radius:height/2
                                x:(gainControl.width-width)*.5
                                y:gainControl.visualPosition*(gainControl.availableHeight-height)
                                color:"white"
                                border.width:column.selected?2:0
                                border.color:"#777a90"
                            }
                        }
                        Caption {
                            anchors.horizontalCenter:parent.horizontalCenter
                            anchors.top:parent.bottom
                            anchors.topMargin:9*equalizer.ratio
                            text:equalizer.label(column.index)
                            px:equalizer.compact?14:17
                        }
                    }
                }
            }
        }
    }
    component Hint:ControllerPrompt {
        foreground:"white"
        factor:equalizer.unit*1.1
        actionable:true
        onActivated:equalizer.navigate(action)
    }
    Item {
        id:footer
        x:equalizer.side
        y:parent.height-80*equalizer.ratio
        width:parent.width-2*x
        Row {
            spacing:36*equalizer.ratio
            Hint {action:2;caption:I18n.tr("Restore")}
            Hint {action:3;caption:I18n.tr("Presets")}
            Hint {visible:!equalizer.compact;action:4;caption:I18n.tr("Save preset")}
        }
        Row {
            anchors.right:parent.right
            spacing:36*equalizer.ratio
            Hint {action:1;caption:I18n.tr("Back")}
            Hint {action:0;caption:I18n.tr(equalizer.adjusting?"Done":"Select");prominent:true}
        }
    }
}
