pragma ComponentBehavior: Bound
import QtQuick
import qs.services

GameSheet {
    id:panel
    required property var hub
    readonly property var audio:hub.audio
    readonly property string mode:hub.mode
    readonly property var library:hub.library
    readonly property var settings:hub.prefs
    readonly property var item:mode==="song" || mode==="addList"?hub.song:mode==="queueEdit"?hub.row:
        selected?.item?.title || selected?.item?.art ? selected.item:hub.current
    readonly property bool playing:MprisState.hasPlayer
    readonly property bool external:playing && !audio.own
    readonly property var tones:({flat:"Flat",voice:"Voices",bass:"Bass",acoustic:"Acoustic",electronic:"Electronic",night:"Night"})
    readonly property var headings:({home:"Music library",importMusic:"Import music",find:"Search music",players:"Players",queue:"Playing Next",
        queueEdit:"Track options",lists:"Playlists",addList:"Add to playlist",listEdit:"Playlist options",effects:"Playback",
        tone:"Equalizer",presets:"Presets",custom:"Custom preset",manage:"Music folder",all:"Tracks",recent:"Recently played",
        liked:"Liked songs",artists:"Artists",albums:"Albums",web:"Search online",radio:"Track radio",search:"Search results",clearQueue:"Clear queue?",
        removeList:"Delete playlist?"})
    function row(id,label,icon="",detail="",value="") {return {id:id,label:I18n.tr(label),icon:icon,detail:detail,value:String(value || "")}}
    function toggle(id,label,t) {return {id:id,label:I18n.tr(label),toggle:!!t}}
    function step(id,label,x) {return {id:id,label:I18n.tr(label),stepper:true,value:String(x)}}
    function signed(n) {return (n>0?"+":"")+n}
    function track(item,i) {
        return {id:(mode==="queue"?"jump:":"track:")+i,label:mode==="artists"?item.artist:mode==="albums"?item.album:item.title,
            art:item.art,item:item,icon:item.art?"":"music",detail:mode==="artists"?"":item.artist || "",
            value:item.size?String(item.size):audio.stamp(item.length || item.seconds),terminal:true}
    }
    onSecondaryPressed:if(mode==="playlist")hub.reorder=!hub.reorder;else hub.open("find")
    secondaryShortcut:mode==="playlist" && selected?.item?I18n.tr(hub.reorder?"Done":"Reorder playlist"):""
    accept:hub.reorder?I18n.tr("Done"):""
    full:true
    cinematic:true
    sceneMass:.96
    albumBackdrop:true
    breadcrumb:mode==="home"?I18n.tr("Console media"):I18n.tr("Music")
    statusText:playing?MprisState.identity:I18n.tr("Music")
    statusIcon:playing?"headphones":"music"
    readonly property bool showTrack:!!(item?.title || playing) && !["album","artist","playlist","lists","artists","albums","recent","search","web","radio","liked","all"].includes(mode)
    artworkWidth:.27
    artworkHeight:.404
    artworkTop:.255
    columnFraction:.51
    feature:cover?jacket:null
    Component {
        id:jacket
        Item {GameCover {picture:panel.cover;width:Math.min(parent.width,parent.height);radius:width*.072}}
    }
    GameMusicTabs {
        hub:panel.hub
        visible:panel.mode==="queue" && panel.width>980*factor
        anchors.horizontalCenter:parent.horizontalCenter
        y:Math.round(43*panel.height/900)
        factor:Math.min(panel.unit,panel.height/750)
        z:2
    }
    busy:audio.busy || !audio.state
    heading:playing?MprisState.identity:I18n.tr("Music")
    readonly property string cover:mode==="playlist"?hub.activeList?.art || item?.art || "":
        item?.art || MprisState.nativeArtUrl || library.picks?.[0]?.art || ""
    artwork:""
    landscape:cover
    symbol:mode==="tone"?"chart":mode==="find"?"search":mode==="importMusic"?"drive":"music"
    shortcut:hub.reorder?"":mode==="lists" && selected?.item?I18n.tr("Playlist options"):
        (mode==="queue" || hub.collecting && !["artists","albums"].includes(mode)) && selected?.item ? I18n.tr("Track options") :
         mode==="effects"?"":I18n.tr("Playback")
    listHeading:showTrack?I18n.tr(headings[mode] || "Track options"):mode==="playlist"?I18n.tr(hub.reorder?"Reorder playlist":"Tracks"):""
    title:{
        if(showTrack && !narrow)return item?.title || MprisState.trackTitle
        if(mode==="playlist")return hub.activeList?.title || I18n.tr("Playlists")
        if(mode==="custom")return hub.custom
        if(mode==="song")return hub.song?.title || ""
        if(mode==="album" || mode==="artist")return hub.request.label || I18n.tr("Music")
        return I18n.tr(headings[mode] || "Music")
    }
    description:{
        if(audio.error)return audio.reason(audio.error)
        if(busy)return I18n.tr("Loading…")
        if(mode==="find")return I18n.tr("Online searches send your query to the selected service.")
        if(mode==="importMusic")return I18n.tr("Import local tracks, M3U or PLS playlists, or a public music link.")
        if(mode==="manage")return hub.activeFolder?.path || ""
        if(mode==="tone" || mode==="presets")return I18n.tr("Changes affect music in QuickGaming only.")
        if(mode==="effects" && external)return I18n.tr("These effects apply to the QuickGaming player.")
        if(mode==="queue")return ShelfState.queueMoveError?I18n.tr("Could not change the queue."):
            !hub.queue.fetched?I18n.tr("Loading Playing Next…"):!hub.queue.supported?I18n.tr("This player does not expose Playing Next."):
                MprisState.trackTitle
        if(mode==="lists" || mode==="addList")return I18n.tr("Playlists on this computer")
        if(mode==="playlist" && hub.activeList?.count)return I18n.tr("%1 tracks").arg(hub.activeList.count)+"   ·   "+audio.stamp(hub.activeList.seconds)
        if(showTrack)return [item?.artist || MprisState.trackArtist,item?.album || MprisState.trackAlbum].filter(Boolean).join("   ·   ")
        if(mode==="home" && playing)return [MprisState.trackTitle,MprisState.trackArtist].filter(Boolean).join("   ·   ")
        if(hub.collecting && !hub.collection.items.length)return I18n.tr("No tracks found.")
        if(mode==="home")return I18n.tr("Find a song or import your music.")
        if(mode==="listEdit" || mode==="removeList")return hub.activeList?.title || ""
        return item?[item.title,item.artist,item.album].filter(Boolean).join("   ·   "):""
    }
    rows:{
        let items=[]
        if(mode==="home") {
            if(playing)items.push(row("now","Now Playing","play",MprisState.trackTitle))
            if(hub.current && !audio.player)items.push(row("resume","Resume music","play",hub.current.title))
            items.push(row("find","Search music","search"),row("all","Tracks","music","",library.songs),
                row("liked","Liked songs","check-circle","",library.liked),row("lists","Playlists","grid","",library.lists.length),
                row("albums","Albums","image","",library.albums),row("artists","Artists","users","",library.artists),
                row("recent","Recently played","clock"),row("importMusic","Import music","plus"),row("effects","Playback","settings"))
            if(playing)items.push(row("players","Players","volume"),row("queue","Playing Next","grid"))
            return items
        }
        if(mode==="find")return [row("local","Music library","search"),row("youtube","YouTube","play"),
                row("soundcloud","SoundCloud","cloud"),row("url","Music link","share","YouTube · SoundCloud · Bandcamp"),row("importMusic","Import music","plus")]
        if(mode==="players")return MprisState.players.map((p,i)=>({id:"player:"+i,label:p.identity,
            detail:p.trackTitle || "",icon:p===MprisState.activePlayer?"check":"music"}))
        if(mode==="importMusic")return [row("folder","Choose folder","drive"),row("file","Choose file","music"),
            row("list","Import playlist","document","M3U · M3U8 · PLS"),row("url","Music link","share","YouTube · SoundCloud · Bandcamp")].concat(
            library.folders.map(f=>({id:"folder:"+f.id,label:f.path,icon:"drive",value:String(f.count)})))
        if(mode==="manage")return [row("scan","Refresh","clock"),row("forget","Remove folder from library","minus",I18n.tr("Files stay on disk."))]
        if(mode==="queue"){
            const list=(hub.queue.items || []).map((t,i)=>track(t,i))
            if(audio.own && list.length)list.push(row("clearQueue","Clear queue","minus"))
            return list.length?list:[row("back","Back","back")]
        }
        if(mode==="queueEdit"){
            if(hub.queue.reorderable)items.push(row("up","Move up","grid"),row("down","Move down","grid"))
            if(hub.queue.editable)items.push(row("remove","Remove from queue","minus"))
            items.push(row("jump","Play","play"))
            return items
        }
        if(mode==="clearQueue")return [row("back","Cancel","back"),row("clear","Clear queue","minus")]
        if(mode==="lists" || mode==="addList")return [row("make","New playlist","plus")].concat(library.lists.map(q=>({
            id:"list:"+q.id,label:q.title,item:q,value:String(q.count),icon:"music"})))
        if(mode==="listEdit")return [row("rename","Rename playlist","edit"),row("removeList","Delete playlist","minus")]
        if(mode==="removeList")return [row("back","Cancel","back"),row("delete","Delete playlist","minus")]
        if(mode==="song" && hub.song) {
            const song=hub.song
            items.push(row("play","Play","play"),row("next","Play next","plus"),row("append","Add to queue","grid"),
                row("addList","Add to playlist","music"),toggle("like","Liked song",song.liked))
            if(song.provider!=="local")items.push(toggle("save","Save in library",song.saved))
            if(song.album)items.push(row("album","View album","image",song.album))
            if(song.artist)items.push(row("artist","View artist","users",song.artist))
            items.push(row("radio","Track radio","volume"))
            if(hub.request.view==="playlist")items.push(row("drop","Remove from playlist","minus"))
            return items
        }
        if(hub.collecting) {
            items=hub.collection.items.map((t,i)=>track(t,i))
            if(hub.collection.more)items.push(row("nextPage","Next page","grid"))
            if(hub.collection.start)items.push(row("prevPage","Previous page","back"))
            if(!items.length)items.push(row("find","Search music","search"),row("importMusic","Import music","plus"))
            return items
        }
        if(!audio.state)return []
        if(mode==="effects") {
            const time=settings.sleep
            items.push(step("volume","Volume",settings.volume+"%"),row("tone","Equalizer","chart"),
                toggle("normalize","Normalize volume",settings.normalize),step("speed","Playback speed",settings.speed+"×"),
                step("pitch","Pitch",signed(settings.pitch)),toggle("shuffle","Shuffle",settings.shuffle),
                step("loop","Repeat",I18n.tr(({None:"Off",Playlist:"Queue",Track:"Track"})[settings.loop] || "Off")),
                step("sleep","Sleep timer",time==="queue"?I18n.tr("End of queue"):time==="track"?I18n.tr("End of track"):time?time+" min":I18n.tr("Off")))
            if(audio.player)items.push(row("stop","Stop music","minus"))
            return items
        }
        if(mode==="tone"){
            if(!audio.state?.frequencies)return []
            items=[toggle("eq","Equalizer",settings.eq),row("presets","Presets","chart")]
            for(const [i,f] of audio.state.frequencies.entries())items.push({id:"freq:"+i,
                label:(f>=1000?f/1000+" kHz":f+" Hz"),stepper:true,value:signed(settings.gains[i])+" dB",progress:(settings.gains[i]+12)/24})
            items.push(row("preset","Save preset","plus"))
            return items
        }
        if(mode==="presets") {
            for(const key of audio.state.presets)items.push(row("tone:"+key,tones[key],"chart"))
            for(const key of Object.keys(settings.custom))items.push({id:"custom:"+key,label:key,icon:"settings"})
            if(Object.keys(settings.custom).length<12)items.push(row("preset","Save preset","plus"))
            return items
        }
        if(mode==="custom")return [row("tone:"+hub.custom,"Apply","check"),row("removePreset","Remove preset","minus")]
        return []
    }
}
