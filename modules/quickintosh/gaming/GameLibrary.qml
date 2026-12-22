pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import QtQuick.Controls.Basic
import Quickshell
import Quickshell.Io
import Quickshell.Widgets
import qs.services
import qs.components
import qs.components.glass

FocusScope {
    id: root
    property var market: null
    readonly property alias cloud:cloudView
    // Favorites are a view of the library. Store and Social own their own
    // navigation stacks and return to the tab that opened them.
    readonly property int headerIndex:tab===2?1:tab
    function changeTab(index) {
        if(index===2)market?.open("store")
        else if(index===4)market?.host.community.open("home")
        else go(index)
    }
    function shoulder(next) {
        if(!next && headerIndex===0)go(4)
        else changeTab(headerIndex+(next?1:-1))
    }
    property var games: []
    onGamesChanged:if(market && !pickingApp)market.loaded=false
    property int tab: 0
    property bool settingsOpen: false
    readonly property var preferences: settingsLoader.item
    property int filter: 0
    property string category: ""
    property bool controllerOnly:false
    property string originFilter:""
    property string collectionName:""
    property var collections:[]
    property string toolPage:"organize"
    readonly property var providers:Array.from(new Set(games.map(g=>g.source).filter(Boolean))).sort()
    readonly property var collectionMembers:collections.find(c=>c.name===collectionName)?.members || []
    readonly property bool inLibrary:tab===1 || tab===2
    readonly property bool localResults:seeking && !keyboard && !browsingApps && !browsingMedia && !!game
    readonly property bool favoriteShelf:tab===2 && !seeking && !pickingApp
    readonly property bool browsingLibrary:inLibrary && !seeking && !browsingApps
    readonly property string activeFilters:[
        tab===2 ? I18n.tr("Favorites") : "",
        filter ? filters[filter] : "",
        collectionName,category,originFilter ? editor.sourceLabel(originFilter) : "",
        controllerOnly ? I18n.tr("Controller support") : "",
        alphabetical ? "A–Z" : ""
    ].filter(Boolean).join("  ·  ")
    function resetFilters() {
        category=""
        filter=0
        collectionName=""
        originFilter=""
        controllerOnly=false
        if(tab===2)tab=1
    }
    function organize(page="organize") {
        if(home)go(1)
        toolPage=page
        tool=0
    }
    property var mediaChoices: []
    property bool browsingMedia: false
    property bool showMediaApps:false
    readonly property bool mediaHome:tab===3 && !browsingMedia && !browsingApps && !seeking && !keyboard && !showMediaApps
    readonly property var mediaLanding:mediaLoader.item
    function showMedia(index,edit) {
        if(!filtered[index])return
        showMediaApps=true
        grid.currentIndex=index
        if(edit)run("edit")
    }
    property bool browsingApps:false
    readonly property bool pickingApp:browsingMedia || browsingApps
    property int appIndex:0
    readonly property var applicationPicker:applications.item
    property bool alphabetical: false
    property bool keyboard: false
    property string query:""
    readonly property string search:keyboard && keys.item?keys.item.field.text:query
    readonly property var virtualKeys:keys.item?.board || null
    readonly property var emptyActions:emptyPage.item
    readonly property bool emptyLibrary:!game && !keyboard && !mediaHome && !editing && !settingsOpen && !busy &&
        !launching && !blocked && !covered && !launchError && tool<0 && !cloudView.visible
    readonly property var backgroundGame:games.find(entry=>!entry.hidden && !entry.media) || null
    property string beforeSearch:""
    function finishSearch(value) {
        value=value.trim()
        if(value && !query)beforeSearch=game?.uid || ""
        const changed=query!==value
        query=value
        seeking=!!value
        if(changed){
            const restored=value ? 0 : Math.max(0,filtered.findIndex(g=>g.uid===beforeSearch))
            grid.currentIndex=restored
            appIndex=restored
            if(!value)beforeSearch=""
        }
        keyboard=false
        forceActiveFocus()
    }
    function clearSearch() {
        resetFilters()
        finishSearch("")
    }
    readonly property alias prompts:footer
    readonly property var tools:organizer.item
    readonly property alias topbar:header
    property bool failed: false
    property var launchError:null
    signal clearLaunchError()
    readonly property var failureView:recovery.item
    readonly property var failedTitle:launchError ? games.find(g=>g.uid===launchError.uid) || null:null
    function resolveFailure(review) {
        if(!launchError || !failureView)return
        const game=failedTitle
        const stream=!!launchError.streamKey
        if(review && (!game || busy || launching || !configurationAvailable))return
        clearLaunchError()
        forceActiveFocus()
        if(review && stream)cloudView.showSettings()
        else if(review)run("edit",game.uid,undefined,game)
    }
    property bool sessionError: false
    property bool historyAvailable:true
    property bool configurationAvailable:true
    property bool editing: false
    property string restore: ""
    property var savedView: ({})
    property string blocked: ""
    onBlockedChanged:if(!blocked && visible && !covered)forceActiveFocus()
    property int edition: 0
    property bool launching: false
    property bool covered: false
    onCoveredChanged:if(!covered && preferences)Qt.callLater(preferences.restore)
    readonly property bool settled: !busy && (base.settled || failed)
    readonly property bool previewPlaying: base.videoPlaying
    readonly property bool previewLoaded: base.videoLoaded
    readonly property var prefs: SettingsPreferences.accessibility
    readonly property bool present: visible && !covered && !cloudView.visible && !settingsOpen && !mediaHome && (home || catalogHeading) && tool<0 && !editing && !launching && !blocked && !launchError &&
        !playing && !Controllers.quickMenu && !keyboard && Controllers.page==="library"
    property bool reloadMedia: false
    onBusyChanged: if(!busy && reloadMedia) Qt.callLater(reloadArtwork)
    function clearCachedArtwork() {
        mediaService.attempted=({})
        reloadArtwork()
    }
    function reloadArtwork() {
        if (busy || editing || launching) {reloadMedia=true;return}
        reloadMedia=false
        run("list")
    }
    readonly property alias editorService:mediaService
    GameMedia {
        id: mediaService
        selection: root.release
        available: root.present && root.transparent && root.prefs.gamingBackdrop && !root.browsingMedia
        automatic: root.prefs.gamingOnline
        onResult: (context,request,data) => {
            if (context==="automatic") {
                if (data.item?.id===request.id) root.reloadArtwork()
            } else editor.mediaResult(context,request,data)
        }
        onFailure: context => {if(context!=="automatic") editor.mediaError(context)}
    }
    readonly property bool playing:!Controllers.launchPending && (Controllers.gameId ?
        runningGames.some(game=>game.uid===Controllers.gameId) : Controllers.externalGame)
    // Follow the launched title, including when it is outside the current filter.
    property var sessionEntry: null
    property var runningGames: []
    signal manageGames()
    property string sessionTitle: ""
    readonly property var runningEntry: playing && Controllers.gameId ?
        games.find(g=>g.uid===Controllers.gameId) || (sessionEntry?.uid===Controllers.gameId ? sessionEntry : null) : null
    readonly property string runningTitle: playing ?
        (runningEntry?.name || Controllers.currentTitle || sessionTitle || I18n.tr("Current game")) : ""
    readonly property bool sessionVisible: header.visible && header.hasSession
    function isRunning(item) {
        return !!item && ((!!runningEntry && (item.uid===runningEntry.uid || (home && item.uid===runningEntry.group))) || runningGames.some(g=>g.uid===item.uid || (home && g.group===item.uid)))
    }
    property var requestedEntry
    readonly property var editions: game ? [game].concat(games.filter(e=>e.group===game.uid && !e.hidden)) : []
    readonly property var release: editions[Math.max(0,Math.min(edition,editions.length-1))] || game
    property int shelf: 0
    property int widgetIndex:0
    readonly property bool customizingHub:hub.personalizing
    readonly property int hubField:hub.field
    readonly property var hubBrowser:hubPicker.item
    readonly property bool hubVideoSelected:hub.option(1)===4 && WallpaperSettings.isVideo(hub.photo)
    readonly property bool hubMoving:!!hubScene.item?.moving
    readonly property string hubLayout:hub.configuration
    readonly property bool inHub:home && shelf===2
    function showShelf(n){
        clearUpperFocus()
        if(n===2)widgetIndex=hub.columns[0][0]
        shelf=n
        Qt.callLater(()=>{
            const end=Math.max(0,homeScroll.contentHeight-homeScroll.height)
            homeScroll.contentY=shelf===0?0:shelf===2?end:Math.max(0,Math.min(end,stars.y+stars.height-homeScroll.height))
        })
    }
    function activateWidget(n){
        if(hub.personalizing){hub.field=3+n;return}
        widgetIndex=n
        if(n===1 && hub.option(4)===2)market?.host.community.open("conversations")
        else if(n===1 && hub.option(4)===3)market?.host.community.open("updates")
        else if(n===2 && hub.option(5)===2)root.controls(false)
        else if(n===4 && hub.option(7)===2 && favorites.length)showShelf(1)
        else if(n===0)market?.host.community.open("me")
        else if(n===1)market?.host.community.open("home")
        else if(n===2)market?.open(hub.storage?"disk":"downloads")
        else if(n===3)market?.host.audio.open("discover")
        else showShelf(0)
    }
    property int tool: -1
    property alias editor: editor
    property alias busy: catalog.running
    readonly property alias coverGrid: grid
    readonly property real readableHeight: viewport.height
    property bool seeking: false
    readonly property bool home: tab===0 && !seeking
    readonly property var categories: Array.from(new Set(games.map(g=>g.category).filter(Boolean))).sort()
    readonly property var filters: [I18n.tr("All games"), I18n.tr("Recent games"), I18n.tr("Installed games"), I18n.tr("Hidden")]
    readonly property var filtered: {
        const list=browsingMedia || browsingApps?mediaChoices:candidates
        const needle=query.toLowerCase()
        return needle?list.filter(g=>g.name.toLowerCase().includes(needle)):list
    }
    readonly property var candidates: {
        if(browsingMedia || browsingApps)return []
        const parents = new Set(games.filter(g=>!g.hidden).map(g=>g.uid))
        let list=games.filter(g=>(!g.group || tab===1 || tab===2 || tab===3 || !parents.has(g.group)) && !!g.hidden===(filter===3 && inLibrary) && (filter!==2 || !inLibrary || g.installed) && (filter!==1 || g.recent>0 || !inLibrary)
            && (!inLibrary || ((!controllerOnly || g.support==="full" || g.support==="partial")
                && (!originFilter || g.source===originFilter) && (!collectionName || collectionMembers.includes(g.uid))))
            && (tab!==2 || g.favorite) && (tab!==3 || g.media) && (tab!==0 || !g.media)
            && (!category || g.category===category))
        return alphabetical && tab!==0 ? list.sort((a,b)=>a.name.localeCompare(b.name)) : list
    }
    readonly property var favorites: filtered.filter(g=>g.favorite)
    readonly property var recent: filtered.filter(g=>g.recent>0)
    readonly property var featured: recent.length ? recent : filtered
    readonly property var game: home ? (shelf===1 ? favorites[stars.index] : featured[last.index]) || featured[0] || null : filtered[pickingApp?appIndex:grid.currentIndex] || filtered[0] || null
    readonly property bool immersive: !!game && transparent && prefs.gamingBackdrop && !keyboard && !browsingMedia && !browsingApps
    readonly property bool catalogHeading: !home && !!game && !seeking && !browsingMedia && !browsingApps &&
        !keyboard && height > 510 * Math.min(1.28,fontScale) && !playing
    readonly property int density: Math.max(0,Math.min(2,prefs.gamingDensity))
    readonly property bool posters: !home && prefs.gamingPosters && !keyboard && !browsingMedia && !browsingApps
    readonly property color ink: inHub || immersive ? "#ffffff" : Theme.textPrimary
    readonly property bool contrast:SettingsPreferences.accessibility.increaseContrast
    readonly property bool transparent: !SettingsPreferences.accessibility.reduceTransparency && !contrast
    readonly property color wash: Qt.alpha(ink,contrast?.15:Theme.isLight?.07:.095)
    readonly property real fontScale: SettingsPreferences.accessibility.textScale*Math.min(2,Math.max(1,Math.min(width/1650,height/900)))
    readonly property real margin: Math.min(width*.0575,128*fontScale)
    readonly property bool compact: width<940*fontScale || height<620
    readonly property var pad: Controllers.pad
    readonly property string mainAction: {
        if(!game) return I18n.tr(browsingApps ? "Back" :tab===3 && !browsingMedia ? "Choose media apps":"Add game")
        if(!browsingMedia && isRunning(release))return I18n.tr("Resume")
        if(browsingApps)return I18n.tr("Add game")
        if(browsingMedia || release?.available===false)return I18n.tr("Game details")
        return I18n.tr("Play game")
    }
    readonly property var tabs: [I18n.tr("Games home"),I18n.tr("Library"),I18n.tr("Store"),I18n.tr("Console media"),I18n.tr("Social")]
    signal controls(bool viaTab)
    signal overlayRequested()
    signal leave()
    signal launcherRequested(string uid)
    signal resume()
    signal play(var entry,bool direct,var position)
    function position() {
        return {tab:tab,filter:filter,category:category,shelf:shelf,alphabetical:alphabetical,seeking:seeking,
                collection:collectionName,controllerOnly:controllerOnly,origin:originFilter,
                search:query,beforeSearch:beforeSearch,edition:edition,scroll:homeScroll.contentY,uid:game?.uid || ""}
    }
    function playFromStore(entry) {
        go(1)
        const position=filtered.findIndex(g=>g.uid===entry.uid)
        if(position>=0){
            grid.currentIndex=position
            grid.positionViewAtIndex(position,GridView.Contain)
        }
        launch(entry,false,true)
    }
    function launch(entry,direct,fromStore=false) {
        if(!entry || launching || launchError || !configurationAvailable) return
        if(sessionError) {failed=true;return}
        if(playing && entry.uid===Controllers.gameId){resume();return}
        if(browsingApps || browsingMedia){run("edit");return}
        if(entry.available===false && !isRunning(entry)){run("edit",entry.uid,undefined,entry);return}
        if(!direct && !isRunning(entry) && !entry.streamKey && entry.streams?.length) {
            cloudView.chooseVersion(entry,fromStore)
            return
        }
        requestedEntry=entry
        play(entry,direct,position())
    }
    function fallback() { blocked="";launch(requestedEntry,true) }
    signal selected(string uid)
    Component.onCompleted: { run("list"); forceActiveFocus() }
    onFavoritesChanged: if (!favorites.length && shelf===1) showShelf(0)
    onGameChanged: {
        edition=0
        if (game) selected(game.uid)
    }
    onKeyboardChanged:if(keyboard)seeking=true
    onEditingChanged: if (!editing) {
        editor.writing=null
        if (mediaService.busy) mediaService.cancel()
        if (reloadMedia) Qt.callLater(reloadArtwork)
        forceActiveFocus()
    }
    function go(next) {
        clearUpperFocus()
        if(next===4) {
            settingsOpen=true
            return
        }
        settingsOpen=false
        browsingMedia=browsingApps=false
        showMediaApps=false
        resetFilters()
        tab=next
        tool=-1
        shelf=0
        seeking=false
        keyboard=false
        query=""
        grid.currentIndex=0
        forceActiveFocus()
    }
    function run(action,uid,fields,recover=null) {
        if (catalog.running || launching) return
        if(action==="launch") {launch(release,false);return}
        if (uid===undefined) uid=(action==="edit"?release:game)?.uid || ""
        if (!uid && !["save","list","browse","apps","edit","collection"].includes(action)) return
        failed=false
        editor.failed=false
        catalog.keep=action==="list" ? (restore || game?.uid || "") : action==="collection" ? game?.uid || "" : uid
        catalog.changedMedia=action==="media" && fields?.media===true
        if(action==="hide" && filter!==3){
            const pos=filtered.findIndex(g=>g.uid===uid)
            catalog.keep=(pos<0?game:filtered[pos+1] || filtered[pos-1])?.uid || uid
        }
        restore=""
        catalog.recoverLaunch=action==="edit" && !!recover
        catalog.entry=action==="edit" ? (uid ? recover || release : null) : game
        catalog.task=action
        catalog.leaveForLauncher=action==="save" && editor.confirmExternal && editor.canOpenLauncher
        catalog.payload=fields ? JSON.stringify(fields) : ""
        catalog.command=["@python@",Quickshell.shellDir+"/tahoedock/games.py",action,uid,"--status"]
        catalog.running=true
    }
    function back() {
        if(hubPicker.active){hubPicker.active=false;return}
        if(upperFocus){clearUpperFocus();return}
        if(inHub && main.visible && main.enabled && !settingsOpen && !covered){if(hub.personalizing)hub.finish(false);else showShelf(0);return}
        if(cloudView.visible){cloudView.back();return}
        if(launchError){resolveFailure(false);return}
        if(settingsOpen) {preferences?.navigate(1);return}
        if (blocked) blocked=""
        else if (editing) editor.navigate(1)
        else if (keyboard)finishSearch(query)
        else if (tool>=0) organizer.item?.navigate(1)
        else if(seeking)finishSearch("")
        else if(browsingMedia || browsingApps || showMediaApps)go(tab)
        else if (tab!==0) go(0)
        else leave()
    }
    function editNew() {run("edit","")}
    function nextCategory(step) {
        const entries=[""].concat(categories)
        category=entries[(entries.indexOf(category)+(step || 1)+entries.length)%entries.length]
    }
    property int heroCursor: -1
    property bool filterFocus: false
    readonly property bool upperFocus: !!header.cursor || heroCursor>=0 || filterFocus
    function clearUpperFocus() {
        header.cursor=null
        heroCursor=-1
        filterFocus=false
    }
    function upperNavigation(b) {
        if(!main.visible || !main.enabled)return false
        if(upperFocus && b===1){clearUpperFocus();return true}
        if(header.cursor) {
            if(!header.navigate(b,false))return false
            if(b===12) {
                if(home && heroLoader.item)heroCursor=0
                else filterFocus=filterButton.visible
            }
            return true
        }
        if(heroCursor>=0 || filterFocus){
            if(b===11){clearUpperFocus();header.enter()}
            else if(b===12)clearUpperFocus()
            else if(b===13 || b===14){
                if(!filterFocus)heroCursor=b===14 && !heroLoader.item?.detailsOnly ? 1 : 0
            } else if(b===0){
                const filter=filterFocus, details=heroCursor===1
                clearUpperFocus()
                if(filter)organize("filter")
                else run(details?"edit":"launch")
            } else {clearUpperFocus();return false}
            return true
        }
        if(b!==11)return false
        if(home && shelf===0 && heroLoader.item){heroCursor=0;return true}
        if(!home && grid.currentIndex>=0 && (favoriteShelf || grid.currentIndex<grid.columns) && !browsingApps){
            if(filterButton.visible)filterFocus=true
            else header.enter()
            return true
        }
        return false
    }
    TapHandler {onTapped:{clearUpperFocus();Controllers.method="pointer"}}
    Connections {
        target:Controllers
        function onMethodChanged(){if(Controllers.method==="pointer")root.clearUpperFocus()}
    }
    SpatialFocus {
        id:cursorNavigation
        scope:root
        focusOnSelect:false
        enabled:root.visible && !root.emptyLibrary && !root.pickingApp && !root.covered && !cloudView.visible && !root.settingsOpen && root.tool<0 && !root.editing && !root.keyboard && !root.blocked && !root.launchError && !root.launching && !Controllers.quickMenu
        outline:Theme.accent
        duration:GameMotion.duration(120)
        onTextRequested:field=>root.keyboard=true
    }
    ControllerCursor {id:libraryCursor;navigator:cursorNavigation;active:cursorNavigation.enabled}
    Connections {
        target:Controllers
        enabled:cursorNavigation.enabled
        function onScroll(value) {
            if(root.favoriteShelf){
                grid.contentX=Math.max(grid.originX,Math.min(grid.originX+grid.contentWidth-grid.width,grid.contentX+value*80))
                return
            }
            const view=root.home?homeScroll:grid
            view.contentY=Math.max(view.originY,Math.min(view.originY+view.contentHeight-view.height,view.contentY+value*46))
        }
    }
    function navigate(b) {
        if(covered) return
        if(cloudView.visible){cloudView.navigate(b);return}
        if(launchError){failureView?.navigate(b);return}
        if(settingsOpen) {preferences?.navigate(b);return}
        if(hubPicker.active){hubPicker.item?.navigate(b);return}
        if(libraryCursor.handle(b))return
        cursorNavigation.engaged=false
        if (blocked) {warning.item?.navigate(b);return}
        if (launching) return
        if (editing) { editor.navigate(b); return }
        if (keyboard) { keys.item?.navigate(b); return }
        if (tool>=0) {organizer.item?.navigate(b); return}
        if(applicationPicker){applicationPicker.navigate(b);return}
        if(inHub && !upperFocus){
            if(hub.personalizing){hub.input(b);return}
            if(b===2){hub.begin();return}
            if(b===1){showShelf(0);return}
            if(b>=11 && b<=14){hub.move(b);return}
            if(b===0){activateWidget(widgetIndex);return}
            if(b!==9 && b!==10)return
        }
        if (upperNavigation(b))return
        if(mediaHome && mediaLanding?.inHeader && mediaLanding.headerInput(b))return
        if (b===1) { back(); return }
        if (b===9 || b===10) {
            shoulder(b===10)
            return
        }
        if (b===5) { if(playing)overlayRequested(); return }
        if(mediaHome && mediaLanding) {mediaLanding.navigate(b);return}
        if(emptyActions && (b===0 || (b>=11 && b<=14) || b===2 && emptyActions.shortcut ||
                            b===3 && emptyActions.secondaryShortcut && !(playing && home))){emptyActions.navigate(b);return}
        if (b===2 && tab===3 && !browsingMedia){market?.host.audio.open("home");return}
        if (b===3 && playing && home) { manageGames(); return }
        if (b===3) { if (tab===0) go(1); keyboard=true; return }
        if (b===4 && browsingApps) {go(1);return}
        if (b===4 || (b===6 && browsingLibrary)) { organize(); return }
        if (b===2 && browsingLibrary && !browsingApps) { organize("filter"); return }
        if (b===6) { if (game) run("edit"); else editNew(); return }
        if (b===7) { alphabetical=!alphabetical; return }
        if (b===8 && home && game && editions.length<=1){market?.host.community.open("home");return}
        if (b===8 && editions.length>1) { edition=(edition+1)%editions.length; return }
        if (b===101 || b===102) { nextCategory(b===101?-1:1); return }
        if (b===0) {
            if(game)run("launch")
            else if(browsingApps)go(1)
            else if(tab===3 && !browsingMedia)run("browse")
            else editNew()
            return
        }
        if (b===2 && !browsingMedia && !browsingApps) { run("favorite"); return }
        if (home) {
            if (b===11 || b===12) {
                showShelf(b===11?0:shelf===0 && favorites.length?1:2)
            }
            if (b===13 || b===14) {
                const row=shelf===0?last:stars
                row.index=Math.max(0,Math.min(row.list.length-1,row.index+(b===13?-1:1)))
            }
            return
        }
        if(favoriteShelf || localResults){
            const step=favoriteShelf?13:11
            if(b===step || b===step+1)
                grid.currentIndex=Math.max(0,Math.min(grid.count-1,grid.currentIndex+(b===step?-1:1)))
            return
        }
        if (b===11 && grid.currentIndex<grid.columns && !browsingApps) organize(inLibrary?"filter":"organize")
        else if (b===11) grid.moveCurrentIndexUp()
        else if (b===12) grid.moveCurrentIndexDown()
        else if (b===13) grid.moveCurrentIndexLeft()
        else if (b===14) grid.moveCurrentIndexRight()
    }
    Keys.onPressed: event => {
        Controllers.method="keyboard"
        // Guide also opens the console's quick controls. F1 is game-only.
        if (event.key===Qt.Key_F1 && (!playing || event.isAutoRepeat)) {
            event.accepted=true
            return
        }
        if (editing && event.key!==Qt.Key_Escape) return
        let b=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_F,Qt.Key_S,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,Qt.Key_O,Qt.Key_I].indexOf(event.key)
        if (event.key===Qt.Key_Left) b=13
        if (event.key===Qt.Key_Right) b=14
        if (event.key===Qt.Key_Up) b=11
        if (event.key===Qt.Key_Down) b=12
        if (event.key===Qt.Key_Q) b=9
        if (event.key===Qt.Key_E) b=10
        if (event.key===Qt.Key_Enter) b=0
        if (b>=0) {
            event.accepted=true
            if(!event.isAutoRepeat || b>=11)navigate(b)
        }
    }
    Process {
        id: catalog
        property string task
        property string keep
        property string payload
        property bool leaveForLauncher: false
        property bool recoverLaunch:false
        property bool changedMedia:false
        property var entry
        stdinEnabled: true
        onStarted: if (task==="save" || task==="collection" || task==="media") { write(payload+"\n"); payload="" }
        stdout: StdioCollector {
            onStreamFinished: {
                if (!text) return
                try {
                    const response=JSON.parse(text)
                    const data=catalog.task==="edit"?response:response.result
                    if(catalog.task!=="edit") {
                        if(catalog.task!=="browse") {
                            root.collections=response.status.collections || []
                            if(root.collectionName && !root.collections.some(c=>c.name===root.collectionName))
                                root.collectionName=""
                        }
                        root.historyAvailable=response.status.history!==false
                        root.configurationAvailable=response.status.configuration!==false
                    }
                    if(catalog.task==="media") {
                        root.mediaChoices=root.mediaChoices.map(app=>app.uid===catalog.keep?
                            Object.assign({},app,{media:catalog.changedMedia}):app)
                        root.games=data
                        return
                    }
                    if (catalog.task==="browse" || catalog.task==="apps") {
                        root.appIndex=0
                        root.query=""
                        root.seeking=false
                        root.browsingApps=catalog.task==="apps"
                        root.mediaChoices=root.browsingApps?data.map(g=>Object.assign({},g,{includeApp:true})):data
                        root.browsingMedia=!root.browsingApps && root.tab===3
                        root.tool=-1
                        grid.currentIndex=0
                        return
                    }
                    if (catalog.task==="edit") {
                        root.editing=true
                        if (!catalog.entry && root.tab===3)data.media=true
                        editor.load(catalog.entry,data)
                        if(catalog.recoverLaunch)editor.reviewLaunch()
                        return
                    }
                    if (catalog.task==="save") {
                        root.editing=false
                        if(catalog.leaveForLauncher) {
                            catalog.leaveForLauncher=false
                            root.launcherRequested(data.uid)
                            return
                        }
                        root.go(root.tab===3?3:1)
                        root.games=data.games
                        catalog.keep=data.uid
                    } else root.games=data
                    const view=root.savedView
                    if(catalog.task==="list" && view.uid) {
                        root.tab=view.tab;root.filter=view.filter;root.category=view.category
                        root.shelf=view.shelf;root.alphabetical=view.alphabetical
                        root.controllerOnly=!!view.controllerOnly;root.originFilter=view.origin || ""
                        root.collectionName=root.collections.some(c=>c.name===view.collection)?view.collection:""
                        root.seeking=view.seeking;root.query=view.search;root.beforeSearch=view.beforeSearch || ""
                        catalog.keep=view.uid
                        root.savedView=({})
                    }
                    if(catalog.task==="hide" && root.filter===3 && !root.filtered.length)root.resetFilters()
                    if (catalog.keep) {
                        grid.currentIndex=Math.max(0,root.filtered.findIndex(g=>g.uid===catalog.keep))
                        last.index=Math.max(0,root.featured.findIndex(g=>g.uid===catalog.keep))
                        stars.index=Math.max(0,root.favorites.findIndex(g=>g.uid===catalog.keep))
                        if(view.uid) Qt.callLater(()=>{
                            root.edition=view.edition
                            if(root.home) homeScroll.contentY=Math.max(0,Math.min(view.scroll,homeScroll.contentHeight-homeScroll.height))
                            else grid.positionViewAtIndex(grid.currentIndex,GridView.Contain)
                        })
                    }
                } catch (_) { root.failed=true }
            }
        }
        onExited: code => {
            if (code!==0) {
                if (task==="save") editor.failed=true
                else root.failed=true
            }
        }
    }
    component Caption: Text {
        color: root.ink
        font.family: "SF Pro Text"
        font.pixelSize: 16*root.fontScale
        elide: Text.ElideRight
        textFormat: Text.PlainText
    }
    component Pill: Button {
        id: pill
        property bool primary: false
        property string glyph: ""
        property bool chosen: false
        padding: 10*root.fontScale
        horizontalPadding: 14*root.fontScale
        hoverEnabled: true
        Accessible.name: text
        font.family: "SF Pro Text"
        font.pixelSize: Math.round(14*root.fontScale)
        font.weight: Font.Medium
        contentItem: RowLayout {
            spacing: 7
            GalleryPngIcon {
                visible: pill.glyph!==""
                size: 18*root.fontScale
                iconName: pill.glyph || "game"
                rotation:pill.glyph==="back" ? 180:0
                foreground: label.color
            }
            Caption {
                id: label
                Layout.fillWidth: true
                visible: !pill.glyph || (!root.compact && !pill.iconOnly)
                text: pill.text
                font: pill.font
                color: (pill.primary || pill.chosen) && root.transparent ? "#16171c" : root.ink
            }
        }
        property bool iconOnly: false
        background: GameGlass {
            scene: base
            action: true
            primary: pill.primary || pill.chosen
            light: Theme.luma(root.ink)<.5
            solid: !root.transparent
            focused: pill.visualFocus
            hovered: pill.hovered
            down: pill.down
        }
        ToolTip.visible: hovered && !!glyph && (iconOnly || root.compact)
        ToolTip.text: text
    }
    component Tile: Item {
        id: tile
        required property var entry
        required property bool current
        function padActivate() {choose()}
        function padContext() {choose();root.run("edit")}
        signal choose()
        signal launch()
        Accessible.role: Accessible.Button
        readonly property bool opened:root.isRunning(entry)
        Accessible.name: entry.name+(opened?" · "+I18n.tr("Game running"):"")
        Accessible.selected:current
        Accessible.onPressAction: { choose(); launch() }
        Rectangle {
            anchors.fill: parent
            anchors.margins: 2
            radius: 24
            color: "transparent"
            border.width: tile.current ? 3 : hover.hovered ? 2 : 0
            border.color: tile.current ? root.ink : Qt.alpha(root.ink,.36)
            scale: tile.current || hover.hovered || SettingsPreferences.accessibility.reduceMotion ? 1 : .987
            Behavior on scale { NumberAnimation { duration: GameMotion.duration(310); easing.type: Easing.BezierSpline; easing.bezierCurve:[.23,1,.32,1,1,1] } }
            GameArt {
                id: tileArt
                portrait: root.posters
                anchors.fill: parent
                anchors.margins: 7
                game: tile.entry
                Rectangle {
                    visible:tile.opened
                    anchors.left:parent.left;anchors.leftMargin:9
                    y:tileArt.labeled ? parent.height-height-9 : 9
                    height:Math.round(Math.min(tileArt.height*.31,29*root.fontScale))
                    width:Math.min(tileArt.width-18,stamp.implicitWidth+18*root.fontScale)
                    radius:height*.5
                    color:"#ef080c13"
                    border.color:"#35ffffff"
                    Row {
                        id:stamp
                        anchors.centerIn:parent;spacing:6*root.fontScale
                        Rectangle {
                            anchors.verticalCenter:parent.verticalCenter
                            width:Math.min(9*root.fontScale,parent.parent.height*.42)
                            height:width;radius:width*.5;color:"#85eeb2"
                        }
                        Text {
                            visible:implicitWidth+34*root.fontScale<=tileArt.width-18 && parent.parent.height>16
                            text:I18n.tr("Game running")
                            color:"white"
                            font.family:"SF Pro Text"
                            font.weight:Font.DemiBold
                            font.pixelSize:Math.min(13*root.fontScale,parent.parent.height*.55)
                        }
                    }
                }
                Caption {
                    visible: !tileArt.labeled
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom
                    anchors.margins: 13
                    color: "white"
                    text: (root.browsingMedia ? tile.entry.media ? "✓  " : "" : tile.entry.favorite ? "★  " : "")+tile.entry.name
                    font.pixelSize: Math.min(parent.height*.15,17*root.fontScale)
                    font.family:"SF Pro Display"
                    font.weight: Font.DemiBold
                }
            }
        }
        HoverHandler { id:hover }
        TapHandler { onTapped: tile.choose(); onDoubleTapped: tile.launch() }
        TapHandler { acceptedButtons: Qt.RightButton; onTapped: { tile.choose(); root.run("edit") } }
    }
    component Shelf: ColumnLayout {
        id: row
        required property var list
        required property string title
        required property int number
        property alias index: strip.currentIndex
        spacing: Math.round((root.compact?6:12)*root.fontScale)
        visible: list.length > 0 && root.shelf === row.number
        RowLayout {
            Layout.fillWidth: true
            spacing: 15 * root.fontScale
            Caption {
                Layout.fillWidth: true
                font.family:"SF Pro Display"
                font.pixelSize: Math.round((root.compact?21:28)*root.fontScale)
                font.letterSpacing:-.35
                font.weight:Font.DemiBold
                text: row.title
            }
            Caption {
                visible: true
                color: Qt.alpha(root.ink,.8)
                font.pixelSize: Math.round((root.compact?14:18) * root.fontScale)
                font.weight: Font.Medium
                text: I18n.tr(row.number===0 && root.favorites.length?"Favorites":"Activity hub")
                TapHandler {onTapped: root.showShelf(row.number===0 && root.favorites.length?1:2)}
            }
            GameSymbol {
                visible:true
                iconName:"arrow"
                size:Math.round((root.compact?18:23)*root.fontScale)
                rotation:0
                foreground:root.ink
                Accessible.ignored:false
                Accessible.role:Accessible.Button
                Accessible.name:I18n.tr(row.number===0 && root.favorites.length?"Favorites":"Activity hub")
                Accessible.onPressAction:root.showShelf(row.number===0 && root.favorites.length?1:2)
                TapHandler {onTapped:root.showShelf(row.number===0 && root.favorites.length?1:2)}
            }
        }
        ListView {
            id: strip
            readonly property int columns:Math.max(2,Math.round(width/Math.max(150,height*1.76)))
            Layout.fillWidth: true
            Layout.preferredHeight: Math.max(96,Math.min(root.height*.187,200*root.fontScale))
            orientation: ListView.Horizontal
            highlightMoveDuration: GameMotion.duration(330)
            clip: true
            spacing: Math.round(7*root.fontScale)
            reuseItems: true
            model: row.list
            delegate: Tile {
                required property var modelData
                required property int index
                entry: modelData
                width: (strip.width-(strip.columns-1)*strip.spacing)/strip.columns
                height: strip.height
                current: !root.upperFocus && root.shelf===row.number && ListView.isCurrentItem
                onChoose: { root.shelf=row.number; strip.currentIndex=index }
                onLaunch: root.run("launch")
            }
        }
    }
    GameBackdrop {
        id: base
        visible:!root.mediaHome && !root.inHub
        anchors.fill: parent
        immersive: root.immersive && visible
        game: root.inHub ? null : root.release
        artwork: root.transparent && SettingsPreferences.accessibility.gamingBackdrop
        browsing: !root.home
        previewEnabled: root.present
    }
    Loader {
        id:hubScene
        anchors.fill:parent
        active:root.inHub
        sourceComponent:Rectangle {
            color:GameImages.shade(hub.option(1))
            readonly property string monitor:root.Window.window?.screen?.name || GameImages.output
            readonly property url art:wallpaper.source
            readonly property bool moving:motion.showing
            readonly property bool missing:hub.option(1)===4 && (!hub.photo || motion.failed || wallpaper.status===Image.Error)
            Image {
                id:wallpaper
                anchors.fill:parent
                source:GameImages.background(hub.option(1),hub.photo,hubScene.item?.monitor || GameImages.output)
                sourceSize.width:Math.round(Math.min(root.width*1.4,2880))
                fillMode:Image.PreserveAspectCrop
                autoTransform:true
                asynchronous:true
                opacity:status===Image.Ready?1:0
                Behavior on opacity {NumberAnimation {duration:GameMotion.duration(300)}}
            }
            GameWallpaperVideo {
                id:motion
                movie:GameImages.movie(hub.option(1),hub.photo,hubScene.item?.monitor || GameImages.output)
                permitted:root.present && !root.playing && !hubPicker.active
            }
            Rectangle {
                anchors.fill:parent
                visible:wallpaper.status===Image.Ready || motion.showing
                gradient:Gradient {
                    GradientStop {position:0;color:"#c2040810"}
                    GradientStop {position:.19;color:"#3b060b15"}
                    GradientStop {position:.36;color:"#76030912"}
                    GradientStop {position:.69;color:"#47030912"}
                    GradientStop {position:1;color:"#ec05080e"}
                }
            }
        }
    }
    Loader {
        id:mediaLoader
        active:root.mediaHome && !!root.market && !root.settingsOpen && !root.editing
        enabled:root.tool<0 && !root.blocked && !root.launching && !root.covered
        anchors.fill:parent
        sourceComponent:GameMediaHome {library:root}
    }
    ColumnLayout {
        id: main
        visible: !root.mediaHome && !root.pickingApp && !root.editing && !root.settingsOpen && !root.keyboard && !root.emptyLibrary
        anchors.fill: parent
        anchors.leftMargin: root.margin
        anchors.rightMargin: root.margin
        anchors.topMargin: Math.min(42,root.height*.0445)
        anchors.bottomMargin: Math.min(54*root.fontScale,root.height*.052)
        spacing: Math.max(7,Math.min(26,root.height*.02))
        enabled: !root.editing && !root.blocked && !root.launching && root.tool<0
        GameHeader {
            id: header
            scene: root.inHub?hubScene:base
            runningEntry: root.runningEntry
            runningTitle: root.runningTitle
            runningCount: root.runningGames.length
            onResume: root.manageGames()
            Layout.fillWidth: true
            tabs: root.favoriteShelf ? [] : root.tabs
            returnLabel:root.favoriteShelf?root.tabs[0]:""
            onReturnRequested:root.back()
            current: root.headerIndex
            downloading:root.market?.working.length || 0
            community:root.favoriteShelf?null:root.market?.host.community || null
            onSocial:root.market?.host.community.open("me")
            onDownloads:root.market?.open("downloads")
            factor: root.fontScale
            ink: root.ink
            playing: root.playing
            solid: !root.transparent
            seeking: root.seeking
            onChange: index => root.changeTab(index)
            onCycle: next => root.shoulder(next)
            onSettings: root.go(4)
            onFindGames: {
                if(root.seeking)root.finishSearch("")
                else {
                    if(root.tab===0)root.go(1)
                    root.keyboard=true
                }
            }
        }
        RowLayout {
            visible:root.editions.length>1 && !root.keyboard
            Layout.fillWidth:true
            Caption { text:I18n.tr("Installation"); font.weight:Font.Medium }
            Pill {
                Layout.maximumWidth:main.width*.68
                text:(root.release?.name || "")+"  ·  "+editor.sourceLabel(root.release?.source || "")
                onClicked:root.navigate(8)
            }
            ControllerPrompt { factor:root.fontScale; action:8;caption:I18n.tr("Switch") }
        }
        RowLayout {
            visible:root.playing && (Controllers.overlayBlocked || !root.sessionVisible)
            Layout.fillWidth:true
            Caption {
                Layout.fillWidth:true
                wrapMode:Text.WordWrap
                maximumLineCount:2
                font.pixelSize:14*root.fontScale
                text:!Controllers.overlayBlocked ? root.runningTitle :
                    (root.sessionVisible?"":root.runningTitle+" · ")+I18n.tr("The game keeps controller input. Use your keyboard or mouse here.")
            }
            Pill {
                text:I18n.tr("Resume")
                glyph:"play"
                primary:true
                onClicked:root.resume()
            }
        }
        Caption {
            visible:root.sessionError || root.failed || !root.historyAvailable || !root.configurationAvailable
            Layout.fillWidth:true
            wrapMode:Text.WordWrap
            font.weight:Font.DemiBold
            text:root.sessionError ? I18n.tr("Protected launch requires the matching Quickintosh compositor. Reopen QuickGaming after updating your session.") :
                !root.configurationAvailable ? I18n.tr("Check games.json before launching games. Your library settings could not be read.") :
                !root.historyAvailable ? I18n.tr("Favorites and recent games are unavailable. Your file has been preserved.") :
                I18n.tr("Action unavailable")
        }
        RowLayout {
            visible:root.seeking
            Layout.fillWidth:true
            Pill {
                glyph:"search"
                Layout.maximumWidth:main.width*.68
                text:root.query || I18n.tr("Search library")
                onClicked:root.keyboard=true
            }
            Caption {text:I18n.tr("Games found")+"  ·  "+root.filtered.length}
            Item {Layout.fillWidth:true}
        }
        Flickable {
            id: homeScroll
            Layout.bottomMargin:root.compact?0:Math.round(root.height*.042)
            visible: root.home && !!root.game
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: width
            contentHeight: homeContent.implicitHeight+1
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            Behavior on contentY { NumberAnimation { duration: GameMotion.duration(335); easing.type:Easing.OutCubic } }
            ColumnLayout {
                id: homeContent
                width: parent.width
                spacing: Math.min(28,root.height*.024)
                Loader {
                    Layout.fillWidth: true
                    Layout.preferredHeight: {
                        if(root.inHub)return 0
                        const row = root.shelf === 1 ? stars : last
                        return Math.max(120,homeScroll.height-row.implicitHeight-homeContent.spacing-1)
                    }
                    id:heroLoader
                    visible:!root.inHub
                    active: root.home && !!root.game
                    sourceComponent: GameHero {
                        cursor:root.heroCursor
                        scene: base
                        solid: !root.transparent
                        factor:root.fontScale
                        ink:root.ink
                        immersive: root.immersive
                        game: root.game
                        playtime:root.market?.host.community.recordedTime(root.release) || ""
                        playing:root.playing
                        activeGame:root.isRunning(root.release)
                        onLaunch: root.run("launch")
                        onDetails: root.run("edit")
                        onFavorite: root.run("favorite")
                    }
                }
                Shelf {
                    id: last
                    Layout.fillWidth: true
                    title: I18n.tr(root.recent.length ? "Recent games" : "Library")
                    number: 0
                    list: root.home ? root.featured : []
                }
                Shelf {
                    id: stars
                    Layout.fillWidth: true
                    number: 1
                    title: I18n.tr("Favorites")
                    list: root.home ? root.favorites : []
                }
                Column {
                    id:hub
                    Layout.leftMargin:12
                    Layout.rightMargin:12
                    visible:root.inHub && !!root.market
                    // Three stable columns keep paired widgets together when the order changes.
                    readonly property string defaults:"00000000"
                    readonly property string saved:/^[0-5][0-6][012][01][0-3][012][01][012]$/.test(root.prefs.gamingHub) &&
                        !root.prefs.gamingHub.endsWith("11111")?root.prefs.gamingHub:defaults
                    property string draft:""
                    property string draftPhoto:""
                    readonly property string photo:personalizing?draftPhoto:root.prefs.gamingHubPhoto
                    readonly property bool photoField:personalizing && field===1 && option(1)===4
                    readonly property bool padWidget:option(5)===2
                    readonly property var controller:Controllers.driver || Controllers.pad
                    readonly property var covers:option(7)===2?root.favorites:root.featured
                    readonly property int messages:contacts.reduce((n,p)=>n+(p.unread || 0),0)
                    property string photoDirectory:""
                    function choosePhoto(wallpapers=false){
                        if(!personalizing)return
                        const dir=WallpaperLibrary.userDir || "~/Pictures/Wallpapers"
                        photoDirectory=wallpapers?dir.replace(/^~(?=\/)/,Quickshell.env("HOME")):""
                        hubPicker.active=true
                    }
                    function selectPhoto(path){
                        draftPhoto="file://"+path.split("/").map(encodeURIComponent).join("/")
                        draft=draft[0]+"4"+draft.slice(2)
                        hubPicker.active=false
                    }
                    property int field:0
                    readonly property bool personalizing:draft!==""
                    readonly property string configuration:hub.personalizing?draft:saved
                    function option(n){return Number(hub.configuration[n] || 0)}
                    readonly property var fields:["Hub layout","Hub background","Hub size","Profile","Social widget",
                        "System widget","Music","Games widget"]
                    readonly property var choices:[
                        ["Balanced layout","Music first","Friends first","Profile centered","Music on the right","Profile on the right"],
                        ["Quickintosh wallpaper","Solid graphite","Solid navy","Solid black","Your photo","Solid plum","Solid evergreen"],
                        ["Balanced layout","Wide profile","Wide social"],
                        ["Widget visible","Widget hidden"],
                        ["Friends","Widget hidden","Messages","Hub notifications"],
                        [storage?"Storage":"Downloads","Widget hidden","Controllers"],
                        ["Widget visible","Widget hidden"],
                        [root.recent.length?"Recent games":"Library","Widget hidden","Favorites"]]
                    function choice(){
                        if(photoField && hubScene.item?.missing)return photo?"Wallpaper unavailable":"Choose wallpaper"
                        if(photoField && WallpaperSettings.isVideo(photo))return "Animated wallpaper"
                        if(field>=3 && option(field)!==1 && columns.reduce((n,c)=>n+c.length,0)===1 &&
                            choices[field].length===2)return "Last widget"
                        return choices[field][option(field)]
                    }
                    readonly property var columns:{
                        const groups=[[0,4],[3],[1,2]]
                        const order=[[0,1,2],[1,0,2],[2,1,0],[2,0,1],[0,2,1],[1,2,0]][option(0)]
                        return order.map(i=>groups[i].filter(j=>option(3+j)!==1)).filter(c=>c.length)
                    }
                    function begin(){
                        field=0
                        draftPhoto=root.prefs.gamingHubPhoto
                        draft=saved
                    }
                    function finish(apply){
                        if(apply){
                            if(option(1)===4 && (!photo || hubScene.item?.missing)){choosePhoto();return}
                            root.prefs.gamingHubPhoto=draftPhoto
                            root.prefs.gamingHub=draft
                        }
                        draft=""
                        if(option(3+root.widgetIndex)===1)root.widgetIndex=columns[0][0]
                    }
                    function input(b){
                        if(b===0 || b===1){finish(b===0);return}
                        if((b===3 || b===6) && field===1){choosePhoto(b===6);return}
                        if(b===2){draft=defaults;draftPhoto="";field=0;return}
                        if(b===11 || b===12){field=(field+(b===11?7:1))%8;return}
                        if(b!==13 && b!==14)return
                        const count=choices[field].length
                        const step=b===13?-1:1
                        let value=(option(field)+step+count)%count
                        if(field>=3 && value===1 && columns.reduce((n,c)=>n+c.length,0)===1)
                            value=(value+step+count)%count
                        draft=draft.slice(0,field)+value+draft.slice(field+1)
                    }
                    function move(b){
                        const col=columns.findIndex(c=>c.includes(root.widgetIndex))
                        if(col<0){root.widgetIndex=columns[0][0];return}
                        const row=columns[col].indexOf(root.widgetIndex)
                        if(b===11 && row===0){root.showShelf(root.favorites.length?1:0);return}
                        const next=columns[col+(b===13?-1:b===14?1:0)]
                        if(next)root.widgetIndex=next[Math.min(next.length-1,row+(b===11?-1:b===12?1:0))]
                    }
                    function geometry(index,w,h,gap){
                        const col=columns.findIndex(c=>c.includes(index))
                        if(col<0)return [0,0,0,0]
                        const weights=[[.425,.265,.31],[.49,.245,.265],[.365,.245,.39]][option(2)]
                        const sizes=columns.map(c=>weights[[0,2,2,1,0][c[0]]])
                        const unit=(w-gap*(columns.length-1))/sizes.reduce((a,b)=>a+b,0)
                        const x=sizes.slice(0,col).reduce((a,b)=>a+b,0)*unit+gap*col
                        const top=(h-gap)*(columns[col][0]===0?.60:.56)
                        const bottom=columns[col][0]!==index
                        return [x,bottom?top+gap:0,unit*sizes[col],columns[col].length===1?h:bottom?h-top-gap:top]
                    }
                    onVisibleChanged:if(!visible){hubPicker.active=false;draft=""}else{
                        hubEnter.restart()
                        root.market?.enqueue({op:"list"})
                    }
                    NumberAnimation {
                        id:hubEnter;target:hub;property:"opacity";from:.24;to:1
                        duration:GameMotion.duration(290);easing.type:Easing.OutCubic
                    }
                    Layout.fillWidth:true
                    Layout.bottomMargin:14
                    spacing:Math.round(24*u)
                    readonly property var social:root.market?.host.community
                    readonly property var contacts:(social?.people || []).filter(p=>p.relation==="friend")
                    readonly property var online:contacts.filter(p=>p.online)
                    readonly property real u:Math.min(width/1110,homeScroll.height/510)
                    readonly property var transfer:root.market?.pending[0]
                    readonly property var disk:root.market?.prefs
                    readonly property bool storage:!transfer && disk?.capacity>0
                    readonly property string backdrop:social?.person?.background || ""
                    Item {
                        width:parent.width;height:homeScroll.height*.245
                        Caption {
                            anchors.bottom:parent.bottom
                            text:I18n.tr(hub.personalizing?"Customize hub":"Activity hub");color:"white"
                            font.pixelSize:Math.round(35*hub.u);font.weight:Font.Medium
                        }
                        Row {
                            visible:hub.personalizing
                            anchors.right:parent.right;anchors.bottom:parent.bottom
                            spacing:14*hub.u
                            Repeater {
                                model:2
                                Rectangle {
                                    id:stepper
                                    required property int index
                                    width:Math.round((index?280:242)*hub.u);height:52*hub.u
                                    radius:height/2;color:index?"#ebf2ff":"#be141d30"
                                    border.color:"#50ffffff"
                                    Caption {
                                        anchors.centerIn:parent;width:parent.width-parent.height*1.6
                                        elide:Text.ElideRight;horizontalAlignment:Text.AlignHCenter
                                        font.pixelSize:18*hub.u;font.weight:Font.DemiBold
                                        color:stepper.index?"#121a2a":"white"
                                        text:I18n.tr(stepper.index?hub.choice():hub.fields[hub.field])
                                        TapHandler {enabled:stepper.index===1 && hub.field===1;onTapped:hub.choosePhoto()}
                                    }
                                    Repeater {
                                        model:2
                                        Item {
                                            required property int index
                                            height:parent.height;width:height*.82
                                            x:index?parent.width-width:0
                                            GameSymbol {
                                                anchors.centerIn:parent;size:18*hub.u;iconName:"chevron-down"
                                                rotation:stepper.index?(parent.index?-90:90):(parent.index?0:180)
                                                foreground:stepper.index?"#121a2a":"white"
                                            }
                                            TapHandler {onTapped:hub.input(11+stepper.index*2+parent.index)}
                                        }
                                    }
                                }
                            }
                        }
                    }
                    Item {
                        width:parent.width
                        height:homeScroll.height*.66
                        Repeater {
                            model:5
                            Item {
                                id:card
                                required property int index
                                readonly property bool profile:index===0
                                readonly property string symbol:["user",hub.option(4)===3?"bell":hub.option(4)===2?"message-circle":"users",
                                    hub.padWidget?"game":hub.storage?"drive":"download","music",hub.option(7)===2?"star":"game"][index]
                                readonly property bool marked:root.inHub && (hub.personalizing?hub.field===index+3:root.widgetIndex===index)
                                readonly property real gap:Math.round(17*hub.u)
                                readonly property real pad:Math.round(22*hub.u)
                                readonly property var box:hub.geometry(index,parent.width,parent.height,gap)
                                visible:box[2]>0
                                x:box[0];y:box[1];width:box[2];height:box[3]
                                Behavior on x {enabled:hub.personalizing;NumberAnimation {duration:GameMotion.duration(320);easing.type:Easing.OutCubic}}
                                Behavior on width {enabled:hub.personalizing;NumberAnimation {duration:GameMotion.duration(320);easing.type:Easing.OutCubic}}
                                readonly property string title:[
                                    hub.social?.person?.name || I18n.tr("Player"),
                                    I18n.tr(hub.choices[4][hub.option(4)]),I18n.tr(hub.choices[5][hub.option(5)]),
                                    MprisState.trackTitle || I18n.tr("Music"),
                                    I18n.tr(hub.choices[7][hub.option(7)])][index]
                                readonly property string detail:[
                                    I18n.tr("My profile"),
                                    hub.option(4)===3?(hub.social?.newUpdates?I18n.tr("New alerts: %1").arg(hub.social.newUpdates):I18n.tr("No new notifications")):
                                    hub.option(4)===2?I18n.tr("Unread messages: %1").arg(hub.messages):
                                    hub.contacts.length?hub.online.length+" / "+hub.contacts.length+"   "+I18n.tr("Online"):I18n.tr("Add friend"),
                                    hub.padWidget?(hub.controller?.name || I18n.tr("Connect a controller")):
                                    hub.storage?root.market.format(hub.disk.free)+" "+I18n.tr("free"):hub.transfer?.name || I18n.tr("View queue"),
                                    MprisState.trackArtist || I18n.tr("Music library"),""][index]
                                scale:marked?1.012:1
                                Behavior on scale {NumberAnimation {duration:GameMotion.duration(230);easing.type:Easing.OutCubic}}
                                ClippingRectangle {
                                    anchors.fill:parent
                                    radius:Math.round(14*hub.u)
                                    color:root.transparent?"#9411151e":"#151927"
                                    // Sample the composited wallpaper (including live frames), never the tiles.
                                    ShaderEffectSource {
                                        id:frost
                                        anchors.fill:parent
                                        readonly property bool enabledHere:root.inHub && root.transparent && !root.playing &&
                                            (card.index===2 || card.index===4 || (card.index===0 && !hub.backdrop) || card.index===1)
                                        sourceItem:enabledHere ? hubScene.item : null
                                        sourceRect:{
                                            const layout=card.x+card.y+card.scale+hub.x+hub.y+homeScroll.contentY+root.width+root.height
                                            const pos=card.mapToItem(root,0,0)
                                            return Qt.rect(pos.x,pos.y,width*card.scale,height*card.scale)
                                        }
                                        readonly property bool useBlur:GraphicsInfo.api!==GraphicsInfo.Software
                                        visible:!useBlur
                                        textureSize:Qt.size(Math.max(1,Math.ceil(width/2)),Math.max(1,Math.ceil(height/2)))
                                        smooth:true
                                        live:true
                                        opacity:useBlur?1:.5
                                    }
                                    Loader {
                                        anchors.fill:parent
                                        active:frost.enabledHere && frost.useBlur
                                        sourceComponent:MultiEffect {
                                            source:frost
                                            autoPaddingEnabled:false
                                            blurEnabled:true
                                            blurMax:24
                                            blur:.85
                                            opacity:.76
                                        }
                                    }
                                    GameGlass {
                                        anchors.fill:parent
                                        visible:frost.enabledHere
                                        corner:14*hub.u
                                        scene:hubScene.item
                                        solid:!root.transparent
                                        light:false
                                    }
                                    Image {
                                        anchors.fill:parent
                                        source:!GameImages.enabled?"":card.profile?hub.backdrop:
                                            card.index===1?hub.online.find(p=>p.background)?.background || hub.contacts.find(p=>p.background)?.background || "":
                                            card.index===3?MprisState.nativeArtUrl || "":""
                                        sourceSize.width:760
                                        asynchronous:true
                                        fillMode:Image.PreserveAspectCrop
                                        scale:card.marked?1.045:1
                                        Behavior on scale {NumberAnimation {duration:GameMotion.duration(490);easing.type:Easing.OutCubic}}
                                    }
                                    Rectangle {
                                        anchors.fill:parent
                                        gradient:Gradient {
                                            GradientStop {position:0;color:["#10070b13","#aa17203b","#38395269","#ad59384f","#19263550"][card.index]}
                                            GradientStop {position:1;color:card.index===3?"#e2161026":"#ef090d16"}
                                        }
                                    }
                                    Item {
                                        visible:card.index===3
                                        width:Math.min(parent.width*.73,parent.height*.57);height:width
                                        anchors.horizontalCenter:parent.horizontalCenter
                                        y:parent.height*.085
                                        Rectangle {
                                            anchors.fill:parent;radius:width/2
                                            gradient:Gradient {
                                                GradientStop {position:0;color:"#10101b"}
                                                GradientStop {position:.3;color:"#524862"}
                                                GradientStop {position:.58;color:"#12101a"}
                                                GradientStop {position:1;color:"#342d47"}
                                            }
                                            Repeater {
                                                model:card.index===3?18:0
                                                Rectangle {
                                                    required property int index
                                                    anchors.centerIn:parent;width:parent.width*(.98-index*.031);height:width
                                                    radius:width/2;color:"transparent";border.color:"#18ffffff"
                                                }
                                            }
                                            Rectangle {
                                                anchors.centerIn:parent;width:parent.width*.41;height:width;radius:width/2
                                                gradient:Gradient {
                                                    GradientStop {position:0;color:"#ffa886"}
                                                    GradientStop {position:1;color:"#d04486"}
                                                }
                                                GameSymbol {anchors.centerIn:parent;iconName:"music";size:Math.round(parent.width*.48)}
                                            }
                                        }
                                        Image {
                                            anchors.fill:parent;source:card.index===3 && GameImages.enabled?MprisState.nativeArtUrl || "":""
                                            fillMode:Image.PreserveAspectCrop;asynchronous:true;sourceSize.width:480
                                        }
                                    }
                                    Rectangle {
                                        anchors.fill:parent;radius:Math.round(14*hub.u);color:"transparent"
                                        border.color:"#30ffffff"
                                    }
                                }
                                Rectangle {
                                    anchors.fill:parent;anchors.margins:-4;radius:14*hub.u+4
                                    color:"transparent";border.width:2;border.color:"white"
                                    opacity:card.marked?1:0
                                    Behavior on opacity {NumberAnimation {duration:GameMotion.duration(160)}}
                                }
                                Row {
                                    visible:card.profile
                                    x:parent.width*.055;y:parent.height*.31
                                    spacing:16*hub.u
                                    GameAvatar {
                                        width:card.height*.26
                                        picture:hub.social?.person?.picture || ""
                                    }
                                    Column {
                                        anchors.verticalCenter:parent.verticalCenter
                                        spacing:3
                                        Caption {text:card.detail;color:"#edffffff";font.pixelSize:Math.max(12,15*hub.u)}
                                        Caption {
                                            text:card.title;width:card.width*.65;color:"white"
                                            textFormat:Text.PlainText;elide:Text.ElideRight
                                            font.pixelSize:Math.max(19,30*hub.u);font.weight:Font.Bold
                                        }
                                    }
                                }
                                Row {
                                    visible:card.profile
                                    x:parent.width*.055;y:parent.height*.73
                                    width:parent.width*.9
                                    Repeater {
                                        model:3
                                        Column {
                                            required property int index
                                            width:parent.width/3;spacing:2
                                            Caption {
                                                width:parent.width;elide:Text.ElideRight;color:"white"
                                                font.weight:Font.DemiBold;font.pixelSize:Math.max(15,22*hub.u)
                                                text:[root.filtered.length,root.favorites.length,
                                                    hub.social?.state?.seconds>0?hub.social.time(hub.social.state.seconds):hub.contacts.length][index]
                                            }
                                            Caption {
                                                width:parent.width;elide:Text.ElideRight;color:"#d8ffffff"
                                                font.pixelSize:Math.max(11,14*hub.u)
                                                text:I18n.tr(["Library","Favorites",hub.social?.state?.seconds>0?"Time in focus":"Friends"][index])
                                            }
                                        }
                                    }
                                }
                                Row {
                                    visible:!card.profile && card.index!==3
                                    x:card.pad;y:card.pad*.78;spacing:10*hub.u
                                    GameSymbol {
                                        iconName:card.symbol
                                        size:Math.round(21*hub.u);anchors.verticalCenter:parent.verticalCenter
                                    }
                                    Caption {
                                        width:card.width-3.6*card.pad;elide:Text.ElideRight
                                        text:card.title;color:"white";font.weight:Font.DemiBold
                                        font.pixelSize:Math.round(19*hub.u)
                                    }
                                }
                                Row {
                                    visible:card.index===4;x:card.pad;y:card.height*.42
                                    spacing:9*hub.u
                                    Repeater {
                                        model:card.index===4?hub.covers.slice(0,4):[]
                                        ClippingRectangle {
                                            id:hubCover
                                            required property var modelData
                                            width:(card.width-2*card.pad-3*parent.spacing)/4;height:card.height*.46
                                            radius:7*hub.u;color:"#323848"
                                            Image {
                                                id:thumb;anchors.fill:parent;source:GameImages.landscape(hubCover.modelData)
                                                sourceSize.width:256;asynchronous:true;fillMode:Image.PreserveAspectCrop
                                            }
                                            Caption {
                                                visible:thumb.status!==Image.Ready;anchors.centerIn:parent
                                                width:parent.width*.9;elide:Text.ElideRight;text:hubCover.modelData.name || ""
                                                color:"white";font.pixelSize:Math.round(14*hub.u)
                                            }
                                        }
                                    }
                                }
                                Row {
                                    // Avatars use only real contacts.
                                    visible:card.index===1 && hub.option(4)!==3;x:card.pad;y:card.height*.35;spacing:-7*hub.u
                                    Repeater {
                                        model:card.index===1?[...hub.online,...hub.contacts.filter(p=>!p.online)].slice(0,5):[]
                                        GameAvatar {
                                            required property var modelData
                                            width:48*hub.u;picture:modelData.picture || ""
                                        }
                                    }
                                }
                                Column {
                                    visible:!card.profile && card.index!==4
                                    x:card.pad;width:card.width-2*card.pad
                                    anchors.bottom:parent.bottom;anchors.bottomMargin:card.pad
                                    spacing:4*hub.u
                                    Caption {
                                        visible:card.index===3;width:parent.width;elide:Text.ElideRight;textFormat:Text.PlainText
                                        text:card.title;color:"white";font.weight:Font.DemiBold;font.pixelSize:Math.round(28*hub.u)
                                    }
                                    Caption {
                                        width:parent.width;elide:Text.ElideRight;textFormat:Text.PlainText
                                        text:card.detail;color:"#ebffffff";font.pixelSize:Math.round(18*hub.u)
                                    }
                                }
                                GameSymbol {
                                    visible:(card.index===2 && !hub.storage && !hub.padWidget) || (card.index===1 && (!hub.contacts.length || hub.option(4)===3))
                                    anchors.right:parent.right;anchors.rightMargin:card.pad
                                    anchors.verticalCenter:parent.verticalCenter
                                    iconName:card.symbol
                                    size:Math.round(78*hub.u);opacity:.16
                                }
                                Row {
                                    visible:card.index===2 && hub.padWidget
                                    anchors.verticalCenter:parent.verticalCenter
                                    x:card.pad;spacing:14*hub.u
                                    Repeater {
                                        model:card.index===2 && hub.padWidget?Controllers.devices.slice(0,4):[]
                                        Caption {
                                            required property var modelData
                                            text:"P"+modelData.player+(modelData.battery!=null && modelData.battery>=0?"  "+modelData.battery+"%":"")
                                            color:"white";font.pixelSize:16*hub.u
                                        }
                                    }
                                }
                                Caption {
                                    visible:card.index===4 && !hub.covers.length
                                    x:card.pad;y:card.height*.52
                                    text:I18n.tr("Game library");color:"white";font.pixelSize:18*hub.u
                                }
                                Accessible.role:Accessible.Button
                                Accessible.name:title+" "+detail
                                Rectangle {
                                    visible:card.index===2 && hub.storage && !hub.padWidget
                                    anchors.verticalCenter:parent.verticalCenter
                                    x:card.pad;width:card.width-card.pad*2;height:7*hub.u
                                    radius:height/2;color:"#40ffffff"
                                    Rectangle {
                                        width:hub.storage?parent.width*Math.min(1,Math.max(0,1-hub.disk.free/hub.disk.capacity)):0
                                        height:parent.height;radius:height/2;color:"#88cbff"
                                    }
                                }
                                Accessible.onPressAction:root.activateWidget(index)
                                TapHandler {onTapped:root.activateWidget(card.index)}
                            }
                        }
                    }
                }
            }
        }
        GameLibraryHeading {
            visible: root.catalogHeading && !root.favoriteShelf
            Layout.fillWidth: true
            Layout.preferredHeight: Math.max(90,Math.min(root.height*.215,root.width*.178,
                (main.height - footer.height - root.fontScale*95)*.39))
            game: root.release

            ink: root.ink
            scaleFactor: root.fontScale
            immersive: root.immersive
            provider: [root.market?.host.community.recordedTime(root.release),editor.sourceLabel(root.release?.source || "")].filter(Boolean).join("  ·  ")
            onDetails: root.run("edit")
        }
        RowLayout {
            id: collection
            Layout.topMargin:root.compact || !root.catalogHeading ? 0:Math.round(9*root.fontScale)
            visible: !root.home && !root.keyboard && !root.seeking && !(root.favoriteShelf && root.catalogHeading)
            Layout.fillWidth: true
            spacing: Math.round(12 * root.fontScale)
            Caption {
                font.family:"SF Pro Display"
                font.pixelSize:Math.round((root.compact?21:28)*root.fontScale)
                font.weight:Font.DemiBold
                text:root.browsingApps ? I18n.tr("Add an installed app") : root.browsingMedia ? I18n.tr("Choose media apps") :
                     root.inLibrary ? I18n.tr("My library") : root.tabs[root.headerIndex]
                Layout.fillWidth:true
            }
            Button {
                id:filterButton
                visible:root.inLibrary && !root.browsingApps
                Layout.maximumWidth:Math.max(0,(root.width-2*root.margin)*.55)
                text:root.activeFilters || I18n.tr("All games")
                Accessible.name:I18n.tr("Filters")+" · "+text
                onClicked:root.organize("filter")
                background:Rectangle {
                    radius:height/2
                    color:parent.hovered?Qt.alpha(root.ink,.14):"transparent"
                    border.width:parent.visualFocus || root.filterFocus?2:0
                    border.color:root.ink
                }
                contentItem:RowLayout {
                    spacing:17*root.fontScale
                    Caption {
                        Layout.fillWidth:true
                        color:Qt.alpha(root.ink,root.contrast?1:.9)
                        font.pixelSize:Math.round((root.compact?15:19)*root.fontScale)
                        text:filterButton.text
                    }
                    GameSymbol {iconName:"chevron-down";size:Math.round(23*root.fontScale);foreground:root.ink}
                }
            }
            Pill {
                visible:root.tab===3 && !root.browsingMedia
                glyph:"music"
                text:I18n.tr("Music")
                onClicked:root.market?.host.audio.open("home")
            }
            Pill {
                visible:!root.inLibrary
                glyph: root.browsingMedia ? "back" : "grid"
                text: I18n.tr(root.browsingMedia ? "Back" : "Organize")
                onClicked: if(root.browsingMedia) root.go(3); else root.organize()
            }
        }
        ColumnLayout {
            visible:root.favoriteShelf && root.catalogHeading
            Layout.fillWidth:true
            Layout.maximumHeight:main.height*(root.posters?.39:.49)
            Layout.fillHeight:true
            spacing:main.spacing
            RowLayout {
                spacing:12*root.fontScale
                GameSymbol {iconName:"heart";foreground:root.ink;size:22*root.fontScale}
                Caption {
                    text:I18n.tr("Favorites")
                    font.weight:Font.DemiBold
                    font.pixelSize:24*root.fontScale
                }
                Caption {text:(grid.currentIndex+1)+"  /  "+grid.count;opacity:.76}
            }
            Item {Layout.fillHeight:true}
            Caption {
                Layout.fillWidth:true
                Layout.maximumWidth:main.width*.77
                text:root.release?.name || ""
                font.family:"SF Pro Display"
                font.pixelSize:Math.min(root.height*.075,72*root.fontScale)
                font.weight:Font.Bold
                font.letterSpacing:-1.4
            }
            RowLayout {
                spacing:13*root.fontScale
                Pill {glyph:root.release?.available===false?"":"play";primary:true;text:root.mainAction;onClicked:root.run("launch")}
                Pill {text:I18n.tr("Details");onClicked:root.run("edit");visible:root.release?.available!==false}
                Caption {
                    text:root.market?.host.community.recordedTime(root.release) || ""
                    visible:main.width>640 && !!text
                }
            }
        }
        Item {
            id: viewport
            Layout.preferredHeight:main.height*.35
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: !root.home && !!root.game
            // Give trailing covers space to pass behind the prompts while the
            // focused row stays in the fully readable part of the viewport.
            readonly property real fade: root.favoriteShelf || root.localResults || root.keyboard || !root.transparent ? 0 : Math.min(footer.height + main.spacing + main.anchors.bottomMargin, Math.max(26, main.spacing * 1.85))
            ColumnLayout {
                visible:root.localResults
                anchors.left:grid.right
                anchors.leftMargin:viewport.width*.05
                anchors.right:parent.right
                anchors.verticalCenter:parent.verticalCenter
                spacing:main.spacing
                GameArt {
                    Layout.fillWidth:true
                    Layout.preferredHeight:Math.max(0,Math.min(width*.48,viewport.height-132*root.fontScale))
                    visible:root.localResults && viewport.height>230*root.fontScale
                    game:visible?root.release:null
                    feature:true
                }
                Caption {
                    Layout.fillWidth:true
                    text:root.release?.name || ""
                    font.pixelSize:Math.min(40*root.fontScale,viewport.height*.105)
                    font.weight:Font.Bold
                }
                RowLayout {
                    spacing:12*root.fontScale
                    Pill {glyph:root.release?.available===false?"":"play";primary:true;text:root.mainAction;onClicked:root.run("launch")}
                    Pill {text:I18n.tr("Details");onClicked:root.run("edit");visible:viewport.width>680 && root.release?.available!==false}
                }
            }
            Component {
                id:matchRow
                Rectangle {
                    id:match
                    required property var modelData
                    required property int index
                    readonly property bool chosen:GridView.isCurrentItem && !root.upperFocus
                    width:grid.cellWidth-12
                    height:grid.cellHeight-7
                    radius:height*.18
                    color:Qt.alpha(root.ink,chosen?.17:hovered.hovered?.1:.045)
                    border.color:chosen?root.ink:"transparent"
                    border.width:2
                    Accessible.role:Accessible.Button
                    Accessible.name:modelData.name
                    Accessible.selected:chosen
                    Accessible.onPressAction:{grid.currentIndex=index;root.run("launch")}
                    function padActivate(){grid.currentIndex=index}
                    function padContext(){grid.currentIndex=index;root.run("edit")}
                    HoverHandler {id:hovered}
                    TapHandler {onTapped:if(match.chosen)root.run("launch");else grid.currentIndex=match.index}
                    RowLayout {
                        anchors.fill:parent
                        anchors.margins:8
                        spacing:14*root.fontScale
                        GameArt {
                            game:match.modelData
                            Layout.fillHeight:true
                            Layout.preferredWidth:Math.min(parent.width*.32,parent.height*1.77)
                        }
                        ColumnLayout {
                            Layout.fillWidth:true
                            Caption {Layout.fillWidth:true;text:match.modelData.name;font.weight:Font.DemiBold}
                            Caption {
                                Layout.fillWidth:true
                                text:editor.sourceLabel(match.modelData.source || "")
                                visible:!!text && match.height>65*root.fontScale
                                opacity:.75
                                font.pixelSize:14*root.fontScale
                            }
                        }
                    }
                }
            }
            GridView {
                id: grid
                flow:root.favoriteShelf?GridView.FlowTopToBottom:GridView.FlowLeftToRight
                readonly property real target: (root.posters ? (root.favoriteShelf?[203,282,362]:[176,234,315]) : [190,248,322])[root.density]
                readonly property int columns: root.localResults?1:Math.max(1,Math.round(width/(target*root.fontScale)))
                // Fit whole rows between the toolbar and the prompt bar. Keep the
                // cover readable in short windows and let the view scroll by row.
                readonly property real idealHeight: Math.max(106,root.posters ? cellWidth*1.46 : cellWidth*.572)
                readonly property int rows:Math.max(1,Math.min(Math.round(viewport.height/idealHeight),
                    Math.floor(viewport.height/Math.max(94*root.fontScale,idealHeight*.8))))
                width: root.localResults?parent.width*.47:parent.width
                height: parent.height + viewport.fade
                bottomMargin: viewport.fade
                highlightRangeMode: GridView.ApplyRange
                preferredHighlightBegin: 0
                preferredHighlightEnd: root.favoriteShelf?width:viewport.height
                clip: true
                cellWidth: root.favoriteShelf?Math.max(1,Math.min(width,height*(root.posters?.69:1.75))):width/columns
                cellHeight:root.favoriteShelf?Math.max(1,height):root.localResults?Math.max(68,Math.round(94*root.fontScale)):Math.max(70,Math.floor(viewport.height/rows))
                snapMode: GridView.SnapToRow
                ScrollBar.vertical: ScrollBar {policy: ScrollBar.AsNeeded}
                interactive:!root.keyboard
                boundsBehavior:Flickable.StopAtBounds
                model:root.home || root.pickingApp ? [] : root.filtered
                highlightMoveDuration: GameMotion.duration(280)
                reuseItems: true
                onCountChanged: if (count && currentIndex<0) currentIndex=0
                onCellHeightChanged: if (visible && !root.keyboard) Qt.callLater(() => grid.positionViewAtIndex(grid.currentIndex, GridView.Contain))
                onColumnsChanged: if (visible && !root.keyboard) Qt.callLater(() => grid.positionViewAtIndex(grid.currentIndex, GridView.Contain))
                delegate:root.localResults?matchRow:coverTile
                Component {
                    id:coverTile
                    Tile {
                        required property var modelData
                        required property int index
                        entry: modelData
                        width: grid.cellWidth
                        height: Math.min(grid.cellHeight,Math.round(grid.idealHeight))
                        current: !root.upperFocus && GridView.isCurrentItem && root.tool<0 && !root.keyboard
                        enabled: y-grid.contentY < viewport.height
                        onChoose: { root.tool=-1; grid.currentIndex=index }
                        onLaunch: root.run("launch")
                    }
                }
            }
            // Use a gradient above the covers, below the commands. This
            // avoids a full-grid offscreen pass and works with software Qt.
            Rectangle {
                visible: viewport.fade > 0
                width: viewport.width
                height: viewport.fade + 5
                y: viewport.height - 5
                z: 3
                readonly property color shade: root.immersive ? "#090d15" : Theme.window
                gradient: Gradient {
                    GradientStop {position: 0; color: Qt.alpha(parentShade.shade,0)}
                    GradientStop {position: .26; color: Qt.alpha(parentShade.shade,.36)}
                    GradientStop {position: .48; color: Qt.alpha(parentShade.shade,.8)}
                    GradientStop {position: .65; color: Qt.alpha(parentShade.shade,.98)}
                    GradientStop {position: .78; color: parentShade.shade}
                    GradientStop {position: 1; color: parentShade.shade}
                }
                id: parentShade
            }
        }
        Item {
            visible:!root.game && catalog.running
            Layout.fillWidth:true
            Layout.fillHeight:true
            Caption {anchors.centerIn:parent;text:I18n.tr("Loading…")}
        }
        Item {
            id:footer
            visible:!root.keyboard
            Layout.fillWidth:true
            implicitHeight:Math.max(Math.round(31*root.fontScale),more.height,primary.height)
            readonly property bool reduced:width<966*root.fontScale
            readonly property bool narrow:width<750*root.fontScale
            readonly property bool tiny:width<535*root.fontScale
            readonly property real gap:Math.round((root.compact?16:35)*root.fontScale)
            readonly property real split:primary.x-more.width
            readonly property bool selected:!!root.game && !root.browsingMedia && !root.browsingApps && root.tool<0
            readonly property real room:Math.max(0,primary.x-gap*2)
            component Command:ControllerPrompt {
                anchors.verticalCenter:parent.verticalCenter
                factor:root.fontScale*(footer.reduced?1:1.2)
                foreground:root.ink
                actionable:true
                onActivated:root.navigate(action)
            }
            Row {
                visible:root.inHub
                anchors.verticalCenter:parent.verticalCenter
                spacing:footer.gap
                Command {
                    action:2
                    caption:I18n.tr(hub.personalizing?"Reset hub":"Customize hub")
                }
                Command {
                    visible:hub.personalizing && hub.field===1
                    action:3
                    caption:I18n.tr("Other folder")
                }
                Command {
                    visible:hub.personalizing && hub.field===1
                    action:6
                    caption:I18n.tr("Wallpapers folder")
                }
            }
            Row {
                id:more
                visible:!root.inHub
                anchors.left:parent.left
                anchors.verticalCenter:parent.verticalCenter
                spacing:footer.gap
                Command {
                    visible:(root.browsingLibrary || footer.selected || root.tab===3 && !root.browsingMedia) && !footer.tiny
                    action:2
                    caption:I18n.tr(root.browsingLibrary?"Filters":root.tab===3 ? "Music library" : root.game?.favorite ? "Remove favorite" : "Favorite")
                    width:Math.min(implicitWidth,Math.max(0,footer.room-
                        (details.visible?details.width+footer.gap:0)-(options.visible?options.width+footer.gap:0)))
                }
                Command {
                    id:details
                    readonly property bool resumeHere:root.playing && root.home && root.release?.uid!==Controllers.gameId
                    visible:!footer.narrow && (root.browsingLibrary || resumeHere || (footer.selected && root.release?.available!==false &&
                            (!root.playing || root.release?.uid===Controllers.gameId)))
                    action:resumeHere || root.browsingLibrary ? 3:6
                    caption:I18n.tr(root.browsingLibrary?"Search":resumeHere?"Open games":footer.reduced?"Details":root.home?"Game options":"Game details")
                }
                Command {
                    id:options
                    visible:!footer.tiny && !root.home && !root.browsingApps
                    action:root.browsingLibrary?6:4
                    caption:I18n.tr("Organize")
                }
            }
            Row {
                id:primary
                anchors.right:parent.right
                anchors.verticalCenter:parent.verticalCenter
                spacing:footer.gap
                Command {
                    action:1
                    caption:I18n.tr(hub.personalizing?"Discard":"Back")
                    width:Math.min(implicitWidth,footer.width*.36)
                }
                Command {
                    action:0
                    caption:hub.personalizing?I18n.tr("Apply"):root.inHub || header.cursor || root.filterFocus ? I18n.tr("Select") : root.heroCursor===1 ? I18n.tr("Game details") : root.mainAction
                    prominent:true
                    width:Math.min(implicitWidth,footer.width*(footer.tiny?.58:footer.narrow?.28:.23))
                }
            }
        }
    }
    Loader {
        id:hubPicker
        anchors.fill:parent
        active:false
        z:50
        focus:active
        sourceComponent:ControllerFilePicker {
            consoleMode:true
            title:I18n.tr(hub.photoDirectory?"Wallpapers folder":"Hub background")
            initial:hub.photoDirectory?hub.photoDirectory+"/.":""
            backdrop:hubScene.item?.art || ""
            filters:["*.png","*.jpg","*.jpeg","*.webp","*.webm","*.mp4","*.mkv","*.mov","*.m4v"]
            onAccepted:path=>hub.selectPhoto(path)
            onCanceled:hubPicker.active=false
        }
    }
    Loader {
        id:applications
        active:root.visible && root.pickingApp && root.filtered.length>0 && root.tool<0 && !root.keyboard && !root.editing &&
            !root.settingsOpen && !root.covered && !root.launching && !root.blocked && !root.launchError
        anchors.fill:parent
        focus:active
        sourceComponent:GameApplicationPicker {library:root}
    }
    Loader {
        id:emptyPage
        active:root.visible && root.emptyLibrary
        anchors.fill:parent
        focus:active
        sourceComponent:GameLibraryEmpty {library:root}
    }
    Loader {
        id:keys
        active:root.keyboard && root.visible
        focus:active
        anchors.fill:parent
        sourceComponent:GameTextEntry {
            context:I18n.tr(root.tab===3?"Console media":"Library")
            title:I18n.tr(root.browsingApps || root.browsingMedia?"Search apps":"Search games")
            initial:root.query
            limit:180
            allowEmpty:true
            acceptLabel:I18n.tr("Search")
            scene:GameImages.landscape(root.game || root.backgroundGame)
            showGames:true
            relatedGames:{
                const needle=value.toLowerCase()
                const entries=root.browsingApps || root.browsingMedia ? root.mediaChoices:root.candidates
                const result=[]
                for(const g of entries){
                    if(!needle || g.name.toLowerCase().includes(needle))result.push(g)
                    if(result.length===3)break
                }
                return result
            }
            relatedTitle:!relatedGames.length?I18n.tr(root.browsingApps || root.browsingMedia?"No apps found":"No games found"):
                I18n.tr(root.browsingApps || root.browsingMedia?"Apps":"In your library")
            onAccepted:value=>root.finishSearch(value)
            onCanceled:root.finishSearch(root.query)
        }
    }
    Loader {
        id:settingsLoader
        anchors.fill:parent
        active: root.settingsOpen
        visible: active
        focus: active
        sourceComponent: GameSettings {
            host:root.market?.host || null
            library:root
            playing:root.playing
            onControllers:root.controls(false)
            onLeave:root.leave()
            onRefreshed:root.clearCachedArtwork()
            onDismissed:{root.settingsOpen=false;root.forceActiveFocus()}
            onCycle:next=>{root.go(next ? 0:3)}
        }
    }
    Loader {
        id: organizer
        anchors.fill: parent
        active: root.tool>=0
        sourceComponent: GameOrganizer {
            library: root
            onDismissed: {root.tool=-1;root.forceActiveFocus()}
        }
    }
    GameEditor {
        id:editor
        anchors.fill:parent
        visible:root.editing
        enabled:visible
        focus:visible
        playtime:root.market?.host.community.recordedTime(editor.game) || ""
        mediaService:root.editorService
        library:root.games
        busy:catalog.running
        onProgressRequested:root.market?.host.community.open("game",editor.game)
        onControllerRequested:section=>Controllers.inspect(Controllers.pad,false,section)
        onDismissed:root.editing=false
        onSubmit:(uid,fields)=>root.run("save",uid,fields)
        onAddStore:{root.editing=false;root.market?.open("accounts")}
        onAddDesktop:{root.editing=false;root.go(1);root.run("apps","")}
    }
    GameCloud {
        id:cloudView
        anchors.fill:parent
        library:root
        z:6
    }
    Loader {
        id:recovery
        anchors.fill:parent
        z:5
        active:!!root.launchError && !root.covered && !root.editing && !root.launching
        focus:active
        sourceComponent:GameOpening {
            entry:root.launchError
            failureDetail:entry?.streamKey?cloudView.reason(entry.cloudError || "unavailable"):""
            preparing:false
            failed:true
            reviewable:!!root.failedTitle && !root.busy && root.configurationAvailable
            onDismiss:root.resolveFailure(false)
            onReview:root.resolveFailure(true)
        }
    }
    Loader {
        id:warning
        anchors.fill:parent
        active:!!root.blocked
        focus:active
        sourceComponent:GameSheet {
            readonly property bool copying:root.blocked==="copy"
            full:true
            heading:root.requestedEntry?.name || "QuickGaming"
            title:I18n.tr(copying?"Folder backup in progress":"Managed input unavailable")
            symbol:copying?"save":"game"
            landscape:GameImages.landscape(root.requestedEntry)
            artwork:root.requestedEntry?.capsule || root.requestedEntry?.image || ""
            description:I18n.tr(({copy:"Wait for the file operation to finish.",
                capability:"This mapping needs an unavailable input or output.",
                busy:"Another application is handling this controller.",
                ambiguous:"Choose a single composite controller in InputPlumber.",
                shared:"The input source cannot be isolated."})[root.blocked] ||
                "InputPlumber could not verify and restore the controller profile.")
            rows:copying?[{id:"back",label:I18n.tr("Back"),icon:"back",terminal:true}]:
                [{id:"back",label:I18n.tr("Cancel"),icon:"back",terminal:true},
                 {id:"play",label:I18n.tr("Play without remapping"),icon:"play",terminal:true}]
            onDismissed:root.blocked=""
            onChoose:key=>{if(key==="play")root.fallback();else root.blocked=""}
        }
    }

}
