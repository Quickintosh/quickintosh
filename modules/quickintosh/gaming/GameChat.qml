pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.services
import qs.components

FocusScope {
    id:room
    required property var flow
    readonly property var person:flow.contact
    readonly property bool replies:flow.mode==="quick"
    readonly property bool writing:!!flow.entry?.alongside
    readonly property var page:flow.sheet
    readonly property var social:flow.community
    readonly property var messages:flow.snapshot.conversation===flow.contactId ? flow.snapshot.messages : []
    readonly property var prefs:SettingsPreferences.accessibility
    readonly property real grid:Math.min(width/1600,height/900)
    readonly property real unit:Math.max(.70,grid)*Math.min(1.4,prefs.textScale)
    readonly property int margin:Math.round(width*.058)
    readonly property bool compact:width<850*unit || height<560*unit
    property real enter:0
    property bool following:true
    Accessible.role:Accessible.Dialog
    Accessible.name:flow.title(person)
    focus:true
    function navigate(code) {
        if(code===1){flow.back();return}
        if(replies){
            if(code===2)flow.editReply()
            else if(code===0 || code===11 || code===12)page.navigate(code)
            return
        }
        if(code===0)flow.press("message")
        if(code===2)flow.open("quick")
        if(code===3)flow.viewContact()
        if(code===11 || code===12 || code===9 || code===10){
            const amount=code<11 ? scroll.height*.86:70*unit
            scroll.contentY=Math.max(0,Math.min(scroll.contentHeight-scroll.height,scroll.contentY+((code===11 || code===9)?-amount:amount)))
            following=scroll.atYEnd
        }
    }
    function scrollToNewest(){if(following)scroll.contentY=Math.max(0,scroll.contentHeight-scroll.height)}
    onMessagesChanged:Qt.callLater(room.scrollToNewest)
    Keys.onPressed:event=>{
        let key=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_X,Qt.Key_Y,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,
                   Qt.Key_O,Qt.Key_I,Qt.Key_PageUp,Qt.Key_PageDown,Qt.Key_Up,Qt.Key_Down].indexOf(event.key)
        if(event.key===Qt.Key_F)key=2
        if(event.key===Qt.Key_S)key=3
        if(event.key===Qt.Key_Q)key=9
        if(event.key===Qt.Key_E)key=10
        if(key!==-1 && (key>=9 || !event.isAutoRepeat))navigate(key)
        if(event.key===Qt.Key_Enter || event.key===Qt.Key_Space)navigate(0)
        event.accepted=true
    }
    NumberAnimation on enter {from:0;to:1;duration:GameMotion.duration(390);easing.type:Easing.OutCubic}
    component Words:Text {
        color:"#f6f8ff"
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(18*room.unit)
        textFormat:Text.PlainText
        elide:Text.ElideRight
    }
    Rectangle {anchors.fill:parent;color:"#080c14"}
    Image {
        anchors.fill:parent
        source:GameImages.landscape(room.flow.localRecent,true)
        fillMode:Image.PreserveAspectCrop
        sourceSize:Qt.size(Math.min(1920,room.width),0)
        asynchronous:true;opacity:.78
    }
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            orientation:Gradient.Horizontal
            GradientStop {position:0;color:room.compact || room.writing?"#df080f19":"#54060a12"}
            GradientStop {position:.42;color:room.compact || room.writing?"#df080f19":"#79080b14"}
            GradientStop {position:.66;color:"#db080b14"}
            GradientStop {position:1;color:"#f8080b14"}
        }
    }
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            GradientStop {position:0;color:"#ce080d16"}
            GradientStop {position:.27;color:"#00080e16"}
            GradientStop {position:.72;color:"#14070e17"}
            GradientStop {position:1;color:"#f4070d16"}
        }
    }
    GameBrand {
        visible:!room.compact
        anchors {left:parent.left;leftMargin:room.margin;top:parent.top;topMargin:room.height*.055}
        size:Math.round(34*room.unit)
        ink:"white"
    }
    Row {
        visible:!room.compact
        anchors {right:parent.right;rightMargin:room.margin;top:parent.top;topMargin:room.height*.048}
        spacing:23*room.unit
        SystemClock {id:clock;precision:SystemClock.Minutes}
        GameSymbol {
            size:Math.round(28*room.unit)
            anchors.verticalCenter:parent.verticalCenter
            iconName:"game"
        }
        Words {
            font.weight:Font.DemiBold
            font.pixelSize:Math.round(23*room.unit)
            text:GamePresentation.time(clock.date)
            anchors.verticalCenter:parent.verticalCenter
        }
        GameAvatar {
            width:Math.round(44*room.unit)
            icon:room.flow.person.avatar || "game"
            picture:room.flow.person.picture || ""
            presence:room.flow.disconnected?"off":room.flow.person.status || ""
        }
    }
    ColumnLayout {
        width:room.writing ? room.width*.375 : room.compact?room.width-2*room.margin:Math.min(room.width*.55,520*room.unit)
        anchors {right:room.writing?undefined:parent.right;rightMargin:room.margin;left:room.writing?parent.left:undefined;leftMargin:room.margin
                 top:parent.top;topMargin:room.compact?room.height*.045:Math.max(room.height*.16,room.height*.048+65*room.unit);
                 bottom:footer.top;bottomMargin:room.height*.045}
        opacity:room.enter
        transform:Translate {y:(1-room.enter)*15}
        spacing:Math.round(15*room.unit)
        RowLayout {
            spacing:Math.round(16*room.unit)
            GameAvatar {
                Layout.preferredWidth:Math.round(70*room.unit)
                Layout.preferredHeight:Layout.preferredWidth
                icon:room.person?.profile.avatar || "game"
                picture:room.person?.picture || ""
                presence:room.flow.presence(room.person)
            }
            ColumnLayout {
                spacing:1
                Layout.fillWidth:true
                Words {
                    Layout.fillWidth:true
                    text:room.flow.title(room.person)
                    font.family:"SF Pro Display";font.weight:Font.DemiBold
                    font.pixelSize:Math.round(29*room.unit)
                }
                Words {
                    Layout.fillWidth:true
                    text:room.flow.subtitle(room.person);color:"#c9d2e1"
                    font.pixelSize:Math.round(18*room.unit)
                }
            }
            Rectangle {
                implicitWidth:Math.round(44*room.unit)
                implicitHeight:implicitWidth
                color:hover.hovered?"#4bffffff":"#22ffffff"
                radius:height/2
                Accessible.role:Accessible.Button
                Accessible.name:I18n.tr("View profile")
                Accessible.onPressAction:room.navigate(3)
                HoverHandler {id:hover;cursorShape:Qt.PointingHandCursor}
                TapHandler {onTapped:room.navigate(3)}
                GameSymbol {
                    anchors.centerIn:parent
                    iconName:"user"
                    size:Math.round(23*room.unit)
                }
            }
        }
        Rectangle {Layout.fillWidth:true;implicitHeight:1;color:"#28ffffff"}
        Words {
            visible:room.replies
            Layout.fillWidth:true
            text:I18n.tr("Quick replies")
            font.weight:Font.DemiBold
            font.pixelSize:Math.round(24*room.unit)
        }
        GameSplitList {
            visible:room.replies
            Layout.fillWidth:true
            Layout.fillHeight:true
            factor:room.unit
            marked:true
            chosen:room.page.index
            model:room.replies?room.page.rows:[]
            line:Math.max(52,Math.min(64,height/(6*factor)-5))
            onPicked:i=>room.page.command(i,0)
            onOptions:i=>{room.page.index=i;room.flow.editReply()}
        }
        Flickable {
            id:scroll
            visible:!room.replies
            Layout.fillWidth:true
            Layout.fillHeight:true
            clip:true
            contentHeight:messagesColumn.implicitHeight
            boundsBehavior:Flickable.StopAtBounds
            onMovementEnded:room.following=atYEnd
            onContentHeightChanged:Qt.callLater(room.scrollToNewest)
            onHeightChanged:Qt.callLater(room.scrollToNewest)
            Column {
                id:messagesColumn
                width:scroll.width
                spacing:Math.round(13*room.unit)
                y:Math.max(0,scroll.height-implicitHeight)
                Repeater {
                    model:room.messages
                    delegate:Item {
                        id:line
                        required property var modelData
                        readonly property bool me:!!modelData.mine
                        width:messagesColumn.width
                        height:box.height+stamp.height+5*room.unit
                        Rectangle {
                            id:box
                            anchors.right:line.me?parent.right:undefined
                            width:Math.min(line.width*.84,Math.ceil(words.implicitWidth+34*room.unit))
                            height:Math.ceil(words.implicitHeight+21*room.unit)
                            radius:Math.round(Math.min(height/2,20*room.unit))
                            color:line.me?"#f1f4fc":"#313949"
                            Words {
                                id:words
                                anchors.centerIn:parent
                                text:line.modelData.message
                                width:Math.max(1,parent.width-32*room.unit)
                                wrapMode:Text.Wrap
                                elide:Text.ElideNone
                                color:line.me?"#131c29":"white"
                            }
                        }
                        Words {
                            id:stamp
                            width:parent.width
                            anchors.bottom:parent.bottom
                            color:"#c6cdda"
                            horizontalAlignment:line.me?Text.AlignRight:Text.AlignLeft
                            font.pixelSize:Math.round(13*room.unit)
                            readonly property date sent:new Date(line.modelData.date*1000)
                            text:[sent.toDateString()===clock.date.toDateString()?GamePresentation.time(sent):room.social.date(line.modelData.date),line.me?I18n.tr(line.modelData.queued?"Queued":line.modelData.delivered?"Delivered":"Sent"):""].filter(Boolean).join("   ·   ")
                        }
                    }
                }
            }
        }
        Words {
            visible:!!text && !room.replies
            Layout.fillWidth:true
            text:room.social.error?room.social.reason(room.social.error):room.person?.online?"":I18n.tr("Messages will be sent when you’re both online.")
            wrapMode:Text.Wrap
            color:"#d5dce7"
            font.pixelSize:Math.round(15*room.unit)
        }
        Rectangle {
            Layout.fillWidth:true
            visible:!room.replies && !room.writing
            Layout.preferredHeight:Math.round(64*room.unit)
            radius:height/2
            color:"#20ffffff";border.color:"white";border.width:2*room.unit
            Accessible.role:Accessible.Button
            Accessible.name:I18n.tr("Write message")
            TapHandler {onTapped:room.navigate(0)}
            Words {
                anchors {left:keyIcon.right;leftMargin:15*room.unit;verticalCenter:parent.verticalCenter;right:send.left;rightMargin:16*room.unit}
                text:room.flow.draft || I18n.tr("Write message")
            }
            GameSymbol {
                id:keyIcon
                anchors.left:parent.left;anchors.leftMargin:21*room.unit;anchors.verticalCenter:parent.verticalCenter
                iconName:"text";size:Math.round(23*room.unit)
            }
            GameSymbol {
                id:send
                anchors.right:parent.right;anchors.rightMargin:21*room.unit;anchors.verticalCenter:parent.verticalCenter
                iconName:"send";size:Math.round(21*room.unit)
            }
        }
    }
    Row {
        id:footer
        visible:!room.writing
        anchors {right:parent.right;rightMargin:room.margin;bottom:parent.bottom;bottomMargin:room.height*.053}
        spacing:Math.round(28*room.unit)
        ControllerPrompt {action:1;caption:I18n.tr("Back");factor:room.unit*1.1;foreground:"white";actionable:true;onActivated:room.navigate(1)}
        ControllerPrompt {action:0;caption:I18n.tr(room.replies?"Select":"Write");factor:room.unit*1.1;foreground:"white";prominent:true;actionable:true;onActivated:room.navigate(0)}
    }
    Row {
        visible:!room.writing
        anchors.left:parent.left;anchors.leftMargin:room.margin;anchors.verticalCenter:footer.verticalCenter
        spacing:Math.round(30*room.unit)
        readonly property real roomLeft:Math.max(0,footer.x-room.margin-10*room.unit)
        ControllerPrompt {
            action:2;caption:I18n.tr(room.replies?"Edit reply":"Quick replies");factor:room.unit*1.1;foreground:"white";actionable:true;onActivated:room.navigate(2)
            width:Math.min(implicitWidth,parent.roomLeft)
        }
        ControllerPrompt {
            visible:!room.replies && parent.roomLeft>implicitWidth+parent.children[0].width+parent.spacing
            action:3;caption:I18n.tr("View profile");factor:room.unit*1.1;foreground:"white";actionable:true;onActivated:room.navigate(3)
        }
    }
}
