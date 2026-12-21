pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import qs.services

Scope {
    id: art
    required property var host
    readonly property var service: host.mediaService
    readonly property bool busy: !!service?.busy
    property var matches: []
    property var preview: null
    property int match: 0
    property string message: ""
    readonly property var fields: [cover,capsule,banner,logo,video]
    readonly property string appId: steamId.text.trim() || (host.game?.source==="steam" ? host.game.steamId : "")
    readonly property bool anyFile: fields.some(i=>i.text.length>0)
    property alias query: term.text
    property alias externalId: steamId.text
    function load(data) {
        preview=null
        message=""
        matches=[]
        match=0
        term.text=host.game?.name || ""
        steamId.text=data.steamId || ""
        cover.text=data.cover || ""
        banner.text=data.banner || ""
        logo.text=data.logo || ""
        capsule.text=data.capsule || ""
        video.text=data.video || ""
    }
    function save() {
        return {steamId:steamId.text.trim(),cover:cover.text,banner:banner.text,logo:logo.text,
                capsule:capsule.text,video:video.text}
    }
    function request(findMatch) {
        if(!service || busy)return
        message=""
        if(findMatch) {
            matches=[]
            service.execute("search",{action:"search",term:term.text.trim() || host.titleText.trim().slice(0,120)})
        } else service.fetch("fetch",appId,SettingsPreferences.accessibility.gamingGallery)
        Qt.callLater(()=>host.focusById("cancelMedia"))
    }
    function result(context,request,data) {
        if(context==="search") {
            matches=data.matches || []
            match=0
            if(matches.length)steamId.text=matches[0].id
            else message=I18n.tr("No matches. Try another name or enter an App ID.")
            Qt.callLater(()=>host.focusById(matches.length ? "matches":"term"))
        } else if(context==="fetch" && data.item?.id===request.id) {
            preview=data.item
            message=I18n.tr("Artwork downloaded")+"  ·  "+preview.name
            Qt.callLater(()=>host.focusById("fetch"))
        } else failure()
    }
    function failure() {
        message=I18n.tr("Could not get artwork from Steam. Your local files are unchanged.")
        Qt.callLater(()=>host.focusById("search"))
    }
    GameField {id:term;name:"term";label:I18n.tr("Game title");hint:art.host.titleText;maximumLength:120}
    GameField {
        id:steamId
        name:"steamId"
        label:"Steam App ID"
        hint:art.host.game?.source==="steam" ? art.host.game.steamId : I18n.tr("Optional")
        maximumLength:10
        onTextChanged:if(art.preview?.id!==art.appId){art.preview=null;art.message=""}
    }
    GameField {id:cover;name:"cover";label:I18n.tr("Poster");picker:"image";glyph:"image";hint:I18n.tr("Automatic")}
    GameField {id:capsule;name:"capsule";label:I18n.tr("Wide cover");picker:"image";glyph:"image";hint:I18n.tr("Automatic")}
    GameField {id:banner;name:"banner";label:I18n.tr("Game banner");picker:"image";glyph:"image";hint:I18n.tr("Automatic")}
    GameField {id:logo;name:"logo";label:I18n.tr("Game logo");picker:"image";glyph:"image";hint:I18n.tr("Automatic")}
    GameField {id:video;name:"video";label:I18n.tr("Video preview");picker:"video";glyph:"video";hint:"WebM, MP4, M4V"}
    readonly property var controls:fields.map(f=>f.row()).concat([
        {id:"online",label:I18n.tr("Search Steam"),icon:"search",value:appId},
        {id:"resetArt",label:I18n.tr("Restore automatic artwork"),icon:"refresh-cw",disabled:!anyFile}])
    readonly property var online:{
        if(busy)return [{id:"cancelMedia",label:I18n.tr("Cancel"),icon:"back"}]
        const rows=[term.row(),{id:"search",icon:"search",label:I18n.tr("Search Steam"),disabled:!(term.text.trim() || host.titleText.trim())}]
        if(matches.length)rows.push({id:"matches",icon:"list",stepper:true,label:I18n.tr("Search results"),
            value:matches[match].name+"  ·  "+matches[match].id})
        rows.push(steamId.row(),{id:"fetch",label:I18n.tr(SettingsPreferences.accessibility.gamingVideos ?
            "Download artwork and preview":"Download artwork"),icon:"download",disabled:!/^[1-9][0-9]{0,9}$/.test(appId)})
        return rows
    }
    function adjust(id,step) {
        if(id==="resetArt"){fields.forEach(f=>f.text="");host.focusById("cover")}
        else if(id==="matches"){
            match=(match+step+matches.length)%matches.length
            steamId.text=matches[match].id
        } else if(id==="cancelMedia"){service.cancel();Qt.callLater(()=>host.focusById("search"))}
        else if(id==="fetch" || id==="search")request(id==="search")
    }
}
