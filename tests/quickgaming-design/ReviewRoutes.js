.import "SessionFlow.js" as Flow
.import "CaptureFlow.js" as Capture
.import "SystemPages.js" as Settings
.import "ControllerMaps.js" as Maps
.import "PadGeometry.js" as Geometry
.import "PadPages.js" as Pads
.import "CompanionPages.js" as Extra
.import "LibraryData.js" as Library
.import "GameOptions.js" as Options

// Review only. Every route is local to the preview. No account, process,
// operating-system action, audio stream or file is opened by this layer.
const strip=["quickHome","sessionMenu","achieve","capture","","friends","inbox","player","inGameDownloads","","mix","quickSettings","power"]
const transfers=["downloads","sources","storeAccount","storage","network"]
const dialogLinks={
    welcomeLibrary:["refresh","accountLogin"],noFavorites:["library"],noResults:["searchGames","library"],
    storeOffline:["library","shop"],noArt:["detail","artPicker"],missingGame:["pickFile","library"],
    hideGame:["gameMenu","hidden"],removeGame:["gameMenu","library"],refresh:["library"],refreshed:["importReview","library"],
    mergeGames:["library","editions"],libraryError:["library","report"],externalOptions:["gameOptions","returnDesktop"],
    resetOptions:["gameOptions","gameOptions"],optionsDirty:["library","gameOptions"],protonInstalling:["downloads","cancelDownload"],
    protonReady:["compatibility","gameOptions"],protonFailed:["protonDownload","protonVersions"],
    runnerUnavailable:["protonVersions","protonDownload"],verifyFiles:["downloads","gameFiles"],
    uninstallGame:["gameFiles","externalOptions"],installReview:["transferFiles","sourceInstall"],
    confirmPower:["power","locked"],quickStop:["inGame","closedGames"],returnDesktop:["inGame","leaveGaming"],
    gameBlocked:["inGame","padRouting"],deleteCapture:["captureGallery","captureGallery"],
    storeInstall:["owned","externalOptions"],sourceWarning:["queuedGame","source"],peerWarning:["queuedGame","torrentInfo"],
    cancelDownload:["downloads","queueEmpty"],friendInvite:["friendVerify","addFriend"],block:["friendCard","blockedContacts"],
    offline:["wifi","messages"],friendsEmpty:["addFriend","shareProfile"],shareProfile:["inviteOptions","revokeInvite"],
    profileRemove:["profileEdit","selectProfile"],pending:["social","friends"],sendInvite:["inviteSent","friends"]
}
const defaults={addToPlaylist:2,downloadOrder:1,layoutMenu:1,switchProfile:1,record:1,playlist:2,player:2,song:2,
    padOrder:1,padDriver:1,musicHistory:4,musicShelf:1,center:1,mix:2}
const grids={padModels:4,focusTest:4,profileAvatars:4,profileArt:3}
const rails=["controllers","padOrder","padDriver","padColor","radial","profileAvatars","profileArt","selectProfile",
    "captureGallery","artGallery","artPicker","clips","padModels","focusTest","anotherGame"]
const menus={
    quickSettings:["brightness","pads","mix","quickWifi","quickBluetooth","performance","quiet","settings"],
    pads:["switchProfile","padVibration","padOrder","pairPad"],mix:["systemAudio","systemAudio","player","voiceSettings","switchAudio","customEq","microphone"],
    power:["quickHome","returnDesktop","locked","suspendGames","confirmPower"],
    performance:["performanceMode","metrics","gamescope","services"],gameWindows:["inGame","windowRules"],
    gameSwitch:["inGame","windowRules"],sessions:["inGame","quickHome","library","quickStop"],
    brightness:["color","monitors","resolution","display","color","display"],
    customStrip:["achieve","capture","friends","inbox","player","inGameDownloads","mix","quickSettings"],
    layoutMenu:["achieve","capture","friends","inbox","player","inGameDownloads","mix","quickSettings"],
    quickBluetooth:["bluetooth","padDetail","btDevice","btPair","pairPad"],quickWifi:["wifi","wifiDetails","wifiJoining","wifiPassword","wifiName"],
    switchProfile:["padProfiles","padProfile","padProfile","oneHand","padCreate"],
    switchAudio:["systemAudio","systemAudio","systemAudio","bluetooth","customEq"],inbox:["alert","chat","downloadReady","friendInvite","song","quiet"],
    notificationOptions:["quietHours","eventTypes","privacy","eventTypes","eventTypes","eventTypes","eventTypes","events"],
    alert:["awardView","achievementPin","inbox"],achieve:["awardView"],achievementPin:["awards"],
    downloads:["downloadInfo","queuedGame","pausedJob","downloadReady"],downloadOrder:["downloads","downloads","downloads","downloads"],
    queueHistory:["detail","detail","detail"],inGameDownloads:["downloadInfo","queuedGame","pausedJob","downloadReady"],
    storeAccount:["accountLibrary","accountLogin","storeConnect","storeConnect","launchers"],
    sources:["sourceDetails","sourceDetails","sourceAddType"],sourceDetails:["sourcePreview","sources","addSource","pickFile","removeSource"],
    storage:["storageGames","storageGames","pickDirectory"],storageGames:["moveGame","moveGame","moveGame","moveGame"],
    network:["limits","limits","limits","limits","schedule","limits","limits"],
    origin:["storeInstall","sourceWarning","torrentInfo","downloadFolder"],source:["sourceWarning","torrentInfo","downloadFolder"],
    padModels:Object.keys(Maps.devices),controllers:["padDetail","padDetail","padDetail","padDetail"],padOrder:Array(4).fill("padSwap"),
    padDriver:Array(4).fill("padTransfer"),padColor:Array(7).fill("padLight"),
    radial:["replayEnable","capture","player","microphone","friends","downloads","inbox","achieve"],
    focusTest:Array(8).fill("repeatKeys"),profileAvatars:Array(12).fill("profileEdit"),profileArt:Array(9).fill("profileEdit"),
    selectProfile:["quickHome","quickHome","quickHome","newProfile"],profileEdit:["nameEntry","profileAvatars","profileArt","status","privacy","selectProfile","profileRemove"],
    status:Array(4).fill("profileEdit"),privacy:["people","people","people","people","people","people","people","blockedContacts"],
    social:Array(6).fill("chat"),friends:Array(6).fill("chat"),messages:["chat","chat","group","party"],quickReply:["chat","chat","chat","chat"],
    addFriend:["friendInvite","nearby","shareProfile"],nearby:["friendInvite","friendInvite"],requests:["friendCard","friendCard"],
    voice:["microphone","voiceSettings"],group:["partyEdit","chatWrite","partyMembers"],party:["partyEdit","voice","partyInvite"],
    musicShelf:["playlist","playlist","record","artist","musicHistory"],musicHistory:Array(6).fill("song"),
    queue:Array(5).fill("player"),record:Array(7).fill("song"),playlist:Array(6).fill("song"),
    songActions:["queue","queue","addToPlaylist","musicShelf","record","artist","artistRadio","trackSettings"],
    trackSettings:["audioQuality","audioQuality","audioQuality","audioQuality","audioQuality","customEq","sleep","musicSources"],
    musicImports:["pickDirectory","pickFile","mediaSources","musicScanning","musicFolders"],
    musicSources:["musicFolders","systemPlayers","mediaSources","trackArt","trackArt","lyricsSource","audioQuality","clearMusic"],
    addToPlaylist:["playlistName","playlist","playlist","playlist","playlist","playlist"],sleep:Array(6).fill("trackSettings"),
    artPicker:Array(4).fill("artwork"),artGallery:["trailer","imageFull","imageFull","imageFull"],
    captureGallery:Array(4).fill("captureFull"),clips:Array(4).fill("captureFull"),
    importReview:["editTitle","pickDirectory","pickFile","compatibility","artwork","library"],
    pickApp:["importReview","importReview","importReview","importReview","searchGames"],
    pickDirectory:["pickDirectory","pickDirectory","pickDirectory","pickDirectory","importReview"],
    emulator:["method","method","pickFile","pickDirectory","method","launchOptions"],
    filter:["","","","stores","storeFilters","storeFilters","collections"],
    storeFilters:["","","filter","","stores","sort"],stores:["","","","","","sourceAddType"],
    libraryView:["sort","libraryView","","","",""]
}
const direct={
    searchGames:"results",newCollection:"collections",detail:"gameMenu",queueEmpty:"shop",addSource:"sourcePreview",sourcePreview:"sources",
    storeConnect:"accountLibrary",sourceError:"sourceAddType",removeSource:"sources",limits:"network",schedule:"network",moveGame:"storageGames",
    downloadInfo:"pausedJob",pausedJob:"downloadInfo",queuedGame:"downloadManage",failedJob:"queuedGame",downloadReady:"install",verifying:"transferFiles",
    install:"sourceInstall",diskFull:"downloadFolder",saveGame:"restoreSave",backup:"saveVersions",restoreSave:"saveVersions",saveConflict:"saveVersions",
    savesEmpty:"saveSettings",awards:"awardView",awardView:"friendAwards",playtime:"detail",imageFull:"artGallery",trailer:"artGallery",
    trim:"trimReview",shareCapture:"confirmShare",startError:"launchOptions",startDelay:"gameWindows",musicFind:"musicSearch",musicSearch:"song",
    musicOffline:"musicShelf",songMissing:"songVersions",artist:"record",artistRadio:"song",lyrics:"song",lyricSettings:"lyrics",
    musicVideo:"mediaVideo",mediaVideo:"clips",mediaApps:"musicSources",audioOutputs:"systemAudio",sound:"customEq",customEq:"trackSettings",
    chat:"chatWrite",chatWrite:"chat",friendCard:"friendGames",friendGames:"friendAwards",friendAwards:"friendCard",profile:"playtime",
    newProfile:"profileAvatars",trophy:"awardView",message:"chat",installed:"downloadReady",invite:"friendInvite",nowPlaying:"song",quiet:"inGame"
}
const shortcuts={
    quickHome:{menu:"gameMenu",down:"favorites",details:"detail",settings:"settings"},
    library:{menu:"organize",x:"filter",y:"searchGames",details:"detail"},
    shop:{menu:"storeFilters",x:"wishlist",y:"searchGames"},owned:{x:"wishlist",y:"trailer"},unowned:{x:"wishlist",y:"trailer"},
    detail:{x:"favorites",y:"gameOptions",menu:"gameMenu"},gameMenu:{x:"favorites"},
    gameOptions:{y:"optionsDirty"},artPicker:{x:"pickFile",y:"artSearch"},
    filter:{y:"library"},storeFilters:{y:"shop"},collections:{x:"newCollection",y:"newCollection"},
    center:{y:"customStrip"},quickSettings:{y:"customStrip"},customStrip:{x:"layoutMenu"},performance:{y:"metrics"},
    pads:{y:"padDetail"},mix:{x:"systemAudio",y:"customEq"},inGameDownloads:{x:"pausedJob",y:"downloads",menu:"downloadManage"},
    inbox:{y:"quiet",menu:"notificationOptions"},achieve:{x:"achievementPin",y:"awards"},achievementPin:{y:"awards"},
    awards:{x:"awardFilters",y:"friendAwards"},playtime:{y:"privacy"},saveGame:{x:"backup",y:"saveImport",menu:"saveSettings"},
    captureGallery:{x:"trim",y:"shareCapture",menu:"shareOptions"},captureFull:{x:"trim",y:"shareCapture",menu:"shareOptions"},
    clips:{x:"trim",y:"shareCapture",menu:"shareOptions"},trim:{x:"captureFull"},
    downloads:{x:"pausedJob",y:"downloadOrder",menu:"queueHistory",options:"downloadManage"},sources:{x:"sources",y:"sourceAddType"},
    storeAccount:{x:"refresh"},storage:{x:"moveGame",y:"storageGames"},network:{y:"schedule"},downloadInfo:{menu:"downloadManage",y:"network"},
    queuedGame:{menu:"downloadManage",x:"cancelDownload",y:"transferFiles"},downloadReady:{menu:"sourceInstall"},
    origin:{y:"sources"},source:{y:"sources"},controllers:{prev:"padDriver",next:"pairPad",x:"padIdentify",y:"padOrder"},
    settings:{x:"profile",y:"settingsSearch"},display:{y:"safeArea"},padDetail:{x:"padIdentify",y:"padLayouts"},
    padVibration:{x:"rumbleTest"},rumbleTest:{y:"padVibration"},remap:{x:"detectKey",y:"padReset"},
    musicBrowse:{x:"queue",y:"musicFind",menu:"songActions"},musicShelf:{x:"playlistName",y:"musicImports",menu:"mediaSources"},
    musicHistory:{y:"musicFind",menu:"songActions"},record:{x:"queue",y:"musicShelf",menu:"songActions"},
    playlist:{x:"playlistOrder",y:"musicFind",menu:"playlistEdit"},song:{x:"addToPlaylist",y:"customEq",menu:"songActions",down:"queue",up:"lyrics"},
    artist:{menu:"artistRadio",y:"musicFind"},player:{up:"song",x:"queue",y:"musicFind",menu:"songActions"},
    queue:{x:"queueActions",y:"queueActions",menu:"queueActions"},mediaVideo:{x:"mediaApps",y:"musicFind",menu:"musicSources"},
    musicSearch:{x:"queue",y:"musicFind",menu:"songActions"},lyrics:{x:"lyricSettings",y:"lyricsSource"},
    social:{x:"addFriend",y:"requests",menu:"messages"},friends:{x:"addFriend",y:"requests"},friendCard:{x:"chat",y:"friendAwards",menu:"friendManage"},
    profile:{x:"profileEdit",y:"shareProfile"},chat:{x:"quickReply",y:"friendCard",menu:"chatActions"},quickReply:{y:"chatWrite"},
    voice:{x:"microphone",y:"voiceSettings"},messages:{x:"groupName",y:"friends"},group:{x:"groupName",menu:"partyEdit"},party:{menu:"partyEdit"},
    addFriend:{y:"nearby",menu:"shareProfile"},privacy:{menu:"blockedContacts"}
}

function clamp(n,max) {return Math.min(Math.max(0,n),Math.max(0,max-1))}
function nextIndex(p) {return defaults[p]??0}
function navigate(s,destination) {
    if(!destination||destination===s.page)return s
    if(destination==="back"){Flow.back(s);return s}
    if(destination==="capture")return Capture.dispatch(s,"capture",null,s.capture.now)
    if(destination==="replay")return Capture.dispatch(s,"replay",null,s.capture.now)
    if(destination==="quickHome"||destination==="inGame")s.visited=[]
    Flow.go(s,destination,destination!=="quickHome"&&destination!=="inGame")
    s.index=nextIndex(destination)
    if(["replayEnable","replayDuration","replayOff"].includes(destination)) {
        s.capture=Object.assign({},s.capture,{returnTo:"captureOptions",draft:s.capture.seconds})
    }
    return s
}
function fields(p) {
    if(p==="settings")return Settings.categories.map(row=>[row[0],row[1],"",row[2]])
    if(Library.menus[p])return Library.menus[p][1].map(row=>[row[0],row[1],row[2],row[7],row[3],row[4],row[5]])
    return Settings.pages[p]?.[3]||Pads.pages[p]?.[3]||Extra.pages[p]?.[3]||Options.pages[p]?.[2]
}
function dialog(p) {
    const info=Settings.actions[p]||Pads.actions[p]||Extra.actions[p]
    return info?[info[4],info[6]].filter(Boolean):dialogLinks[p]
}
function change(s,name,value) {
    s.preferences=Object.assign({},s.preferences||{})
    s.preferences[name]=value
    return s
}
function turn(list,index,key) {
    return list[(index+list.length+(key==="prev"?-1:1))%list.length]
}
function button(s,options,key,value,horizontal,dir) {
    if(!options.length)return s
    if(horizontal||key==="up"||key==="down")s.button=clamp(s.button+dir,options.length)
    if(key==="ok"||key==="choice")return navigate(s,options[key==="ok"?s.button:value])
    return s
}
function interact(s,key,value) {
    const p=s.page, now=s.capture.now,dir=["left","up","prev"].includes(key)?-1:1
    const horiz=["left","right"].includes(key),vert=["up","down"].includes(key)
    const go=target=>navigate(s,target)
    const enter=key==="ok"||key==="row"
    const pageKey=key==="prev"||key==="next"
    const rowKey=key==="row"?value:s.index
    if(key==="back" && s.focus!=="header") {
        if(p==="locked")return s
        if(p==="inGame")return s
        if(p==="center")return go("inGame")
        if(p==="musicBrowse"&&s.focus==="tools"){s.focus="cards";s.index=0;return s}
        if(p==="sessionMenu"&&!s.visited.length)return go("center")
        if(p==="captureGallery"&&!s.visited.length)return go("capture")
        Flow.back(s)
        return s
    }
    if(key==="settings")return go("settings")
    if(key==="profile")return go("profile")
    if(key==="downloads")return go("downloads")
    if(key==="find")return go(p==="musicBrowse"?"musicFind":"searchGames")
    if(key==="strip"&&strip[value]) {s.index=value;return go(strip[value])}
    if(key==="row"&&p==="sessionMenu"){s.index=value;return Flow.dispatch(s,"ok")}
    if(p==="locked")return s
    if(key==="manage"||key==="home"||key==="guide"||s.focus==="header")return Flow.dispatch(s,key,value)
    if(shortcuts[p]?.[key])return go(shortcuts[p][key])
    if(p==="center") {
        if(horiz||pageKey) {
            let pos=s.index+dir
            if(strip[pos]==="")pos+=dir
            s.index=clamp(pos,strip.length)
        }
        if(enter)return go(strip[rowKey])
        if(key==="up")return go("inGame")
        return s
    }
    if(p==="inGame"||p==="sessionMenu"||p==="opening"||Flow.tabs.includes(p)&&pageKey||
        ["openGames","anotherGame","resumeHome","closedGames","closeFailed","closingGame","closeGame"].includes(p))return Flow.dispatch(s,key,value)
    if(Flow.lists[p]){
        if(key==="x")return change(s,"favorite."+Flow.selectedId(s),!s.preferences?.["favorite."+Flow.selectedId(s)])
        return Flow.dispatch(s,key,value)
    }
    if(p==="owned"||p==="unowned") {
        if(key==="play")return go(p==="owned"?"storeInstall":"source")
        return button(s,p==="owned"?["storeInstall","origin","wishlist"]:["source","wishlist"],key,value,horiz,dir)
    }
    if(p==="detail"||p==="resumeHome") {
        if(key==="play"||key==="ok"&&s.focus!=="tools"&&s.button===0){Flow.launch(s,s.target||"383870",false);return s}
        if(vert)s.focus=dir<0?"cards":"tools"
        if(horiz&&s.focus!=="tools")s.button=dir<0?0:2
        if(horiz&&s.focus==="tools")s.index=clamp(s.index+dir,4)
        if(enter&&s.focus==="tools")return go(["awards","playtime","saveGame","artGallery"][rowKey])
        if(enter)return go("gameMenu")
        return s
    }
    if(pageKey && transfers.includes(p))return go(turn(transfers,transfers.indexOf(p),key))
    const map=Maps.devices[p]
    if(pageKey && (map||Pads.sections.includes(p))) {
        if(map)s.padMap=p
        const next=turn(Pads.sections,map?0:Pads.sections.indexOf(p),key)
        return go(next==="padSense"?s.padMap||next:next)
    }
    if(map) {
        const links=Maps.map(Geometry.points(Maps.layout(map),false),map)
        if(horiz||vert)s.index=Maps.move(links,s.index,key)
        if(key==="x")return go("detectKey")
        if(key==="y")return go("padLive")
        if(enter) {
            const pressed=links[rowKey]
            if(!pressed)return s
            s.index=rowKey
            s.padMap=p
            change(s,"mapping.label",pressed.key[1])
            change(s,"mapping.code",pressed.key[0])
            return go(({"-1":"triggerLeft","-2":"triggerRight",7:"leftAxis",8:"rightAxis"})[pressed.code]||"remap")
        }
        return s
    }
    const step=Pads.setup(p)
    if(step) {
        if(key==="menu"||step===9&&key==="y")return go("padSetupExit")
        if(key==="x"&&step!==6)return go("padSetup1")
        if(horiz||key==="row")s.index=clamp(key==="row"?value:s.index+dir,step===7?3:[2,8].includes(step)?2:1)
        if(key==="ok"||key==="y") {
            change(s,"setup."+step,key==="y"?0:s.index)
            return go(step===9?"controllers":"padSetup"+(step+1))
        }
        return s
    }
    if(p==="padModels"&&pageKey){s.index=(s.index+24+dir*8)%24;return s}
    if(p==="safeArea") {
        if(horiz||vert)return change(s,"safeArea.scale",Math.max(80,Math.min(100,(s.preferences?.["safeArea.scale"]??96)+dir)))
        if(key==="x")return change(s,"safeArea.scale",100)
        return enter?go("display"):s
    }
    if(p==="musicBrowse") {
        if(vert&&s.focus!=="tools"&&dir<0) {s.focus="tools";s.index=0;return s}
        if(s.focus==="tools") {
            if(vert&&s.index===2&&dir>0){s.focus="cards";s.index=0}
            else if(vert)s.index=clamp(s.index+dir,3)
            if(enter)return go(["musicFind","musicShelf","mediaVideo"][rowKey])
        } else {
            if(horiz)s.index=clamp(s.index+dir,6)
            if(enter)return go("record")
        }
        if(key==="now")return go("song")
        if(key==="queue")return go("queue")
        if(key==="lyrics")return go("lyrics")
        return s
    }
    if(p==="song"||p==="player") {
        if(horiz)s.index=clamp(s.index+dir,5)
        if(key==="down")return go("queue")
        if(enter) {
            if(rowKey===2)return change(s,"music.paused",!s.preferences?.["music.paused"])
            if(rowKey===0||rowKey===4)return change(s,"music."+rowKey,!s.preferences?.["music."+rowKey])
            return change(s,"music.track",((s.preferences?.["music.track"]??0)+6+(rowKey===1?-1:1))%6)
        }
        return s
    }
    if(["typeText","typeNumber","typeAccent"].includes(p)&&pageKey)return go(key==="prev"?"typeAccent":"typeNumber")
    const form=Settings.entry[p]||Extra.entry[p]||Pads.entry[p]
    if(form)return enter?go(form[3]):s
    if(Options.edit[p])return enter?go(p==="artSearch"?"artPicker":"gameOptions"):s
    if(Options.pages[p]&&key==="y")return go(p.startsWith("proton")?"downloads":"optionsDirty")
    if(dialog(p))return button(s,dialog(p),key,value,horiz,dir)
    const data=fields(p), list=menus[p], group=Library.groups[p]
    const n=data?.length||list?.length||group?.[1]?.length||0
    if(n) {
        if(horiz&&p==="origin"||horiz&&p==="source")return s
        if(group||rails.includes(p)?horiz||vert||pageKey:vert) {
            const cols=grids[p]||1
            let cursor=clamp(s.index+dir*(vert?cols:1),n)
            while(data?.[cursor]?.[6] && cursor>0 && cursor<n-1)cursor+=dir
            if(!data?.[cursor]?.[6])s.index=cursor
            return s
        }
        if(enter||horiz&&Array.isArray(data?.[rowKey]?.[3])) {
            if(rowKey<0||rowKey>=n||data?.[rowKey]?.[6])return s
            s.index=rowKey
            if(group){s.target=group[1][rowKey];return go(group[0]==="Lista de desejos"?"unowned":"detail")}
            if(p==="controllers")change(s,"controller",rowKey)
            const field=data?.[rowKey]
            const name=p+"."+rowKey
            if(field) {
                const previous=s.preferences?.[name]??field[2]
                if(["+","-"].includes(previous))return change(s,name,previous==="+"?"-":"+")
                if(Array.isArray(field[3])) {
                    const values=field[3]
                    return change(s,name,values[(values.indexOf(previous)+values.length+dir)%values.length])
                }
                if(field[3])return go(field[3])
            }
            if(list?.[rowKey])return go(list[rowKey])
        }
        return s
    }
    if(enter&&direct[p])return go(direct[p])
    return s
}
function dispatch(before,key,value) {
    const s=Object.assign({},before,{request:null,captureRequest:null})
    if(["ended","opened","resumed","closeError","launchError"].includes(key))return Flow.dispatch(s,key,value)
    if(key==="finish")return s
    if(Capture.has(s.page)||["capture","captureDone","replay","tick","switchGame","locked"].includes(key)){
        const prior=Flow.snapshot(s)
        if(key==="back"&&s.visited.length && (s.page==="capture"&&s.capture.origin!=="center"||
            ["captureOptions","captureDest","captureVideo","captureAudio","replayEnable"].includes(s.page)&&
            !Capture.has(s.visited[s.visited.length-1].page)&&s.visited[s.visited.length-1].page!=="center")) {
            Flow.back(s)
            return s
        }
        const next=Capture.dispatch(s,key,value,s.capture.now+(key==="tick"?1:0))
        if(next.page==="captureGallery"&&s.page==="capture")next.visited=s.visited.concat([prior])
        if(next.page==="inGame")next.visited=[]
        return next
    }
    const next=interact(s,key,value)
    if(next.page!==before.page) {
        if(next.page==="center"&&before.page==="inGame")next.index=1
        if(next.page==="inGame")next.visited=[]
        // Capture only follows a game when explicitly started by the player.
        if(before.capture.record!=="off" && next.page==="anotherGame") {
            const prompt=Capture.dispatch(s,"switchGame","anotherGame",s.capture.now)
            prompt.target=next.target
            return prompt
        }
    }
    return next
}
