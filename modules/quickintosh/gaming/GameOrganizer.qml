pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// Keep the same library selection under the sheet. Only explicit changes to
// collections are written to disk. Browsing and filter choices stay local.
FocusScope {
    id:pane
    required property var library
    readonly property var prefs:SettingsPreferences.accessibility
    readonly property var entries:menu.rows
    readonly property alias sheet:menu
    readonly property var entry:keyboard.item
    readonly property var selectedCollection:library.collections.find(c=>c.name===collection) || null
    readonly property bool filtered:page==="filter"
    readonly property bool editing:!!form
    property var selectedGame:null
    property var trail:[]
    property string page:"organize"
    property string form:""
    property string collection:""
    property string pending:""
    property string feedback:""
    readonly property var poster:selectedGame || library.release
    readonly property var games:library.games.filter(g=>!g.hidden && !g.media)
    readonly property string details:{
        if(feedback)return feedback
        if(page==="delete")return I18n.tr("Only this collection will be removed. Your games and files will remain on this computer.")
        if(filtered)return I18n.tr("Games found")+"  ·  "+library.filtered.length
        if(page==="collection" || page==="members")return I18n.tr("Games in collection")+"  ·  "+(selectedCollection?.members.length || 0)
        if(page==="view" || page==="selected")return selectedGame?.name || ""
        return I18n.tr("Game library")+"  ·  "+games.length+"     "+I18n.tr("Collections")+"  ·  "+library.collections.length
    }
    signal dismissed()
    focus:true
    Component.onCompleted:{
        selectedGame=library.release
        load(library.toolPage)
    }
    function load(mode,i=0) {
        page=mode
        feedback=""
        menu.index=menu.selectable(i)
        library.tool=menu.index
        Qt.callLater(restore)
    }
    function restore() {
        if(!visible || editing)return
        menu.forceActiveFocus()
        menu.reveal()
    }
    function open(mode,i=0) {
        trail=trail.concat([{mode:page,index:menu.index}])
        load(mode,i)
    }
    function back() {
        if(editing){form="";Qt.callLater(restore);return}
        if(!trail.length){dismissed();return}
        const prior=trail[trail.length-1]
        trail=trail.slice(0,-1)
        load(prior.mode,prior.index)
    }
    function navigate(code) {
        if(keyboard.active)keyboard.item?.navigate(code)
        else if(code===4)back()
        else menu.navigate(code)
    }
    function rotate(list,current,step) {
        const i=list.indexOf(current)
        return list[(Math.max(0,i)+list.length+(step || 1))%list.length]
    }
    function action(id,label,icon,value="") {
        return {id,label:I18n.tr(label),icon,value:String(value)}
    }
    function stepper(id,label,icon,value) {
        return Object.assign(action(id,label,icon,value),{stepper:true})
    }
    function toggle(id,label,icon,on) {
        return Object.assign(action(id,label,icon),{toggle:!!on})
    }
    function rows() {
        const l=library, g=selectedGame, c=selectedCollection
        if(filtered) {
            const result=[
                toggle("installed","Installed","drive",l.filter===2),
                toggle("controller","Supported by controller","game",l.controllerOnly),
                toggle("favorites","Favorites","heart",l.tab===2),
                stepper("origin","Game source","grid",l.originFilter?l.editor.sourceLabel(l.originFilter):I18n.tr("All launchers"))]
            if(l.categories.length)result.push(stepper("category","Categories","tag",l.category || I18n.tr("All categories")))
            if(l.collections.length)result.push(stepper("group","Collection","folder",l.collectionName || I18n.tr("All collections")))
            result.push(toggle("recent","Recent games","clock",l.filter===1),toggle("hidden","Hidden","eye-off",l.filter===3))
            return result
        }
        if(page==="view")return [
            stepper("layout","Cover format","layout",I18n.tr(l.posters?"Posters":"Wide covers")),
            stepper("density","Covers per row","grid",l.coverGrid.columns),
            toggle("art","Library game art","image",prefs.gamingBackdrop),
            toggle("logo","Game logo","image",prefs.gamingLogo),
            toggle("video","Video previews","play",prefs.gamingVideos),
            toggle("repeat","Repeat preview","refresh-cw",prefs.gamingLoop)]
        if(page==="collections")return [action("create","New collection","folder-plus")].concat(l.collections.map((it,i)=>({
            id:"group:"+i,label:it.name,icon:"folder",value:String(it.members.length)})))
        if(page==="collection"){
            const actions=[action("show","View collection","grid")]
            if(g)actions.push(action("member",c?.members.includes(g.uid)?"Remove this game":"Add this game","star",g.name))
            actions.push(action("games","Games in collection","list"),action("rename","Rename collection","edit"),
                         action("delete","Delete collection","trash"))
            return actions
        }
        if(page==="members")return games.map((it,i)=>({id:"member:"+i,label:it.name,game:it,toggle:c?.members.includes(it.uid) || false}))
        if(page==="delete")return [action("cancel","Cancel","back"),action("remove","Delete collection","trash")]
        if(page==="selected" && g) {
            const running=l.isRunning(g)
            const visibility=Object.assign(action("visibility",g.hidden?"Restore to library":"Hide from library",g.hidden?"eye":"eye-off"),{
                disabled:running || !l.historyAvailable,
                detail:running?I18n.tr("Close the game first."):!l.historyAvailable?I18n.tr("Library changes are unavailable."):""})
            if(g.hidden)return [visibility]
            return [action("edit","Game options","settings"),toggle("favorite","Favorite","star",g.favorite),
                action("progress","Local data","chart"),action("collections","Collections","folder"),visibility]
        }
        if(l.browsingMedia)return [action("media","Back","back"),action("refresh","Refresh","refresh-cw")]
        const options=[l.tab===3?action("media","Choose media apps","plus"):action("add","Add game","plus")]
        if(l.inLibrary)options.push(action("collections","Collections","folder",l.collections.length))
        options.push(stepper("sort","Sort","list",l.alphabetical?"A–Z":I18n.tr("Recent")),
            action("view","View options","layout",I18n.tr(l.posters?"Posters":"Wide covers")))
        if(l.inLibrary)options.push(action("hidden","Hidden","eye-off",l.games.filter(it=>it.hidden).length))
        options.push(action("refresh","Refresh library","refresh-cw"))
        if(g && !g.media)options.push(g.hidden?
            Object.assign(action("visibility","Restore to library","eye",g.name),{disabled:l.isRunning(g) || !l.historyAvailable}):
            action("selected","Game options","settings",g.name))
        if(l.tab===3)options.push(action("add","Add game","plus"))
        return options
    }
    function change(action,name,uid="",target="") {
        if(library.busy)return
        pending=action
        feedback=""
        library.run("collection",uid,{action,name,target})
    }
    function saveName(value) {
        const name=value.trim()
        const rename=form==="rename"
        form=""
        if(library.collections.some(g=>g.name.toLowerCase()===name.toLowerCase() && (!rename || g.name!==collection))) {
            feedback=I18n.tr("Collection already exists.")
        } else if(rename)change("rename",collection,"",name)
        else change("new",name,selectedGame?.uid || "")
        Qt.callLater(restore)
    }
    Connections {
        target:pane.library
        function onBusyChanged() {
            if(pane.library.busy || !pane.pending)return
            const op=pane.pending
            pane.pending=""
            if(pane.library.failed){pane.feedback=I18n.tr("Could not update the collection.");return}
            if(op==="delete" || op==="rename") {
                pane.trail=pane.trail.slice(0,Math.max(0,pane.trail.length-(op==="delete"?2:1)))
                pane.load("collections")
            } else Qt.callLater(pane.restore)
        }
    }
    function membership(game) {
        if(!game || !selectedCollection)return
        change(selectedCollection.members.includes(game.uid)?"remove":"add",collection,game.uid)
    }
    function press(key,d) {
        const l=library
        const step=d || 1
        if(key.startsWith("group:")){collection=l.collections[Number(key.slice(6))].name;open("collection");return}
        if(key.startsWith("member:")){membership(games[Number(key.slice(7))]);return}
        switch(key) {
        case "sort":l.alphabetical=!l.alphabetical;break
        case "view":case "collections":case "selected":case "delete":open(key);break
        case "media":dismissed();if(l.browsingMedia)l.go(3);else l.run("browse");break
        case "layout":prefs.gamingPosters=!prefs.gamingPosters;break
        case "density":prefs.gamingDensity=(l.density+3-step)%3;break
        case "art":prefs.gamingBackdrop=!prefs.gamingBackdrop;break
        case "logo":prefs.gamingLogo=!prefs.gamingLogo;break
        case "video":prefs.gamingVideos=!prefs.gamingVideos;break
        case "repeat":prefs.gamingLoop=!prefs.gamingLoop;break
        case "installed":l.filter=l.filter===2?0:2;break
        case "recent":l.filter=l.filter===1?0:1;break
        case "favorites":l.tab=l.tab===2?1:2;break
        case "controller":l.controllerOnly=!l.controllerOnly;break
        case "origin":l.originFilter=rotate([""].concat(l.providers),l.originFilter,step);break
        case "category":l.nextCategory(step);break
        case "group":l.collectionName=rotate([""].concat(l.collections.map(c=>c.name)),l.collectionName,step);break
        case "hidden":
            if(filtered)l.filter=l.filter===3?0:3
            else {const hidden=l.filter===3;l.resetFilters();l.filter=hidden?0:3;dismissed()}
            break
        case "create":case "rename":form=key;break
        case "cancel":back();break
        case "member":membership(selectedGame);break
        case "games":open("members");break
        case "remove":change("delete",collection);break
        case "show":l.resetFilters();l.collectionName=collection;dismissed();break
        case "refresh":dismissed();l.run(l.browsingMedia?"browse":"list");break
        case "add":dismissed();l.editNew();break
        case "edit":dismissed();l.run("edit");break
        case "progress":dismissed();l.market?.host.community.open("game",selectedGame);break
        case "visibility":{
            if(!selectedGame || !l.historyAvailable || l.isRunning(selectedGame))return
            const uid=selectedGame.uid, restore=selectedGame.hidden
            if(!l.games.some(g=>g.uid===uid && g.hidden===restore))return
            l.run("hide",uid)
            dismissed()
            break
        }
        case "favorite":dismissed();l.run("favorite",selectedGame.uid);break
        }
    }
    GameSheet {
        id:menu
        anchors.fill:parent
        full:true
        cinematic:true
        columnFraction:.44
        breadcrumb:I18n.tr("Library")
        title:pane.page==="collection"?pane.collection:I18n.tr(({organize:"Organize library",filter:"Filter games",
            collections:"Collections",members:"Games in collection",delete:"Delete collection?",view:"Library view",selected:"Game options"})[pane.page] || "Library")
        description:pane.details
        artwork:pane.prefs.gamingLogo && !simple ? pane.poster?.logo || "":""
        landscape:GameImages.landscape(pane.poster)
        symbol:"grid"
        rows:pane.rows()
        enabled:!pane.editing
        busy:pane.library.busy
        onIndexChanged:if(pane.library && pane.library.tool>=0)pane.library.tool=index
        onChoose:(key,delta)=>pane.press(key,delta)
        onDismissed:pane.back()
        onMore:pane.back()
        shortcut:pane.filtered?I18n.tr("Reset filters"):""
        secondaryShortcut:pane.filtered?I18n.tr("Apply filters"):""
        onShortcutPressed:pane.library.resetFilters()
        onSecondaryPressed:if(pane.filtered)pane.dismissed()
    }
    Loader {
        id:keyboard
        anchors.fill:parent
        active:pane.editing
        focus:active
        sourceComponent:GameTextEntry {
            title:I18n.tr(pane.form==="rename"?"Rename collection":"New collection")
            context:I18n.tr("Library")
            scene:GameImages.landscape(pane.poster)
            fieldIcon:"folder"
            acceptLabel:I18n.tr(pane.form==="rename"?"Save":"Create")
            relatedTitle:I18n.tr("Selected games")
            relatedGames:pane.form==="rename"?pane.games.filter(g=>pane.selectedCollection?.members.includes(g.uid)):
                pane.selectedGame?[pane.selectedGame]:[]
            showGames:relatedGames.length>0
            initial:pane.form==="rename"?pane.collection:""
            limit:60
            onAccepted:value=>pane.saveName(value)
            onCanceled:pane.back()
        }
    }
}
