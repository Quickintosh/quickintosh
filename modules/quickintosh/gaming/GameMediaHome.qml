pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import qs.services
import qs.components

Item {
    id:media
    required property var library
    readonly property var market:library.market
    readonly property var audio:market.host.audio
    readonly property real factor:library.fontScale
    readonly property real unit:Math.max(.52,Math.min(width/1600,height/900))
    readonly property real typeSize:Math.min(factor,Math.max(.76,unit)*Math.min(1.4,SettingsPreferences.accessibility.textScale))
    readonly property real margin:library.margin
    readonly property bool solid:!library.transparent
    readonly property bool small:width<1140*typeSize || height<670*typeSize
    readonly property bool thin:width<850*typeSize
    readonly property bool active:visible && !library.covered && enabled
    readonly property bool hasPlayer:MprisState.hasPlayer
    readonly property bool pausable:MprisState.canTogglePlaying
    readonly property var picks:{
        const items=audio.library.picks || []
        return audio.own && items.length>1?items.filter(t=>t.id!==audio.current?.id):items
    }
    readonly property var first:picks[0] || null
    readonly property string cover:hasPlayer?MprisState.nativeArtUrl || "":first?.art || ""
    readonly property string title:hasPlayer?MprisState.trackTitle || MprisState.identity:first?.title || I18n.tr("Music")
    readonly property string byline:(hasPlayer?[MprisState.trackArtist,MprisState.trackAlbum]:[first?.artist,first?.album]).filter(Boolean).join("  ·  ")
    readonly property var links:[
        {key:"find",icon:"search",label:I18n.tr("Search music")},
        {key:"home",icon:"grid",label:I18n.tr("Your collection")},
        {key:"clips",icon:"video",label:I18n.tr("Game clips")},
        {key:"apps",icon:"monitor",label:I18n.tr("Media apps")}
    ]
    readonly property var apps:library.filtered
    readonly property var shelf:picks.length?picks:apps.length?apps:[
        {key:"importMusic",icon:"folder-plus",label:I18n.tr("Import music")},
        {key:"find",icon:"search",label:I18n.tr("Search online")},
        {key:"apps",icon:"monitor",label:I18n.tr("Media apps")}
    ]
    readonly property var commands:hasPlayer?[
        {key:"toggle",icon:MprisState.isPlaying && pausable?"pause":"play",
         label:I18n.tr(!pausable?"Open player":MprisState.isPlaying?"Pause":"Play music")},
        {key:"queue",icon:"list",label:I18n.tr("Queue")},
        {key:"lyrics",icon:"mic",label:I18n.tr("Lyrics")}
    ]:first?[
        {key:"start",icon:"play",label:I18n.tr("Listen now")},
        {key:"home",icon:"grid",label:I18n.tr("Your collection")}
    ]:[{key:"importMusic",icon:"plus",label:I18n.tr("Import music")}]
    // 0 = transport, 1 = shortcuts, 2 = albums/apps.
    property int region:2
    property int command:0
    property int link:0
    property int current:0
    readonly property var selected:shelf[current]
    readonly property var focused:region===2?selected:region===0?commands[command]:links[link]
    readonly property string accept:region===2 && picks.length?I18n.tr(selected?.isAlbum?"View album":"Play track"):
        focused?.label || I18n.tr("Open")
    onActiveChanged:if(active)audio.previewLibrary()
    Component.onCompleted:if(active)audio.previewLibrary()
    onCommandsChanged:command=Math.min(command,commands.length-1)
    onShelfChanged:current=Math.min(current,Math.max(0,shelf.length-1))
    function invoke(key) {
        if(key==="clips")market.host.capture.browse()
        else if(key==="apps") {
            if(apps.length)library.showMedia(0,false)
            else library.run("browse")
        } else if(key==="start")play(first)
        else if(key==="toggle" && pausable)MprisState.togglePlaying()
        else audio.open(key==="toggle"?"now":key)
    }
    function play(track) {
        if(!track?.id)return
        audio.open("now")
        if(audio.visible)audio.send({op:"play",ids:[track.id]})
    }
    function choose(i) {
        current=i
        region=2
        const item=shelf[i]
        if(!item)return
        if(!picks.length) {
            if(item.uid)library.launch(item,false)
            else invoke(item.key)
        } else if(item.isAlbum)audio.open("home",{view:"album",label:item.album,artist:item.artist})
        else play(item)
    }
    function navigate(b) {
        if(b===2) {audio.open("home");return}
        if(b===3) {audio.open("find");return}
        if(b===4){library.organize();return}
        if(b===8 && hasPlayer){audio.open("now");return}
        if(b===6) {
            if(region===2 && picks.length)audio.open("home",{song:selected})
            else if(region===2 && selected?.uid)library.showMedia(current,true)
            else audio.open("effects")
            return
        }
        if(b===0) {
            if(region===2)choose(current)
            else if(focused)invoke(focused.key)
        } else if(region===2) {
            if(b===11)region=current>=Math.ceil(Math.min(rail.columns,shelf.length)*.76) && current>0?1:0
            else if(b===13 || b===14)current=Math.max(0,Math.min(shelf.length-1,current+(b===13?-1:1)))
        } else if(region===1) {
            if(b===11)link=Math.max(0,link-1)
            else if(b===12 && link===links.length-1)region=2
            else if(b===12)link++
            else if(b===13)region=0
        } else {
            if(b===13)command=Math.max(0,command-1)
            else if(b===14 && command===commands.length-1)region=1
            else if(b===14)command++
            else if(b===12)region=2
        }
    }
    GameAtmosphere {
        id:scene
        picture:media.solid?"":media.cover
        amount:.53
        base:media.solid?"#08090e":"#24223f"
    }
    GameHeader {
        id:header
        x:media.margin
        y:Math.round(39*media.unit)
        width:parent.width-x*2
        height:implicitHeight
        scene:scene
        tabs:media.library.tabs
        current:3
        downloading:media.market.working.length
        community:media.market.host.community
        onSocial:media.market.host.community.open("me")
        onDownloads:media.market.open("downloads")
        factor:media.factor
        ink:"white"
        playing:media.library.playing
        runningEntry:media.library.runningEntry
        runningTitle:media.library.runningTitle
        runningCount:media.library.runningGames.length
        onResume:media.library.manageGames()
        solid:media.solid
        seeking:false
        onChange:index=>media.library.changeTab(index)
        onCycle:next=>media.library.shoulder(next)
        onSettings:media.library.go(4)
        onFindGames:media.audio.open("find")
    }
    component LabelText:Text {
        property real px:20
        textFormat:Text.PlainText
        font.pixelSize:Math.round(px*media.typeSize)
        elide:Text.ElideRight
        maximumLineCount:1
        color:"white"
    }
    component Action:Button {
        id:action
        required property var spec
        required property bool marked
        property bool primary:false
        property bool compact:false
        property bool menu:false
        text:spec.label
        padding:0
        hoverEnabled:true
        implicitWidth:Math.ceil(content.implicitWidth+40*media.typeSize)
        implicitHeight:Math.round((menu?61:47)*media.typeSize)
        background:Rectangle {
            radius:action.menu?height*.27:height*.5
            color:action.primary?"#f5f5f8":action.down?"#54ffffff":action.hovered || action.marked?"#35ffffff":action.menu?"transparent":"#1bffffff"
            border.width:action.marked?Math.max(2,Math.round(2*media.unit)):0
            border.color:"white"
            Behavior on color {ColorAnimation {duration:GameMotion.duration(150)}}
            Rectangle {
                visible:action.marked && action.primary
                anchors.fill:parent
                anchors.margins:-4
                radius:height/2
                color:"transparent"
                border.width:2
                border.color:"white"
            }
        }
        contentItem:Item {
            Row {
                id:content
                anchors.verticalCenter:parent.verticalCenter
                x:action.menu?19*media.typeSize:Math.round((parent.width-width)/2)
                spacing:12*media.typeSize
                GameSymbol {
                    anchors.verticalCenter:parent.verticalCenter
                    iconName:action.spec.icon
                    size:Math.round((action.menu?23:19)*media.typeSize)
                    foreground:action.primary?"#15161d":"white"
                }
                LabelText {
                    visible:!action.compact
                    anchors.verticalCenter:parent.verticalCenter
                    width:action.menu?Math.max(0,action.width-92*media.typeSize):implicitWidth
                    text:action.text
                    color:action.primary?"#15161d":"white"
                    px:action.menu?20:18
                    font.weight:Font.Medium
                }
            }
            GameSymbol {
                visible:action.menu
                anchors.right:parent.right
                anchors.rightMargin:12*media.typeSize
                anchors.verticalCenter:parent.verticalCenter
                iconName:"chevron-down"
                rotation:-90
                size:Math.round(16*media.typeSize)
                foreground:"#c7ffffff"
            }
        }
    }
    Item {
        id:hero
        x:media.margin
        width:parent.width-x*2
        y:Math.max(header.y+header.height+12*media.unit,158*media.unit)
        height:Math.min(225*media.unit,Math.max(0,section.y-y-16*media.unit))
        GameCover {
            id:jacket
            visible:!media.thin && !!(media.hasPlayer || media.first)
            width:parent.height
            picture:media.cover
            Accessible.role:Accessible.Button
            Accessible.name:media.title
            Accessible.onPressAction:media.invoke(media.hasPlayer?"now":"start")
            TapHandler {onTapped:media.invoke(media.hasPlayer?"now":"start")}
        }
        Column {
            id:copy
            x:jacket.visible?jacket.width+40*media.unit:0
            width:shortcuts.x-x-12*media.unit
            spacing:7*media.unit
            anchors.verticalCenter:parent.verticalCenter
            Row {
                visible:!media.small && !!(media.hasPlayer || media.first)
                spacing:12*media.unit
                GameSymbol {anchors.verticalCenter:parent.verticalCenter;iconName:"volume-2";size:Math.round(22*media.unit)}
                LabelText {text:I18n.tr(media.hasPlayer?"Now Playing":media.first?.heard?"Recently played":"Your collection");px:19}
            }
            LabelText {
                width:parent.width
                text:media.title
                px:media.small?38:56
                font.weight:Font.DemiBold
                font.letterSpacing:-1*media.unit
                Accessible.role:Accessible.Button
                Accessible.onPressAction:media.invoke(media.hasPlayer?"now":media.first?"start":"find")
                TapHandler {onTapped:media.invoke(media.hasPlayer?"now":media.first?"start":"find")}
            }
            LabelText {
                visible:!!text && hero.height>138*media.typeSize
                width:parent.width
                text:media.byline || (!media.hasPlayer && !media.first?I18n.tr("Find a song or import your music."):"")
                color:"#dddde7"
                px:21
            }
            Item {width:1;height:11*media.unit;visible:!media.small}
            Row {
                spacing:15*media.unit
                Repeater {
                    model:media.commands
                    Action {
                        required property int index
                        required property var modelData
                        spec:modelData
                        primary:index===0
                        marked:media.region===0 && media.command===index
                        compact:copy.width<(media.hasPlayer?425:355)*media.typeSize && (index>0 || copy.width<270*media.typeSize)
                        onClicked:{media.region=0;media.command=index;media.invoke(spec.key)}
                    }
                }
            }
        }
        Column {
            id:shortcuts
            anchors.right:parent.right
            anchors.verticalCenter:parent.verticalCenter
            width:Math.min(435*media.typeSize,Math.max(381*media.unit,parent.width*(media.small?.38:.27)))
            spacing:4*media.unit
            Repeater {
                model:media.links
                Action {
                    required property int index
                    required property var modelData
                    width:shortcuts.width
                    height:Math.min(61*media.typeSize,Math.max(29,(hero.height-(media.links.length-1)*shortcuts.spacing)/media.links.length))
                    spec:modelData
                    marked:media.region===1 && media.link===index
                    menu:true
                    onClicked:{media.region=1;media.link=index;media.invoke(spec.key)}
                }
            }
        }
    }
    LabelText {
        id:section
        x:media.margin
        y:Math.max(header.y+header.height+148*media.unit,426*media.unit)
        width:parent.width-2*x
        px:28
        font.weight:Font.DemiBold
        text:I18n.tr(media.picks.length?media.first?.heard?"Listen again":"Your collection":media.apps.length?"Media apps":"Music and apps")
    }
    ListView {
        id:rail
        readonly property int columns:Math.min(7,Math.max(3,Math.round(width/Math.max(152*media.typeSize,240*media.unit))))
        readonly property real inset:Math.ceil(9*media.unit)
        x:media.margin-inset
        width:parent.width-2*x
        y:section.y+section.height+12*media.unit
        height:Math.max(0,footer.y-y-17*media.unit)
        orientation:ListView.Horizontal
        currentIndex:media.current
        clip:true
        boundsBehavior:Flickable.StopAtBounds
        highlightMoveDuration:GameMotion.duration(310)
        model:media.shelf
        delegate:Item {
            id:card
            required property var modelData
            required property int index
            property bool picked:media.region===2 && media.current===index
            property bool song:!!media.picks.length
            property string label:song?(modelData.isAlbum?modelData.album:modelData.title):modelData.name || modelData.label || ""
            width:rail.width/rail.columns
            height:rail.height
            Accessible.role:Accessible.Button
            Accessible.name:label
            Accessible.onPressAction:media.choose(index)
            Item {
                id:tile
                x:rail.inset
                y:rail.inset
                width:Math.min(parent.width-2*x,Math.max(0,parent.height-y-(card.song?66:40)*media.typeSize))
                height:width
                scale:card.picked && !SettingsPreferences.accessibility.reduceMotion?1.018:1
                Behavior on scale {NumberAnimation {duration:GameMotion.duration(235);easing.type:Easing.OutCubic}}
                Loader {
                    anchors.fill:parent
                    sourceComponent:card.modelData.uid?app:cover
                    Component {id:app;GameArt {game:card.modelData}}
                    Component {id:cover;GameCover {picture:card.modelData.art || "";symbol:card.modelData.icon || "music";tint:["#39355e","#293e55","#503550"][card.index%3]}}
                }
                Rectangle {
                    anchors.fill:parent
                    anchors.margins:-Math.max(3,5*media.unit)
                    border.width:Math.max(2,Math.ceil(2.8*media.unit))
                    border.color:"white"
                    color:"transparent"
                    radius:width*.1
                    opacity:card.picked || hover.hovered?1:0
                    Behavior on opacity {NumberAnimation {duration:GameMotion.duration(130)}}
                }
            }
            LabelText {
                id:album
                x:tile.x
                y:tile.y+tile.height+12*media.unit
                width:parent.width-2*x
                text:card.label
                font.weight:Font.DemiBold
                px:19
            }
            LabelText {
                visible:card.song
                x:tile.x
                y:album.y+album.height+2*media.unit
                width:album.width
                text:card.modelData.artist || ""
                color:"#c5c7d6"
                px:17
            }
            HoverHandler {id:hover}
            TapHandler {onTapped:media.choose(card.index)}
        }
    }
    component Hint:ControllerPrompt {
        foreground:"white"
        factor:media.typeSize*1.13
        actionable:true
        onActivated:media.library.navigate(action)
    }
    Item {
        id:footer
        x:media.margin
        y:parent.height-79*media.unit
        width:parent.width-2*x
        Row {
            spacing:Math.round(37*media.unit)
            Hint {action:8;caption:I18n.tr("Open player");visible:media.hasPlayer && !media.thin}
            Hint {action:2;caption:I18n.tr("Your collection");visible:!media.hasPlayer && !media.thin}
            Hint {action:3;caption:I18n.tr("Search music");visible:!media.small}
            Hint {action:6;caption:I18n.tr(media.region===2 && media.picks.length?"Track options":media.region===2 && media.selected?.uid?"Game options":"Playback");visible:!media.thin}
        }
        Row {
            anchors.right:parent.right
            spacing:Math.round(37*media.unit)
            Hint {action:1;caption:I18n.tr("Back")}
            Hint {action:0;caption:media.accept;prominent:true}
        }
    }
}
