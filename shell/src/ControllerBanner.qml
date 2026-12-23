pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.components
import qs.services

Item {
    id: banner
    required property var activity
    property bool expanded:false
    readonly property var device:activity?.device ? Controllers.devices.find(p=>p.id===activity.device) : null
    readonly property string layout:activity?.layout || (device?Controllers.layoutFor(device):"")
    readonly property bool contrast:SettingsPreferences.accessibility.increaseContrast
    readonly property real factor:SettingsPreferences.accessibility.textScale
    readonly property int level:device?.battery ?? -1
    readonly property bool showCharge:level>=0 && level<=100
    readonly property bool charging:!!device?.charging && level<100
    readonly property bool tight:width<372*factor
    readonly property real unit:Math.min(factor,Math.max(.7,width/(expanded?402:437)))
    readonly property color chargeColor:charging?"#70ed84":level<=15?"#ff655d":level<=25?"#ffca48":"#6fe77d"
    readonly property string title:device?.name || activity?.title || ""
    readonly property string subtitle:(expanded || Controllers.devices.length>1 || activity?.event==="player" ?
        activity?.label : activity?.subtitle) || ""
    readonly property string status:subtitle+(expanded && device?.connection ? "  ·  "+I18n.tr(device.connection):"")
    implicitHeight:Math.round((expanded?68:90)*factor)
    implicitWidth:Math.round((expanded?430:450)*factor)
    Accessible.role:Accessible.StaticText
    Accessible.name:title+"  "+status+(showCharge?"  "+level+"%":"")
    RowLayout {
        anchors.fill:parent
        anchors.leftMargin:Math.round((banner.expanded?6:banner.tight?18:34)*banner.unit)
        anchors.rightMargin:Math.round((banner.expanded?8:banner.tight?16:29)*banner.unit)
        spacing:Math.round((banner.tight?12:21)*banner.unit)
        Item {
            Layout.preferredHeight:Math.round((banner.expanded?49:53)*banner.unit)
            Layout.preferredWidth:Math.round((banner.tight?53:banner.expanded?62:70)*banner.unit)
            PadView {
                anchors.fill:parent
                visible:!!banner.layout
                device:banner.device || null
                layout:banner.layout
                fallbackColor:"white"
                live:false
            }
            GalleryPngIcon {
                visible:!banner.layout
                anchors.centerIn:parent
                size:Math.round(34*banner.unit)
                iconName:"game"
                foreground:"white"
            }
        }
        Rectangle {
            Layout.preferredWidth:1
            Layout.preferredHeight:Math.round(38*banner.unit)
            color:banner.contrast ? "white":"#45e7edff"
        }
        ColumnLayout {
            spacing:Math.round(4*banner.unit)
            Layout.fillWidth:true
            Layout.minimumWidth:0
            Text {
                Layout.fillWidth:true
                Layout.minimumWidth:0
                font.family:"SF Pro Display"
                font.weight:Font.DemiBold
                font.pixelSize:Math.round((banner.expanded?18:19)*banner.factor)
                color:"white"
                textFormat:Text.PlainText
                text:banner.title
                elide:Text.ElideRight
                maximumLineCount:1
            }
            Text {
                Layout.fillWidth:true
                Layout.minimumWidth:0
                font.family:"SF Pro Text"
                font.pixelSize:Math.round((banner.expanded?14:16)*banner.factor)
                color:banner.contrast?"white":"#b6b6bf"
                textFormat:Text.PlainText
                text:banner.status
                elide:Text.ElideRight
                maximumLineCount:1
            }
        }
        RowLayout {
            visible:banner.showCharge
            spacing:Math.round(9*banner.unit)
            Text {
                color:"white"
                font.family:"SF Pro Display"
                font.pixelSize:Math.round(18*banner.factor)
                font.weight:Font.DemiBold
                text:banner.showCharge?banner.level+"%":""
            }
            Item {
                visible:banner.width>=320*banner.factor
                Layout.preferredWidth:Math.round(49*banner.unit)
                Layout.preferredHeight:Math.round(21*banner.unit)
                Rectangle {
                    id:cell
                    height:parent.height;width:parent.width-Math.max(4,4*banner.unit)
                    radius:Math.max(3,height*.21)
                    border.width:banner.contrast?2:1.55
                    border.color:"white"
                    color:"#393b40"
                    Rectangle {
                        x:cell.border.width+1.5
                        y:x
                        height:parent.height-2*y
                        width:Math.max(0,(parent.width-2*x)*banner.level/100)
                        color:banner.chargeColor
                        radius:Math.min(width/2,Math.max(1,cell.radius-2))
                        Behavior on width {NumberAnimation{duration:ShellMotion.duration(150);easing.type:Easing.OutCubic}}
                    }
                    Text {
                        visible:banner.charging
                        anchors.centerIn:parent
                        font.family:"SF Pro Display"
                        font.pixelSize:Math.round(parent.height*.82);font.weight:Font.Bold
                        text:"ϟ"
                        style:Text.Outline
                        styleColor:"#141618"
                        color:"white"
                    }
                }
                Rectangle {
                    width:Math.max(2,Math.round(2.4*banner.unit));height:parent.height*.42
                    anchors.right:parent.right
                    anchors.verticalCenter:parent.verticalCenter
                    radius:width/2
                    color:"#dcdee5"
                }
            }
        }
    }
}
