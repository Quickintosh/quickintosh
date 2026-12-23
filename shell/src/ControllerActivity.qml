pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import qs.services
import qs.components

Item {
    id: card
    required property var activity
    readonly property var device: Controllers.devices.find(p=>p.id===activity?.device)
    readonly property real wantH: content.implicitHeight+8
    implicitHeight: wantH
    implicitWidth: 424
    signal dismissed()
    component Chip: Button {
        id: action
        padding: 7
        implicitHeight: Math.max(33,contentItem.implicitHeight+12)
        hoverEnabled: true
        Accessible.name: text
        background:Rectangle {
            radius:11
            border.color:SettingsPreferences.accessibility.increaseContrast ? "white":"transparent"
            color:action.down ? "#616167" : action.hovered ? "#414146" : "#29292c"
        }
        contentItem:Text {
            text:action.text
            textFormat:Text.PlainText
            color:"white"
            elide:Text.ElideRight
            horizontalAlignment:Text.AlignHCenter
            verticalAlignment:Text.AlignVCenter
            font.weight:Font.Medium
            font.family:"SF Pro Text"
            font.pixelSize: 12*SettingsPreferences.accessibility.textScale
        }
    }
    ColumnLayout {
        id:content
        anchors.fill:parent
        anchors.margins:4
        spacing:8
        ControllerBanner {
            Layout.fillWidth:true
            Layout.preferredHeight:implicitHeight
            activity:card.activity
            expanded:true
        }
        RowLayout {
            Layout.fillWidth:true
            spacing:8
            Chip {
                visible:Controllers.quickAllowed(card.device) && Controllers.canIdentify(card.device)
                Layout.fillWidth:true
                text:I18n.tr("Identify")
                onClicked:Controllers.identify(card.device)
            }
            Chip {
                visible:Controllers.quickAllowed(card.device) && Controllers.profiles.length>0
                Layout.fillWidth:true
                Layout.maximumWidth: 159
                text:Controllers.named(card.device?.profile)+"  ›"
                Accessible.name:I18n.tr("Next profile")+" · "+text
                onClicked: {
                    const i=Controllers.profiles.findIndex(p=>p.id===card.device?.override)
                    Controllers.quickProfile(card.device,(i+2)%(Controllers.profiles.length+1))
                }
            }
            Chip {
                Layout.fillWidth:true
                text:I18n.tr(card.device?.mapped===false && !card.device?.conflict ? "Set up":"Settings")
                onClicked:{
                    const target=card.device
                    card.dismissed()
                    Controllers.inspect(target,target?.mapped===false && !target.conflict)
                }
            }
        }
    }
}
