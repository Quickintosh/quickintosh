pragma ComponentBehavior: Bound
import QtQuick
import qs.services
import qs.components

FocusScope {
    id:screen
    required property var hub
    readonly property var audio:hub.audio
    readonly property var host:audio.host
    readonly property var lib:host.browser
    readonly property var stats:hub.library
    readonly property bool playing:MprisState.hasPlayer
    readonly property bool solid:SettingsPreferences.accessibility.reduceTransparency || SettingsPreferences.accessibility.increaseContrast
    readonly property real unit:Math.min(width/1600,height/900)
    readonly property real type:Math.max(.73,unit)*Math.min(1.38,SettingsPreferences.accessibility.textScale)
    readonly property bool narrow:width<1040*type
    readonly property real margin:width*.0575
    readonly property var sections:{
        let list=[]
        if(playing)list.push({id:"now",label:I18n.tr("Now Playing"),icon:"play"})
        else if(hub.current && !audio.player)list.push({id:"resume",label:I18n.tr("Resume music"),icon:"play"})
        list.push({id:"liked",label:I18n.tr("Liked songs"),icon:"heart",value:stats.liked},
            {id:"lists",label:I18n.tr("Playlists"),icon:"list",value:stats.lists.length},
            {id:"albums",label:I18n.tr("Albums"),icon:"image",value:stats.albums},
            {id:"artists",label:I18n.tr("Artists"),icon:"users",value:stats.artists},
            {id:"recent",label:I18n.tr("Listening history"),icon:"clock"},
            {id:"all",label:I18n.tr("Tracks"),icon:"music",value:stats.songs},
            {id:"importMusic",label:I18n.tr("Import music"),icon:"plus"})
        if(playing)list.push({id:"players",label:I18n.tr("Players"),icon:"headphones",value:MprisState.players.length},
            {id:"queue",label:I18n.tr("Playing Next"),icon:"list"})
        return list
    }
    readonly property string section:menu.selection?.id || ""
    readonly property string previewKey:section==="now" || section==="resume" || section==="queue"?"recent":
        section==="importMusic"?"all":section
    readonly property var samples:hub.samples[previewKey] || []
    readonly property var choices:{
        if(previewKey==="lists")return stats.lists.map(p=>({label:p.title,id:"list:"+p.id,art:p.art || "",item:p,
            value:duration(p.seconds),detail:p.count===1?I18n.tr("1 track"):I18n.tr("%1 tracks").arg(p.count)}))
        if(previewKey==="players")return MprisState.players.map((p,i)=>({id:"player:"+i,
            label:p.identity,detail:p.trackTitle || "",icon:"headphones"}))
        return samples.map((p,i)=>({label:previewKey==="albums"?p.album:previewKey==="artists"?p.artist:p.title,
            art:p.art || "",item:p,detail:previewKey==="artists"?"":p.artist,value:p.size || audio.stamp(p.seconds)}))
    }
    readonly property string title:section===previewKey?menu.selection?.label || "":
        I18n.tr(previewKey==="recent"?"Recently played":"Tracks")
    readonly property var choice:results.selection
    readonly property string reason:audio.error?audio.reason(audio.error):audio.busy?I18n.tr("Loading…"):
        I18n.tr(previewKey==="lists"?"No playlists yet":previewKey==="liked"?"Like songs to find them here.":
                previewKey==="recent"?"Play a track to see it here.":"Find a song or import your music.")
    function duration(value) {
        if(!value)return ""
        const seconds=Math.round(value)
        return Math.floor(seconds/3600)>0?Math.floor(seconds/3600)+" h "+Math.floor(seconds%3600/60)+" min":audio.stamp(seconds)
    }
    function select(i) {
        if(!sections[i])return
        hub.category=i
        hub.onRight=false
        hub.pick=0
    }
    function open(i) {
        if(!sections[i] || audio.busy)return
        select(i)
        hub.press(sections[i].id)
    }
    function activate(i,options=false) {
        const entry=choices[i]
        if(!entry || audio.busy)return
        hub.onRight=true
        hub.pick=i
        if(entry.id){
            if(options && previewKey==="lists"){hub.activeList=entry.item;hub.open("listEdit")}
            else hub.press(entry.id)
        } else if(previewKey==="albums")hub.browse({view:"album",label:entry.item.album,artist:entry.item.artist})
        else if(previewKey==="artists")hub.browse({view:"artist",label:entry.item.artist})
        else if(options) {
            hub.collection={items:samples,more:false,start:0}
            hub.song=entry.item
            hub.open("song")
        } else hub.browse({view:previewKey},i)
    }
    function changeTab(index) {
        if(!lib || audio.busy)return
        audio.close()
        lib.changeTab(index)
    }
    function navigate(b) {
        if(bar.navigate(b,(hub.onRight?hub.pick:hub.category)<=0))return
        if(b===1){hub.navigate(b);return}
        if(b===5){if(host.gameVisible){audio.close();host.resume()}return}
        if(b===9 || b===10){changeTab(b===9?2:4);return}
        if(b===11 || b===12){(hub.onRight?results:menu).step(b===11?-1:1);return}
        if(b===13){hub.onRight=false;return}
        if(b===14 && choices.length){hub.onRight=true;return}
        if(audio.busy)return
        if(b===0){if(hub.onRight)activate(hub.pick);else open(hub.category)}
        else if(b===2)hub.edit("make")
        else if(b===3)hub.open("importMusic")
        else if(b===4)hub.open("find")
        else if(b===6 && hub.onRight)activate(hub.pick,true)
        else if(b===6)hub.open("effects")
        else if(b===8 && playing)hub.open("now")
    }
    onSectionsChanged:if(hub.category>=sections.length)select(0)
    onChoicesChanged:{
        if(hub.pick>=choices.length)hub.pick=0
        if(!choices.length)hub.onRight=false
    }
    Component.onCompleted:{forceActiveFocus();Qt.callLater(hub.updateShelf)}
    Keys.onPressed:event=>{
        Controllers.method="keyboard"
        let b=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_F,Qt.Key_S,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,Qt.Key_O,Qt.Key_I,
               Qt.Key_Q,Qt.Key_E,Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].indexOf(event.key)
        if(event.key===Qt.Key_Space || event.key===Qt.Key_Enter)b=0
        if(event.key===Qt.Key_X)b=2
        if(event.key===Qt.Key_Y)b=3
        if(b>=0 && (!event.isAutoRepeat || b>=11))navigate(b)
        event.accepted=true
    }
    GameAtmosphere {
        id:scene
        music:true
        picture:GameImages.musicScene
        base:"black"
        amount:.7
    }
    GameHeader {
        id:bar
        visible:!!screen.lib
        x:screen.margin
        y:40*screen.unit
        width:parent.width-2*x
        height:visible?implicitHeight:0
        scene:scene
        current:3
        factor:screen.type
        solid:screen.solid
        ink:"white"
        community:screen.host.community
        tabs:screen.lib?.tabs || []
        playing:!!screen.lib?.playing
        runningEntry:screen.lib?.runningEntry || null
        runningTitle:screen.lib?.runningTitle || ""
        runningCount:screen.host.running.games.length
        downloading:screen.host.commerce.working.length
        seeking:false
        onFindGames:screen.hub.open("find")
        onCycle:next=>screen.changeTab(next?4:2)
        onChange:index=>screen.changeTab(index)
        onDownloads:{screen.audio.close();screen.host.commerce.open("downloads")}
        onResume:{screen.audio.close();screen.host.running.manage()}
        onSocial:screen.changeTab(4)
        onSettings:{screen.audio.close();screen.lib.go(4)}
    }
    component Heading:Text {
        font.weight:Font.DemiBold
        color:"white"
        textFormat:Text.PlainText
        elide:Text.ElideRight
    }
    Heading {
        visible:!bar.visible
        text:"‹    "+I18n.tr("Music")
        x:screen.margin
        y:50*screen.unit
        font.pixelSize:Math.round(23*screen.type)
        TapHandler {onTapped:screen.hub.back()}
    }
    Item {
        id:body
        x:screen.margin
        y:Math.max(155*screen.unit,bar.y+bar.height+27*screen.unit)
        width:parent.width-2*x
        height:Math.max(0,footer.y-y-30*screen.unit)
        Heading {
            id:name
            width:menu.width
            font.pixelSize:Math.round((screen.narrow?33:46)*screen.type)
            font.letterSpacing:-1.1*screen.type
            text:I18n.tr("Your collection")
        }
        Heading {
            x:results.x+14*screen.type
            anchors.baseline:name.baseline
            font.pixelSize:Math.round(30*screen.type)
            text:screen.title
            width:parent.width-x
        }
        GameSplitList {
            id:menu
            width:parent.width*(screen.narrow?.44:.312)
            y:name.height+Math.min(41*screen.unit,parent.height*.056)
            height:Math.max(0,parent.height-y)
            line:Math.max(49,Math.min(65,(height/screen.sections.length)/screen.type-5))
            factor:screen.type
            model:screen.sections
            chosen:screen.hub.category
            marked:!bar.cursor && !screen.hub.onRight
            highlighted:true
            onMoved:i=>screen.select(i)
            onPicked:i=>screen.open(i)
            onOptions:i=>{screen.select(i);screen.hub.open("effects")}
        }
        GameSplitList {
            id:results
            x:parent.width*(screen.narrow?.5:.394)
            y:menu.y-4*screen.unit
            height:Math.max(0,parent.height-y)
            width:parent.width-x
            model:screen.choices
            factor:screen.type
            line:Math.max(65,Math.min(87,height/Math.max(1,Math.min(6,count))/screen.type-5))
            chosen:screen.hub.pick
            marked:!bar.cursor && screen.hub.onRight
            preview:true
            placeholder:screen.reason
            onMoved:i=>screen.hub.pick=i
            onPicked:i=>screen.activate(i)
            onOptions:i=>screen.activate(i,true)
        }
    }
    component Hint:ControllerPrompt {
        actionable:true
        factor:screen.type*1.13
        foreground:"white"
        onActivated:screen.navigate(action)
    }
    Item {
        id:footer
        x:screen.margin
        width:parent.width-2*x
        y:screen.height-78*screen.unit
        Row {
            spacing:36*screen.unit
            Hint {action:2;caption:I18n.tr("New playlist");visible:!screen.narrow}
            Hint {action:3;caption:I18n.tr("Import music")}
            Hint {action:6;caption:I18n.tr(screen.hub.onRight?screen.previewKey==="lists"?"Playlist options":"Track options":"Playback");visible:!screen.narrow}
        }
        Row {
            anchors.right:parent.right
            spacing:36*screen.unit
            Hint {action:1;caption:I18n.tr("Back")}
            Hint {action:0;prominent:true;caption:bar.cursor?I18n.tr("Select"):I18n.tr("Open")}
        }
        Heading {
            visible:!!screen.audio.error || screen.audio.busy
            anchors.horizontalCenter:parent.horizontalCenter
            y:-32*screen.type
            width:parent.width
            horizontalAlignment:Text.AlignHCenter
            text:screen.reason
            font.pixelSize:Math.round(19*screen.type)
        }
    }
}
