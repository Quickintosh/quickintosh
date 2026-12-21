pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import Quickshell.Widgets
import qs.services
import qs.components

// Home, friend list, conversations and the local profile all use the same
// profile identity, connection state and observed foreground activity.
FocusScope {
    id:board
    readonly property Item glassScene:scene
    required property var hub
    readonly property var page:hub.sheet
    readonly property var community:hub.community
    readonly property var browser:community.host.browser
    readonly property bool mine:hub.mode==="me"
    readonly property bool visiting:hub.visiting
    readonly property bool profile:mine || visiting
    readonly property bool panel:hub.mode==="friends" || !onTop
    readonly property bool showPreview:home || hub.mode==="friends"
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
    readonly property var recent:visiting ? (friend?.profile.recent || []).map((t,i)=>({title:t,seconds:friend?.profile.recentSeconds?.[i]})) : hub.snapshot.games || []
    readonly property var target:recent[hub.recentIndex]
    readonly property bool live:!!(friend?.online && friend.profile.game)
    readonly property string sharedTitle:live ? friend.profile.game : friend?.profile?.recent?.[0] || ""
    readonly property var currentGame:sharedTitle ?
        hub.sharedGame(sharedTitle):null
    readonly property var game:friend ? (visiting && hub.inRecent && target?hub.sharedGame(target.title):currentGame) :
        mine && target?hub.game(target):hub.localRecent
    readonly property string playtime:community.time((visiting?identity:hub.snapshot).seconds)
    readonly property bool hasTime:(visiting?identity:hub.snapshot).seconds!=null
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
        const data=(visiting || showPreview && friend)?identity:hub.snapshot
        let items=[]
        if(data.seconds!=null)items.push({value:community.time(data.seconds),text:I18n.tr("Time in focus")})
        if(data.gameCount)items.push({value:String(data.gameCount),text:I18n.tr("games")})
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
    readonly property bool inHeader:!!header.cursor
    property int featuredIndex:-1
    onHomeChanged:featuredIndex=-1
    onVisibleChanged:if(!visible)featuredIndex=-1
    Connections {
        target:Controllers
        function onMethodChanged(){if(Controllers.method==="pointer")board.featuredIndex=-1}
    }
    function headerInput(b){
        if(focusProfile.visible && !header.cursor){
            if(featuredIndex<0 && b===13){featuredIndex=0;return true}
            if(featuredIndex>=0){
                const from=featuredIndex
                if(focusProfile.welcome && !small){
                    if(b===12 && from<3){featuredIndex=3+Math.min(1,from);return true}
                    if(from>=3){
                        if(b===11){featuredIndex=from-3;return true}
                        if(b===13){featuredIndex=3;return true}
                        if(b===14){featuredIndex=from===3?4:-1;return true}
                        featuredIndex=-1
                        if(b===0)activate(from===3?"address":"requests")
                        return true
                    }
                }
                if(b===13){featuredIndex=Math.max(0,from-1);return true}
                featuredIndex=-1
                if(b===14){if(from<(small?1:2))featuredIndex=from+1;return true}
                if(b===0){activate(featured[from]?.id || (friend?"friendOptions":"options"));return true}
                if(b===1 || b===12)return true
                if(b===11)return panel || header.navigate(b,true)
            }
        }
        return onTop && !panel && header.navigate(b,profile ? !hub.inRecent : page.index<=0)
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
        color:GameImages.shade(GameImages.style)
        motion:GameMotion.duration(1)>0
        readonly property string wallpaper:board.friend?.background || (board.mine?board.person.background:"") || ""
        readonly property string art:(!board.profile && board.game?.stills?.[1]) || board.game?.banner || GameImages.landscape(board.game,true) || ""
        picture:!GameImages.enabled?"":(board.profile && board.hub.inRecent && art ? art :
            (board.showPreview?"":wallpaper) || GameImages.libraryScene)
        GameWallpaperVideo {
            permitted:board.visible && !board.community.host.gameVisible && !board.browser?.playing &&
                (board.showPreview || (!scene.wallpaper && !board.hub.inRecent))
            opacity:.58
        }
        end:1
        mass:board.profile?.73:.64
        leftEdge:board.profile?.88:.8
        rightEdge:!board.profile
        Rectangle {
            anchors.fill:parent
            gradient:Gradient {
                orientation:Gradient.Horizontal
                GradientStop {position:0;color:board.profile?"#61050a14":"#3c050a14"}
                GradientStop {position:.51;color:"#05050a14"}
                GradientStop {position:1;color:board.profile?"#08050a14":"#88050a14"}
            }
        }
        Rectangle {anchors.fill:parent;visible:board.solid;color:"#ea080910"}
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
        background:Item {
            GameGlass {
                anchors.fill:parent
                scene:board.glassScene
                solid:board.solid
                light:false
                primary:button.prominent
                action:true
                focused:button.selected && !primary
                hovered:button.hovered
                down:button.down
            }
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
        onVisibleChanged:if(visible)reveal.restart()
        Connections {
            target:board.hub
            function onModeChanged(){if(body.visible)reveal.restart()}
        }
        ParallelAnimation {
            id:reveal
            NumberAnimation {target:body;property:"opacity";from:.4;to:1;duration:GameMotion.duration(235);easing.type:Easing.OutCubic}
            NumberAnimation {target:body;property:"yOffset";from:12*board.scaleUnit;to:0;duration:GameMotion.duration(300);easing.type:Easing.OutCubic}
        }
        property real yOffset:0
        transform:Translate {y:body.yOffset}
        x:board.side
        width:parent.width-2*x
        y:Math.max((board.panel?145:158)*board.scaleUnit,header.y+header.height+23*board.scaleUnit)
        height:Math.max(0,footer.y-y-20*board.scaleUnit)
        Item {
            id:sideList
            Rectangle {
                anchors.fill:parent;anchors.margins:-18*board.scaleUnit
                radius:29*board.scaleUnit
                color:board.solid?"#101115":"#b30d1017"
                border.color:"#27ffffff"
            }
            visible:!board.profile
            width:parent.width*(board.small?.455:board.messages?.438:.36)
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
                    text:board.hub.contacts.length?I18n.tr("%1 online").arg(board.hub.contacts.filter(p=>p.online).length):""
                    width:Math.max(0,sideList.width-parent.children[0].width-contactTools.width-30*board.unit)
                }
            }
            GameSplitList {
                id:directory
                model:board.mine?[]:board.page.rows
                y:listTitle.height+21*board.unit
                width:parent.width
                height:Math.max(0,parent.height-y)
                factor:board.unit
                line:Math.max(66,Math.min(110,((height+5*board.unit)/(board.messages?5:6))/board.unit-5))
                chosen:board.page.index
                marked:!header.cursor && board.featuredIndex<0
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
        Item {
            id:focusProfile
            visible:board.showPreview
            onWelcomeChanged:if(board.featuredIndex>2)board.featuredIndex=-1
            width:sideList.x-68*board.scaleUnit
            height:body.height
            readonly property real pad:Math.round(29*board.scaleUnit)
            readonly property bool welcome:!board.hub.contacts.length && !board.friend
            readonly property bool games:!!board.sharedTitle && height>380*board.unit
            readonly property string banner:board.friend?.background || (!board.friend?board.person.background:"") || (board.friend?scene.art:"") || GameImages.libraryScene
            onVisibleChanged:if(!visible)board.featuredIndex=-1
            ClippingRectangle {
                id:bannerFrame
                width:parent.width
                height:parent.height*(focusProfile.games?.555:focusProfile.welcome?.64:.72)
                radius:Math.round(28*board.scaleUnit)
                color:"#14161d"
                Image {
                    anchors.fill:parent
                    source:GameImages.enabled && focusProfile.visible?focusProfile.banner:""
                    sourceSize.width:Math.min(1600,Math.round(width*1.3))
                    fillMode:Image.PreserveAspectCrop
                    autoTransform:true;asynchronous:true
                    opacity:status===Image.Ready?1:0
                    Behavior on opacity {NumberAnimation {duration:GameMotion.duration(300)}}
                }
                Rectangle {
                    anchors.fill:parent
                    gradient:Gradient {
                        GradientStop {position:0;color:"#15050a12"}
                        GradientStop {position:.37;color:"#4d060a12"}
                        GradientStop {position:1;color:"#f605080e"}
                    }
                }
                Rectangle {
                    anchors.fill:parent;radius:bannerFrame.radius;color:"transparent";border.color:"#32ffffff"
                }
                GameSymbol {
                    visible:focusProfile.welcome && !focusProfile.banner && !board.small
                    anchors.right:parent.right;anchors.top:parent.top;anchors.margins:focusProfile.pad
                    iconName:"users";size:Math.round(bannerFrame.height*.34);opacity:.17
                }
                Column {
                    anchors.left:parent.left;anchors.right:parent.right;anchors.bottom:parent.bottom
                    anchors.margins:focusProfile.pad
                    spacing:9*board.scaleUnit
                    Row {
                        spacing:22*board.scaleUnit
                        GameAvatar {
                            id:face
                            width:Math.min(bannerFrame.height*.35,104*board.unit)
                            picture:board.face;presence:board.presence
                        }
                        Column {
                            anchors.verticalCenter:parent.verticalCenter
                            width:bannerFrame.width-face.width-2*focusProfile.pad-parent.spacing
                            spacing:4*board.scaleUnit
                            Label {
                                width:parent.width
                                px:board.small?28:42
                                font.weight:Font.DemiBold
                                font.letterSpacing:-.8*board.unit
                                text:board.displayName
                            }
                            Label {width:parent.width;color:"#ecf2fc";px:19;text:board.caption}
                        }
                    }
                    Label {
                        visible:!!text && !board.small
                        width:parent.width;color:"#dce1ea";px:18
                        text:board.identity.bio || (!board.hub.contacts.length?I18n.tr("Add friends with a friend code."):"")
                    }
                    Row {
                        spacing:12*board.scaleUnit
                        Repeater {
                            model:board.featured
                            Action {
                                required property int index
                                required property var modelData
                                entry:modelData
                                prominent:index===0
                                selected:board.featuredIndex===index
                                iconOnly:board.small && !!entry.icon && index===0
                            }
                        }
                        Action {
                            iconOnly:true
                            visible:!board.small
                            selected:board.featuredIndex===2
                            entry:({id:board.friend?"friendOptions":"options",icon:"more-horizontal",label:I18n.tr(board.friend?"Contact options":"Profile options")})
                        }
                    }
                }
            }
            Row {
                visible:focusProfile.welcome && !board.small
                y:bannerFrame.height+32*board.scaleUnit
                spacing:15*board.scaleUnit
                Action {
                    selected:board.featuredIndex===3
                    entry:({id:"address",label:I18n.tr("My friend code"),icon:"key"})
                }
                Action {
                    selected:board.featuredIndex===4
                    entry:({id:"requests",label:I18n.tr("Requests"),icon:"mail"})
                }
            }
            Row {
                id:figures
                y:bannerFrame.height+19*board.scaleUnit
                width:parent.width
                visible:!focusProfile.welcome && board.summary.length>0 && !board.small
                Repeater {
                    model:board.summary
                    Row {
                        required property var modelData
                        required property int index
                        width:figures.width/board.summary.length
                        spacing:10*board.scaleUnit
                        Label {id:number;text:parent.modelData.value;px:23;font.weight:Font.DemiBold}
                        Label {
                            anchors.baseline:number.baseline
                            width:Math.max(0,parent.width-number.width-16*board.scaleUnit)
                            text:parent.modelData.text;px:16;color:"#d2d8e4"
                        }
                    }
                }
            }
            Column {
                visible:focusProfile.games
                y:figures.y+(figures.visible?figures.height+18*board.scaleUnit:0)
                width:parent.width
                spacing:13*board.scaleUnit
                Label {
                    text:I18n.tr(board.live?"Current game":"Recent games")
                    font.weight:Font.DemiBold;px:22
                }
                Row {
                    spacing:16*board.scaleUnit
                    Repeater {
                        model:!focusProfile.visible || !board.friend?[]:board.live?[board.sharedTitle]:
                            (board.identity.recent || []).slice(0,board.small?2:3)
                        Column {
                            id:preview
                            required property string modelData
                            required property int index
                            readonly property var duration:board.live?null:board.identity.recentSeconds?.[index]
                            width:(focusProfile.width-(board.small?16:32)*board.scaleUnit)/(board.small?2:3)
                            spacing:8*board.scaleUnit
                            GameArt {
                                id:previewArt
                                width:parent.width;height:Math.min(width*9/16,body.height*.17)
                                game:board.hub.sharedGame(preview.modelData) || {name:preview.modelData,uid:preview.modelData}
                            }
                            Label {
                                width:parent.width
                                px:16
                                text:[preview.modelData,preview.duration!=null?
                                      board.community.time(preview.duration):""].filter(Boolean).join("   ·   ")
                                color:"#e8ebf1"
                            }
                        }
                    }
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
                    Label {
                        width:parent.width;px:20;color:"#dee2eb"
                        text:[board.visiting?board.caption:"",board.hasTime && !statsRow.visible?
                            I18n.tr("Time in focus")+"  "+board.playtime:"",board.identity.bio].filter(Boolean).join("   ·   ") || board.caption
                    }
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
                        selected:!header.cursor && !board.hub.inRecent && board.page.index===index
                        prominent:index===0
                    }
                }
            }
            Row {
                id:statsRow
                y:tools.y+tools.height+25*board.scaleUnit
                visible:!board.small && implicitWidth<body.width*.69 && height+y+22*board.scaleUnit<body.height*.58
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
            Image {
                anchors.right:parent.right
                anchors.rightMargin:body.width*.045
                y:body.height*.115
                width:body.width*.30
                height:body.height*.235
                fillMode:Image.PreserveAspectFit
                source:board.profile && !board.small && GameImages.enabled && SettingsPreferences.accessibility.gamingLogo &&
                    board.hub.inRecent && scene.art ? board.game?.logo || "" : ""
                sourceSize:Qt.size(900,420)
                asynchronous:true
                mipmap:true
                opacity:status===Image.Ready?1:0
                Behavior on opacity {NumberAnimation {duration:GameMotion.duration(320);easing.type:Easing.OutCubic}}
            }
            Label {
                id:recentTitle
                y:Math.max(tools.y+tools.height+32*board.scaleUnit,body.height*(statsRow.visible?.58:.51))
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
                    width:Math.min(recentGames.width/Math.min(5,Math.max(3,recentGames.count)),Math.max(140*board.scaleUnit,(height-49*board.unit)*1.78))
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
                        scale:selected?1:.963
                        Behavior on scale {NumberAnimation {duration:GameMotion.duration(225);easing.type:Easing.OutCubic}}
                        game:board.visiting?board.hub.sharedGame(gameTile.modelData.title) || {name:gameTile.modelData.title,uid:gameTile.modelData.title}:board.hub.game(gameTile.modelData)
                        x:10*board.scaleUnit
                        y:x
                        width:parent.width-2*x
                        height:width*9/16
                        selected:board.hub.inRecent && board.hub.recentIndex===gameTile.index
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
                    Rectangle {
                        anchors.fill:cover
                        anchors.margins:-5*board.scaleUnit
                        color:"transparent"
                        radius:cover.radius+5*board.scaleUnit
                        border.color:"white"
                        border.width:Math.max(2,3*board.scaleUnit)
                        opacity:cover.selected?1:0
                        Behavior on opacity {NumberAnimation {duration:GameMotion.duration(145)}}
                    }
                    Label {
                        visible:gameTile.modelData.seconds!=null
                        y:cover.y+cover.height+11*board.scaleUnit
                        x:cover.x;width:cover.width;px:17
                        text:visible?board.community.time(gameTile.modelData.seconds):""
                        color:cover.selected?"white":"#d6dce6"
                    }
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
            Hint {action:4;visible:board.profile && !!board.recent.length && !board.small;caption:I18n.tr(board.mine?"All games":"Recent games")}
            Hint {action:2;visible:!board.profile && board.row?.id!=="add";caption:I18n.tr("Add friend")}
            Hint {action:3;caption:board.visiting?I18n.tr("Achievements"):board.mine?I18n.tr("Privacy"):I18n.tr("Requests")+"  ("+board.hub.requests.length+")";visible:!board.small && (board.hub.inRecent || !["badgesFriend","privacy","requests"].includes(board.row?.id)) && (board.visiting?!!board.identity.badges?.length:board.mine || board.hub.requests.length>0)}
            Hint {action:6;caption:I18n.tr(board.visiting?"Contact options":board.mine || !board.friend?"Profile options":"View profile");visible:!board.small && board.profile && (board.hub.inRecent || !["friendOptions","options"].includes(board.row?.id))}
        }
        Row {
            anchors.right:parent.right
            spacing:35*board.unit
            Hint {action:1;caption:I18n.tr("Back")}
            Hint {action:0;caption:board.inHeader || board.featuredIndex>=0?I18n.tr("Select"):board.primary;prominent:true}
        }
    }
}
