pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import qs.services

// Indeterminate by design. Launchers do not report loading percentages.
// The compositor owns the transition to the application as soon as it appears.
GameLaunchScene {
    id: scene
    required property var entry
    required property bool preparing
    signal dismiss()
    signal review()
    property bool reviewable:false
    property string failureDetail:""
    property bool waiting:false
    property int selected:0
    property bool isolated: false
    readonly property var preferences: SettingsPreferences.accessibility
    function navigate(b) {
        if(b===1){dismiss();return}
        if(!failed)return
        if(b===0) {
            if(reviewable && selected===0)review()
            else dismiss()
        } else if(reviewable && (b===13 || b===14))selected=b===13?0:1
    }
    // Let the artwork and animated leaf carry the transition.
    caption:""
    name: entry?.name || ""
    backdrop: GameImages.opening(scene.entry)
    wordmark: preferences.gamingLogo && !preferences.increaseContrast ? entry?.logo || "" : ""
    leaf: Quickshell.shellDir+"/components/logo/quickintosh.png"
    simple: preferences.reduceTransparency || preferences.increaseContrast
    safe: GamePresentation.fraction
    motion: GameMotion.scale
    textScale: preferences.textScale
    Accessible.role: failed?Accessible.Dialog:Accessible.ProgressBar
    Accessible.name: name + " · " + (failed ? I18n.tr("The game couldn’t start") :
        waiting ? I18n.tr("Waiting for the game window…") : I18n.tr("Opening game…"))
    MouseArea {anchors.fill: parent}
    Timer {
        running: scene.visible && !scene.failed && !scene.waiting
        interval:4500
        onTriggered:scene.waiting=true
    }
    Loader {
        active:scene.failed
        anchors.horizontalCenter:parent.horizontalCenter
        y:scene.height*.5+41*scene.unit
        width:scene.width*.87*scene.safe
        sourceComponent:Column {
            spacing:19*scene.unit
            opacity:Math.min(1,scene.enter(115,470)*1.15)
            transform:Translate {y:(1-scene.enter(115,470))*30*scene.unit}
            Text {
                width:parent.width
                horizontalAlignment:Text.AlignHCenter
                text:I18n.tr("The game couldn’t start")
                color:"white"
                font.family:"SF Pro Display"
                font.pixelSize:Math.round(38*scene.textUnit)
                font.weight:Font.DemiBold
                minimumPixelSize:16
                fontSizeMode:Text.HorizontalFit
            }
            Text {
                width:parent.width
                horizontalAlignment:Text.AlignHCenter
                text:scene.failureDetail || I18n.tr("Check the launch options for %1.").arg(scene.name)
                wrapMode:Text.Wrap
                maximumLineCount:2
                textFormat:Text.PlainText
                elide:Text.ElideRight
                color:scene.simple?"white":"#d6d9de"
                font.family:"SF Pro Text"
                font.pixelSize:Math.max(13,Math.round(22*scene.textUnit))
            }
            Item {width:1;height:3*scene.unit}
            Row {
                anchors.horizontalCenter:parent.horizontalCenter
                spacing:16*scene.unit
                Repeater {
                    model:scene.reviewable?[I18n.tr(scene.entry?.streamKey?"Streaming settings":"Review launch options"),I18n.tr("Back to library")]:[I18n.tr("Back to library")]
                    delegate:Button {
                        id:choice
                        required property int index
                        required property string modelData
                        readonly property bool chosen:index===scene.selected
                        text:modelData
                        width:Math.min((scene.width*scene.safe*.86-16*scene.unit)/2,label.implicitWidth+58*scene.unit)
                        height:Math.round(65*scene.unit)
                        padding:12*scene.unit
                        focusPolicy:Qt.NoFocus
                        Accessible.selected:chosen
                        onClicked:{scene.selected=index;scene.navigate(0)}
                        background:Rectangle {
                            radius:height/2
                            color:choice.chosen?"#fafbff":scene.simple?"#172338":choice.hovered?"#45ffffff":"#2bffffff"
                            border.width:scene.simple?2:1
                            border.color:scene.simple?"white":"#33ffffff"
                            Behavior on color {ColorAnimation{duration:GameMotion.duration(160)}}
                        }
                        contentItem:Text {
                            id:label
                            text:choice.text
                            color:choice.chosen?"#12151e":"white"
                            font.family:"SF Pro Text"
                            font.pixelSize:Math.round(21*scene.textUnit)
                            font.weight:Font.DemiBold
                            horizontalAlignment:Text.AlignHCenter
                            verticalAlignment:Text.AlignVCenter
                            fontSizeMode:Text.HorizontalFit
                            minimumPixelSize:12
                            elide:Text.ElideRight
                        }
                        scale:down?.97:1
                        Behavior on scale {NumberAnimation {duration:GameMotion.duration(115)}}
                    }
                }
            }
        }
    }
    Row {
        visible:scene.failed || scene.waiting
        spacing:35*scene.unit
        anchors.bottom:parent.bottom
        anchors.right:parent.right
        anchors.rightMargin:scene.width*(1-scene.safe)/2+scene.unit*92
        anchors.bottomMargin:scene.height*(1-scene.safe)/2+scene.unit*51
        ControllerPrompt {
            factor:Math.max(.77,scene.textUnit)
            action:1;foreground:"white"
            caption:scene.failed?I18n.tr("Back"):I18n.tr(scene.preparing?"Cancel launch":"Stop waiting")
            actionable:true
            onActivated:scene.navigate(1)
        }
        ControllerPrompt {
            visible:scene.failed
            factor:Math.max(.77,scene.textUnit)
            action:0;foreground:"white"
            caption:I18n.tr("Select")
            actionable:true
            onActivated:scene.navigate(0)
        }
    }
}
