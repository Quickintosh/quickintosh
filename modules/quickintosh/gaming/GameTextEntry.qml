pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import qs.services
import qs.components

// Inline keyboard on the same exclusive surface. A canceled edit never
// writes to the model and links are never forwarded to an external browser.
FocusScope {
    id: form
    required property string title
    property string initial:""
    property bool inset:true
    readonly property bool consoleForm:true
    property bool cinematic:false
    property bool conversation:false
    property bool showGames:false
    property var relatedGames:[]
    property string relatedTitle:""
    property string wordmark:""
    property string gameName:""
    property color tint:"#143958"
    readonly property bool wide:width>=930*unit && height>=505*unit
    readonly property bool split:wide && cinematic
    readonly property bool alongside:wide && conversation
    readonly property bool preview:wide && showGames
    readonly property real side:Math.round(width*.058)
    readonly property bool banner:!alongside && inset && !!context && height>530*unit
    readonly property real topSpace:banner?height*.138:height*.04
    readonly property real usable:height*.86-topSpace
    readonly property real typeScale:Math.min(unit,height/570)
    readonly property real footerScale:Math.min(unit*1.073,width/870)
    readonly property string value:keepWhitespace?field.text:field.text.trim()
    property string validationError:""
    readonly property bool canSubmit:!validationError && (allowEmpty || value.length>0)
    property bool secret:false
    property bool reveal:false
    property string acceptLabel:I18n.tr("Done")
    property string scene:""
    property string fieldIcon:"search"
    property bool nameForm:false
    readonly property var board:keys
    readonly property bool solid:SettingsPreferences.accessibility.increaseContrast || SettingsPreferences.accessibility.reduceTransparency
    property string context:""
    property string placeholder:""
    property int limit:256
    property bool allowEmpty:false
    property bool multiline:false
    property bool keepWhitespace:false
    readonly property var field:multiline?lines:input
    property bool lowercase:false
    readonly property real unit:Math.min(1.8,Math.max(.76,Math.min(width/1300,height/750)))*Math.min(SettingsPreferences.accessibility.textScale,1.35)
    signal accepted(string value)
    signal canceled()
    focus:true
    Accessible.name:title
    Accessible.role:Accessible.Dialog
    function submit() {
        if(canSubmit)accepted(value)
    }
    function navigate(button) {
        if(button===1)canceled()
        else if(button===8 && secret)reveal=!reveal
        else if(button===8)field.paste()
        else keys.navigate(button)
    }
    onActiveFocusChanged:if(!activeFocus)reveal=false
    Timer {running:form.reveal;interval:4500;onTriggered:form.reveal=false}
    Keys.onEscapePressed:canceled()
    Rectangle {anchors.fill:parent;visible:!form.alongside;color:"#10151e"}
    Loader {
        anchors.fill:parent
        active:!form.solid && !form.alongside
        sourceComponent:form.split?cinema:ambient
    }
    Component {
        id:ambient
        GameAtmosphere {
            picture:GameImages.enabled?form.scene:""
            base:form.tint
            amount:.72
            Rectangle {anchors.fill:parent;color:"#45030812"}
        }
    }
    Component {
        id:cinema
        GameSceneBackground {
            picture:GameImages.enabled?form.scene:""
            motion:GameMotion.scale>0
            end:1;leftEdge:.71;rightEdge:true;mass:.91
            Rectangle {anchors.fill:parent;color:"#7107080e"}
        }
    }
    property real entrance:0
    NumberAnimation on entrance {
        from:0;to:1;duration:GameMotion.duration(310)
        easing.type:Easing.OutCubic
    }
    MouseArea {anchors.fill:parent;onClicked:form.canceled()}
    Row {
        visible:form.banner
        x:form.side;y:form.height*.065
        spacing:13*form.unit
        GameSymbol {iconName:"chevron-down";rotation:90;size:20*form.unit;anchors.verticalCenter:parent.verticalCenter}
        Label {text:form.context;color:"white";font.pixelSize:19*form.unit;font.family:"SF Pro Text"}
        TapHandler {onTapped:form.canceled()}
    }
    SystemClock {id:clock;precision:SystemClock.Minutes}
    Row {
        visible:form.banner
        anchors.right:parent.right;anchors.rightMargin:form.side
        y:form.height*.065
        spacing:10*form.unit
        GameSymbol {
            visible:!!form.gameName
            iconName:"game"
            size:Math.round(20*form.unit)
            anchors.verticalCenter:parent.verticalCenter
        }
        Label {
            width:Math.min(implicitWidth,form.width*.37)
            text:form.gameName || GamePresentation.time(clock.date)
            textFormat:Text.PlainText
            color:"#edf1f8"
            font.family:"SF Pro Text"
            font.pixelSize:Math.round(19*form.unit)
            elide:Text.ElideRight
        }
    }
    Column {
        x:form.side
        y:Math.max(form.topSpace,Math.min(form.height*.20,(form.height-height)/2))
        width:form.width*.36
        visible:form.split
        opacity:form.entrance
        spacing:Math.round(form.height*.064)
        Image {
            visible:status===Image.Ready
            source:form.split && !form.solid ? form.wordmark:""
            width:form.width*.253
            height:form.height*.174
            fillMode:Image.PreserveAspectFit
            horizontalAlignment:Image.AlignLeft
            sourceSize:Qt.size(Math.round(width*1.5),0)
            asynchronous:true
        }
        Label {
            width:parent.width
            text:form.title
            textFormat:Text.PlainText
            color:"white"
            font.family:"SF Pro Display"
            font.pixelSize:Math.round(41*form.unit)
            font.weight:Font.DemiBold
            font.letterSpacing:-1*form.unit
            wrapMode:Text.Wrap
            maximumLineCount:3
            elide:Text.ElideRight
        }
    }
    ColumnLayout {
        id:body
        width:Math.round(form.split?form.width*.477:form.alongside?form.width*.45:form.preview?form.width*.452:
                         Math.min(form.width*.86,form.height*1.072,1550))
        x:form.split || form.alongside ? form.width-form.side-width:
          form.preview ? form.side:Math.round((form.width-width)/2)
        y:Math.max(form.topSpace,Math.round(form.height*(form.split || form.alongside?.495:.481)-height/2))
        opacity:form.entrance
        transform:Translate {y:(1-form.entrance)*14}
        spacing:Math.round(Math.min(form.height*.028,22*form.typeScale))
        Label {
            visible:!form.split && !form.alongside
            Layout.fillWidth:true
            text:form.title
            textFormat:Text.PlainText
            elide:Text.ElideRight
            color:"white";font.family:"SF Pro Display"
            font.pixelSize:Math.round(39*form.typeScale);font.weight:Font.DemiBold
            font.letterSpacing:-.75*form.typeScale
        }
        TextField {
            id:input
            visible:!form.multiline
            Layout.fillWidth:true
            Layout.preferredHeight:Math.round(Math.min(form.height*.094,62*form.typeScale))
            color:"white";font.family:"SF Pro Text";font.pixelSize:Math.round(21*form.typeScale)
            leftPadding:Math.round(55*form.typeScale);rightPadding:leftPadding
            echoMode:form.secret && !form.reveal?TextInput.Password:TextInput.Normal
            inputMethodHints:form.secret?Qt.ImhHiddenText | Qt.ImhSensitiveData | Qt.ImhNoPredictiveText | Qt.ImhNoAutoUppercase:Qt.ImhNone
            passwordMaskDelay:0
            GameSymbol {
                iconName:form.secret?"locked":form.fieldIcon
                x:18*form.unit;anchors.verticalCenter:parent.verticalCenter
                size:Math.round(21*form.unit)
            }
            GameSymbol {
                visible:input.length>0;iconName:form.secret?(form.reveal?"eye-off":"eye"):"delete"
                anchors.right:parent.right;anchors.rightMargin:18*form.unit;anchors.verticalCenter:parent.verticalCenter
                size:Math.round(22*form.unit)
                TapHandler {onTapped:form.secret?form.navigate(8):keys.erase()}
            }
            placeholderText:form.placeholder;placeholderTextColor:"#abb8cf"
            maximumLength:form.limit
            text:form.initial
            Accessible.name:form.title
            selectByMouse:!form.secret
            focus:!form.multiline
            onAccepted:form.submit()
            Keys.onEscapePressed:form.canceled()
            background:Rectangle {
                radius:17*form.unit
                color:form.solid?"#303a4c":"#39000000"
                border.color:form.solid?"white":"#78ffffff"
                border.width:form.solid?2:1
            }
        }
        ScrollView {
            visible:form.multiline
            Layout.fillWidth:true
            Layout.preferredHeight:Math.round(Math.min(form.height*.158,119*form.typeScale))
            ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
            TextArea {
                id:lines
                text:form.multiline?form.initial:""
                textFormat:TextEdit.PlainText
                wrapMode:TextEdit.WrapAnywhere
                placeholderText:form.placeholder
                placeholderTextColor:"#abb8cf"
                color:"white";font.family:"SF Pro Text";font.pixelSize:Math.round(20*form.unit)
                Accessible.name:form.title
                selectByMouse:true
                focus:form.multiline
                padding:14*form.unit
                Keys.onEscapePressed:form.canceled()
                Keys.onPressed:event=>{
                    if((event.key===Qt.Key_Return || event.key===Qt.Key_Enter) && event.modifiers & Qt.ControlModifier) {
                        event.accepted=true
                        if(!event.isAutoRepeat)form.submit()
                    }
                }
                onTextChanged:if(text.length>form.limit)remove(form.limit,text.length)
                background:Rectangle {
                    radius:17*form.unit
                    color:form.solid?"#303a4c":"#39000000"
                    border.color:form.solid?"white":"#78ffffff"
                    border.width:form.solid?2:1
                }
            }
        }
        GameKeys {
            id:keys
            preferLower:form.lowercase
            preserveCase:form.secret || form.lowercase
            Layout.fillWidth:true
            field:form.field
            consoleForm:true
            submitEnabled:form.canSubmit
            acceptLabel:form.acceptLabel
            multiline:form.multiline
            readonly property real room:Math.max(0,form.usable-(
                (form.split || form.alongside?0:58*form.typeScale+body.spacing)
                +(form.multiline?form.height*.158:form.height*.094)+body.spacing))
            keyHeight:Math.floor(Math.max(20,Math.min(room/(rowCount*1.15),width*(form.split || form.alongside || form.preview?.084:.069),118)))
            dark:true
            onDone:form.submit()
        }
    }
    Label {
        x:body.x
        y:Math.min(body.y+body.height+8*form.typeScale,form.height*.875-height)
        width:body.width
        visible:!!form.validationError
        text:form.validationError
        textFormat:Text.PlainText
        color:form.solid?"white":"#ffcebd"
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(18*form.typeScale)
        wrapMode:Text.Wrap
        maximumLineCount:2
        elide:Text.ElideRight
    }
    Column {
        id:matches
        visible:form.preview
        x:form.width*.58
        width:form.width-form.side-x
        anchors.verticalCenter:parent.verticalCenter
        spacing:Math.round(18*form.unit)
        opacity:form.entrance
        Label {
            width:parent.width
            text:form.relatedTitle
            font.family:"SF Pro Display";font.weight:Font.DemiBold
            font.pixelSize:Math.round(24*form.unit)
            color:"white";elide:Text.ElideRight
        }
        Repeater {
            model:form.preview?form.relatedGames.slice(0,form.height<660*form.unit?2:3):[]
            RowLayout {
                id:matchRow
                required property var modelData
                width:matches.width
                spacing:Math.round(19*form.unit)
                GameCover {
                    Layout.preferredWidth:Math.round(Math.min(form.width*.152,form.height*.245))
                    Layout.preferredHeight:Math.round(Layout.preferredWidth*.563)
                    picture:matchRow.modelData.capsule || GameImages.landscape(matchRow.modelData) ||
                            (matchRow.modelData.cover?matchRow.modelData.image:"") || ""
                    symbol:"game"
                }
                ColumnLayout {
                    spacing:Math.round(6*form.unit)
                    Layout.fillWidth:true
                    Label {
                        text:matchRow.modelData.name
                        textFormat:Text.PlainText
                        Layout.fillWidth:true
                        font.family:"SF Pro Text";font.pixelSize:Math.round(21*form.unit);font.weight:Font.DemiBold
                        color:"white";elide:Text.ElideRight
                    }
                    Label {
                        Layout.fillWidth:true
                        visible:!!text
                        text:matchRow.modelData.origin?.launcher || ""
                        textFormat:Text.PlainText
                        font.family:"SF Pro Text";font.pixelSize:Math.round(17*form.unit)
                        color:"#d4dbe6";elide:Text.ElideRight
                    }
                }
            }
        }
    }
    Row {
        visible:form.width>=790*form.unit
        anchors.left:parent.left;anchors.leftMargin:form.width*.058
        anchors.bottom:parent.bottom;anchors.bottomMargin:form.height*.052
        spacing:30*form.unit
        ControllerPrompt {factor:form.footerScale;action:2;keyboardSymbol:"⌫";caption:I18n.tr("Erase letter");foreground:"white";actionable:true;onActivated:keys.erase()}
        ControllerPrompt {visible:form.secret || form.nameForm || !pasteHint.visible;factor:form.footerScale;action:3;keyboardSymbol:"⇧";caption:I18n.tr("Shift");foreground:"white";actionable:true;onActivated:form.navigate(3)}
        ControllerPrompt {visible:form.secret && !keyboard && form.width>=1190*form.unit;factor:form.footerScale;action:4;caption:I18n.tr("Symbols");foreground:"white";actionable:true;onActivated:form.navigate(4)}
        ControllerPrompt {id:pasteHint;visible:!form.secret && !form.nameForm && !!symbol;factor:form.footerScale;action:8;keyboardSymbol:"Ctrl+V";caption:I18n.tr("Paste");foreground:"white";actionable:true;onActivated:form.field.paste()}
    }
    Row {
        anchors.right:parent.right;anchors.rightMargin:form.width*.058
        anchors.bottom:parent.bottom;anchors.bottomMargin:form.height*.052
        spacing:30*form.unit
        ControllerPrompt {factor:form.footerScale;action:1;caption:I18n.tr("Back");foreground:"white";actionable:true;onActivated:form.canceled()}
        ControllerPrompt {
            factor:form.footerScale
            action:form.nameForm && !keyboard ? 0:6
            keyboardSymbol:form.multiline?"Ctrl+↵":"↵"
            prominent:true
            opacity:action===6 && !form.canSubmit?.56:1
            caption:action===0 && keys.activeKey!=="✓" ? I18n.tr("Type character") : form.acceptLabel
            foreground:"white";actionable:true;onActivated:form.navigate(action)
        }
    }
    Component.onCompleted:{field.forceActiveFocus();field.cursorPosition=field.text.length}
}
