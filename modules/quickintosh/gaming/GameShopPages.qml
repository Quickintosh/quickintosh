pragma ComponentBehavior: Bound
import QtQuick
import qs.services

GameSheet {
    id:page
    required property var flow
    readonly property var market:flow.market
    readonly property var prefsStore:market.prefs
    readonly property var game:flow.product
    readonly property string mode:flow.mode
    readonly property var job:flow.job
    readonly property var review:flow.review
    readonly property var source:flow.source
    readonly property var preview:flow.preview
    readonly property var featured:mode==="downloads" || mode==="history" ? market.jobs.find(j=>"job:"+j.id===selected?.id) :
        ["job","files","add","linked","cancelJob","forgetJob","jobInfo"].includes(mode)?job:null
    readonly property var visualGame:{
        if(featured)return flow.illustration(featured)
        if(mode==="priority" || mode==="review" && !flow.request?.offer)return null
        if(mode==="preview")return flow.artForSource(preview)[0] || null
        return game || flow.host.entry || market.host.browser?.game || null
    }
    function rate(value) {return value?String(value)+" MiB/s":I18n.tr("Unlimited")}
    function bytes(value){return market.format(value)}
    function stepper(id,label,value) {return {id:id,label:I18n.tr(label),stepper:true,value:String(value)}}
    function row(id,label,icon="",detail="") {return {id:id,label:I18n.tr(label),icon:icon,detail:detail}}
    function confirm(key,label,first=false) {
        const go=row(key,label,"check")
        const no=row("back","Cancel","back")
        return first?[go,no]:[no,go]
    }
    function status(item,withPhase=true) {
        if(item.error)return market.reason(item.error)
        if(item.stage==="waiting" && market.restricted)return I18n.tr("Scheduled for %1").arg(market.timeOfDay(prefsStore.start))
        if(item.stage==="waiting" && market.playing && !prefsStore.during)return I18n.tr("Resumes after the game")
        return [withPhase?market.phase(item.stage):"",item.total && item.stage!=="complete"?bytes(item.done)+" / "+bytes(item.total):item.done?bytes(item.done):"",
            item.speed>0?bytes(item.speed)+"/s":""].filter(Boolean).join("   ·   ")
    }
    full:true
    cinematic:true
    breadcrumb:mode==="priority" && market.section==="priority"?I18n.tr("Settings"):["job","jobInfo","forgetJob","queueOptions","newDownload","cancelJob","add","files","linked"].includes(mode)?I18n.tr("Downloads"):I18n.tr("Store")
    readonly property bool choosingOrigin:mode==="origins"
    readonly property bool showingTitle:choosingOrigin || mode==="review" && !!flow.request?.offer
    statusText:transferPage || showingTitle?"":"QuickGaming"
    listHeading:choosingOrigin?I18n.tr(game?.origins.length?"Where to download":"Game options"):""
    rowHeight:choosingOrigin?77:64
    readonly property bool jobDecision:mode==="cancelJob" || mode==="forgetJob"
    readonly property bool transferPage:mode==="job" || jobDecision
    readonly property string activePhase:mode==="job" ? job?.stage || "":""
    readonly property string jobProtocol:job?.kind==="torrent"?"BitTorrent":job?.kind==="magnet"?"Magnet":job?.kind==="metalink"?"Metalink":job?.kind?.toUpperCase() || ""
    readonly property string checkLabel:job?.checksum?"SHA-256":["magnet","torrent"].includes(job?.kind)?"BitTorrent":I18n.tr("Not provided")
    onActivePhaseChanged:if(activePhase)index=0
    panelContent:transferPage?jobPanel:null
    Component {id:jobPanel;GameTransferDetail {page:page}}
    columnFraction:choosingOrigin?.362:transferPage?.419:.465
    sceneMass:transferPage || showingTitle?1:.9
    artworkHeight:transferPage?.175:.195
    artworkTop:transferPage?.254:.227
    alignPanelTop:transferPage || choosingOrigin
    listTop:.208
    visualTitle:transferPage?job?.name || title:title
    preferLogo:(transferPage || showingTitle) && !!visualGame?.logo
    retainRow:mode==="priority"
    reorderMode:!!flow.movingOrigin
    onMoveSelection:delta=>flow.moveOrigin(delta)
    accept:reorderMode?I18n.tr("Apply"):mode==="priority" && selected?.id?.startsWith("rank:")?I18n.tr("Move"):jobDecision?I18n.tr("Select"):transferPage && selected?selected.label:""
    customNavigation:code=>{
        if(!transferPage || busy || rows.length<2 || (code!==13 && code!==14))return false
        if(index<2)index=code===13?0:1
        return true
    }
    busy:flow.busy
    heading:mode==="downloads" ? (market.speed?bytes(market.speed)+"/s    ·    ":"") + bytes(prefsStore.free)+" "+I18n.tr("free") :
        ["job","preferences","add","files","linked"].includes(mode)?I18n.tr("Downloads"):I18n.tr("Store")
    symbol:mode==="priority"?"list":mode==="filters"?"sliders":["sources","manage","preview"].includes(mode)?"document":mode==="preferences"?"settings":mode==="accounts"?"game":"cloud"
    landscape:GameImages.landscape(visualGame,!transferPage && !showingTitle && mode!=="filters" && mode!=="preview") || GameImages.libraryScene
    artwork:mode!=="preview" && !simple && prefs.gamingLogo ? visualGame?.logo || visualGame?.capsule || "":""
    secondaryShortcut:mode==="filters"?I18n.tr("Apply filters"):""
    shortcut:mode==="filters"?I18n.tr("Reset filters"):mode==="downloads"?I18n.tr("Download settings"):choosingOrigin?I18n.tr("Manage sources"):mode==="options"?I18n.tr("Downloads"):""
    title:{
        if(mode==="filters")return I18n.tr("Filter games")
        if(mode==="priority")return I18n.tr("Origin order")
        if(mode==="jobInfo")return I18n.tr("Transfer details")
        if(mode==="forgetJob")return I18n.tr("Remove from history?")
        if(mode==="job")return job?.name || I18n.tr("Downloads")
        if(mode==="origins")return game?.name || ""
        if(mode==="manage")return source?.title || I18n.tr("Download sources")
        if(mode==="preview")return preview?.title || ""
        if(mode==="review")return review?.name || ""
        if(mode==="client")return flow.clientLabel
        if(mode==="add")return I18n.tr(flow.file?.kind==="archive"?"Extract files":"Add to library")
        return I18n.tr(({queueOptions:"Queue options",newDownload:"New download",history:"Download history",schedule:"Schedule downloads",disk:"Storage",options:"Store options",accounts:"Store libraries",sources:"Download sources",remove:"Remove source?",
            forgetSteam:"Remove the imported list?",downloads:"Downloads",cancelJob:"Cancel download?",preferences:"Download settings",
            files:"Game files",linked:"Added to library"})[mode] || "Store")
    }
    description:{
        if(market.error)return market.reason(market.error)
        if(busy)return I18n.tr("Loading…")
        if(choosingOrigin) {
            const note=market.playing && game?.origins.some(o=>o.kind==="store")?
                I18n.tr("Finish the game before opening a store client. Other downloads can continue."):
                I18n.tr(game?.origins.length?"Choose where to get this game.":"Add a trusted catalogue using an HTTPS link or a JSON file.")
            return [[game?.studio,game?.installed?I18n.tr("Installed locally"):""].filter(Boolean).join("    ·    "),note].filter(Boolean).join("\n")
        }
        if(mode==="options" || mode==="filters")return flow.filterTitle || I18n.tr("Available in your imported libraries and enabled sources.")
        if(mode==="priority")return reorderMode?I18n.tr("Move up or down and confirm. Back cancels the move."):
            I18n.tr(flow.preferLibrary?"Games in your accounts appear before download sources.":"Choose the order of available origins. You pick where to download each game.")
        if(mode==="sources")return I18n.tr("Add a trusted catalogue using an HTTPS link or a JSON file.")
        if(mode==="manage")return [source?.domain,source?.count===1?I18n.tr("1 game"):source?.count+" "+I18n.tr("games")].join("   ·   ")
        if(mode==="preview")return [preview?.domain,preview?.count===1?I18n.tr("1 game"):preview?.count+" "+I18n.tr("games")].join("   ·   ")
        if(mode==="accounts")return I18n.tr("Use local Heroic libraries or import your Steam game list.")
        if(mode==="client" && flow.client.startsWith("public:") && !game?.freeSteam)return I18n.tr("Open Steam to check the price or install this game.")
        if(mode==="client")return I18n.tr("QuickGaming will close and the store will take over installation.")
        if(mode==="review")return [review?.domain || review?.source,review?.protocol.toUpperCase(),review?.digest?"SHA-256":"",
            review?.peer?I18n.tr("BitTorrent shares your IP address and pieces of the file with peers."):
                !review?.digest?I18n.tr("No checksum provided. Use only trusted sources."):""].filter(Boolean).join("   ·   ")
        if(mode==="downloads")return featured?status(featured):market.jobs.length?I18n.tr("Select a download to manage it.") : I18n.tr("Your download queue is empty.")
        if(mode==="preferences")return [I18n.tr("Changes apply to new and active downloads. The folder only affects new files."),
                                         bytes(prefsStore.free)+" "+I18n.tr("free")].join(" ")
        if(mode==="jobInfo")return job?.folder || ""
        if(mode==="job" || jobDecision)return job?[job.source,job.total ? bytes(job.total):""].filter(Boolean).join("    ·    "):""
        if(mode==="files")return I18n.tr(flow.files.length?"Select an archive or a game executable.":"No supported game files found.")
        if(mode==="add")return [flow.file?.name,I18n.tr("Nothing runs until you launch the game.")].join("   ·   ")
        if(mode==="linked")return I18n.tr("You can change the runtime and launch options in your library.")
        return I18n.tr("Downloaded files stay on disk.")
    }
    beforeList:mode==="preview"?previewPanel:null
    Component {id:previewPanel; GameSourcePreview {page:page}}
    rows:{
        if(mode==="filters"){
            const filters=[stepper("availability","Availability",flow.availabilityNames[flow.availability])]
            if(Object.keys(flow.channels).length>1)filters.push(stepper("channel","Origin",flow.channels[flow.channel] || flow.channels[""]))
            return filters.concat([{id:"wishOnly",label:I18n.tr("Wishlist"),icon:"heart",toggle:flow.wishlist},
                stepper("orderBy","Sort",flow.sortNames[flow.sorting]),row("applyFilters","Apply filters","check-circle")])
        }
        if(mode==="priority"){
            return [{id:"preferLibrary",label:I18n.tr("Prefer my libraries"),icon:"book",toggle:flow.preferLibrary}].concat(
                flow.order.map((key,i)=>({id:"rank:"+key,label:flow.orderNames[key],icon:"move",value:String(i+1),terminal:true,
                    disabled:key==="sources" && flow.preferLibrary})))
        }
        if(mode==="options") {
            const options=[row("filters","Filters","sliders"),row("downloads","Downloads","cloud"),row("sources","Download sources","document"),row("accounts","Store libraries","users"),
                row("wishlist","Wishlist","check-circle"),row("all","All games","grid"),row("refresh","Refresh","clock")]
            if(game)options.unshift(row("origins","Game options","game",game.name),row("product","Game details","info"))
            return options
        }
        if(mode==="origins") {
            const options=(game?.origins || []).map((o,i)=>({id:"origin:"+i,label:o.label,icon:o.kind==="store"?"book":o.kind==="magnet"?"users":"download",
                detail:o.kind==="store"?I18n.tr(o.provider==="public"?(game?.freeSteam?"Free to play":"Purchase options"):o.provider==="steam"?"Imported library":"Local Heroic library"):[o.domain,o.kind==="magnet"?"Magnet":"HTTPS",o.verified?"SHA-256":""].filter(Boolean).join("   ·   "),
                value:o.size || "",
                disabled:o.kind==="store" && market.playing}))
            if(flow.readyEntry)options.unshift(row("play","Play game","play"))
            if(game?.steamId)options.push(row("art","Download artwork","image"))
            if(!game?.origins.length)options.push(row("sources","Download sources","plus"))
            else if(prefsStore.folder)options.push({id:"disk",label:I18n.tr("Storage"),icon:"drive",value:bytes(prefsStore.free)+" "+I18n.tr("free")})
            return options
        }
        if(mode==="sources")return market.sources.map(o=>({id:"source:"+o.id,label:o.title,icon:o.remote?"globe":"document",detail:o.remote?"HTTPS":I18n.tr("On this device"),source:o,
            value:o.enabled?o.count+" "+I18n.tr("games"):I18n.tr("Off")})).concat([row("sourceUrl","Add source","plus","HTTPS"),row("sourceFile","Choose file","document","JSON")])
        if(mode==="preview")return confirm("confirmSource","Add source",true)
        if(mode==="manage")return [{id:"toggle",label:I18n.tr("Show in store"),icon:"eye",toggle:!!source?.enabled},
            ...(source?.enabled?[row("sourceGames","Browse","grid")]:[]),
            row("update","Refresh","refresh-cw"),row("remove","Remove source","trash")]
        if(mode==="remove")return confirm("delete","Remove source")
        if(mode==="accounts") {
            const list=Object.keys(market.accounts).map(name=>({id:"store:"+name,label:name,icon:"grid",
                detail:market.accounts[name]+" "+I18n.tr("games"),value:I18n.tr("Browse")}))
            list.push(row("steamFile","Import Steam library","document","GetOwnedGames · JSON"),
                row("priority","Origin order","list"),row("refresh","Refresh","clock"))
            if(market.accounts.Steam)list.push(row("forgetSteam","Remove Steam list","minus"))
            return list
        }
        if(mode==="forgetSteam")return confirm("clearSteam","Remove Steam list")
        if(mode==="client")return confirm("handoff","Open store")
        if(mode==="review")return [row("confirmDownload",review?.peer?"Allow and download":"Download","cloud"),
            row("preferences","Download settings","settings",prefsStore.folder),row("back","Cancel","back")]
        if(mode==="downloads" || mode==="history") {
            const jobs=mode==="history"?market.finished:market.jobs
            const list=jobs.map(item=>{
                const picture=flow.illustration(item)
                return {id:"job:"+item.id,job:item,game:picture,label:item.name,detail:status(item),
                    progress:item.total && item.stage!=="complete"?item.done/item.total:undefined,
                    value:item.total && item.stage!=="complete"?Math.floor(100*item.done/item.total)+"%":""}
            })
            if(!list.length && mode==="downloads" && !market.playing)return [row("explore","Explore store","plus")]
            return list.concat(mode==="history"?[]:[row("newDownload","New download","plus"),row("queueOptions","Queue options","more-horizontal")])
        }
        if(mode==="queueOptions"){
            const list=[row("newDownload","New download","plus")]
            if(market.working.length)list.push(row("pauseAll","Pause all","clock"))
            if(market.jobs.some(j=>j.stage==="paused" || j.stage==="interrupted"))list.push(row("resumeAll","Resume all","play"))
            return list.concat([row("history","Download history","clock"),row("sources","Download sources","grid"),row("schedule","Schedule downloads","clock"),row("preferences","Download settings","settings")])
        }
        if(mode==="newDownload")return [row("link","Add link","plus","HTTPS · HTTP · Magnet"),
            row("torrent","Choose file","document","BitTorrent · Metalink"),row("folder","Download folder","folder",prefsStore.folder)]
        if(mode==="disk")return [row("folder","Download folder","folder",prefsStore.folder),row("history","Download history","clock")]
        if(mode==="schedule")return [{id:"scheduled",label:I18n.tr("Use a daily schedule"),toggle:!!prefsStore.scheduled},
            stepper("start","Start time",market.timeOfDay(prefsStore.start || 0)),
            stepper("end","End time",market.timeOfDay(prefsStore.end || 0))]
        if(mode==="preferences")return [row("folder","Download folder","drive",prefsStore.folder),
            {id:"during",label:I18n.tr("Download while playing"),toggle:!!prefsStore.during},
            stepper("gameRate","In-game speed",rate(prefsStore.gameRate)),stepper("rate","Speed limit",rate(prefsStore.rate)),
            stepper("parallel","Simultaneous downloads",prefsStore.parallel),stepper("split","Connections per download",prefsStore.split),
            row("schedule","Schedule downloads","clock")]
        if(mode==="job") {
            if(!job || job.stage==="stopping")return [row("back","Back","back")]
            const list=[]
            const inactive=["complete","canceled"].includes(job.stage)
            if(job.stage==="complete")list.push(row("files","Game files","folder"))
            else if(["active","waiting"].includes(job.stage))list.push(row("pause","Pause","pause"))
            else list.push(row("resume",job.stage==="failed"?"Retry":"Resume download","play"))
            list.push(inactive?row("forgetJob","Remove from history"):row("cancelJob","Cancel"))
            if(["waiting","paused","interrupted"].includes(job.stage) && market.pending[0]?.id!==job.id)
                list.push(row("first","Move to front","grid"))
            list.push({id:"jobInfo",label:I18n.tr("Download folder"),icon:"folder",value:job.folder?.split("/").slice(-2,-1).join("") || jobProtocol})
            if(list.length===3 && !["paused","interrupted","failed"].includes(job.stage))
                list.push({id:"jobInfoCheck",label:I18n.tr("Verification"),icon:"shield",value:checkLabel})
            list.push(row("preferences","Download settings","settings"))
            if(!inactive && ["paused","interrupted","failed"].includes(job.stage) && list.length<5)
                list.push(row("forgetJob","Remove from history","trash"))
            return list
        }
        if(jobDecision) {
            const keep=row("back",mode==="cancelJob"?"Keep in queue":"Keep")
            if(!job || mode==="cancelJob" && ["complete","canceled"].includes(job.stage))return [keep]
            return [keep,{id:mode==="cancelJob"?"cancel":"forget",label:I18n.tr(mode==="cancelJob"?"Cancel download":"Remove from history"),destructive:true}]
        }
        if(mode==="jobInfo"){
            const info=(id,label,icon,value)=>({id:id,label:I18n.tr(label),icon:icon,value:value,terminal:true,disabled:true})
            const list=[]
            if(job){
                if(job.filename)list.push(info("name","File name","file",job.filename))
                list.push(info("protocol","Protocol","globe",jobProtocol))
                list.push(info("check","Verification","shield",checkLabel))
                if(job.total)list.push(info("size","Download size","drive",bytes(job.total)))
            }
            return list.concat([row("back","Back","back")])
        }
        if(mode==="files")return flow.files.length?flow.files.map((item,i)=>({id:"file:"+i,label:item.name,icon:item.kind==="archive"?"document":"game",
            detail:item.kind==="archive"?I18n.tr("Extract files"):item.kind==="wine"?"Wine":"Linux",value:bytes(item.bytes)})):[row("back","Back","back")]
        if(mode==="add")return flow.file?.kind==="archive"?confirm("extract","Extract files"):confirm("install","Add to library")
        if(mode==="linked")return [row("downloads","Downloads","cloud")]
        return []
    }
}
