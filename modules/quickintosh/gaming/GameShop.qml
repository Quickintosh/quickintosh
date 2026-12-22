pragma ComponentBehavior: Bound
import QtQuick
import qs.services
import qs.components

FocusScope {
    id:flow
    required property var market
    readonly property var host:market.host
    readonly property alias sheet:detail
    readonly property alias hero:store
    readonly property var productView:productLoader.item
    readonly property var searchPage:results.item
    readonly property bool searching:!!market.term
    readonly property bool inHeader:searching ? !!results.item?.inHeader : store.inHeader
    readonly property var transfers:manager.item
    readonly property bool managing:["downloads","history","accounts","sources","manage","preferences","disk","schedule"].includes(mode)
    property string focusKey:""
    property string queuedId:""
    readonly property var library:host.browser?.games || host.running.games
    function illustration(item) {
        if(!item)return null
        const key=item.steam || item.steamId
        const found=g=>!g.media && !g.hidden && (key?g.steamId===key:g.name===item.name)
        return market.products.find(found) || library.find(found) || item
    }
    function artForSource(source) {
        return (source?.sample || []).map(item=>illustration(item))
    }
    readonly property var entry:entryLoader.item
    readonly property var picker:pickerLoader.item
    readonly property bool typing:entryLoader.active || !!picker?.typing
    property int index:0
    property string editing:""
    property string choosing:""
    property string path:""
    property string selectedSource:""
    property string selectedJob:""
    property string client:""
    property string clientLabel:""
    property var stack:[]
    property var review:null
    property var request:null
    property var preview:null
    property var files:[]
    property var file:null
    property bool lastPage:false
    readonly property var orderNames:({"steam":"Steam","legendary":"Epic Games Store","gog":"GOG","nile":"Amazon Games","sources":I18n.tr("Download sources")})
    readonly property bool preferLibrary:market.prefs.preferLibrary!==false
    readonly property var savedOrder:market.prefs.originOrder || []
    readonly property var sortedOrder:preferLibrary?savedOrder.filter(k=>k!=="sources").concat(["sources"]):savedOrder
    property string movingOrigin:""
    property var draftOrder:[]
    readonly property var order:movingOrigin?draftOrder:sortedOrder
    readonly property var availabilityNames:({"all":I18n.tr("All games"),"owned":I18n.tr("In my accounts"),
        "installed":I18n.tr("Installed games"),"available":I18n.tr("To download"),"sources":I18n.tr("Download sources")})
    readonly property var sortNames:({"default":I18n.tr("Relevance"),"title":"A – Z","reverse":"Z – A"})
    readonly property var channels:{
        const result={"":I18n.tr("All origins")}
        for(const name of Object.keys(market.accounts))result[name]=name
        for(const source of market.sources)if(source.enabled)result[source.id]=source.title
        return result
    }
    property string availability:"all"
    property string sorting:"default"
    property string channel:""
    property bool wishlist:false
    readonly property string filterTitle:[market.term,market.channelLabel,market.favorites?I18n.tr("Wishlist"):"",
        market.availability!=="all"?availabilityNames[market.availability]:"",market.sort!=="default"?sortNames[market.sort]:""
    ].filter(Boolean).join("    ·    ")
    readonly property string mode:market.page
    readonly property var job:market.jobs.find(row=>row.id===selectedJob) || null
    readonly property var source:market.sources.find(row=>row.id===selectedSource) || null
    readonly property var product:market.products[index] || null
    readonly property var readyEntry:{
        if(!product || !host.library || !host.browser)return null
        const uid=product.installed || product.streamEntry
        if(!uid)return null
        return host.browser.games.find(g=>g.uid===uid && !g.media && !g.hidden && g.available &&
            (product.installed || g.streams?.length)) || null
    }
    readonly property bool busy:market.busy || art.busy
    focus:true
    function restore() {
        if(typing || picker)return
        if(mode==="product")productView?.forceActiveFocus()
        else if(mode==="store")(results.item || store).forceActiveFocus()
        else if(managing)transfers?.forceActiveFocus()
        else detail.forceActiveFocus()
    }
    function open(page,start=0) {
        if(mode===page)return
        if(page==="filters") {
            availability=market.availability
            sorting=market.sort
            channel=channels[market.channel]?market.channel:""
            wishlist=market.favorites
        }
        stack=stack.concat([{page:mode,index:detail.index,selection:detail.selected?.id || ""}])
        jump(page,start)
    }
    function jump(page,start=0) {
        market.error=""
        market.page=page
        detail.index=detail.selectable(start)
        focusKey=detail.selected?.id || ""
        Qt.callLater(restore)
    }
    function back() {
        if(editing || choosing){editing="";choosing="";Qt.callLater(restore);return}
        if(market.error){market.error="";return}
        if(movingOrigin){endOrder(false);return}
        if(mode==="product" && productView?.collapse())return
        if(!busy && mode==="store" && market.filtered){resetBrowse();return}
        if(transfers?.moving){transfers.endMove();return}
        if(busy) {
            if(art.busy){art.cancel();return}
            market.close()
            return
        }
        if(!stack.length){market.close();return}
        const old=stack[stack.length-1]
        stack=stack.slice(0,-1)
        jump(old.page,old.index)
        restoreKey(old.selection)
    }
    function restoreKey(key) {
        if(!key)return
        const index=detail.rows.findIndex(r=>r.id===key && !r.disabled)
        if(index>=0){detail.index=index;focusKey=key}
    }
    function to(page) {
        let n=stack.length-1
        while(n>=0 && stack[n].page!==page)n--
        stack=n>0?stack.slice(0,n):[]
        jump(page)
    }
    function edit(key) {
        if(busy)return
        market.error=""
        editing=key
    }
    function choosePath(task) {
        choosing=task
        market.error=""
    }
    function input(key,value) {
        editing="";choosing=""
        Qt.callLater(restore)
        if(key==="search") {
            market.term=value.trim()
            results.item?.reset()
            browse(market.favorites,market.channel,market.channelLabel)
        } else if(key==="source") {
            path=value
            market.ask("source",{path:path})
        } else if(key==="folder")market.enqueue({op:"set",key:key,value:value})
        else if(key==="steam")market.ask("steam",{path:value})
        else describe({link:value})
    }
    function describe(params) {
        request=params
        market.ask("describe",params)
    }
    function resetBrowse(favorites=false,filter="",label="") {
        market.term=""
        market.availability="all"
        market.sort="default"
        browse(favorites,filter,label)
    }
    function step(map,current,delta) {
        const keys=Object.keys(map)
        return keys[(Math.max(keys.indexOf(current),0)+(delta || 1)+keys.length)%keys.length]
    }
    function moveOrigin(delta) {
        const i=draftOrder.indexOf(movingOrigin), next=i+delta
        if(i<0 || next<0 || next>=draftOrder.length-(preferLibrary?1:0))return
        const updated=draftOrder.slice()
        updated.splice(next,0,updated.splice(i,1)[0])
        draftOrder=updated
        restoreKey("rank:"+movingOrigin)
    }
    function endOrder(save) {
        const id=movingOrigin
        movingOrigin=""
        if(save && draftOrder.join()!==sortedOrder.join())market.saveOrder("originOrder",draftOrder)
        restoreKey("rank:"+id)
    }
    function browse(favorites,filter="",label="") {
        market.channel=filter
        market.channelLabel=label
        if(mode!=="store")to("store")
        index=0
        market.selectedId=""
        market.offset=0
        market.favorites=favorites
        market.ask("catalog")
    }
    function move(delta) {
        const next=index+delta
        if(next<0 && !market.offset || market.offset*24+next>=market.count)return
        if(next<0 || next>=market.products.length){
            lastPage=next<0
            market.selectedId=""
            market.ask("catalog",{page:market.offset+(next<0?-1:1)})
        } else {
            index=next
            market.selectedId=product?.uid || ""
        }
    }
    function play() {
        const item=readyEntry
        const browser=host.browser
        if(!item || !browser || browser.busy){market.error="missing";return}
        market.selectedId=product.uid
        market.close()
        browser.playFromStore(item)
    }
    function navigate(button) {
        if(entry){entry.navigate(button);return}
        if(picker){picker.navigate(button);return}
        if(mode==="product"){productView?.navigate(button);return}
        if(!busy && mode==="store" && (searching ? results.item?.handle(button) : store.headerInput(button)))return
        if(managing && transfers?.headerInput(button))return
        if(button===1){back();return}
        if(busy)return
        if(button===5 && market.playing){market.close();host.resume();return}
        if(managing){transfers?.navigate(button);return}
        if(mode!=="store"){detail.navigate(button);return}
        if(button===9 || button===10){store.go(button===9?1:3);return}
        if(button===4 || button===101)open("downloads")
        else if(button===6)open("options")
        else if(button===3)edit("search")
        else if(button===2 && product) {
            market.selectedId=product.uid
            market.ask("wish",{id:product.uid,name:product.name,steam:product.steamId})
        } else if(button===13 || button===14)move(button===13?-1:1)
        else if(button===0 || button===12) {
            if(!product) {
                if(market.filtered)resetBrowse()
                else open("sources")
            } else if(button===0)open("product")
            else open("origins")
        }
    }
    function configure(key,delta) {
        const prefs=market.prefs
        if(key==="folder"){choosePath(key);return}
        if(key==="scheduled"){market.enqueue({op:"set",key:key,value:!prefs.scheduled});return}
        if(key==="start" || key==="end"){
            const step=(delta || 1)*15
            let val=(prefs[key]+step+1440)%1440
            if(val===prefs[key==="start"?"end":"start"])val=(val+step+1440)%1440
            market.enqueue({op:"set",key:key,value:val})
            return
        }
        const list=key==="parallel"?[1,2,3,4]:key==="split"?[1,2,4,6,8,12,16]:prefs.limits
        let val=key==="during"?!prefs.during:list[(list.indexOf(prefs[key])+(delta || 1)+list.length)%list.length]
        market.enqueue({op:"set",key:key,value:val})
    }
    function choose(key,delta) {
        if(busy)return
        market.error=""
        if(key==="back")back()
        else if(key==="downloads" && mode==="linked")to("downloads")
        else if(key==="play")play()
        else if(movingOrigin)endOrder(true)
        else if(key==="preferLibrary")market.saveOrder(key,!preferLibrary)
        else if(key.startsWith("rank:")){
            draftOrder=sortedOrder.slice()
            movingOrigin=key.slice(5)
        }
        else if(key==="availability")availability=step(availabilityNames,availability,delta)
        else if(key==="orderBy")sorting=step(sortNames,sorting,delta)
        else if(key==="channel")channel=step(channels,channel,delta)
        else if(key==="wishOnly")wishlist=!wishlist
        else if(key==="applyFilters"){
            market.availability=availability
            market.sort=sorting
            browse(wishlist,channel,channel?channels[channel]:"")
        }
        else if(key==="explore" || key==="resetFilters")resetBrowse()
        else if(key==="jobInfoCheck")open("jobInfo")
        else if(key==="all" || key==="wishlist")resetBrowse(key==="wishlist")
        else if(key==="art")art.fetch("manual",product.steamId,SettingsPreferences.accessibility.gamingGallery)
        else if(key.startsWith("store:") || key==="sourceGames"){
            const bySource=key==="sourceGames"
            if(bySource && !source?.enabled)return
            resetBrowse(false,bySource?source.id:key.slice(6),bySource?source.title:key.slice(6))
        }
        else if(key==="refresh")market.ask("refresh")
        else if(key==="sourceUrl")edit("source")
        else if(key==="sourceFile")choosePath("source")
        else if(key==="steamFile")choosePath("steam")
        else if(key==="clearSteam")market.ask("forgetSteam")
        else if(key.startsWith("source:")){selectedSource=key.slice(7);open("manage")}
        else if(key==="toggle")market.ask("toggle",{id:selectedSource})
        else if(key==="update")market.ask("source",{id:selectedSource})
        else if(key==="delete")market.ask("remove",{id:selectedSource})
        else if(key==="confirmSource")market.ask("source",{path:path,revision:preview.revision})
        else if(key.startsWith("origin:")) {
            const origin=product.origins[Number(key.slice(7))]
            if(origin.kind==="store") {
                clientLabel=origin.label
                market.ask("client",{id:origin.id})
            } else describe({offer:origin.id})
        } else if(key==="handoff")market.beginStore(client)
        else if(key==="link")edit("link")
        else if(key==="torrent")choosePath(key)
        else if(key==="confirmDownload")market.enqueue(Object.assign({op:"add",signature:review.signature,peers:!!review.peer},request))
        else if(key.startsWith("job:")){selectedJob=key.slice(4);open("job")}
        else if(key==="pauseAll" || key==="resumeAll")market.enqueue({op:key})
        else if(["pause","resume","cancel","first","forget"].includes(key)) {
            market.enqueue({op:key,id:selectedJob})
            if(key==="forget" || key==="cancel")to("downloads")
        } else if(key==="files")market.ask("files",{id:selectedJob})
        else if(key.startsWith("file:")){file=files[Number(key.slice(5))];open("add")}
        else if(key==="extract" || key==="install")market.ask(key==="extract"?"extract":"link",{id:selectedJob,file:file.id})
        else if(["folder","during","gameRate","rate","parallel","split","scheduled","start","end"].includes(key))configure(key,delta)
        else if(key==="history" || key==="downloads" || key==="sources" || key==="accounts" || key==="preferences"){
            if(stack.some(entry=>entry.page===key))to(key)
            else open(key)
        }
        else open(key)
    }
    function selectProduct() {
        const previous=market.products.findIndex(item=>item.uid===market.selectedId)
        index=lastPage?Math.max(0,market.products.length-1):Math.max(0,previous)
        market.selectedId=product?.uid || ""
        lastPage=false
    }
    Component.onCompleted:{selectProduct();Qt.callLater(restore)}
    Connections {
        target:flow.market
        function onResult(op,data) {
            if(data.products)flow.selectProduct()
            if(data.preview){flow.preview=data.preview;flow.open("preview")}
            else if(data.review){flow.review=data.review;flow.open("review")}
            else if(data.client){flow.client=data.client;flow.open("client")}
            else if(op==="source" && flow.mode==="preview"){
                flow.path=""
                flow.to(flow.market.section==="store"?"store":"sources")
            } else if(op==="remove")flow.to("sources")
            else if(op==="queued") {
                flow.selectedJob=data.added
                flow.queuedId=data.added
                flow.request=null
                if(flow.market.section==="store")flow.stack=[{page:"store",index:0}]
                else flow.stack=[]
                flow.jump("downloads")
            } else if(data.files) {
                flow.files=data.files
                if(op==="extract")flow.to("files")
                else flow.open("files")
            } else if(op==="link")flow.open("linked")
        }
    }
    readonly property string logoKey:product?.listed && !product?.logo && market.discover &&
        SettingsPreferences.accessibility.gamingLogo && !market.playing && visible &&
        ((mode==="store" && !searching) || mode==="product") ? product.steamId : ""
    readonly property string titleLogo:product?.logo || market.logos[logoKey] || ""
    onLogoKeyChanged:logoDelay.restart()
    Timer {
        id:logoDelay
        interval:240
        running:true
        onTriggered:{
            const key=flow.logoKey
            if(key && !flow.market.logos[key])
                titles.execute("title",{action:"logo",id:key})
        }
    }
    GameMedia {
        id:titles
        onResult:(context,request,data)=>{
            if(!data.logo)return
            const cache=Object.assign({},flow.market.logos)
            if(Object.keys(cache).length>=96)delete cache[Object.keys(cache)[0]]
            cache[request.id]=data.logo
            flow.market.logos=cache
        }
    }
    GameMedia {
        id:art
        selection:flow.product
        automatic:SettingsPreferences.accessibility.gamingOnline && !flow.searching && flow.mode==="store" && !flow.market.playing
        available:flow.visible && !flow.market.busy
        onResult:(context,request,data)=>{
            if(!flow.market.busy)flow.market.ask("catalog")
        }
        onFailure:context=>{if(context!=="automatic")flow.market.error="network"}
    }
    GameShopHero {
        id:store
        anchors.fill:parent
        flow:flow
        visible:flow.mode==="store" && !flow.searching
        enabled:visible && !flow.editing && !flow.choosing
    }
    Loader {
        id:results
        anchors.fill:parent
        active:flow.searching
        visible:flow.mode==="store"
        enabled:visible && !flow.typing
        focus:enabled
        sourceComponent:GameSearchResults {flow:flow}
    }
    Loader {
        id:manager
        anchors.fill:parent
        active:flow.managing
        focus:active
        enabled:!flow.editing && !flow.choosing
        sourceComponent:GameDownloads {flow:flow}
    }
    Loader {
        id:productLoader
        anchors.fill:parent
        active:flow.mode==="product"
        focus:active
        sourceComponent:GameProduct {flow:flow}
    }
    GameShopPages {
        id:detail
        anchors.fill:parent
        flow:flow
        visible:flow.mode!=="store" && flow.mode!=="product" && !flow.managing
        enabled:!flow.editing && !flow.choosing
        onChoose:(key,delta)=>flow.choose(key,delta)
        onDismissed:flow.back()
        onShortcutPressed:flow.choose(flow.mode==="filters"?"resetFilters":flow.mode==="origins"?"sources":flow.mode==="downloads"?"preferences":"downloads",0)
        onSecondaryPressed:if(flow.mode==="filters")flow.choose("applyFilters",0)
        onMore:if(flow.mode==="downloads")flow.open("preferences")
    }
    Loader {
        id:entryLoader
        anchors.fill:parent
        active:!!flow.editing;focus:active
        sourceComponent:GameTextEntry {
            title:I18n.tr(flow.editing==="search"?"Search games":flow.editing==="source"?"Source URL":"Download link")
            context:I18n.tr(flow.editing==="search"?"Store":"Downloads")
            acceptLabel:I18n.tr(flow.editing==="search"?"Search":"Review")
            fieldIcon:flow.editing==="search"?"search":"download"
            scene:GameImages.landscape(flow.illustration(flow.product) || flow.host.browser?.release)
            relatedTitle:I18n.tr(relatedGames.length?"In your library":"No games found")
            readonly property string needle:value.toLowerCase()
            relatedGames:{
                const matches=[]
                if(preview)for(const g of flow.library) {
                    if(!g.media && !g.hidden && (!needle || g.name.toLowerCase().includes(needle)))matches.push(g)
                    if(matches.length===3)break
                }
                return matches
            }
            showGames:flow.editing==="search" && flow.library.length>0
            placeholder:flow.editing==="search"?"":flow.editing==="source"?"https://…/games.json":"https://…  ·  magnet:?…"
            initial:flow.editing==="search"?flow.market.term:""
            lowercase:flow.editing!=="search"
            limit:flow.editing==="search"?120:4096
            allowEmpty:flow.editing==="search"
            onAccepted:value=>flow.input(flow.editing,value)
            onCanceled:flow.back()
        }
    }
    Loader {
        id:pickerLoader
        anchors.fill:parent
        active:!!flow.choosing;focus:active
        sourceComponent:Rectangle {
            color:"#f009101d"
            readonly property alias typing:tree.typing
            function navigate(b){tree.navigate(b)}
            ControllerFilePicker {
                id:tree
                anchors.fill:parent
                consoleMode:true
                kind:flow.choosing==="folder"?"folder":"file"
                title:I18n.tr(kind==="folder"?"Choose folder":"Choose file")
                filters:kind==="folder"?["*"]:flow.choosing==="torrent"?["*.torrent","*.metalink","*.meta4"]:["*.json"]
                onAccepted:path=>flow.input(flow.choosing,path)
                onCanceled:flow.back()
            }
        }
    }
}
