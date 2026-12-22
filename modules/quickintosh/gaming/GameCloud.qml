pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.services

// One settings surface, independent account grants. No provider tabs, no
// streaming shelf and no network requests just because the library opened.
GameSheet {
    id:cloud
    required property var library
    property string page:""
    property var trail:[]
    property var accounts:[]
    property var choices:({})
    property var options:({})
    property string provider:""
    property var partners:[]
    property var regions:[]
    property string currentRegion:"auto"
    property bool measured:false
    readonly property var partnerAccount:accounts.find(p=>p.provider==="gfn")
    readonly property bool regionAvailable:!!partnerAccount?.available && !!partnerAccount.linked &&
        !library.runningGames.some(g=>g.streamProvider==="gfn") && library.sessionEntry?.streamProvider!=="gfn"
    property var game:null
    property var device:null
    property var request:null
    property var response:null
    property bool canceled:false
    property bool fromStore:false
    property string error:""
    property int found:-1
    readonly property var account:accounts.find(p=>p.provider===provider)
    readonly property bool picking:page==="choice"
    readonly property bool changing:worker.running && request?.op==="set"
    readonly property bool authorizing:worker.running && !!device && found<0
    readonly property bool showingQr:authorizing && !!device?.qr && !narrow
    readonly property bool occupied:library.runningGames.some(g=>g.streamProvider===provider) ||
        library.sessionEntry?.streamProvider===provider
    readonly property string risk:I18n.tr("The game can keep running in the background. Your provider may end an inactive session.")
    readonly property string settingTitle:I18n.tr("Cloud gaming")
    visible:page!==""
    focus:visible
    full:true
    cinematic:picking
    consoleSettings:!picking
    retainRow:true
    visualFraction:showingQr?.295:authorizing?0:.11
    artworkHeight:.168
    rowHeight:picking?88:68
    columnFraction:.48
    artwork:picking && prefs.gamingLogo ? game?.logo || "":""
    landscape:picking?GameImages.landscape(game):""
    atmosphere:!picking ? GameImages.landscape(library.release) : ""
    visualTitle:authorizing?service(provider):page==="logout"?I18n.tr("Disconnect account"):title
    listHeading:page==="logout"?service(provider):page==="regions"?"GeForce NOW":picking?I18n.tr("Where to play"):page==="settings"?I18n.tr("Accounts"):""
    breadcrumb:authorizing?I18n.tr("Sign in"):picking?I18n.tr(fromStore?"Store":"Library"):page==="settings"?I18n.tr("Console settings"):settingTitle
    statusText:picking?"":"QuickGaming"
    busy:worker.running && !changing && !authorizing && found<0
    symbol:showingQr?"":page==="connection" || page==="regions"?"globe":page==="statistics"?"trending-up":page==="interaction"?"game":page==="quality" || page==="videoOptions"?"monitor":page==="logout"?"log-out":"cloud"
    feature:showingQr ? qr:null
    shortcut:page==="regions" && !busy && regions.length?I18n.tr("Test connection"):""
    onShortcutPressed:if(!worker.running && page==="regions")ask("measure",{provider:"gfn"})
    title: {
        if(picking)return game?.name || ""
        if(authorizing)return I18n.tr("Sign in to %1").arg(service(provider))
        if(found>=0)return I18n.tr("Syncing games")
        if(page==="account" || page==="partners")return service(provider)
        if(page==="logout")return I18n.tr("Disconnect %1?").arg(service(provider))
        return I18n.tr(({quality:"Streaming quality",videoOptions:"Advanced video",interaction:"Controls and audio",
            connection:"Streaming network",regions:"Server region",statistics:"Streaming statistics"})[page] || "Cloud gaming")
    }
    description: {
        if(error)return reason(error)
        if(picking)return selected?.id==="local"?I18n.tr("Play the installed version on this computer."):risk
        if(authorizing)return showingQr ? I18n.tr("Scan with your phone or enter the code at the address shown.") :
            I18n.tr("On another device, open the address shown and enter the code.")
        if(found>=0)return found===1?I18n.tr("1 game checked"):I18n.tr("Games checked: %1").arg(found)
        if(busy)return I18n.tr("Connecting…")
        if(page==="logout")return I18n.tr("This removes this account’s streaming options from QuickGaming. Installed games stay on this computer.")
        if(page==="partners")return I18n.tr("Choose the provider for your GeForce NOW account.")
        if(page==="account") {
            if(occupied)return I18n.tr("End this stream before changing its account.")
            if(!account?.linked)return I18n.tr("Sign in on another device. Your plan and region determine which games you can stream.")
            const synced=account.updated?Qt.formatDateTime(new Date(account.updated*1000),"dd/MM/yyyy  HH:mm"):""
            return [account.label!==service(provider)?account.label:"",gameCount(account.count),
                    synced?I18n.tr("Last sync %1").arg(synced):"",
                    account.temporary?I18n.tr("Signed in for this desktop session only."):""].filter(Boolean).join("   ·   ")
        }
        if(page==="regions")return measured?I18n.tr("HTTPS response times from the available regions. Actual game latency may differ."):
            I18n.tr("Choose a region offered by your account, or let the service choose when you connect.")
        if(["quality","interaction","videoOptions","connection","statistics"].includes(page))
            return selected?.help || I18n.tr("Preferences apply at the next launch. The service and your connection determine the actual stream quality.")
        return selected?.help || I18n.tr("Compatible games appear in your library. Choose how to play when you launch a game.")
    }
    beforeList:authorizing?codePanel:found>=0 || busy?working:null
    accept:picking?I18n.tr("Play game"):authorizing || found>=0?I18n.tr("Cancel"):I18n.tr("Select")
    rows: {
        if(authorizing || found>=0)return [{id:"cancel",label:I18n.tr("Cancel"),terminal:true}]
        if(picking) {
            const result=[]
            if(game?.localAvailable)result.push({id:"local",label:I18n.tr("On this computer"),icon:"monitor",
                                                  detail:I18n.tr("Installed")})
            for(const route of game?.streams || []) result.push({id:"via:"+route.key,label:service(route.provider),
                icon:"cloud",detail:[I18n.tr("Stream game"),route.provider==="gfn"?storeName(route.store):""].filter(Boolean).join("   ·   ")})
            return result
        }
        if(page==="account") {
            if(!account?.available || occupied)return [line("back","Back","back")]
            if(account.linked)return [line("sync","Sync games","grid"),line("logout","Disconnect account","log-out")]
            return [line("login","Sign in","user"),line("back","Back","back")]
        }
        if(page==="regions"){
            const list=[{key:"auto",name:I18n.tr("Automatic")}].concat(regions)
            return list.map(r=>({id:"region:"+r.key,label:r.name,icon:r.key===currentRegion?"check-circle":"globe",terminal:true,
                value:r.ping!==undefined?r.ping+" ms":measured && r.key!=="auto"?"—":""}))
        }
        if(page==="partners")return partners.map((p,i)=>({id:"partner:"+i,label:p.label,icon:"globe"}))
        if(page==="logout")return [line("back","Cancel","back"),line("confirmLogout","Disconnect account","log-out")]
        return settingsRows(page)
    }
    function settingsRows(section) {
        if(section==="quality")return [
            option("bitrate","Bitrate limit","wifi","",I18n.tr("Auto uses the player default. The actual bitrate depends on your connection.")),
            option("resolution","Resolution","monitor","GeForce NOW"),
            option("fps","Frame rate","trending-up","GeForce NOW"),
            option("codec","Video codec","video","GeForce NOW"),
            option("hdr","HDR","sun","GeForce NOW"),
            option("profile","H.264 profile","sliders","Xbox"),
            option("stretch","Stretch to fill","layout","Xbox"),
            line("statistics","Streaming statistics","trending-up"),
            line("videoOptions","Advanced video","sliders")]
        if(section==="statistics")return [
            option("stats","Show streaming statistics","cpu"),
            option("statsPosition","Statistics position","layout"),
            option("statsScale","Statistics size","type"),
            option("statsOpacity","Background opacity","eye")]
        if(section==="connection"){
            const zone=line("regions","Server region","globe")
            zone.disabled=!regionAvailable
            zone.detail="GeForce NOW"
            zone.help=I18n.tr("Xbox chooses its own region. For GeForce NOW, check the servers offered by your account.")
            if(!regionAvailable)zone.detail=partnerAccount?.linked?I18n.tr("End the stream to change regions."):I18n.tr("Sign in to %1").arg("GeForce NOW")
            return [option("saveBandwidth","Data saver","wifi","GeForce NOW"),
                option("l4s","L4S","trending-up","GeForce NOW",I18n.tr("Request low-latency traffic when the network supports L4S.")),
                option("networkTest","Test before playing","wifi","GeForce NOW",I18n.tr("Ask the service to check the connection before starting a supported session.")),zone]
        }
        if(section==="videoOptions")return [
            option("decoder","Video decoder","cpu","GeForce NOW",I18n.tr("Software decoding can increase CPU usage.")),
            option("color","Color format","monitor","GeForce NOW",I18n.tr("H.264 and software decoding require 8-bit 4:2:0. AV1 supports 4:2:0. HDR requires a compatible screen.")),
            option("fsr","AMD FSR 1","monitor","GeForce NOW",I18n.tr("Upscale the stream on this device. Availability depends on your graphics system.")),
            option("sharpness","Sharpness","sliders","GeForce NOW",I18n.tr("Applies when AMD FSR 1 is on.")),
            option("denoise","Noise reduction","sliders","GeForce NOW",I18n.tr("Applies when AMD FSR 1 is on."))]
        if(section==="interaction")return [
            option("language","Game language","globe"),
            option("vibration","Vibration","game"),
            option("deadzone","Left stick dead zone","game"),
            option("rightDeadzone","Right stick dead zone","game"),
            option("swapAB","Swap A and B in games","game","",I18n.tr("Applies to the streamed game only. QuickGaming navigation stays the same.")),
            option("muteBackground","Mute in background","volume-2"),
            option("microphone","Voice chat microphone","mic","",I18n.tr("Off by default. Turn on only to send microphone audio to a supported game.")),
            option("keyboard","Keyboard controls","keyboard","Xbox",I18n.tr("Use the arrow keys, A, B, X and Y as controller buttons.")),
            option("keyboardLayout","Keyboard layout","keyboard","GeForce NOW"),
            option("controllerLauncher","Controller-friendly launcher","game","GeForce NOW",I18n.tr("Request a controller layout such as Steam Big Picture when the remote launcher supports it."))]
        return accounts.map(p=>({id:"account:"+p.provider,label:service(p.provider),icon:p.linked?"check-circle":"user",
            value:!p.available?I18n.tr("Unavailable"):p.linked?gameCount(p.count):I18n.tr("Sign in"),
            help:!p.available?reason("service"):p.temporary?I18n.tr("Signed in for this desktop session only."):""})).concat([
            line("quality","Streaming quality","monitor"),line("interaction","Controls and audio","game"),
            line("connection","Streaming network","wifi"),
            option("showCloud","Show games in library","grid"),
            option("artwork","Game artwork","image","",I18n.tr("Load covers and backgrounds from the connected services when you select a game."))])
    }
    // Keep search local. It never needs to fetch an account or a status.
    function searchOptions() {
        const groups=["settings","quality","videoOptions","interaction","statistics","connection"]
        const rows=["gfn","xbox"].map(name=>({id:"account:"+name,label:service(name),icon:"user"}))
        for(const group of groups)
            for(const row of settingsRows(group))
                if(!row.id.startsWith("account:"))
                    rows.push({id:row.id,label:row.label,icon:row.icon,subpage:group})
        return rows
    }
    function gameCount(count) {return count===1?I18n.tr("1 game"):I18n.tr("%1 games").arg(count)}
    function service(name) {return name==="gfn"?"GeForce NOW":"Xbox Cloud Gaming"}
    function storeName(value) {
        const key=String(value || "").toUpperCase().replace(/[- ]+/g,"_")
        return ({STEAM:"Steam",EPIC:"Epic Games",EPIC_GAMES:"Epic Games",GOG:"GOG",XBOX:"Xbox",
                 UPLAY:"Ubisoft Connect",UBISOFT_CONNECT:"Ubisoft Connect",EA_APP:"EA app",EA:"EA app",EPIC_GAMES_STORE:"Epic Games"})[key] || value || ""
    }
    function line(key,label,symbol) {return {id:key,label:I18n.tr(label),icon:symbol}}
    function option(key,label,symbol,only="",help="") {
        const val=options[key]
        const row=line("set:"+key,label,symbol)
        row.disabled=!choices[key] || choices[key].length<2 || (key==="sharpness" || key==="denoise") && !options.fsr
        row.help=help
        if(key==="codec" || key==="decoder")row.help=[row.help,I18n.tr("H.264 or software decoding turns off HDR and uses 8-bit 4:2:0.")].filter(Boolean).join(" ")
        if(key==="hdr")row.help=I18n.tr("HDR needs a compatible display, codec, decoder and plan.")
        if(only)row.detail=only
        if(typeof val==="boolean")row.toggle=val
        else {
            row.stepper=true
            if(key==="bitrate")row.value=val?val+" Mb/s":I18n.tr("Auto")
            else if(key==="fps")row.value=val+" FPS"
            else if(key==="statsPosition")row.value=I18n.tr(({"top-left":"Top left","top-right":"Top right",
                "bottom-left":"Bottom left","bottom-right":"Bottom right"})[val] || "Top right")
            else if(key==="decoder")row.value=I18n.tr(({hardware:"Hardware decoding",software:"Software decoding"})[val] || "Auto")
            else if(key==="sharpness" || key==="denoise")row.value=String(val ?? "")
            else if(key==="color")row.value=({"8bit_420":"8-bit · 4:2:0","8bit_444":"8-bit · 4:4:4","10bit_420":"10-bit · 4:2:0","10bit_444":"10-bit · 4:4:4"})[val] || ""
            else if(key==="rightDeadzone" && val===-1)row.value=I18n.tr("Same as left")
            else if(["vibration","deadzone","rightDeadzone","statsScale","statsOpacity"].includes(key))row.value=val+"%"
            else if(key==="language" || key==="keyboardLayout")row.value=({"pt-BR":"Português (Brasil)","es-ES":"Español (España)","es-MX":"Español (México)",
                "en-US":"English (US)","de-DE":"Deutsch","it-IT":"Italiano","ja-JP":"日本語","fr-FR":"Français"})[val] || I18n.tr("System language")
            else if(key==="resolution")row.value=String(val || "").replace("x"," × ")
            else if(key==="profile")row.value=val==="auto"?I18n.tr("Auto"):String(val).toUpperCase()
            else row.value=val==="auto"?I18n.tr("Auto"):String(val || "")
        }
        return row
    }
    function reason(key) {
        return I18n.tr(({account:"Sign in again in Streaming settings.",storage:"Couldn’t access the secure session storage.",
            denied:"Sign-in was declined.",clock:"Check the system date and time.",busy:"The streaming player is busy.",expired:"This sign-in code expired. Try again.",
            library:"Couldn’t finish syncing. Refresh the library.",protocol:"This version of the streaming player is incompatible.",
            service:"The streaming player is unavailable.",subscription:"Check your region, subscription and remaining playtime.",
            selection:"Select this store edition in GeForce NOW.",link:"Link the store account in GeForce NOW first.",
            ownership:"This game is unavailable on this account.",maintenance:"The service is updating this game.",
            missing:"Sync the library and choose the game again.",limited:"Try again later.",network:"Check the connection and try again.",
            option:"This setting is unavailable."})[key] || "The service couldn’t start this game.")
    }
    function focusPage(key="") {
        if(!visible)return
        if(key)index=selectable(Math.max(0,rows.findIndex(r=>r.id===key)))
        else index=selectable(0)
        forceActiveFocus()
        reveal()
    }
    property string initialRow:""
    function showSettings(key="") {
        const target=key && searchOptions().find(row=>row.id===key)
        const group=target?.subpage || "settings"
        initialRow=target?.id || ""
        page=group
        game=null
        trail=group==="settings"?[]:["videoOptions","statistics"].includes(group)?[{page:"settings",selection:"quality"},
             {page:"quality",selection:group}]:[{page:"settings",selection:group}]
        error=""
        ask("status")
        Qt.callLater(focusPage,initialRow)
    }
    function chooseVersion(entry,store=false) {
        if(!entry.localAvailable && entry.streams.length===1){start(entry,entry.streams[0]);return}
        game=entry
        fromStore=store
        trail=[]
        error=""
        page="choice"
        Qt.callLater(focusPage)
    }
    function start(entry,route) {
        closePage()
        const launch=route ? Object.assign({},entry,{streamKey:route.key,streamProvider:route.provider,
            applications:[],customApplication:false,nested:false,managed:false,localAvailable:false,available:true}) :
            Object.assign({},entry,{streams:[],available:entry.localAvailable})
        library.launch(launch,false)
    }
    function closePage() {
        fromStore=false
        page=""
        error=""
        initialRow=""
        game=null
        device=null
        trail=[]
        library.forceActiveFocus()
        if(library.settingsOpen)Qt.callLater(library.preferences.restore)
    }
    function push(target) {
        trail=trail.concat([{page:page,selection:selected?.id || ""}])
        error=""
        page=target
        Qt.callLater(focusPage)
    }
    function back() {
        if(worker.running) {
            if(request.op==="set")return
            canceled=true
            device=null
            found=-1
            worker.running=false
            return
        }
        if(error){error="";return}
        if(!trail.length){
            const store=picking && fromStore
            closePage()
            if(store)library.market?.open("store")
            return
        }
        const last=trail[trail.length-1]
        trail=trail.slice(0,-1)
        page=last.page
        Qt.callLater(focusPage,last.selection)
    }
    function ask(operation,params={}) {
        if(worker.running)return
        error=""
        canceled=false
        found=-1
        device=null
        response=null
        request=Object.assign({op:operation,provider:provider},params)
        worker.running=true
    }
    function apply(data) {
        device=null
        found=-1
        if(data.providers) {
            accounts=data.providers
            choices=data.choices
            options=data.settings
        }
        if(data.error) {
            error=data.error
            if(data.providers)library.reloadArtwork()
            return
        }
        if(data.regions){
            currentRegion=data.region || "auto"
            if(request.op==="region"){
                back()
                return
            }
            measured=request.op==="measure"
            regions=data.regions
            if(page!=="regions")push("regions")
            Qt.callLater(focusPage,"region:"+currentRegion)
            return
        }
        if(data.partners) {
            partners=data.partners
            if(partners.length===1){ask("login",{partner:partners[0].id});return}
            push("partners")
            return
        }
        if(request.op==="status") {
            focusPage(initialRow || (page==="account" && account?.linked?"sync":""))
            initialRow=""
            return
        }
        if(request.op==="set") {
            if(["showCloud","artwork"].includes(request.name)) {
                attempted=({})
                if(library.market)library.market.loaded=false
                library.reloadArtwork()
            }
            focusPage("set:"+request.name)
            return
        }
        library.reloadArtwork()
        if(library.market)library.market.loaded=false
        if(page!=="account") {
            page="account"
            trail=trail.slice(0,1)
        }
        focusPage()
    }
    onDismissed:back()
    onChoose:(key,step)=>{
        if(key==="cancel" || key==="back"){back();return}
        if(worker.running)return
        if(key==="local"){start(game,null);return}
        if(key==="regions"){
            if(regionAvailable)ask("regions",{provider:"gfn"})
            return
        }
        if(key.startsWith("region:")){
            const zone=key.slice(7)
            if(zone===currentRegion){back();return}
            ask("region",{key:zone,provider:"gfn"})
            return
        }
        if(key.startsWith("via:")) {
            const route=game?.streams?.find(r=>r.key===key.slice(4))
            if(route)start(game,route)
        } else if(key.startsWith("account:")) {
            provider=key.slice(8)
            push("account")
        } else if(key==="login")ask(provider==="gfn"?"partners":"login")
        else if(key.startsWith("partner:"))ask("login",{partner:partners[Number(key.slice(8))].id})
        else if(key==="confirmLogout")ask("logout")
        else if(key==="sync")ask("sync")
        else if(key.startsWith("set:")) {
            const name=key.slice(4)
            const values=choices[name]
            if(!values?.length)return
            const next=(values.indexOf(options[name])+(step || 1)+values.length)%values.length
            ask("set",{name:name,value:values[next]})
        } else push(key)
    }
    Connections {
        target:Controllers
        function onLockedChanged() {
            if(Controllers.locked && cloud.page) {
                cloud.canceled=true
                worker.running=false
                cloud.closePage()
            }
        }
    }
    Process {
        id:worker
        command:["@python@",Quickshell.shellDir+"/tahoedock/game_cloud.py"]
        stdinEnabled:true
        onStarted:write(JSON.stringify(cloud.request)+"\n")
        stdout:SplitParser {
            onRead:line=>{
                if(cloud.canceled)return
                try {
                    const data=JSON.parse(line)
                    if(data.done)cloud.response=data
                    else if(data.device){cloud.device=data.device;cloud.focusPage()}
                    else if(data.syncing){cloud.device=null;cloud.found=data.count;cloud.focusPage()}
                } catch(_){cloud.error="protocol"}
            }
        }
        onExited:code=>{
            if(cloud.canceled) {
                if(cloud.visible)Qt.callLater(cloud.ask,"status")
                return
            }
            const reply=cloud.response
            if(cloud.visible)cloud.apply(code===0 && reply?reply:{error:"network"})
        }
    }
    // Artwork follows focus, without prefetching every subscription title.
    property var attempted:({})
    readonly property string wanted:library.present && !library.editing && !library.busy && !library.launching &&
        library.release?.streams?.length && (!library.release?.banner || !library.release?.cover) ?
        (library.release.streams.find(s=>!attempted[s.key])?.key || ""):""
    onWantedChanged:if(wanted)delay.restart()
    Timer {
        id:delay
        interval:850
        onTriggered:{
            if(!cloud.wanted)return
            if(art.running){restart();return}
            art.targetKey=cloud.wanted
            cloud.attempted[art.targetKey]=true
            art.running=true
        }
    }
    Process {
        id:art
        property string targetKey:""
        property bool refresh:false
        command:worker.command
        stdinEnabled:true
        onStarted:{refresh=false;write(JSON.stringify({op:"art",key:targetKey})+"\n")}
        stdout:SplitParser {
            onRead:line=>{try {art.refresh=!!JSON.parse(line).changed} catch(_){}}
        }
        onExited:if(refresh && library.present)library.reloadArtwork()
    }
    Component {
        id:qr
        Image {
            source:cloud.device?.qr || ""
            fillMode:Image.PreserveAspectFit
            horizontalAlignment:Image.AlignLeft
            smooth:false
            cache:false
        }
    }
    Component {
        id:codePanel
        Column {
            spacing:Math.round(14*cloud.unit)
            Text {
                width:parent.width
                text:cloud.device?.url || ""
                textFormat:Text.PlainText
                color:"#dbe4f0"
                font.family:"SF Pro Text"
                font.pixelSize:Math.round(21*cloud.unit)
                wrapMode:Text.WrapAnywhere
            }
            Text {
                width:parent.width
                color:"white"
                text:cloud.device?.code || ""
                textFormat:Text.PlainText
                font.family:"SF Pro Display"
                font.letterSpacing:4*cloud.unit
                font.pixelSize:Math.round(55*cloud.unit)
                font.weight:Font.DemiBold
                fontSizeMode:Text.HorizontalFit
                minimumPixelSize:14
            }
        }
    }
    Component {
        id:working
        Item {
            implicitHeight:36*cloud.unit
            Rectangle {width:parent.width;height:4*cloud.unit;radius:height/2;color:"#26ffffff"}
            Rectangle {
                id:progressBar
                width:GameMotion.scale===0?parent.width:parent.width*.24;height:4*cloud.unit;radius:height/2;color:"white"
                SequentialAnimation on x {
                    running:cloud.visible && GameMotion.scale>0
                    onRunningChanged:if(!running)progressBar.x=0
                    loops:Animation.Infinite
                    NumberAnimation {to:cloud.width*.28;duration:Math.max(1,GameMotion.duration(1300));easing.type:Easing.InOutSine}
                    NumberAnimation {to:0;duration:Math.max(1,GameMotion.duration(1300));easing.type:Easing.InOutSine}
                }
            }
        }
    }
}
