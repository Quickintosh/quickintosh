pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.services

Rectangle {
    id: gallery
    required property var images
    required property string title
    property int index: 0
    readonly property real factor: SettingsPreferences.accessibility.textScale
    signal dismissed()
    radius: 24
    color: "#101116"
    focus: true
    function show(position) {if(images.length)index=(position+images.length)%images.length}
    function navigate(code) {
        if(code===1)dismissed()
        if(code===13 || code===9 || code===11)show(index-1)
        if([0,10,12,14].includes(code))show(index+1)
    }
    Keys.onPressed: event=>{
        const value=({[Qt.Key_Escape]:1,[Qt.Key_Left]:13,[Qt.Key_Right]:14,[Qt.Key_Space]:0})[event.key]
        if(value!==undefined){
            event.accepted=true
            if(!event.isAutoRepeat || value>=11)navigate(value)
        }
    }
    MouseArea {anchors.fill:parent}
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 12
        RowLayout {
            Layout.fillWidth: true
            GameOptionButton {text:I18n.tr("Back");round:true;prominent:Theme.isLight;onClicked:gallery.dismissed()}
            Text {
                text: gallery.title
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                font.family: "SF Pro Display"
                font.pixelSize: Math.round(20*gallery.factor)
                font.weight: Font.DemiBold
                textFormat: Text.PlainText
                color: "white"
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
            }
            Text {
                text: (gallery.index+1)+" / "+gallery.images.length
                font.family: "SF Pro Text"
                font.pixelSize: Math.round(15*gallery.factor)
                color: "#ddffffff"
            }
        }
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 0
            Repeater {
                model: gallery.images
                Image {
                    required property int index
                    required property string modelData
                    anchors.fill: parent
                    opacity: gallery.index===index && status===Image.Ready ? 1 : 0
                    Behavior on opacity { NumberAnimation {duration:GameMotion.duration(205);easing.type:Easing.OutCubic} }
                    fillMode: Image.PreserveAspectFit
                    asynchronous: true
                    sourceSize: Qt.size(1920,1080)
                    source: modelData
                    Accessible.name: gallery.title+"  "+(index+1)
                    Accessible.ignored: gallery.index!==index
                }
            }
            TapHandler {onTapped: point=>gallery.navigate(point.position.x<parent.width/2 ? 13:14)}
        }
        RowLayout {
            Layout.alignment: Qt.AlignHCenter
            spacing: 12
            GameOptionButton {text:I18n.tr("Previous");onClicked:gallery.navigate(13);prominent:Theme.isLight;round:true}
            Repeater {
                model: gallery.images
                Rectangle {
                    required property int index
                    height: 7
                    width: index===gallery.index ? 18 : 7
                    radius: height/2
                    color: index===gallery.index ? "white" : "#50ffffff"
                    Behavior on width {NumberAnimation {duration:GameMotion.duration(175)}}
                }
            }
            GameOptionButton {text:I18n.tr("Next");onClicked:gallery.navigate(14);prominent:Theme.isLight;round:true}
        }
    }
}
