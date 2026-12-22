pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.components
import qs.services

FocusScope {
    id:home
    required property var flow
    readonly property var market:flow.market
    readonly property var host:market.host
    readonly property var selection:flow.searching ? null : flow.product
    readonly property var prefs:SettingsPreferences.accessibility
    readonly property bool simple:prefs.reduceTransparency || prefs.increaseContrast
    readonly property real u:Math.min(2,Math.max(.79,Math.min(width/1450,height/835)))*Math.min(1.4,prefs.textScale)
    readonly property real side:Math.round(host.browser?.margin || Math.min(.0575*width,135))
    readonly property bool compact:width<990*u || height<660*u
    readonly property bool wishing:market.favorites
    readonly property bool posters:wishing && !!selection
    readonly property int visibleCards:width<700*u?3:compact?4:5
    readonly property real gap:Math.round(23*u)
    readonly property real tile:Math.round((width-2*side-(visibleCards-1)*gap)/visibleCards)
    readonly property real cardWidth:posters?Math.min(tile,height*.329):tile
    readonly property real cardHeight:Math.round(posters?cardWidth*1.5:Math.min(height*.191,cardWidth*.5625))
    readonly property string action:posters?I18n.tr("Game options"):selection ?
        I18n.tr(flow.readyEntry ? "Play game" : selection.origins.length ? "Download" : "Game options") :
        I18n.tr(market.filtered?"All games":"Add source")
    readonly property bool ready:!market.busy && market.loaded
    focus:true
    function go(index) {
        if(index===2){flow.open("options");return}
        const browser=host.browser
        market.close()
        browser?.changeTab(index)
    }
    function reveal() {
        if(cards.count && cards.currentIndex>=0)cards.positionViewAtIndex(cards.currentIndex,ListView.Contain)
    }
    onVisibleChanged:if(visible){forceActiveFocus();Qt.callLater(reveal)}else heroCursor=-1
    Component.onCompleted:{forceActiveFocus();Qt.callLater(reveal)}
    onSelectionChanged: {
        if(GameMotion.duration(1))change.restart()
        Qt.callLater(reveal)
    }
    Keys.onPressed:event=>{
        Controllers.method="keyboard"
        let button=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_F,Qt.Key_S,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,
            Qt.Key_O,Qt.Key_I,Qt.Key_Q,Qt.Key_E,Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].indexOf(event.key)
        if(event.key===Qt.Key_Enter || event.key===Qt.Key_Space)button=0
        if(event.key===Qt.Key_X)button=2
        if(event.key===Qt.Key_Y)button=3
        if(button>=0 && (!event.isAutoRepeat || button>=11))flow.navigate(button)
        event.accepted=true
    }
    component Copy: Text {
        color:"white";font.family:"SF Pro Text";font.pixelSize:Math.round(20*home.u)
        textFormat:Text.PlainText;elide:Text.ElideRight
    }
    GameBackdrop {
        id:backdrop
        anchors.fill:parent
        game:home.selection
        artwork:home.prefs.gamingBackdrop && !home.simple
        immersive:true
        browsing:home.posters
        previewEnabled:home.visible && !home.flow.typing && !home.market.playing
    }
    property int heroCursor:-1
    readonly property bool inHeader:!!header.cursor
    function quickAction(){
        if(!selection)flow.navigate(0)
        else if(flow.readyEntry)flow.play()
        else flow.open("origins")
    }
    function headerInput(b){
        if(header.cursor){
            if(!header.navigate(b,false))return false
            if(b===12 && !posters)heroCursor=0
            return true
        }
        if(b===11){
            if(heroCursor<0 && !posters)heroCursor=0
            else {heroCursor=-1;header.enter()}
            return true
        }
        if(heroCursor<0)return false
        if(b===13 || b===14){
            heroCursor=selection?Math.max(0,Math.min(2,heroCursor+(b===14?1:-1))):(b===14?2:0)
            return true
        }
        const chosen=heroCursor
        heroCursor=-1
        if(b===0 && chosen===1 && selection){flow.open("product");return true}
        if(b===0 && chosen===2){flow.open("options");return true}
        if(b===0){quickAction();return true}
        return b===1 || b===12
    }
    Connections {
        target:Controllers
        function onMethodChanged(){if(Controllers.method==="pointer")home.heroCursor=-1}
    }
    GameHeader {
        id:header
        x:home.side;y:Math.round(.0445*home.height)
        width:parent.width-2*x;height:implicitHeight
        scene:backdrop
        returnLabel:home.wishing?I18n.tr("Store"):""
        onReturnRequested:home.flow.back()
        tabs:home.wishing?[]:home.host.browser?.tabs || []
        current:2
        factor:home.host.browser?.fontScale || home.u
        ink:"white"
        playing:home.market.playing
        runningTitle:home.host.activeTitle
        runningEntry:home.host.entry
        runningCount:home.host.running.games.length
        downloading:home.market.working.length
        solid:home.simple
        seeking:!!home.market.term
        onChange:index=>home.go(index)
        community:home.wishing?null:home.host.community
        onCycle:next=>home.go(next?3:1)
        onSettings:{home.market.close();home.host.browser?.go(4)}
        onResume:{home.market.close();home.host.running.manage()}
        onSocial:home.go(4)
        onDownloads:home.flow.open("downloads")
        onFindGames:home.flow.edit("search")
    }
    NumberAnimation {
        id:change;target:hero;property:"opacity";from:.5;to:1
        duration:GameMotion.duration(315);easing.type:Easing.OutCubic
    }
    Item {
        id:hero
        visible:!home.posters
        x:home.side
        width:parent.width-2*x
        y:header.y+header.height+12*home.u
        height:Math.max(0,shelf.y-y-20*home.u)
        Column {
            width:parent.width
            anchors.verticalCenter:parent.verticalCenter
            spacing:Math.round(Math.min(20*home.u,hero.height*.064))
            Copy {
                readonly property var store:home.selection?.origins.find(o=>o.kind==="store" && o.provider!=="public")
                visible:(!!store || !!home.selection?.freeSteam) && !home.compact
                text:store?I18n.tr("In your library"):I18n.tr("Free to play")
                font.pixelSize:Math.round(18*home.u)
                font.weight:Font.DemiBold
            }
            Item {
                width:Math.min(parent.width*.65,780*home.u)
                height:Math.max(0,Math.min(154*home.u,hero.height*.46))
                Image {
                    id:titleArt
                    width:Math.min(parent.width,445*home.u)
                    height:parent.height
                    source:!home.simple && home.prefs.gamingLogo?home.flow.titleLogo:""
                    asynchronous:true;sourceSize:Qt.size(876,365)
                    fillMode:Image.PreserveAspectFit
                    horizontalAlignment:Image.AlignLeft;verticalAlignment:Image.AlignBottom
                    visible:status===Image.Ready
                }
                Copy {
                    visible:!titleArt.visible
                    anchors.fill:parent
                    text:home.selection?.name || (home.market.busy ? I18n.tr("Loading…") : home.market.filtered ? I18n.tr("No games found") : I18n.tr("Store"))
                    font.family:"SF Pro Display";font.pixelSize:Math.round(68*home.u);font.weight:Font.Bold
                    fontSizeMode:Text.Fit;minimumPixelSize:18;maximumLineCount:2
                    wrapMode:Text.Wrap;verticalAlignment:Text.AlignBottom
                }
            }
            Copy {
                width:parent.width*(home.compact?1:.7)
                text:home.market.error ? home.market.reason(home.market.error) :
                    home.selection ? [home.selection.favorite ? I18n.tr("Wishlist"):"",home.selection.installed?I18n.tr("Installed on this computer"):""].filter(Boolean).join("    ·    ") :
                    home.market.offline ? home.market.reason("network") : home.market.filtered ? I18n.tr("Try another title or remove the filters.") : I18n.tr("Find games in your accounts and download sources.")
                visible:text.length>0
                color:home.market.error?"#ffc4ad":"#f0f4fd"
                font.weight:Font.Medium
            }
            Row {
                spacing:15*home.u
                GamePlayButton {
                    height:Math.min(hero.height*.23,58*home.u)
                    width:Math.min(implicitWidth,home.width*.44)
                    scene:backdrop
                    factor:home.u
                    marked:home.heroCursor===0
                    text:home.action
                    detailsOnly:!home.selection || (!home.flow.readyEntry && !home.selection.origins.length)
                    symbol:home.flow.readyEntry?"play":"download"
                    enabled:!home.market.busy
                    onClicked:home.quickAction()
                }
                Button {
                    id:details
                    visible:!!home.selection
                    enabled:!home.market.busy
                    hoverEnabled:true
                    text:I18n.tr("Details")
                    Accessible.name:text
                    height:options.height
                    width:Math.min(home.width*.29,implicitContentWidth+46*home.u)
                    onClicked:home.flow.open("product")
                    background:GameGlass {
                        scene:backdrop;light:false;solid:home.simple;action:true
                        focused:details.visualFocus || home.heroCursor===1;hovered:details.hovered;down:details.down
                    }
                    contentItem:Copy {
                        text:details.text
                        font.weight:Font.DemiBold
                        horizontalAlignment:Text.AlignHCenter
                        verticalAlignment:Text.AlignVCenter
                    }
                }
                Button {
                    id:options
                    hoverEnabled:true
                    text:I18n.tr("Store options")
                    Accessible.name:text
                    width:height;height:Math.min(hero.height*.23,58*home.u)
                    onClicked:home.flow.open("options")
                    background:GameGlass {
                        scene:backdrop;light:false;solid:home.simple;action:true
                        focused:options.visualFocus || home.heroCursor===2;hovered:options.hovered;down:options.down
                    }
                    contentItem:Item {
                        Row {
                            anchors.centerIn:parent;spacing:4*home.u
                            Repeater {model:3;Rectangle{width:5*home.u;height:width;radius:width/2;color:"white"}}
                        }
                    }
                }
            }
        }
    }
    GameLibraryHeading {
        visible:home.posters
        x:home.side
        width:home.width-2*x
        anchors.bottom:shelf.top
        anchors.bottomMargin:Math.round(29*home.u)
        height:Math.max(36,Math.min(home.height*.204,shelf.y-header.y-header.height-48*home.u))
        ink:"white"
        scaleFactor:home.u
        game:home.selection
        collectionTitle:I18n.tr("Wishlist")
        collectionIcon:"book"
        favorites:home.market.count
        immersive:false
        provider:[home.market.channelLabel,home.market.term,home.selection?.origins[0]?.label].filter(Boolean).join("    ·    ")
        onDetails:home.flow.navigate(0)
    }
    Column {
        id:shelf
        x:home.side;width:parent.width-x*2
        anchors.bottom:footer.top;anchors.bottomMargin:Math.round((home.posters?home.height*.061:(home.compact?39:61)*home.u))
        spacing:23*home.u
        visible:home.market.products.length>0
        RowLayout {
            visible:!home.posters
            width:parent.width
            Copy {
                Layout.fillWidth:true;font.weight:Font.DemiBold;font.pixelSize:Math.round(25*home.u)
                text:home.flow.filterTitle || I18n.tr(home.market.publicLoaded ? "Featured games" : "Your catalogue")
            }
            Copy {
                text:(home.market.offset*24+home.flow.index+1)+"  /  "+home.market.count
                font.pixelSize:Math.round(17*home.u);color:"#c9d0df"
            }
        }
        ListView {
            id:cards
            width:parent.width;height:home.cardHeight
            orientation:ListView.Horizontal
            spacing:home.gap
            model:home.flow.searching ? [] : home.market.products
            currentIndex:home.flow.index
            boundsBehavior:Flickable.StopAtBounds
            highlightMoveDuration:GameMotion.duration(185)
            highlightFollowsCurrentItem:false
            delegate:AbstractButton {
                id:card
                required property var modelData
                required property int index
                width:home.cardWidth;height:cards.height
                focusPolicy:Qt.NoFocus
                hoverEnabled:true
                text:modelData.name
                Accessible.selected:ListView.isCurrentItem
                onClicked:{home.flow.index=index;home.flow.navigate(0)}
                HoverHandler {onPointChanged:if(hovered && !cards.moving)home.flow.index=card.index}
                scale:ListView.isCurrentItem && !home.prefs.reduceMotion ? 1.032:1
                Behavior on scale {NumberAnimation{duration:GameMotion.duration(205);easing.type:Easing.OutCubic}}
                background:GameArt {id:cover;game:card.modelData;portrait:home.posters}
                contentItem:Item {
                    Rectangle {
                        anchors.fill:parent;anchors.margins:-5
                        radius:cover.radius+5;visible:!header.cursor && home.heroCursor<0 && card.ListView.isCurrentItem
                        border.width:Math.max(2,home.u*3);border.color:"white";color:"transparent"
                    }
                    Copy {
                        visible:!cover.labeled
                        x:12;anchors.bottom:parent.bottom;anchors.bottomMargin:12
                        width:parent.width-2*x
                        text:card.text;font.pixelSize:Math.round(17*home.u);font.weight:Font.DemiBold
                    }
                }
                Copy {
                    visible:!home.posters
                    anchors.top:parent.bottom
                    anchors.topMargin:Math.round(9*home.u)
                    width:parent.width
                    font.pixelSize:Math.round(16*home.u)
                    color:"#e1e3eb"
                    text:card.modelData.name
                }
                padding:0
            }
        }
    }
    component Hint:ControllerPrompt {
        factor:home.u;foreground:"white";actionable:true
        onActivated:home.flow.navigate(action)
    }
    Item {
        id:footer
        x:home.side;width:parent.width-2*x
        anchors.bottom:parent.bottom;anchors.bottomMargin:Math.round(.037*home.height)
        height:Math.round(30*home.u)
        Row {
            anchors.verticalCenter:parent.verticalCenter
            spacing:28*home.u
            Hint {visible:!!home.selection && (!home.compact || home.posters);action:2;caption:I18n.tr(home.selection?.favorite?"Remove from wishlist":"Wishlist")}
            Hint {visible:home.posters && !home.compact;action:6;caption:I18n.tr("Store options")}
            Hint {visible:!home.posters && home.width>745*home.u;action:3;caption:I18n.tr("Search games")}
            Hint {visible:!home.posters && home.width>590*home.u;action:4;caption:I18n.tr("Downloads")}
        }
        Row {
            anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter
            spacing:28*home.u
            Hint {action:1;caption:I18n.tr("Back")}
            Hint {action:0;caption:home.inHeader?I18n.tr("Select"):home.heroCursor===2?I18n.tr("Store options"):home.heroCursor===1?I18n.tr("Details"):home.heroCursor<0 && home.selection ? I18n.tr("Game details"):home.action;prominent:true}
        }
    }
}
