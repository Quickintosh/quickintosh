pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import qs.services

// The compositor owns window lifetimes. This view holds only selection and
// presentation state. A close confirmation never infers that a game exited.
FocusScope {
    id:panel
    required property var sessions
    readonly property var host:sessions.host
    readonly property var prefs:SettingsPreferences.accessibility
    readonly property var games:sessions.games
    readonly property var person:host.community.person
    readonly property string mode:sessions.page
    readonly property bool warning:mode==="warning"
    readonly property bool list:mode==="list"
    readonly property bool current:mode==="current"
    readonly property bool closing:mode==="closing"
    readonly property bool failed:mode==="failed"
    readonly property bool confirming:mode==="close" || closing || failed
    readonly property bool busy:sessions.busy
    readonly property bool group:games.length>1
    readonly property var target:sessions.pendingLaunch?.item
    readonly property var game:mode==="list" ? games[index] || sessions.selected : sessions.selected
    readonly property var featured:warning?target:game
    readonly property string heading:I18n.tr(group?"Open games":"Game open")
    readonly property string title:game?sessions.nameFor(game):""
    readonly property string targetName:target?sessions.nameFor(target):""
    readonly property bool solid:prefs.increaseContrast || prefs.reduceTransparency
    readonly property real grid:Math.min(2,Math.max(.4,Math.min(width/1600,height/900)))
    readonly property real unit:Math.min(2.2,Math.max(.68,grid)*Math.min(1.45,prefs.textScale))
    readonly property real side:Math.round(width*.058)
    readonly property real span:width-2*side
    readonly property bool small:height<765*unit || width<1290*unit
    readonly property bool narrow:width<970*unit || height<560*unit
    readonly property bool stacked:width<730*unit
    readonly property bool canClose:!!game && !sessions.closingId && sessions.canSwitch
    readonly property int visibleCards:small?2:3
    readonly property int firstCard:Math.max(0,Math.min(index-1,games.length-visibleCards))
    property int index:0
    property int region:0
    property int commandIndex:0
    property real clockMs:0
    property real cardPhase:0
    property bool flowing:false
    property string previousMode:""
    readonly property int warningCount:Math.min(2,games.length)
    readonly property int railCount:Math.min(games.length,visibleCards)
    readonly property real mix:cardPhase*cardPhase*(3-2*cardPhase)
    readonly property real curve:Math.sin(mix*Math.PI)
    readonly property real headingLevel:progress(115,480)
    readonly property real actionLevel:progress(170,420)
    readonly property real entrance:progress(100,480)
    function progress(delay,length) {
        const t=Math.max(0,Math.min(1,(clockMs-delay)/length))
        return 1-Math.pow(1-t,2.7)
    }
    function placeCards() {
        const goingToList=mode==="list"
        const adjacent=!stacked && ((previousMode==="warning" && goingToList) || (previousMode==="list" && mode==="warning"))
        const destination=goingToList?1:0
        moveCards.stop()
        flowing=adjacent && GameMotion.duration(420)>0
        if(flowing) {
            moveCards.from=cardPhase
            moveCards.to=destination
            moveCards.restart()
        } else cardPhase=destination
        previousMode=mode
    }
    readonly property var rows:{
        if(warning)return [{id:"return",icon:"grid",label:I18n.tr(group?"Manage games":"View game")},
            {id:"launch",icon:"play",label:I18n.tr("Open anyway"),disabled:!sessions.canSwitch}]
        if(list)return games.map(g=>({id:g.uid,label:sessions.nameFor(g)}))
        if(closing)return [{id:"cancel",icon:"",label:I18n.tr("Back to list")}]
        if(confirming)return [{id:failed?"return":"cancel",icon:"",label:I18n.tr(failed?"Resume":"Back")},
            {id:"confirm",icon:failed?"refresh-cw":"minus",label:I18n.tr(failed?"Try again":"Close game"),
             disabled:!canClose || (failed && !game)}]
        return actions
    }
    readonly property var actions:[{id:"return",icon:"play",label:I18n.tr("Resume")},
        {id:"close",icon:"minus",label:I18n.tr("Close game"),disabled:!canClose}]
    readonly property var shortcuts:{
        const entries=[{id:"downloads",icon:"download",label:I18n.tr("Downloads"),count:host.commerce.pending.length}]
        if(!game?.media && !game?.hidden && !game?.streamKey && host.community.prepared)
            entries.push({id:"awards",icon:"award",label:I18n.tr("Achievements")})
        entries.push({id:"inbox",icon:"bell",label:I18n.tr("Notifications"),count:host.community.unread})
        entries.push({id:"clips",icon:"image",label:I18n.tr("My gallery")})
        return entries
    }
    readonly property var selected:region===1?actions[commandIndex]:region===2?shortcuts[commandIndex]:rows[index]
    readonly property string problem:sessions.rejected?I18n.tr("The game window changed. Select the game again."):""
    readonly property var pad:Controllers.driver || Controllers.pad
    Accessible.role:Accessible.Dialog
    Accessible.name:warning?I18n.tr("Start another game?"):confirming?decisionTitle.text:heading
    focus:true
    function observed(item) {
        const elapsed=host.community.state?.openGames?.find(g=>g.uid===item?.uid)?.seconds
        return elapsed>=1?host.community.time(elapsed):""
    }
    function landscape(item) {
        return GameImages.enabled ? item?.stills?.[0] || GameImages.landscape(item) : ""
    }
    function thumb(item) {
        return item?.stills?.[1] || item?.banner || item?.capsule || (item?.cover && item.image) || ""
    }
    function source(item) {
        if(!item)return ""
        if(item.streamProvider)return item.streamProvider==="gfn"?"GeForce NOW":"Xbox Cloud Gaming"
        return item.origin?.launcher || host.browser?.editor?.sourceLabel(item.source || "") ||
            (item.uid?.startsWith("steam:")?"Steam":"")
    }
    function resetFocus() {
        region=0
        commandIndex=0
        index=mode==="list"?Math.max(0,games.findIndex(g=>g.uid===sessions.selectedId)):0
        if(GameMotion.duration(590))reveal.restart()
        else clockMs=590
    }
    onModeChanged:{placeCards();resetFocus()}
    onGamesChanged:if(mode==="list")index=Math.max(0,games.findIndex(g=>g.uid===sessions.selectedId))
    onIndexChanged:if(mode==="list" && games[index])sessions.selectedId=games[index].uid
    Component.onCompleted:{previousMode=mode;placeCards();resetFocus();forceActiveFocus()}
    function shortcut(key) {
        if(!current || busy || !game)return
        const item=game
        const coordinator=host
        sessions.dismissAll()
        if(key==="downloads")coordinator.commerce.open("downloads")
        if(key==="awards")coordinator.community.open("game",item)
        if(key==="inbox")coordinator.openInbox()
        if(key==="clips"){
            if(coordinator.overlay)coordinator.overlay.openSection("capture")
            else coordinator.capture.browse()
        }
    }
    function choose(action) {
        if(!action || action.disabled || busy || !mode)return
        if(region===2){shortcut(action.id);return}
        if(list && !region){if(game)sessions.switchTo(game.uid);return}
        switch(action.id) {
        case "return":
            if(warning)sessions.viewPending()
            else if(game)sessions.switchTo(game.uid)
            break
        case "launch":sessions.confirm();break
        case "close":if(canClose)sessions.askClose(game.uid,mode);break
        case "confirm":
            if(failed)sessions.askClose(game?.uid,sessions.closeFrom)
            else sessions.closeCurrent()
            break
        case "cancel":sessions.dismiss();break
        }
    }
    function navigate(code) {
        if(code===1){sessions.dismiss();return}
        if(busy || !mode)return
        if(code===0){choose(selected);return}
        if(code===2 && (list || current) && canClose){sessions.askClose(game.uid,mode);return}
        if(list && (code===11 || code===12)){
            region=code===11?1:0
            commandIndex=0
            return
        }
        if(current && (code===11 || code===12)){
            region=code===12?2:0
            commandIndex=0
            return
        }
        if(code<11 || code>14)return
        const d=code===13 || code===11?-1:1
        if(region){
            const options=region===2?shortcuts:actions
            const next=Math.min(options.length-1,Math.max(0,commandIndex+d))
            if(!options[next]?.disabled)commandIndex=next
        } else {
            const next=Math.min(rows.length-1,Math.max(0,index+d))
            if(!rows[next]?.disabled)index=next
        }
    }
    Keys.onPressed:event=>{
        Controllers.method="keyboard"
        const key=event.key
        let code=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_X,Qt.Key_Y,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,
            Qt.Key_O,Qt.Key_I,Qt.Key_Q,Qt.Key_E,Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].indexOf(key)
        if(key===Qt.Key_Enter || key===Qt.Key_Space)code=0
        if(key===Qt.Key_Backspace)code=1
        if(key===Qt.Key_Tab)code=region?list?12:11:list?11:12
        if(code>=0 && (!event.isAutoRepeat || code>=11))navigate(code)
        event.accepted=true
    }
    NumberAnimation {
        id:reveal;target:panel;property:"clockMs";from:0;to:590
        duration:GameMotion.duration(590)
    }
    NumberAnimation {
        id:moveCards;target:panel;property:"cardPhase"
        duration:GameMotion.duration(420)
    }
    component Caption:Text {
        property real px:22
        color:"white";textFormat:Text.PlainText
        font.family:px>=23?"SF Pro Display":"SF Pro Text"
        font.pixelSize:Math.round(px*panel.unit)
        font.weight:Font.Medium
        elide:Text.ElideRight
        verticalAlignment:Text.AlignVCenter
    }
    component Status:Row {
        id:stateRow
        required property var item
        property real px:18
        spacing:10*panel.grid
        Rectangle {
            width:Math.round(10*panel.unit);height:width;radius:height/2;color:"#88f1b3"
            anchors.verticalCenter:parent.verticalCenter
        }
        Caption {
            px:stateRow.px;color:"#ebeff6"
            text:[I18n.tr("Game running"),panel.observed(stateRow.item)].filter(Boolean).join("   ·   ")
        }
    }
    component Ring:Rectangle {
        property real rounding:20*panel.grid
        anchors.fill:parent
        anchors.margins:-Math.round(6*panel.grid)
        color:"transparent"
        radius:rounding-anchors.margins
        border.width:Math.max(2,Math.round(3*panel.grid))
        border.color:"#ffffff"
    }
    component GameAction:Button {
        id:command
        required property var entry
        required property bool marked
        property bool primary:marked
        property real maxWidth:panel.span*.48
        property bool compact:panel.small
        focusPolicy:Qt.NoFocus
        padding:0
        hoverEnabled:true
        text:entry?.label || ""
        enabled:!entry?.disabled && !panel.busy
        Accessible.name:text
        Accessible.selected:marked
        width:Math.min(maxWidth,line.implicitWidth+(compact?37:60)*panel.unit)
        height:Math.round((compact?51:62)*panel.unit)
        opacity:enabled?1:.54
        scale:down?.965:hovered && !panel.prefs.reduceMotion?1.025:1
        Behavior on scale {NumberAnimation {duration:GameMotion.duration(140);easing.type:Easing.OutCubic}}
        background:Rectangle {
            radius:height/2
            color:command.primary?"#f7f8fa":panel.solid?"#20242f":command.hovered?"#56ffffff":"#24ffffff"
            border.color:command.primary?"transparent":panel.prefs.increaseContrast?"white":"#40ffffff"
            Behavior on color {ColorAnimation{duration:GameMotion.duration(150)}}
            Ring {visible:command.marked && command.enabled;rounding:parent.radius}
        }
        contentItem:Item {
          Row {
            id:line
            anchors.centerIn:parent
            spacing:10*panel.grid
            GameSymbol {
                anchors.verticalCenter:parent.verticalCenter
                visible:!!command.entry?.icon
                iconName:command.entry?.icon || "game"
                size:Math.round((panel.small?20:25)*panel.unit)
                foreground:command.primary?"#131620":"#f7f9fc"
            }
            Caption {
                anchors.verticalCenter:parent.verticalCenter
                text:command.text
                px:panel.small?19:22
                width:Math.min(implicitWidth,command.maxWidth-75*panel.unit)
                font.weight:Font.DemiBold
                color:command.primary?"#131620":"#f7f9fc"
            }
          }
        }
    }
    component Snapshot:Item {
        id:card
        required property var item
        required property int position
        property bool marked:false
        Accessible.name:[item?.name,I18n.tr("Game running"),panel.observed(item)].filter(Boolean).join(". ")
        Accessible.role:Accessible.Button
        Accessible.focused:marked
        Accessible.onPressAction:tap()
        function tap() {
            if(panel.busy || !item)return
            if(panel.warning)panel.sessions.viewPending(item.uid)
            else {panel.region=0;panel.index=position;panel.sessions.switchTo(item.uid)}
        }
        readonly property real rounding:Math.round(19*panel.grid)
        scale:(marked?1:panel.list?.978:1)
        Behavior on scale {NumberAnimation {duration:GameMotion.duration(315);easing.type:Easing.BezierSpline;easing.bezierCurve:[.23,1,.32,1,1,1]}}
        GameCover {anchors.fill:parent;picture:panel.thumb(card.item);symbol:"game";radius:card.rounding;tint:"#243148";pixels:Math.min(1024,Math.max(256,Math.ceil(470*panel.grid)))}
        Rectangle {
            anchors.fill:parent;radius:card.rounding
            gradient:Gradient {
                GradientStop {position:0;color:"#04030609"}
                GradientStop {position:.36;color:"#10050a12"}
                GradientStop {position:.8;color:"#d5070911"}
                GradientStop {position:1;color:"#f7090b13"}
            }
            border.color:"#38ffffff"
        }
        Column {
            x:Math.round(24*panel.grid)
            width:parent.width-2*x
            anchors.bottom:parent.bottom
            anchors.bottomMargin:Math.round(21*panel.grid)
            spacing:Math.round(5*panel.grid)
            Caption {width:parent.width;text:card.item?.name || "";px:panel.small?21:26;font.weight:Font.DemiBold}
            Status {item:card.item;px:panel.small?15:18;visible:implicitWidth<=parent.width}
        }
        Ring {visible:card.marked || hover.hovered;rounding:card.rounding}
        HoverHandler {id:hover}
        TapHandler {onTapped:card.tap()}
    }
    GameSceneBackground {
        picture:panel.warning?GameImages.landscape(panel.target):panel.landscape(panel.game)
        motion:GameMotion.duration(1)>0
        mass:panel.warning?.57:.9
        end:1
        leftEdge:panel.warning?.86:.82
        rightEdge:panel.confirming
    }
    Rectangle {
        anchors.fill:parent
        visible:panel.warning
        gradient:Gradient {
            orientation:Gradient.Horizontal
            GradientStop {position:0;color:"#46030712"}
            GradientStop {position:.45;color:"#08060911"}
            GradientStop {position:.77;color:"#7f060910"}
            GradientStop {position:1;color:"#dc080a10"}
        }
    }
    MouseArea {anchors.fill:parent}
    GameBrand {x:panel.side;y:height*.6+12*panel.grid;size:Math.round(32*panel.grid);ink:"white"}
    SystemClock {id:clock;precision:SystemClock.Minutes}
    Row {
        anchors.right:parent.right;anchors.rightMargin:panel.side
        y:Math.round(40*panel.grid)
        spacing:Math.round(24*panel.grid)
        GameSymbol {anchors.verticalCenter:parent.verticalCenter;visible:panel.host.commerce.pending.length>0;iconName:"download";size:Math.round(24*panel.unit)}
        GameSymbol {anchors.verticalCenter:parent.verticalCenter;visible:!!panel.pad;iconName:"game";size:Math.round(28*panel.unit)}
        Caption {anchors.verticalCenter:parent.verticalCenter;text:GamePresentation.time(clock.date);px:22;font.weight:Font.DemiBold}
        GameAvatar {width:Math.round(43*panel.unit);icon:panel.person?.avatar || "game";picture:panel.person?.picture || ""}
    }
    Column {
        id:question
        visible:panel.warning
        x:panel.side
        width:panel.stacked?panel.span:panel.span*.605
        spacing:Math.round((panel.small?16:22)*panel.grid)
        anchors.verticalCenter:parent.verticalCenter
        anchors.verticalCenterOffset:-11*panel.grid
        opacity:panel.entrance
        transform:Translate {x:(panel.entrance-1)*52*panel.grid}
        Image {
            id:logo
            visible:status===Image.Ready && !panel.narrow
            source:panel.warning && panel.prefs.gamingLogo && !panel.prefs.increaseContrast?panel.target?.logo || "":""
            sourceSize.width:Math.round(555*panel.grid)
            width:Math.round(373*panel.grid);height:Math.round(144*panel.grid)
            fillMode:Image.PreserveAspectFit;horizontalAlignment:Image.AlignLeft
            asynchronous:true
        }
        Caption {
            visible:!logo.visible;width:parent.width
            text:panel.targetName;px:panel.small?32:56;font.weight:Font.Bold
        }
        Item {height:panel.small?0:13*panel.grid;width:1}
        Caption {
            width:parent.width
            text:I18n.tr("Start another game?");px:panel.small?39:60
            font.letterSpacing:-1.6*panel.grid;font.weight:Font.DemiBold
            wrapMode:Text.Wrap;maximumLineCount:2
        }
        Caption {
            width:Math.min(parent.width,596*panel.unit)
            px:panel.small?20:25;lineHeight:1.25;color:"#eceef4";wrapMode:Text.Wrap;maximumLineCount:4
            text:panel.problem || (panel.group?I18n.tr("%1 will open without closing your other games. Performance may drop.").arg(panel.targetName):
                I18n.tr("%1 will open without closing %2. Performance may drop.").arg(panel.targetName).arg(panel.title))
        }
        Item {height:panel.small?0:12*panel.grid;width:1}
        Row {
            opacity:panel.actionLevel
            transform:Translate {y:(1-panel.actionLevel)*34*panel.grid}
            spacing:Math.round(18*panel.grid)
            Repeater {
                model:panel.warning?panel.rows:[]
                delegate:GameAction {
                    required property var modelData
                    required property int index
                    entry:modelData;marked:index===panel.index
                    maxWidth:Math.max(1,(question.width-18*panel.grid)/2)
                    onClicked:panel.choose(entry)
                }
            }
        }
    }
    Item {
        id:warningStack
        x:parent.width-panel.side-width
        width:Math.min(panel.span*.365,470*panel.unit)
        height:stackTitle.height+panel.warningCount*(thumbHeight+spacing)+(remaining.visible?remaining.height+spacing:0)
        readonly property real thumbHeight:Math.round(197*panel.grid)
        readonly property real spacing:Math.round(20*panel.grid)
        readonly property real start:stackTitle.height+spacing
        visible:panel.warning && !panel.stacked
        anchors.verticalCenter:parent.verticalCenter
        anchors.verticalCenterOffset:-6*panel.grid
        opacity:panel.headingLevel
        transform:Translate {x:(panel.headingLevel-1)*33*panel.grid}
        Row {
            id:stackTitle
            spacing:12*panel.grid
            Caption {text:panel.heading;px:panel.small?22:28;font.weight:Font.DemiBold}
            Rectangle {
                visible:panel.group
                anchors.verticalCenter:parent.verticalCenter
                width:Math.max(height,counter.implicitWidth+16*panel.grid);height:32*panel.unit;radius:height/2
                color:"#26ffffff";border.color:"#25ffffff"
                Caption {id:counter;text:String(panel.games.length);px:19;anchors.centerIn:parent}
            }
        }
        Caption {
            id:remaining
            anchors.bottom:parent.bottom
            visible:panel.games.length>2
            text:"+"+(panel.games.length-2)+"   "+I18n.tr("Open games")
            px:19
        }
    }
    // One delegate per visible game survives the warning/list transition.
    // Animating its coordinates preserves the loaded image and input target.
    Repeater {
        // Read mode directly. Intermediate changes to a pair of dependent
        // booleans must not drop the model for a frame and unload its covers.
        model:panel.mode==="list" || panel.mode==="warning" && !panel.stacked ? panel.railCount:0
        delegate:Snapshot {
            id:runningCard
            objectName:"runningCard"+index
            z:moveCards.running?3:1
            required property int index
            readonly property bool linked:index<panel.warningCount
            readonly property real t:linked?panel.mix:1
            readonly property real arc:linked?panel.curve:0
            readonly property real intro:linked && panel.flowing?1:panel.progress(89,420)
            readonly property real targetWidth:(overview.width-(panel.visibleCards-1)*overview.gap)/panel.visibleCards
            readonly property real targetX:panel.side+index*(targetWidth+overview.gap)
            readonly property real targetY:Math.round(546*panel.grid)+(panel.height-900*panel.grid)*.6
            readonly property real originY:warningStack.y+warningStack.start+index*(warningStack.thumbHeight+warningStack.spacing)
            position:(panel.mode==="list"?panel.firstCard:0)+index
            item:panel.games[position] || null
            marked:panel.list && position===panel.index && !panel.region
            visible:!!item && (linked || panel.list)
            opacity:linked?intro:panel.progress(89,420)
            width:warningStack.width*(1-t)+targetWidth*t
            height:warningStack.thumbHeight*(1-t)+Math.round(201*panel.grid)*t
            x:warningStack.x*(1-t)+targetX*t+(1-intro)*97*panel.grid
            y:originY*(1-t)+targetY*t-54*arc*panel.grid
            transform:Scale {
                origin.x:runningCard.width/2;origin.y:runningCard.height/2
                xScale:1-.042*runningCard.arc-.054*(1-runningCard.intro)
                yScale:xScale
            }
        }
    }

    Item {
        id:overview
        visible:panel.list || panel.current
        x:panel.side;width:panel.span;height:parent.height
        readonly property real centerHeight:height*(panel.current?.645:.59)
        readonly property real gap:Math.round(28*panel.grid)
        readonly property string timeText:panel.observed(panel.game)
        readonly property string provider:panel.source(panel.game)
        Row {
            opacity:panel.entrance
            transform:Translate {x:(panel.entrance-1)*52*panel.grid}
            y:Math.round(heightOffset*panel.grid)
            readonly property real heightOffset:panel.small?130:175
            spacing:Math.round(13*panel.unit)
            GameSymbol {iconName:panel.current?"clock":"grid";size:Math.round(25*panel.unit);anchors.verticalCenter:parent.verticalCenter}
            Caption {
                text:panel.current?I18n.tr("Current game"):panel.heading+"   ·   "+panel.games.length
                px:panel.small?18:22;font.weight:Font.DemiBold
            }
        }
        Caption {
            opacity:panel.headingLevel
            transform:Translate {x:(panel.headingLevel-1)*33*panel.grid}
            y:Math.round((panel.small?192:232)*panel.grid)
            width:parent.width*.95
            px:panel.narrow?34:panel.small?47:75
            font.letterSpacing:-2*panel.grid;font.weight:Font.Bold
            text:panel.title
        }
        Caption {
            opacity:panel.headingLevel
            transform:Translate {y:(1-panel.headingLevel)*30*panel.grid}
            y:Math.round((panel.small?289:339)*panel.grid)
            px:panel.small?18:23;color:"#ebeef5"
            width:parent.width
            text:panel.problem || [overview.provider,overview.timeText?I18n.tr("Time in focus")+"   "+overview.timeText:
                I18n.tr("Game running")].filter(Boolean).join("   ·   ")
        }
        Row {
            opacity:panel.actionLevel
            transform:Translate {y:(1-panel.actionLevel)*34*panel.grid}
            y:Math.round((panel.small?367:412)*panel.grid)
            spacing:Math.round(18*panel.grid)
            Repeater {
                model:overview.visible?panel.actions:[]
                delegate:GameAction {
                    required property var modelData
                    required property int index
                    entry:modelData
                    marked:panel.current?panel.region===0 && panel.index===index:panel.region===1 && panel.commandIndex===index
                    primary:marked || (index===0 && (panel.list?panel.region===0:panel.region===2))
                    onClicked:{
                        if(panel.current){panel.region=0;panel.index=index}
                        else {panel.region=1;panel.commandIndex=index}
                        panel.choose(entry)
                    }
                }
            }
        }
        Caption {
            visible:panel.list && panel.games.length>panel.visibleCards
            anchors.right:parent.right;y:overview.centerHeight-height
            text:(panel.index+1)+" / "+panel.games.length
            px:20
        }
        Caption {
            y:Math.round(542*panel.grid)
            visible:panel.current && !panel.narrow
            px:24;font.weight:Font.DemiBold
            text:I18n.tr("Game shortcuts")
        }
        Row {
            visible:panel.current
            y:Math.round(602*panel.grid)
            spacing:overview.gap
            Repeater {
                model:panel.current?panel.shortcuts:[]
                delegate:Button {
                    id:tile
                    required property int index
                    required property var modelData
                    readonly property bool marked:panel.region===2 && panel.commandIndex===index
                    readonly property int total:panel.shortcuts.length
                    width:(overview.width-(total-1)*overview.gap)/total
                    height:Math.round(165*panel.grid)
                    focusPolicy:Qt.NoFocus
                    enabled:!panel.busy
                    padding:0;hoverEnabled:true
                    Accessible.name:modelData.label
                    Accessible.selected:marked
                    text:modelData.label
                    onClicked:panel.shortcut(modelData.id)
                    background:Item {
                        GameCover {
                            anchors.fill:parent
                            symbol:tile.modelData.icon
                            tint:"#1d2532"
                            radius:Math.round(17*panel.grid)
                            picture:panel.game?.stills?.[tile.index] || panel.thumb(panel.game)
                        }
                        Rectangle {
                            anchors.fill:parent
                            radius:Math.round(17*panel.grid)
                            color:panel.solid?"#1a202b":"#9f040911"
                            border.color:"#33ffffff"
                        }
                        Ring {visible:tile.marked || tile.hovered}
                    }
                    contentItem:Column {
                        leftPadding:Math.round(20*panel.grid)
                        topPadding:Math.round(24*panel.grid)
                        spacing:Math.round(12*panel.grid)
                        Row {
                            spacing:Math.round(14*panel.grid)
                            GameSymbol {iconName:tile.modelData.icon;size:Math.round(32*panel.grid)}
                            Caption {visible:!!tile.modelData.count;text:String(tile.modelData.count || "");px:18}
                        }
                        Caption {
                            width:tile.width-2*parent.leftPadding
                            text:tile.text;px:panel.small?16:22;font.weight:Font.DemiBold
                            wrapMode:Text.Wrap;maximumLineCount:2
                        }
                    }
                }
            }
        }
    }
    Column {
        id:decision
        visible:panel.confirming
        x:panel.side
        width:panel.span
        spacing:Math.round(20*panel.grid)
        anchors.verticalCenter:parent.verticalCenter
        anchors.verticalCenterOffset:-10*panel.grid
        opacity:panel.entrance
        transform:Translate {y:(1-panel.entrance)*16*panel.grid}
        Row {
            spacing:20*panel.grid
            GameCover {
                width:Math.round(130*panel.grid);height:Math.round(76*panel.grid)
                radius:14*panel.grid
                picture:panel.confirming?panel.game?.capsule || panel.thumb(panel.game):""
                symbol:"game"
            }
            Column {
                anchors.verticalCenter:parent.verticalCenter
                spacing:5*panel.grid
                Caption {width:panel.span-165*panel.grid;text:panel.title;px:panel.small?22:28;font.weight:Font.DemiBold}
                Status {item:panel.game;px:panel.small?16:20}
            }
        }
        Item {height:7*panel.grid;width:1}
        Caption {
            id:decisionTitle
            width:parent.width
            px:panel.small?39:54;font.letterSpacing:-1.3*panel.grid;font.weight:Font.DemiBold
            wrapMode:Text.Wrap;maximumLineCount:2
            text:I18n.tr(panel.closing?"Closing game…":panel.failed?"The game is still running":"Close this game?")
        }
        Caption {
            width:Math.min(610*panel.unit,panel.span)
            text:panel.problem || (panel.closing?I18n.tr("Waiting for the game to close."):
                panel.failed?I18n.tr("Check for a save prompt."):I18n.tr("Unsaved progress may be lost.")+
                (panel.group?" "+I18n.tr("Your other games will stay open."):""))
            px:panel.small?19:24;wrapMode:Text.Wrap;lineHeight:1.25;color:"#e0e4ed";maximumLineCount:4
        }
        Item {height:15*panel.grid;width:1}
        Row {
            spacing:18*panel.grid
            Repeater {
                model:panel.confirming?panel.rows:[]
                delegate:GameAction {
                    required property int index
                    required property var modelData
                    entry:modelData;marked:panel.index===index
                    onClicked:panel.choose(entry)
                }
            }
        }
    }
    ControllerPrompt {
        anchors.left:parent.left;anchors.leftMargin:panel.side
        anchors.verticalCenter:footer.verticalCenter
        visible:(panel.list || panel.current) && panel.canClose && !panel.busy && width+panel.side+12<footer.x
        action:2;caption:I18n.tr("Close game");foreground:"white";factor:panel.unit*1.26
        actionable:true
        onActivated:panel.navigate(2)
    }
    Row {
        id:footer
        opacity:panel.progress(112,325)
        transform:Translate {y:(1-panel.progress(112,325))*18*panel.grid}
        anchors.right:parent.right;anchors.rightMargin:panel.side
        anchors.bottom:parent.bottom;anchors.bottomMargin:height*.9+19*panel.grid
        spacing:Math.round(32*panel.grid)
        ControllerPrompt {
            action:1;caption:I18n.tr("Back");foreground:"white";factor:panel.unit*1.26
            actionable:true;onActivated:panel.navigate(1)
        }
        ControllerPrompt {
            visible:!panel.busy && !panel.selected?.disabled
            action:0;caption:I18n.tr((panel.list && !panel.region || panel.current && !panel.region && !panel.index)?"Resume":"Select")
            foreground:"white";factor:panel.unit*1.26;prominent:true
            actionable:true;onActivated:panel.navigate(0)
        }
    }
}
