pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// This is a preview of the selected game's local artwork. It never requests
// remote media or activates a second player.
Item {
    id:sample
    required property var sheet
    required property var library
    required property var person
    readonly property var game:library.release || library.games[0] || null
    readonly property string scene:GameImages.landscape(game)
    readonly property real unit:sheet.unit
    GameAvatar {
        visible:sample.sheet.identity
        anchors.verticalCenter:parent.verticalCenter
        width:Math.min(parent.height,parent.width)
        icon:sample.person?.avatar || "game"
        picture:sample.sheet.identity ? sample.person?.picture || "":""
    }
    Rectangle {
        visible:sample.sheet.textArt
        width:Math.min(sample.width,Math.max(line.implicitWidth+50*sample.unit,sample.width*.73))
        height:Math.min(parent.height,85*sample.unit)
        radius:Math.round(15*sample.unit)
        color:"#05070d"
        border.width:sample.sheet.prefs.increaseContrast?4:2
        border.color:"white"
        Row {
            id:line
            anchors.verticalCenter:parent.verticalCenter
            x:24*sample.unit
            spacing:16*sample.unit
            Text {
                id:letters
                text:"Aa";font.family:"SF Pro Display";font.pixelSize:Math.round(37*sample.unit)
                font.weight:Font.DemiBold;color:"white"
            }
            Text {
                anchors.verticalCenter:parent.verticalCenter
                width:Math.max(0,Math.min(implicitWidth,sample.width-68*sample.unit-letters.width))
                text:I18n.tr("Focus preview")
                elide:Text.ElideRight
                font.family:"SF Pro Text";font.pixelSize:Math.round(21*sample.unit)
                font.weight:Font.DemiBold;color:"white"
            }
        }
    }
    Rectangle {
        visible:sample.sheet.screenArt
        height:Math.min(parent.height*.88,width*9/16)
        width:Math.min(parent.width,parent.height*.88*16/9)
        Rectangle {
            anchors.horizontalCenter:parent.horizontalCenter
            y:parent.height
            color:"#8397acc2"
            width:parent.width*.21
            height:Math.max(4,parent.height*.046)
            Rectangle {
                anchors.horizontalCenter:parent.horizontalCenter
                y:parent.height
                color:parent.color
                width:parent.width*1.94
                height:Math.max(2,parent.height*.46)
                radius:height/2
            }
        }
        radius:11*sample.unit
        color:"#07101d"
        border.color:"#a8bbd0"
        border.width:Math.max(1,1.45*sample.unit)
        Item {
            anchors.fill:parent
            anchors.margins:6*sample.unit
            clip:true
            Image {
                id:art
                anchors.fill:parent
                source:sample.sheet.screenArt?sample.scene:""
                fillMode:Image.PreserveAspectCrop
                sourceSize:Qt.size(640,360)
                asynchronous:true
                smooth:true
            }
            GameSymbol {
                visible:art.status!==Image.Ready
                anchors.centerIn:parent
                iconName:"monitor"
                size:Math.round(parent.height*.28)
            }
            Loader {
                active:sample.sheet.topic==="appearance" && sample.library.games.length>0
                anchors.fill:parent
                sourceComponent:Item {
                    Rectangle {
                        anchors.fill:parent
                        gradient:Gradient {
                            GradientStop {position:.3;color:"transparent"}
                            GradientStop {position:1;color:"#ef080d15"}
                        }
                    }
                    Row {
                        x:parent.width*.052
                        y:parent.height*.7
                        spacing:parent.width*.017
                        Repeater {
                            model:sample.library.games.slice(0,5)
                            GameArt {
                                required property var modelData
                                required property int index
                                width:parent.parent.width*.164
                                height:width*.5625
                                game:modelData
                                selected:index===0
                            }
                        }
                    }
                }
            }
        }
    }
}
