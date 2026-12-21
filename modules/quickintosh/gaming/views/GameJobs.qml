pragma ComponentBehavior: Bound
import QtQuick

Column {
    id: jobs
    required property var ui
    property bool small: false
    property int current: 0
    property bool running: true
    property var transfers: [
        ["1977170","Jusant","Steam","9,6 de 15 GB",.64,"3 min",26.4],
        ["383870","Firewatch","Acervo pessoal","Na fila",0,"3,7 GB",0],
        ["1382070","Viewfinder","Epic Games","Pausado",.37,"6 GB",0],
        ["638230","Journey","Steam","Pronto para jogar",1,"",0]
    ]
    spacing:small?19:23
    Repeater {
        model:jobs.transfers
        Item {
            id: job
            required property var modelData
            required property int index
            readonly property bool active: index===0 && !done
            readonly property bool queued: modelData[4]===0
            readonly property bool done: modelData[4]===1
            height:jobs.small?95:101
            width:jobs.width
            TapHandler {onTapped:jobs.ui.command("row",job.index)}
            Rectangle {
                visible:job.index===jobs.current
                anchors.fill:parent;anchors.leftMargin:-17;anchors.rightMargin:-17
                anchors.topMargin:-10;anchors.bottomMargin:-10
                radius:20;color:"#1affffff";border.color:"#f8faff";border.width:2
            }
            Cover {
                id:pic
                file:jobs.ui.art[job.modelData[0]].capsule
                anchors.verticalCenter:parent.verticalCenter
                width:jobs.small?129:164;height:width*.561
                corner:12
            }
            Item {
                width:parent.width-pic.width-22
                x:pic.width+22
                height:info.implicitHeight
                anchors.verticalCenter:parent.verticalCenter
                Column {
                    id:info
                    width:parent.width
                    spacing:jobs.small?6:8
                    Item {
                        width:parent.width;height:heading.implicitHeight
                        ConsoleText {id:heading;text:job.modelData[1];weight:Font.DemiBold;px:jobs.small?22:26}
                        ConsoleText {
                            anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter
                            text:job.active?Math.round(job.modelData[4]*100)+"%":job.modelData[5];color:job.active?"white":"#bac0cc";px:jobs.small?18:20
                        }
                        Symbol {visible:job.done;name:"circle-check";color:"#8ce7bd";size:23;anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter}
                    }
                    Rectangle {
                        visible:!job.queued && !job.done
                        height:5;width:parent.width;radius:3;color:"#30ffffff"
                        Rectangle {
                            width:parent.width*job.modelData[4];height:parent.height;radius:3
                            color:job.active?"#f7f9fd":"#a9afbe"
                        }
                    }
                    Row {
                        spacing:9
                        Symbol {
                            visible:!job.done
                            anchors.verticalCenter:parent.verticalCenter
                            name:job.active?"download":job.queued?"clock-3":"pause"
                            size:jobs.small?15:17;color:"#c7cdd9"
                        }
                        ConsoleText {
                            text:job.active && jobs.small?"26,4 MB/s  ·  Restam 3 min":job.modelData[2]+"  ·  "+job.modelData[3]
                            color:"#c8cdd7";px:jobs.small?16:18
                        }
                    }
                }
            }
        }
    }
}
