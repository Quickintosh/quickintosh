pragma ComponentBehavior: Bound
import QtQuick
import qs.services
import qs.components

FocusScope {
    id:screen
    required property var hub
    readonly property var social:hub.community
    readonly property var browser:social.host.browser
    readonly property var page:hub.sheet
    readonly property var profile:hub.person
    readonly property string mode:hub.mode
    readonly property bool chooser:mode==="profiles"
    readonly property bool images:mode==="avatar" || mode==="background"
    readonly property bool deleting:mode==="removeProfile"
    readonly property real scaleUnit:Math.min(width/1600,height/900)
    readonly property real unit:Math.max(.68,scaleUnit)*Math.min(1.4,SettingsPreferences.accessibility.textScale)
    readonly property real side:width*.0575
    readonly property bool small:height<685*unit || width<1160*unit
    readonly property bool desktop:!!browser && !browser.editing && !browser.settingsOpen
    readonly property string heading:social.signingIn && social.firstPlayer ? I18n.tr("Welcome to QuickGaming") : I18n.tr(({profile:"Edit profile",profiles:"Who’s playing?",privacy:"Privacy",
        avatar:"Profile picture",background:"Profile background",removeProfile:"Remove this profile?"})[mode] || "My profile")
    readonly property string description:social.error?social.reason(social.error):deleting?
        I18n.tr("This deletes local contacts, messages and activity. Games and original files stay on this device."):
        page.selected?.disabled && page.selected?.detail?page.selected.detail:
        mode==="avatar"?I18n.tr("Photos stay on this device."):
        mode==="privacy"?I18n.tr("Only accepted friends can see what you share."):
        mode==="background"?!GameImages.enabled?I18n.tr("Backgrounds are off with your accessibility settings."):
        I18n.tr("Choose a local picture for your profile."):I18n.tr("Your friends see your name and bio when you connect.")
    readonly property var portraits:gallery.item
    readonly property bool singlePortrait:mode==="avatar" && !!portraits && !portraits.tiles.length
    readonly property bool centered:chooser || singlePortrait
    readonly property string selectedPicture:images && portraits?.candidate || ""
    readonly property var available:chooser?page.rows:[]
    readonly property bool solid:SettingsPreferences.accessibility.increaseContrast || SettingsPreferences.accessibility.reduceTransparency
    Accessible.role:Accessible.Pane
    Accessible.name:heading
    function headerInput(b){
        return desktop && !social.signingIn && !images && !chooser && !social.busy && header.navigate(b,page.index<=0)
    }
    function navigate(code) {
        if(code===1){hub.back();return}
        if(code===5 && social.host.gameVisible){social.close();social.host.resume();return}
        if(social.busy || social.error)return
        if(images){portraits?.navigate(code);return}
        if(chooser) {
            if(code===13 || code===14 || code===11 || code===12)
                page.navigate(code===13 || code===11?11:12)
            else if(code===0)page.command(page.index,0)
            return
        }
        if(mode==="profile" && code===2){hub.press("address");return}
        page.navigate(code)
    }
    function changeSection(index){
        if(!desktop || social.busy || social.signingIn)return
        if(index===4){hub.stack=[];hub.go("home");return}
        social.close()
        browser.changeTab(index)
    }
    Keys.onPressed:event=>{
        Controllers.method="keyboard"
        let code=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_X,Qt.Key_Y,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,
            Qt.Key_O,Qt.Key_I,Qt.Key_Q,Qt.Key_E,Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].indexOf(event.key)
        if(event.key===Qt.Key_Enter || event.key===Qt.Key_Space)code=0
        if(event.key===Qt.Key_F)code=2
        if(event.key===Qt.Key_S)code=3
        if(code>=0 && (code>=11 || !event.isAutoRepeat))navigate(code)
        event.accepted=true
    }
    Component.onCompleted:forceActiveFocus()
    GameSceneBackground {
        id:scene
        motion:GameMotion.duration(1)>0
        picture:!GameImages.enabled?"":(screen.mode==="background"?screen.selectedPicture:"") ||
            screen.profile.background || GameImages.landscape(screen.hub.localRecent,true)
        end:1
        mass:.93
        leftEdge:.91
        rightEdge:true
        Rectangle {
            anchors.fill:parent
            color:screen.solid?"#080910":screen.mode==="background" && screen.selectedPicture?"#53070a12":"#a6080b15"
        }
    }
    component Label:Text {
        property int px:21
        font.family:px>=24?"SF Pro Display":"SF Pro Text"
        font.pixelSize:Math.round(px*screen.unit)
        color:"white"
        textFormat:Text.PlainText
        elide:Text.ElideRight
    }
    GameHeader {
        id:header
        visible:!screen.social.signingIn
        x:screen.side
        y:40*screen.scaleUnit
        width:parent.width-2*x
        height:implicitHeight
        scene:scene
        factor:screen.unit
        tabs:screen.desktop?screen.browser.tabs:[]
        current:4
        community:screen.social
        playing:!!screen.browser?.playing
        runningEntry:screen.browser?.runningEntry || null
        runningTitle:screen.browser?.runningTitle || ""
        runningCount:screen.social.host.running.games.length
        downloading:screen.social.host.commerce.working.length
        seeking:false
        solid:screen.solid
        ink:"white"
        onChange:index=>screen.changeSection(index)
        onCycle:next=>screen.changeSection(next?0:3)
        onSocial:screen.hub.back()
        onSettings:if(screen.desktop){screen.social.close();screen.browser.go(4)}
        onDownloads:{screen.social.close();screen.social.host.commerce.open("downloads")}
        onResume:{screen.social.close();screen.social.host.running.manage()}
        onFindGames:if(screen.desktop){screen.social.close();screen.browser.go(1);screen.browser.keyboard=true}
    }
    Item {
        id:content
        x:screen.side
        width:parent.width-2*x
        y:Math.max(158*screen.scaleUnit,header.y+header.height+19*screen.scaleUnit)
        height:Math.max(0,footer.y-y-22*screen.scaleUnit)
        Label {
            id:caption
            text:screen.heading
            px:screen.small?34:screen.chooser?52:45
            font.weight:Font.DemiBold
            font.letterSpacing:-1.3*screen.unit
            y:screen.chooser?Math.min(51*screen.scaleUnit,parent.height*.09):0
            horizontalAlignment:screen.centered?Text.AlignHCenter:Text.AlignLeft
            width:screen.centered?parent.width:details.width
            wrapMode:Text.Wrap
            maximumLineCount:2
        }
        Column {
            id:details
            visible:!screen.chooser
            x:screen.singlePortrait?(parent.width-width)/2:0
            y:caption.height+Math.min((screen.singlePortrait?38:66)*screen.scaleUnit,parent.height*.1)
            width:parent.width*(screen.small?.37:.395)
            spacing:Math.min(19*screen.unit,content.height*.03)
            GameAvatar {
                x:screen.singlePortrait?(parent.width-width)/2:0
                width:Math.round(Math.max(44,Math.min(189*screen.scaleUnit,content.height*(screen.small?.22:.31))))
                picture:screen.mode==="avatar" && screen.portraits?.selecting ? screen.selectedPicture : screen.profile.picture || ""
                presence:screen.hub.disconnected?"off":screen.profile.status || "available"
            }
            Label {
                width:parent.width
                horizontalAlignment:screen.singlePortrait?Text.AlignHCenter:Text.AlignLeft
                text:screen.hub.title(screen.profile)
                px:screen.small?29:37
                font.weight:Font.DemiBold
                font.letterSpacing:-.7*screen.unit
            }
            Label {
                width:parent.width
                visible:!screen.small && !screen.singlePortrait && !!text
                text:screen.profile.bio || ""
                px:18
                color:"#cad0df"
            }
            Label {
                width:screen.singlePortrait?parent.width:parent.width*.94
                horizontalAlignment:screen.singlePortrait?Text.AlignHCenter:Text.AlignLeft
                text:screen.description
                color:screen.social.error?"#ffb09a":"#d6dae5"
                wrapMode:Text.Wrap
                lineHeight:1.14
                maximumLineCount:screen.small?4:6
                px:screen.small?18:21
            }
        }
        Item {
            visible:!screen.chooser
            x:screen.singlePortrait?(parent.width-width)/2:parent.width-width
            width:parent.width*(screen.small?.59:.508)
            y:screen.singlePortrait?Math.min(details.y+details.height+20*screen.unit,parent.height-70*screen.unit):
                screen.images || screen.small?12*screen.scaleUnit:Math.min(67*screen.scaleUnit,parent.height*.1)
            height:parent.height-y
            Loader {
                id:gallery
                active:screen.images
                anchors.fill:parent
                sourceComponent:GamePortraits {hub:screen.hub;factor:screen.unit}
            }
            GameSplitList {
                id:settings
                visible:!screen.images && !screen.chooser
                anchors.fill:parent
                model:visible?screen.page.rows:[]
                factor:screen.unit
                line:Math.min(72,Math.max(56,Math.floor((height+spacing)/(Math.max(1,count)*factor))-5))
                preferences:true
                chosen:screen.page.index
                marked:true
                onPicked:i=>screen.page.command(i,0)
            }
        }
        ListView {
            id:people
            visible:screen.chooser
            height:Math.max(0,content.height-y)
            y:caption.y+caption.height+Math.min(77*screen.scaleUnit,content.height*.1)
            readonly property real tile:Math.min(content.width/(screen.small?4:5),Math.round(280*screen.unit))
            width:Math.min(parent.width,count*tile)
            anchors.horizontalCenter:parent.horizontalCenter
            boundsBehavior:Flickable.StopAtBounds
            orientation:ListView.Horizontal
            clip:true
            model:screen.available
            currentIndex:Math.min(count-1,screen.page.index)
            highlightMoveDuration:GameMotion.duration(295)
            delegate:Item {
                id:person
                required property int index
                required property var modelData
                width:people.tile
                height:people.height
                readonly property bool selected:index===screen.page.index
                enabled:!modelData.disabled
                opacity:enabled || selected || modelData.local?.id===screen.profile.id ? 1:.55
                Accessible.role:Accessible.Button
                Accessible.name:[modelData.label, modelData.value].filter(Boolean).join(" · ")
                Accessible.selected:selected
                Accessible.onPressAction:screen.page.command(index,0)
                TapHandler {onTapped:screen.page.command(person.index,0)}
                GameAvatar {
                    id:circle
                    anchors.horizontalCenter:parent.horizontalCenter
                    y:22*screen.scaleUnit
                    width:Math.max(1,Math.round(Math.min(parent.width*.72,parent.height*.56)))
                    visible:!!person.modelData.local
                    picture:person.modelData.picture || ""
                }
                Rectangle {
                    anchors.centerIn:circle
                    anchors.alignWhenCentered:false
                    width:circle.width
                    height:width
                    radius:width/2
                    visible:!circle.visible
                    color:"#1cffffff";border.color:"#4dffffff"
                    GameSymbol {iconName:"plus";size:Math.round(parent.width*.28);anchors.centerIn:parent}
                }
                Rectangle {
                    anchors.centerIn:circle
                    anchors.alignWhenCentered:false
                    visible:person.selected
                    width:circle.width+20*screen.scaleUnit
                    height:width
                    radius:width/2
                    color:"transparent";border.color:"white";border.width:Math.max(2,3*screen.scaleUnit)
                }
                Label {
                    id:name
                    width:parent.width-18*screen.unit
                    y:circle.y+circle.height+30*screen.scaleUnit
                    horizontalAlignment:Text.AlignHCenter
                    anchors.horizontalCenter:parent.horizontalCenter
                    text:person.modelData.label
                    font.weight:Font.DemiBold
                    px:screen.small?21:27
                }
                Label {
                    anchors.horizontalCenter:parent.horizontalCenter
                    y:name.y+name.height+6*screen.unit
                    text:person.modelData.value || ""
                    color:"#cdd3df";px:17
                }
            }
        }
        Label {
            visible:screen.chooser && !!text
            anchors.horizontalCenter:parent.horizontalCenter
            anchors.bottom:parent.bottom
            text:screen.social.error?screen.social.reason(screen.social.error):screen.hub.inGame?I18n.tr("Close games to switch profiles."):""
        }
    }
    component Hint:ControllerPrompt {
        foreground:"white"
        factor:screen.unit*1.12
        actionable:true
        onActivated:screen.navigate(action)
    }
    Item {
        id:footer
        x:screen.side
        y:parent.height-78*screen.scaleUnit
        width:parent.width-2*x
        Hint {action:2;caption:I18n.tr("My friend code");visible:screen.mode==="profile"}
        Row {
            anchors.right:parent.right
            spacing:35*screen.unit
            Hint {action:1;caption:I18n.tr(screen.social.signingIn && screen.chooser?"Exit QuickGaming":"Back")}
            Hint {action:0;caption:I18n.tr("Select");visible:!screen.social.error && !screen.page.selected?.disabled;prominent:true}
        }
    }
}
