pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import qs.services
import qs.components

// Home, friend list, conversations and the local profile all use the same
// profile identity, connection state and observed foreground activity.
FocusScope {
    id:board
    required property var hub
    readonly property var page:hub.sheet
    readonly property var community:hub.community
    readonly property var browser:community.host.browser
    readonly property bool mine:hub.mode==="me"
    readonly property bool visiting:hub.visiting
    readonly property bool profile:mine || visiting
    readonly property bool panel:hub.mode==="friends" || !onTop
    readonly property bool messages:hub.mode==="conversations"
    readonly property bool home:hub.mode==="home"
    readonly property bool onTop:!!browser && !browser.editing && !browser.settingsOpen
    readonly property var person:hub.person
    readonly property var row:page.selected
    readonly property var friend:visiting?hub.contact:row?.player || null
    readonly property var identity:friend?.profile || person
    readonly property string displayName:friend?hub.title(friend):hub.title(person)
    readonly property string face:friend?friend.picture || "":person.picture || ""
    readonly property string presence:friend?hub.presence(friend):hub.disconnected?"off":person.status || "available"
    readonly property var recent:visiting ? (friend?.profile.recent || []).map(t=>({title:t})) : hub.snapshot.games || []
    readonly property var target:recent[hub.recentIndex]
    readonly property bool live:!!(friend?.online && friend.profile.game)
    readonly property string sharedTitle:live ? friend.profile.game : friend?.profile?.recent?.[0] || ""
    readonly property var currentGame:sharedTitle ?
        hub.sharedGame(sharedTitle):null
    readonly property var game:(home || visiting) && friend?currentGame || hub.localRecent:mine && target?hub.game(target):hub.localRecent
    readonly property real scaleUnit:Math.min(width/1600,height/900)
    readonly property real unit:Math.max(.68,scaleUnit)*Math.min(SettingsPreferences.accessibility.textScale,1.38)
    readonly property real side:width*.0575
    readonly property bool small:width<1130*unit || height<680*unit
    readonly property bool solid:SettingsPreferences.accessibility.reduceTransparency || SettingsPreferences.accessibility.increaseContrast
    readonly property string caption:community.error?community.reason(community.error):friend?hub.subtitle(friend):
        !person.name?I18n.tr("Your profile is stored on this device."):hub.status(hub.snapshot.network)
    readonly property string primary:visiting?hub.inRecent?I18n.tr("Recent games"):row?.label || "":mine?hub.inRecent?I18n.tr("Game activity"):row?.label || "":
        (home || messages) && friend?I18n.tr("Start a conversation"):friend?I18n.tr("View profile"):I18n.tr("Open")
    readonly property var featured:friend?[
        {id:"chat",icon:"message-circle",label:I18n.tr(messages?"Open conversation":"Message")},
        {id:"person",icon:"",label:I18n.tr("View profile")}]:
        [{id:"me",icon:"user",label:I18n.tr("My profile")},
         {id:"add",icon:"user-plus",label:I18n.tr("Add friend")}]
    readonly property var summary:{
        const data=visiting?identity:hub.snapshot
        let items=[]
        if(data.gameCount)items.push({value:String(data.gameCount),text:I18n.tr("games")})
        if(data.seconds)items.push({value:community.time(data.seconds),text:I18n.tr("Time in focus")})
        if(data.earned!==undefined && data.earned!==null)items.push({value:String(data.earned),text:I18n.tr("Imported achievements")})
        return items
    }
    function activate(key) {
        if(!key || community.busy)return
        if(key==="me"){hub.inRecent=false;hub.recentIndex=0}
        if(key==="chat") {
            if(!friend || friend.relation!=="friend")return
            hub.contactId=friend.id
            hub.press("talk")
        } else if(key==="activityGame" && visiting){
            if(target){hub.open("recentFriend");page.index=hub.stack[hub.stack.length-1].recent}
        } else if(key==="activityGame"){
            if(!target)return
            community.selectedGame=hub.game(target)
            community.progress=({})
            hub.open("game")
            community.detail("game")
        } else if(key==="friendOptions" && friend) {
            hub.contactId=friend.id
            hub.open("friendOptions")
        } else if(key==="person" && friend){
            hub.contactId=friend.id
            hub.viewContact()
        } else hub.press(key)
    }
    function choose(i,options=false) {
        if(!page.rows[i] || community.busy)return
        page.index=i
        if(page.selected?.player){
            if(options || hub.mode==="friends")activate("person")
            else activate("chat")
        } else page.command(i,0)
    }
    function changeTab(index) {
        if(!onTop || community.modifying)return
        if(index===4){
            if(!home){hub.stack=[];hub.go("home")}
            return
        }
        community.close()
        browser.changeTab(index)
    }
    function navigate(b) {
        if(b===1){hub.back();return}
        if((b===9 || b===10) && home && onTop) {
            community.close()
            browser.go(b===10?4:3)
            return
        }
        if(profile) {
            if(b===11)hub.inRecent=false
            else if(b===12 && recent.length)hub.inRecent=true
            else if(b===13 || b===14) {
                const delta=b===13?-1:1
                if(hub.inRecent)hub.recentIndex=Math.max(0,Math.min(recent.length-1,hub.recentIndex+delta))
                else page.index=(page.index+page.rows.length+delta)%page.rows.length
            } else if(b===0)activate(hub.inRecent?"activityGame":row?.id)
            else if(b===2)activate(visiting?"talk":"profile")
            else if(b===3 && (!visiting || identity.badges?.length))activate(visiting?"badgesFriend":"privacy")
            else if(b===6)activate(visiting?"friendOptions":"options")
            else if(b===4 && recent.length)activate(visiting?"recentFriend":"activity")
            return
        }
        if(b===0)choose(page.index)
        else if(b===2)hub.press("add")
        else if(b===3)hub.open("requests")
        else if(b===4)hub.open("me")
        else if(b===6)activate(friend?"person":"options")
        else if(b===8 && hub.contacts.length && !messages)hub.open("conversations")
        else if(b===11 || b===12)directory.step(b===11?-1:1)
        else if(b===13 || b===14){
            const n=Math.max(1,Math.floor(directory.height/(directory.line*unit+directory.spacing)))
            page.index=Math.max(0,Math.min(page.rows.length-1,page.index+(b===14?n:-n)))
        }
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
    Component.onCompleted:forceActiveFocus()
    onRecentChanged:{
        if(!recent.length)hub.inRecent=false
        hub.recentIndex=Math.min(Math.max(0,recent.length-1),hub.recentIndex)
    }
    GameSceneBackground {
        id:scene
        motion:GameMotion.duration(1)>0
        picture:GameImages.enabled && board.mine && board.person.background ? board.person.background :
            GameImages.enabled && board.game?.stills?.[1] && (board.home && board.friend || board.visiting) ?
            board.game.stills[1] : GameImages.landscape(board.game || board.hub.accent,true)
        end:1
        mass:.93
        leftEdge:.91
        rightEdge:true
        Rectangle {anchors.fill:parent;color:board.solid?"#080910":board.profile?"#9d070c19":"#50070c19"}
    }
    component Label:Text {
        property int px:20
        font.family:px>=24?"SF Pro Display":"SF Pro Text"
        font.pixelSize:Math.round(px*board.unit)
        color:"white"
        textFormat:Text.PlainText
        elide:Text.ElideRight
    }
    component Action:Button {
        id:button
        required property var entry
        property bool prominent:false
        property bool selected:false
        property bool iconOnly:false
        text:entry.label
        padding:0
        implicitHeight:Math.round((board.small?51:58)*board.unit)
        implicitWidth:iconOnly?height:Math.ceil(info.implicitWidth+47*board.unit)
        hoverEnabled:true
        scale:down?.95:1
        Behavior on scale {NumberAnimation{duration:GameMotion.duration(140);easing.type:Easing.OutCubic}}
        Accessible.name:text
        Accessible.selected:selected
        ToolTip.visible:iconOnly && hovered
        ToolTip.text:text
        background:Rectangle {
            radius:height/2
            color:button.prominent?"#f4f5fa":button.hovered || button.down?"#42ffffff":"#20ffffff"
            border.color:button.selected?"white":"#30ffffff"
            border.width:button.selected?2:1
            Rectangle {
                visible:button.selected && button.prominent
                anchors.fill:parent
                anchors.margins:-5*board.unit
                radius:height/2
                border.width:2
                border.color:"white"
                color:"transparent"
            }
        }
        contentItem:Item {
            Row {
                id:info
                anchors.centerIn:parent
                spacing:10*board.unit
                GameSymbol {
                    anchors.verticalCenter:parent.verticalCenter
                    iconName:button.entry.icon || ""
                    visible:!!iconName
                    foreground:button.prominent?"#10141c":"white"
                    size:Math.round(22*board.unit)
                }
                Label {
                    anchors.verticalCenter:parent.verticalCenter
                    visible:!button.iconOnly
                    text:button.text
                    color:button.prominent?"#10141c":"white"
                    font.weight:Font.DemiBold
                }
            }
        }
        onClicked:board.activate(entry.id)
    }
    GameHeader {
        id:header
        x:board.side
        y:40*board.scaleUnit
        width:parent.width-2*x
        height:implicitHeight
        scene:scene
        factor:board.unit
        tabs:board.panel?[]:board.browser.tabs
        current:board.onTop?4:0
        community:board.community
        playing:!!board.browser?.playing
        runningEntry:board.browser?.runningEntry || null
        runningTitle:board.browser?.runningTitle || ""
        runningCount:board.community.host.running.games.length
        downloading:board.community.host.commerce.working.length
        seeking:false
        solid:board.solid
        ink:"white"
        onChange:index=>board.changeTab(index)
        onCycle:next=>board.navigate(next?10:9)
        onSocial:if(!board.mine)board.hub.open("me")
        onSettings:if(board.onTop){board.community.close();board.browser.go(4)}
        onDownloads:{board.community.close();board.community.host.commerce.open("downloads")}
        onResume:{board.community.close();board.community.host.running.manage()}
        onFindGames:if(board.onTop){board.community.close();board.browser.go(1);board.browser.keyboard=true}
    }
    Item {
        id:body
        x:board.side
        width:parent.width-2*x
        y:Math.max((board.panel?145:158)*board.scaleUnit,header.y+header.height+23*board.scaleUnit)
        height:Math.max(0,footer.y-y-20*board.scaleUnit)
        Item {
            id:sideList
            visible:!board.profile
            width:parent.width*(board.small?.488:board.messages?.438:.38)
            x:board.messages?0:parent.width-width
            height:parent.height
            Row {
                id:contactTools
                anchors.right:parent.right
                visible:!board.messages && !board.small
                spacing:12*board.unit
                Action {
                    iconOnly:true
                    height:49*board.unit
                    entry:({id:"add",label:I18n.tr("Add friend"),icon:"user-plus"})
                }
                Action {
                    iconOnly:true
                    height:49*board.unit
                    entry:({id:"conversations",label:I18n.tr("Messages"),icon:"message-circle"})
                    visible:board.hub.contacts.length>0
                }
            }
            Row {
                id:listTitle
                spacing:15*board.unit
                Label {
                    text:I18n.tr(board.messages?"Messages":"Friends")
                    px:board.small?34:42
                    font.weight:Font.DemiBold
                    font.letterSpacing:-board.unit
                }
                Label {
                    visible:!board.messages && !board.small && width>6*board.unit
                    color:"#ccd2df"
                    px:17
                    anchors.baseline:parent.children[0].baseline
                    text:I18n.tr("%1 online").arg(board.hub.contacts.filter(p=>p.online).length)
                    width:Math.max(0,sideList.width-parent.children[0].width-contactTools.width-30*board.unit)
                }
            }
            GameSplitList {
                id:directory
                model:board.mine?[]:board.page.rows
                y:listTitle.height+(board.messages?50:36)*board.unit
                width:parent.width
                height:Math.max(0,parent.height-y)
                factor:board.unit
                line:Math.max(66,Math.min(110,((height+5*board.unit)/(board.messages?5:6))/board.unit-5))
                chosen:board.page.index
                marked:true
                onPicked:i=>board.choose(i)
                onOptions:i=>board.choose(i,true)
                onMoved:i=>board.page.index=i
                placeholder:I18n.tr("No friends yet")
            }
        }
        Column {
            id:messagePreview
            visible:board.messages && !!board.friend
            x:sideList.width+Math.max(40*board.unit,body.width*.12)
            y:Math.max(0,Math.min(body.height-height,114*board.scaleUnit))
            width:parent.width-x
            spacing:Math.min(22*board.unit,body.height*.034)
            GameAvatar {
                width:Math.round((board.small?83:100)*board.unit)
                icon:board.identity.avatar || "game"
                picture:board.face
                presence:board.presence
            }
            Label {
                width:parent.width
                px:board.small?28:35
                font.weight:Font.DemiBold
                text:board.displayName
            }
            Label {
                width:parent.width
                text:board.hub.previews && board.friend?.excerpt || board.caption
                color:"#e2e6ec"
                wrapMode:Text.Wrap
                maximumLineCount:board.small?2:3
                px:21
            }
            Row {
                spacing:16*board.unit
                Repeater {
                    model:board.featured
                    Action {
                        required property int index
                        required property var modelData
                        entry:modelData
                        prominent:index===0
                        iconOnly:board.small && index===0
                    }
                }
            }
        }
        Column {
            id:focusProfile
            visible:board.home && !board.panel
            x:0
            y:Math.max(0,Math.min(body.height-height,51*board.scaleUnit))
            width:sideList.x-52*board.scaleUnit
            spacing:Math.min(39*board.scaleUnit,body.height*.065)
            Item {
                width:parent.width
                height:face.height
                GameAvatar {
                    id:face
                    width:Math.round((board.small?90:112)*board.unit)
                    icon:board.identity.avatar || "game"
                    picture:board.face
                    presence:board.presence
                }
                Column {
                    anchors.verticalCenter:parent.verticalCenter
                    x:face.width+25*board.unit
                    width:parent.width-x
                    spacing:6*board.unit
                    Label {
                        width:parent.width
                        px:board.small?33:50
                        font.weight:Font.DemiBold
                        font.letterSpacing:-1.3*board.unit
                        text:board.displayName
                    }
                    Label {width:parent.width;color:"#dadddf";px:21;text:board.caption}
                }
            }
            Label {
                width:parent.width
                visible:!!text
                wrapMode:Text.Wrap
                maximumLineCount:board.small?2:3
                color:"#e4e7ee"
                px:21
                text:board.identity.bio || (!board.hub.contacts.length && !board.friend?I18n.tr("Add friends with a friend code."):"")
            }
            Row {
                visible:!!board.currentGame
                spacing:22*board.unit
                GameArt {
                    game:board.currentGame
                    width:Math.min(203*board.unit,focusProfile.width*.35)
                    height:width*9/16
                }
                Column {
                    width:focusProfile.width*.58
                    spacing:7*board.unit
                    Label {text:I18n.tr(board.live?"Current game":"Recent games");px:17;color:"#d0d4dc"}
                    Label {text:board.currentGame?.name || "";px:30;font.weight:Font.DemiBold;width:parent.width}
                }
            }
            Label {
                width:parent.width
                visible:!!text && !board.small
                text:board.friend?board.page.stats(board.identity.seconds,board.identity.earned):""
                px:18;color:"#e0e3eb"
            }
            Row {
                spacing:16*board.unit
                Repeater {
                    model:board.featured
                    Action {
                        required property int index
                        required property var modelData
                        entry:modelData
                        prominent:index===0
                        iconOnly:board.small && !!entry.icon && index===0
                    }
                }
                Action {
                    iconOnly:true
                    visible:!board.small
                    entry:({id:board.friend?"friendOptions":"options",icon:"more-horizontal",label:I18n.tr(board.friend?"Contact options":"Profile options")})
                }
            }
        }
        Item {
            anchors.fill:parent
            visible:board.profile
            Item {
                id:profileIdentity
                width:parent.width
                height:portrait.height
                GameAvatar {
                    id:portrait
                    width:Math.round(Math.min(152*board.scaleUnit,body.height*.26))
                    picture:board.face
                    icon:board.identity.avatar || "game"
                    presence:board.presence
                    TapHandler {onTapped:board.hub.open(board.visiting?"friendOptions":"avatar")}
                }
                Column {
                    anchors.verticalCenter:parent.verticalCenter
                    x:portrait.width+32*board.unit
                    width:parent.width-x
                    spacing:6*board.unit
                    Label {
                        width:parent.width
                        text:board.displayName
                        px:board.small?38:54
                        font.weight:Font.DemiBold
                        font.letterSpacing:-1.4*board.unit
                    }
                    Label {width:parent.width;px:20;color:"#dee2eb";text:board.identity.bio || board.caption}
                }
            }
            Row {
                id:tools
                y:profileIdentity.height+Math.min(38*board.scaleUnit,body.height*.065)
                spacing:16*board.unit
                Repeater {
                    model:board.profile?board.page.rows:[]
                    Action {
                        required property var modelData
                        required property int index
                        entry:modelData
                        iconOnly:index===2 || modelData.id==="friendOptions"
                        selected:!board.hub.inRecent && board.page.index===index
                        prominent:index===0
                    }
                }
            }
            Row {
                anchors.right:parent.right
                y:tools.y
                visible:!board.small && implicitWidth+tools.width+20*board.unit<body.width
                spacing:35*board.unit
                Repeater {
                    model:board.summary
                    Column {
                        required property var modelData
                        spacing:4*board.unit
                        Label {text:modelData.value;px:32;font.weight:Font.DemiBold}
                        Label {text:modelData.text;px:16;color:"#dde4ec"}
                    }
                }
            }
            Label {
                id:recentTitle
                y:Math.max(tools.y+tools.height+32*board.scaleUnit,body.height*.542)
                text:I18n.tr(board.visiting?"Recent games":"Recent activity")
                px:board.small?24:29
                font.weight:Font.DemiBold
            }
            Label {
                anchors.right:parent.right
                anchors.baseline:recentTitle.baseline
                text:I18n.tr("All games")+"   ›"
                visible:board.mine && board.recent.length>0
                Accessible.role:Accessible.Button
                Accessible.name:text
                Accessible.onPressAction:board.activate("activity")
                TapHandler {onTapped:board.activate("activity")}
            }
            Label {
                visible:!board.recent.length
                y:recentTitle.y+recentTitle.height+20*board.unit
                text:I18n.tr(board.visiting?"No games shared yet":"Your activity will appear after you play.")
                color:"#c9cfdf"
                width:parent.width
                wrapMode:Text.Wrap
                maximumLineCount:2
            }
            ListView {
                id:recentGames
                clip:true
                y:recentTitle.y+recentTitle.height+18*board.scaleUnit
                x:-9*board.scaleUnit
                width:parent.width-2*x
                height:Math.max(0,parent.height-y)
                orientation:ListView.Horizontal
                boundsBehavior:Flickable.StopAtBounds
                model:board.profile?board.recent:[]
                currentIndex:board.hub.recentIndex
                highlightMoveDuration:GameMotion.duration(315)
                delegate:Item {
                    id:gameTile
                    required property int index
                    required property var modelData
                    width:Math.min(recentGames.width/(board.small?4:5),Math.max(140*board.scaleUnit,(height-49*board.unit)*1.78))
                    height:recentGames.height
                    Accessible.name:modelData.title
                    Accessible.role:Accessible.Button
                    Accessible.onPressAction:tap()
                    function tap() {
                        board.hub.recentIndex=index
                        board.hub.inRecent=true
                        board.activate("activityGame")
                    }
                    GameArt {
                        id:cover
                        game:board.visiting?board.hub.sharedGame(gameTile.modelData.title) || {name:gameTile.modelData.title}:board.hub.game(gameTile.modelData)
                        x:10*board.scaleUnit
                        y:x
                        width:parent.width-2*x
                        height:width*9/16
                        selected:board.hub.inRecent && board.hub.recentIndex===gameTile.index
                        Rectangle {
                            anchors.fill:parent
                            anchors.margins:-5*board.scaleUnit
                            color:"transparent"
                            radius:cover.radius+5*board.scaleUnit
                            border.color:"white"
                            border.width:Math.max(2,3*board.scaleUnit)
                            visible:cover.selected
                        }
                        Label {
                            visible:!cover.labeled
                            font.weight:Font.DemiBold
                            x:10*board.scaleUnit
                            width:parent.width-2*x
                            anchors.bottom:parent.bottom
                            anchors.bottomMargin:9*board.scaleUnit
                            text:gameTile.modelData.title
                            px:18
                        }
                    }
                    Label {visible:board.mine;y:cover.y+cover.height+11*board.scaleUnit;x:cover.x;px:17;text:board.community.time(gameTile.modelData.seconds)}
                    TapHandler {onTapped:gameTile.tap()}
                }
            }
        }
    }
    component Hint:ControllerPrompt {
        foreground:"white"
        factor:board.unit*1.12
        actionable:true
        onActivated:board.hub.navigate(action)
    }
    Item {
        id:footer
        x:board.side
        y:parent.height-78*board.scaleUnit
        width:parent.width-2*x
        Row {
            spacing:35*board.unit
            Hint {action:2;caption:I18n.tr(board.visiting?"Message":board.mine?"Edit profile":"Add friend")}
            Hint {action:3;caption:board.visiting?I18n.tr("Achievements"):board.mine?I18n.tr("Privacy"):I18n.tr("Requests")+"  ("+board.hub.requests.length+")";visible:!board.small && (board.visiting?!!board.identity.badges?.length:board.mine || board.hub.requests.length>0)}
            Hint {action:6;caption:I18n.tr(board.visiting?"Contact options":board.mine || !board.friend?"Profile options":"View profile");visible:!board.small && !board.home && !board.messages}
        }
        Row {
            anchors.right:parent.right
            spacing:35*board.unit
            Hint {action:1;caption:I18n.tr("Back")}
            Hint {action:0;caption:board.primary;prominent:true}
        }
    }
}
