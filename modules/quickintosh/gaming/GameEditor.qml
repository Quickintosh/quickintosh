pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// The page stack owns navigation, never the settings. Every field belongs to
// a single draft, sent to the library only after an explicit confirmation.
FocusScope {
    id:root
    property string playtime:""
    property var game:null
    property var library:[]
    property var mediaService:null
    property var runtimeInfo:({})
    property var versions:[]
    property bool failed:false
    property string errorText:""
    property bool busy:false
    property int section:0
    property string page:"menu"
    property var stack:[]
    property string chosenProfile:""
    property string chosenMethod:"default"
    property string group:""
    property bool media:false
    property bool emulation:false
    property bool confirmExternal:false
    property bool galleryOpen:false
    property var picking:null
    property var writing:null
    property var original:({})
    property string savedFields:""
    property bool defaultMedia:false
    readonly property bool existing:!!game
    readonly property bool cloudOnly:game?.source==="cloud"
    readonly property var services:Array.from(new Set((game?.streams || []).map(option=>
        option.provider==="gfn" ? "GeForce NOW" : "Xbox Cloud Gaming")))
    readonly property bool manual:!game || game.uid.startsWith("manual:")
    readonly property bool managingLibrary:!!game?.uid?.startsWith("emulator:") || (!game && emulation)
    readonly property bool editableLaunch:manual || managingLibrary
    readonly property bool canSetArguments:editableLaunch || (chosenMethod!=="desktop" &&
        (/^steam:[1-9][0-9]{0,9}$/.test(game?.uid || "") || ["heroic","legendary"].includes(game?.source)))
    readonly property bool canOpenLauncher:!Controllers.protectedGame && !!runtimeInfo.properties
    readonly property var origin:game?.origin || ({})
    readonly property string titleText:nameField.text
    readonly property string vendor:cloudOnly ? sourceLabel("cloud") : origin.launcher || sourceLabel(game?.source || "")
    readonly property string runtimeName:options.usesProton?"Proton · UMU":options.usesWine?"Wine":editableLaunch?"Linux":origin.runtime || ""
    readonly property var profiles:[{name:I18n.tr("Automatic"),id:""}].concat(Controllers.profiles)
    readonly property var profile:profiles.find(p=>p.id===chosenProfile) || null
    readonly property var pad:Controllers.pad
    readonly property bool steamInput:game?.source==="steam" || !!pad?.steam || Controllers.devices.some(d=>d.steam)
    readonly property bool padPage:section===2 && ["section","profiles","map","clearMap","steam","binding","source","target","modifier"].includes(page)
    readonly property bool bindingPage:["map","source","target","binding","modifier","recordKeys"].includes(page)
    readonly property string shownInput:bindingPage && page==="source" && menu.selected?.code?menu.selected.code:route.selected
    property string detected:""
    property bool keyRejected:false
    readonly property bool routeConflict:Controllers.devices.some(d=>d.steam || ["HHD","joycond"].includes(d.origin))
    readonly property bool inspectable:Controllers.enabled && !Controllers.protectedGame && !Controllers.locked
    readonly property string deviceName:pad?.alias || pad?.name || I18n.tr("Game Controllers")
    readonly property var methods:game?.methods || ["default"]
    readonly property var groups:[{uid:"",name:I18n.tr("Keep separate")}].concat(library.filter(g=>g.uid!==game?.uid && !g.group && !g.hidden))
    readonly property var artPreview:art.preview && art.preview.id===art.appId ? art.preview : null
    readonly property var galleryImages:SettingsPreferences.accessibility.gamingGallery ?
        (artPreview?[artPreview.still0,artPreview.still1,artPreview.still2].filter(Boolean):game?.stills || []):[]
    readonly property alias galleryView:gallery.item
    readonly property alias routePanel:route
    readonly property alias runtimePanel:options
    readonly property alias artworkPanel:art
    readonly property alias filePicker:picker.item
    readonly property alias sheet:menu
    readonly property var typing:writer.item?.field || null
    readonly property var current:menu.selected?.control || menu.selected
    readonly property var actions:menu.rows.map(r=>r.control || r)
    readonly property bool working:options.manager.busy || art.busy
    readonly property bool hasChanges:!!savedFields && savedFields!==JSON.stringify(fields())
    readonly property var pages:cloudOnly ? [0,2,5] : [0,1,2,3,4,5].filter(i=>i!==4 || editableLaunch)
    readonly property var titles:["Information and source","Launch options","Controller","Compatibility","Performance","Game identity"]
    readonly property string artwork: {
        if(bindingPage)return ""
        if(page==="routing")return GameImages.landscape(game)
        if(padPage && pad)return ControllerPhotos.source(Controllers.artworkKey(Controllers.layoutFor(pad)))
        if(!SettingsPreferences.accessibility.gamingLogo)return ""
        return artPreview?.logo || game?.logo || ""
    }
    readonly property string heading: {
        if(entries.active)return entries.title
        if(options.subpage)return options.headings[page]
        if(page==="section" && section===3 && options.usesWine)return "Wine"
        if(page==="missingProton")return I18n.tr("Proton unavailable")
        if(page==="proton")return options.manager.heading
        if(page==="menu")return I18n.tr(existing?"Game preferences":"New game")
        if(page==="section")return I18n.tr(titles[section])
        if(page==="profiles")return I18n.tr("Controller profile")
        if(page==="routing")return I18n.tr("Managed output")
        if(page==="recordKeys")return detected?route.describeShortcut(detected):I18n.tr("Press the keys")
        if(page==="binding")return I18n.tr("Action type")
        if(page==="source")return I18n.tr("Physical input")
        if(page==="target")return I18n.tr(route.groupLabels[route.group] || "Output")
        if(page==="modifier")return I18n.tr("Modifier")
        if(page==="map")return I18n.tr("Game mapping")
        if(page==="clearMap")return I18n.tr("Reset game mapping?")
        if(page==="steam")return "Steam Input"
        return I18n.tr(({newGame:"Add game",about:"About this game",
            online:"Search Steam",save:"Save changes?",discard:"Unsaved changes",restore:"Restore original settings?",
            external:"Save and return to desktop"})[page] || "Game preferences")
    }
    signal progressRequested()
    signal controllerRequested(string section)
    signal dismissed()
    signal submit(string uid,var fields)
    signal addStore()
    signal addDesktop()
    focus:true

    GameField {id:nameField;name:"name";label:I18n.tr(root.managingLibrary && !root.existing?"Library name":"Game title");maximumLength:180}
    GameField {id:category;name:"category";label:I18n.tr("Categories");maximumLength:100;glyph:"tag";hint:I18n.tr("Optional")}
    GameField {id:executable;name:"program";label:I18n.tr(root.managingLibrary?"Emulator":"Executable");glyph:"play";picker:"program"}
    GameField {id:folder;name:"cwd";label:I18n.tr(root.managingLibrary?"Game folder":"Working directory");glyph:"folder";picker:"folder";hint:I18n.tr("Optional")}
    GameField {id:extensions;name:"extensions";label:I18n.tr("File extensions");hint:".rom, .iso"}
    GameTextArea {id:args;name:"arguments";label:I18n.tr("Arguments");hint:I18n.tr("One argument per line")}
    GameField {id:application;name:"application";label:I18n.tr("Window application ID");glyph:"monitor";hint:I18n.tr("Automatic");maximumLength:400}
    GameTextArea {id:environment;name:"env";label:I18n.tr("Environment variables");hint:"DXVK_HUD=fps"}
    GameRunOptions {id:options;host:root}
    GameLaunchEntries {id:entries;editor:root;argumentsField:args;environmentField:environment}
    GameRoute {id:route}
    ControllerRouteProbe {
        id:inputCheck
        active:root.visible && root.page==="routing" && !Controllers.locked
    }
    GameArtwork {id:art;host:root}

    function sourceLabel(source) {
        return ({"cloud":I18n.tr("Cloud gaming"),"manual":I18n.tr("Added manually"),"desktop":I18n.tr("Desktop shortcut"),"emulator":I18n.tr("Emulator"),
                 "steam":"Steam","epic":"Epic Games Launcher","faugus":"Faugus","legendary":"Legendary",
                 "heroic":"Heroic","bottles":"Bottles","lutris":"Lutris"})[source] || source
    }
    function packageLabel(key) {
        if(!key)return ""
        return I18n.tr(({default:"Automatic",native:"Native",desktop:"Desktop shortcut",flatpak:"Flatpak",legendary:"Legendary"})[key] || key)
    }
    function mediaResult(context,request,data) {art.result(context,request,data)}
    function mediaError(context) {art.failure()}
    function addVersion(item) {
        versions=[item].concat(versions.filter(v=>v.id!==item.id))
    }
    function useVersion(item) {
        if(!options.manual || item?.source!=="umu" || !versions.some(v=>v.id===item.id))return
        options.runtime="proton"
        options.versionId=item.id
        options.manager.clearResult()
        switchSection(3)
        focusById("version")
    }
    function load(entry,data) {
        savedFields=""
        game=entry
        original=data
        runtimeInfo=data.runtimeInfo || ({})
        versions=runtimeInfo.versions || []
        defaultMedia=!!data.media
        restoreDraft()
        savedFields=JSON.stringify(fields())
        section=0
        stack=[]
        go(existing?"menu":"newGame")
    }
    function restoreDraft() {
        entries.order=null
        entries.last=0
        const data=original
        emulation=!!game?.uid?.startsWith("emulator:")
        extensions.text=data.extensions || ""
        nameField.text=game?.name || ""
        category.text=game?.category || ""
        executable.text=data.executable || ""
        args.text=data.arguments || ""
        folder.text=data.cwd || ""
        application.text=data.application || ""
        environment.text=data.launch?.environment || ""
        media=!!game?.media || defaultMedia
        chosenProfile=game?.profile || ""
        chosenMethod=methods.includes(game?.method)?game.method:"default"
        group=game?.group || ""
        route.managed=!!game?.managed
        route.outputs=data.outputs || ({})
        route.selected="button:South"
        options.load(data)
        art.load(data)
        writing=picking=null
        failed=confirmExternal=false
        errorText=""
    }
    function fields() {
        const launch=options.save()
        if(editableLaunch)launch.environment=environment.text
        return Object.assign({emulator:managingLibrary,extensions:managingLibrary?extensions.text:"",name:titleText,
            category:category.text,executable:executable.text,arguments:canSetArguments?args.text:"",cwd:folder.text,
            application:application.text,media,includeApp:!!game?.includeApp,method:chosenMethod,profile:chosenProfile,group,
            managed:editableLaunch && route.managed,outputs:editableLaunch?route.outputs:{},launch},art.save())
    }
    function invalid(n,key,message) {
        stack=[{page:"menu",index:Math.max(0,pages.indexOf(n)),section:n}]
        section=n
        if(n===5)stack=stack.concat([{page:"section",index:5,section:n}])
        go(n===5?"online":"section")
        failed=true
        errorText=message
        focusById(key)
    }
    function reviewLaunch() {
        if(options.usesProton && options.missingVersion) {
            switchSection(3)
            focusById("version")
            open("missingProton")
        } else if(options.windows && (!options.tools["umu-run"] && options.usesProton ||
                                      !options.tools.wine && options.usesWine))switchSection(3)
        else if(options.missing.length)switchSection(4)
        else switchSection(1)
    }
    function saveChanges() {
        if(busy || working)return
        if(!titleText.trim())return invalid(0,"name",I18n.tr("Enter a game title."))
        if(editableLaunch && !executable.text.trim())return invalid(1,"program",I18n.tr("Choose an executable."))
        if(managingLibrary && (!folder.text.trim() || !extensions.text.trim()))
            return invalid(1,folder.text.trim()?"extensions":"cwd",I18n.tr("Choose the game folder and file extensions."))
        if(options.windows && !/\.exe$/i.test(executable.text))
            return invalid(1,"program",I18n.tr("Select an .exe file for Wine or Proton."))
        if(art.externalId && !/^[1-9][0-9]{0,9}$/.test(art.externalId.trim()))
            return invalid(5,"steamId",I18n.tr("Check the Steam App ID."))
        errorText=""
        confirmExternal=page==="external" && canOpenLauncher
        submit(game?.uid || "",fields())
    }
    function row(id,label,icon,value="") {
        return {id,label:I18n.tr(label),icon,value:String(value)}
    }
    function choice(id,label,icon,value) {
        return Object.assign(row(id,label,icon,value),{stepper:true})
    }
    function rows() {
        if(entries.active)return entries.rows
        if(page==="newGame")return [
            row("accounts","Add from a store","download"),row("desktop","Add an installed app","grid"),
            row("exe","Executable","terminal",I18n.tr("Linux or Windows")),row("emulator","Emulator library","game"),
            row("folder","From a folder","folder")]
        if(page==="menu") {
            const values=[vendor,editableLaunch ? I18n.tr("Default launch") : packageLabel(chosenMethod),
                profiles.find(p=>p.id===chosenProfile)?.name || "",runtimeName,options.gamescope?"Gamescope":"", ""]
            const labels=["info","play","game","sliders","chart","image"]
            const result=pages.map(n=>row("section:"+n,titles[n],labels[n],values[n]))
            if(game && !game.media && !cloudOnly)result.push(row("progress","Local data","folder"))
            return result
        }
        if(page==="discard")return [row("cancel","Keep editing","back"),row("save","Save","save"),row("discard","Discard changes","trash")]
        if(page==="save" || page==="external")return [row("save",page==="external"?"Save and return to desktop":"Save","save"),row("cancel","Keep editing","edit")]
        if(page==="restore")return [row("cancel","Cancel","back"),row("restoreNow","Restore","refresh-cw")]
        if(page==="profiles"){
            const items=profiles.map(p=>({id:"apply:"+p.id,label:p.name,icon:p.id?"game":"refresh-cw",
                value:p.id===chosenProfile?I18n.tr("Active profile"):"",terminal:true}))
            if(inspectable && pad)items.push(row("editProfiles","Edit profiles","settings",deviceName))
            return items
        }
        if(page==="routing"){
            const items=[{id:"title",label:I18n.tr("Title"),value:titleText,icon:"game",informational:true,terminal:true},
                {id:"check",label:"InputPlumber",value:I18n.tr(inputCheck.status || "Check"),icon:"radio",disabled:inputCheck.running},
                {id:"exclusive",label:I18n.tr("Exclusive input"),icon:"shield",informational:true,terminal:true,
                 value:I18n.tr(routeConflict?"Input is shared":inputCheck.status==="Ready"?"Available":"Not confirmed")}]
            if(inspectable)items.push(row("diagnostics","Diagnostics","chart"))
            items.push({id:"managed",label:I18n.tr("Use managed output"),icon:route.managed?"check":"layers",
                       value:I18n.tr("On next launch"),disabled:routeConflict},
                       row("direct","Use direct input",!route.managed?"check":"game"))
            return items
        }
        if(["binding","source","target","modifier"].includes(page))return route.picker(page)
        if(page==="recordKeys")return [row("cancel","Cancel","back")].concat(detected?[row("useKeys","Use shortcut","keyboard")]:[])
        if(page==="map")return route.controls
        if(page==="clearMap")return [row("cancel","Cancel","back"),row("clearNow","Reset game mapping","trash")]
        if(page==="steam"){
            const items=[]
            if(canOpenLauncher && game?.source==="steam")items.push({id:"external",label:I18n.tr("Open settings in %1").arg("Steam"),icon:"settings"})
            if(inspectable && pad)items.push(row("diagnostics","Diagnostics","info",deviceName))
            items.push(row("cancel","Back","back"))
            return items
        }
        if(options.subpage)return options.subRows()
        if(page==="missingProton")return [row("chooseVersion","Choose version","package"),row("proton","Download GE-Proton","download")]
        if(page==="proton")return options.manager.controls
        if(page==="online")return art.online
        if(page==="about") {
            const data=[["Developer",game?.studio],["Game source",vendor],["Store",origin.store],
                ["Platform",origin.platform],["Package",packageLabel(origin.package)],["Version",origin.build],
                ["Run with",runtimeName],["Game ID",origin.originId],["Location",origin.installation || executable.text],
                ["Controller support",game?.support?I18n.tr(game.support==="full"?"Full":"Partial"):""]]
            for(const service of services)data.push(["Stream game",service])
            return data.filter(v=>!!v[1]).map((v,i)=>Object.assign(row("fact:"+i,v[0],"info",v[1]),{terminal:true}))
        }
        if(section===0) {
            const result=[nameField.row(),category.row()]
            if(!cloudOnly)result.push({id:"media",label:I18n.tr("Entertainment"),icon:"video",toggle:media})
            if(existing){
                result.push(row("about",cloudOnly?"Game source":"Source and installation","info",vendor))
                if(origin.originId || game.steamId)
                    result.push(Object.assign(row("storeId",origin.originId?"Game ID":"Steam App ID","key",origin.originId || game.steamId),{terminal:true}))
                if(game.recent>0)result.push(Object.assign(row("lastOpened","Last opened","clock",GamePresentation.time(game.recent*1000,"dd MMM  ")),{terminal:true}))
            }
            if(!game?.editions?.length && groups.length>1)result.push(choice("group","Group with","folder",groups.find(g=>g.uid===group)?.name || ""))
            if(galleryImages.length)result.push({id:"gallery",label:I18n.tr("Screenshot gallery"),icon:"image",glyph:"image",value:String(galleryImages.length)})
            return result
        }
        if(section===1){
            const result=[]
            if(editableLaunch) {
                result.push(executable.row(),folder.row())
                if(managingLibrary)result.push(extensions.row())
            } else result.push(choice("method","Launch method","play",packageLabel(chosenMethod)))
            if(canSetArguments)result.push(args.row())
            if(editableLaunch)result.push(environment.row())
            result.push(application.row())
            return result
        }
        if(section===2){
            const result=[Object.assign(row("profile","Controller profile","game",profile?.name || I18n.tr("Profile unavailable")),
                {stepper:profiles.length>1})]
            if(editableLaunch)result.push(row("manage","Routing","arrow",route.managed?"InputPlumber":I18n.tr("Direct input")))
            if(steamInput && !cloudOnly)result.push({id:"steam",label:"Steam Input",icon:"grid",value:Controllers.devices.some(d=>d.steam)?I18n.tr("Device detected"):I18n.tr("Managed by launcher")})
            if(editableLaunch)result.push(row("map","Edit mapping","sliders",route.rules||""))
            if(inspectable && Controllers.supportsFeedback(pad)){
                const active=!chosenProfile || pad?.profile===chosenProfile
                const value=Controllers.muted?I18n.tr("Off"):active && pad?.vibration!==undefined?pad.vibration+"%":""
                result.push(row("feedback","Vibration and feedback","volume",value))
            }
            if(inspectable)result.push(row("devices","Game Controllers","settings",pad?deviceName:""))
            return result
        }
        if(section===3) {
            const result=options.engineRows.slice()
            if(options.usesWine)result.push(args.row(),environment.row())
            if(!options.manual) {
                result.push(Object.assign(row("owned","Run with","package",runtimeName || I18n.tr("Managed by launcher")),{terminal:true}))
                if(canOpenLauncher)result.push({id:"external",label:I18n.tr(game?.source==="steam"?"Open settings in %1":"Open %1").arg(vendor),icon:"settings"})
            }
            if(options.manual || options.usesSteam)result.push(row("proton","Download GE-Proton","download"))
            return result
        }
        if(section===4)return options.perfRows
        return art.controls
    }
    function description() {
        if(failed)return errorText || I18n.tr("Check the title, executable and local file paths.")
        if(entries.active)return entries.help
        if(options.help)return options.help
        if(page==="newGame")return I18n.tr("Choose how to add a game.")
        if(page==="menu")return existing ? [playtime || I18n.tr("Only for this game"),game.recent>0 ?
            I18n.tr("Last opened")+"  "+I18n.date(game.recent*1000,"dd MMM"):""].filter(Boolean).join("\n"):titleText
        if(page==="missingProton")return I18n.tr("The selected version is no longer installed. Choose another version or download GE-Proton.")
        if(page==="proton")return options.manager.status || I18n.tr("GE-Proton is a community build. Versions and downloads come from GloriousEggroll on GitHub.")
        if(page==="online")return art.message || I18n.tr("Search sends this title to Steam. Only artwork and public details are downloaded. Local files take priority.")
        if(page==="external")return I18n.tr("This closes QuickGaming and opens the launcher on the desktop.")
        if(page==="about")return menu.selected?.value || game?.summary || ""
        if(page==="profiles")return I18n.tr(menu.selected?.id==="editProfiles"?"Configure controllers and player order. Your unsaved changes will be kept here.":"This profile applies when the game starts.")
        if(page==="routing"){
            if(menu.selected?.id==="check")return I18n.tr("Check the service without changing how your controller works.")
            if(routeConflict)return I18n.tr("Another service manages this controller. Use direct input to avoid duplicate commands.")
            if(menu.selected?.id==="direct")return I18n.tr("The game receives the controller directly. QuickGaming does not remap its inputs.")
            return I18n.tr("A managed game requires exclusive access. QuickGaming checks again when you launch and asks before falling back to direct input.")
        }
        if(page==="recordKeys")return I18n.tr(detected?"Use this shortcut for %1?":keyRejected?"Unsupported shortcut. Try a letter, a number or an arrow key.":"Press a key with up to two modifiers. Escape cancels.").replace("%1",route.title(route.selected))
        if(page==="binding")return I18n.tr("Choose what %1 sends to the game. Direct input keeps the original action.").arg(route.title(route.selected))
        if(["source","target","modifier"].includes(page))
            return [route.title(route.selected),I18n.tr(route.groupLabels[route.group] || "Original action")].join("   ·   ")
        if(page==="map")return I18n.tr(route.managed?"Guide stays available for QuickGaming. Changes apply on the next launch.":"Choose InputPlumber under Routing to use this mapping. Direct input leaves the game controls unchanged.")
        if(page==="clearMap")return I18n.tr("This removes only the mappings saved for this game.")
        if(page==="steam")return I18n.tr("Steam manages its layouts. Use direct input here when Steam Input handles the controller.")
        if(page!=="section")return titleText
        if(section===0)return menu.selected?.id==="about" ? game?.summary || vendor : [vendor,origin.platform].filter(Boolean).join("  ·  ")
        if(section===1){
            if(menu.selected?.id==="env")return I18n.tr("One NAME=value per line. Only game, graphics, audio and language variables are accepted.")
            if(menu.selected?.id==="application")return I18n.tr("Set this only if QuickGaming asks you to identify the game window.")
            if(managingLibrary)return I18n.tr("The emulator and arguments apply to every game in this folder. The game file is passed last.")
            return [vendor,runtimeName].filter(Boolean).join("  ·  ")
        }
        if(section===2) {
            if(menu.selected?.id==="manage")return I18n.tr(route.managed?"InputPlumber must take exclusive control before the game starts.":"The game receives the controller directly. QuickGaming does not remap its inputs.")
            if(menu.selected?.id==="map" && !route.managed)return I18n.tr("Choose InputPlumber under Routing to use this mapping. Direct input leaves the game controls unchanged.")
            if(menu.selected?.id==="feedback")return I18n.tr("Edit feedback for the connected controller. Games manage their own vibration.")
            if(menu.selected?.id==="devices")return I18n.tr("Configure controllers and player order. Your unsaved changes will be kept here.")
            if(menu.selected?.id==="steam")return I18n.tr("Steam manages its layouts. Use direct input here when Steam Input handles the controller.")
            if(!profile)return I18n.tr("This profile was removed. Select another one or use automatic selection.")
            return I18n.tr("This profile applies when the game starts.")
        }
        if(section===5)return art.message || I18n.tr("Only local files and public store artwork are used.")
        if(options.missing.length)return I18n.tr("Missing tools")+"  ·  "+options.missing.join(", ")
        if(section===3) {
            if(managingLibrary)return I18n.tr("The emulator manages compatibility for this library.")
            if(!manual)return I18n.tr("This launcher manages compatibility. Its files and settings stay under its control.")
            if(options.usesProton)return I18n.tr("UMU runs Proton outside Steam. Automatic mode can download its runtime on first launch.")
            if(options.usesWine)return I18n.tr("Leave the prefix empty to keep this game separate from your other Wine apps.")
        }
        return I18n.tr("Only for this game")
    }
    function restoreFocus() {
        if(!visible || typing || picking || galleryOpen)return
        menu.forceActiveFocus()
        menu.reveal()
    }
    function focusById(id) {
        const index=menu.rows.findIndex(it=>it.id===id)
        if(index>=0) {
            menu.index=menu.selectable(index)
            Qt.callLater(restoreFocus)
        }
    }
    function focusControl(control) {
        if(control)focusById(control.name || control.id)
    }
    function go(mode,i=0) {
        errorText=""
        failed=false
        page=mode
        menu.index=menu.selectable(i)
        Qt.callLater(restoreFocus)
    }
    function open(mode,position=0) {
        stack=stack.concat([{page,index:menu.index,section}])
        go(mode,position)
    }
    function switchSection(n) {
        if(writing || picking || galleryOpen || working || !pages.includes(n))return
        section=n
        stack=[{page:"menu",index:pages.indexOf(section),section}]
        go("section")
    }
    function step(next) {
        if(!["section","menu"].includes(page))return
        const start=page==="menu"?Math.min(pages.length-1,menu.index):pages.indexOf(section)
        switchSection(pages[(start+pages.length+(next?1:-1))%pages.length])
    }
    function back() {
        if(busy)return
        if(entries.moving){entries.finish(false);return}
        if(options.manager.busy){options.manager.stop();return}
        if(page==="proton" && options.manager.decision){options.manager.adjust("releaseList",0);return}
        if(art.busy){mediaService.cancel();return}
        if(stack.length) {
            const previous=stack[stack.length-1]
            stack=stack.slice(0,-1)
            section=previous.section
            go(previous.page,previous.index)
        } else if(hasChanges)open("discard")
        else dismissed()
    }
    function requestSave() {
        if(working || busy || writing || picking || page==="newGame")return
        if(page==="save" || page==="external")saveChanges()
        else if(menu.canEdit)open("save")
    }
    function recordShortcut(event) {
        if(page!=="recordKeys")return false
        if(event.isAutoRepeat)return true
        const key=event.key
        if(key===Qt.Key_Escape){back();return true}
        if(detected)return false
        if([Qt.Key_Shift,Qt.Key_Alt,Qt.Key_Control,Qt.Key_Meta].includes(key))return true
        detected=route.shortcut(key,event.modifiers)
        keyRejected=!detected
        if(detected)focusById("useKeys")
        return true
    }
    function adjust(key,delta) {
        if(busy)return
        const step=delta || 1
        function rotate(list,value){return list[(Math.max(0,list.indexOf(value))+list.length+step)%list.length]}
        if(entries.active){entries.choose(key);return}
        if(key.startsWith("section:")){switchSection(Number(key.slice(8)));return}
        if(key==="storeId" || key==="lastOpened"){open("about");return}
        if(key.startsWith("fact:") || key==="owned"){back();return}
        if(menu.selected?.control) {
            const field=menu.selected.control
            if(field===args || field===environment){entries.last=0;open(field.name)}
            else if(field.browse)pick(field)
            else writing=field
            return
        }
        if((section===3 || section===4) && options.choose(key,delta))return
        if(page==="missingProton") {
            go(key==="chooseVersion"?"protonVersions":"proton")
            return
        }
        if(key==="manage" && editableLaunch){
            open("routing")
            focusById(route.managed && !routeConflict?"managed":"direct")
            return
        }
        if(page==="routing"){
            if(key==="check"){inputCheck.check();return}
            if(key==="managed" || key==="direct"){
                if(key==="managed" && routeConflict)return
                route.managed=key==="managed"
                back()
                return
            }
        }
        if(page==="map" && key==="recordKeys" && route.group==="key"){
            detected=""
            keyRejected=false
            open("recordKeys")
            return
        }
        if(page==="recordKeys" && key==="useKeys" && detected && route.group==="key"){
            route.put("key:"+detected)
            back()
            return
        }
        if(page==="map" && !delta && ["mapped","origin","output","modifier"].includes(key)){
            const next=({mapped:"binding",origin:"source",output:"target",modifier:"modifier"})[key]
            const pos=route.picker(next).findIndex(row=>row.current)
            open(next,Math.max(0,pos))
            return
        }
        if(["binding","source","target","modifier"].includes(page) && key.startsWith("pick:")){
            if(!menu.selected || menu.selected.id!==key)return
            route.pick(page,menu.selected.code)
            back()
            return
        }
        if(["map","clearMap","steam"].includes(key)){open(key);return}
        if(key==="clearNow"){
            route.outputs=({})
            back()
            focusById("origin")
            return
        }
        if(key==="restoreInput"){
            route.adjust("restoreInput",1)
            focusById("origin")
            return
        }
        if(key==="profile" && !delta){
            open("profiles",Math.max(0,profiles.indexOf(profile)))
            return
        }
        if(page==="profiles" && key.startsWith("apply:")){
            chosenProfile=key.slice(6)
            back()
            return
        }
        if(key==="editProfiles" && inspectable && pad){
            controllerRequested("profiles")
            return
        }
        if(["feedback","devices","diagnostics"].includes(key) && inspectable) {
            controllerRequested(key==="devices"?"":key==="diagnostics"?"advanced":key)
            return
        }
        if(key==="accounts"){addStore();return}
        if(key==="desktop"){addDesktop();return}
        if(["exe","emulator","folder"].includes(key)) {
            emulation=key==="emulator"
            switchSection(1)
            if(key==="folder")pick(folder)
            else pick(executable)
            return
        }
        if(["about","proton","advanced","online","external"].includes(key)){open(key);return}
        if(key==="cancel"){back();return}
        if(key==="discard"){dismissed();return}
        if(key==="save"){saveChanges();return}
        if(key==="restoreNow") {
            restoreDraft()
            stack=[]
            go(existing?"menu":"newGame")
            return
        }
        if(key==="gallery"){openScreenshot(0);return}
        if(key==="progress"){progressRequested();return}
        if(key==="media")media=!media
        else if(key==="method")chosenMethod=rotate(methods,chosenMethod)
        else if(key==="profile")chosenProfile=rotate(profiles.map(p=>p.id),chosenProfile)
        else if(key==="group")group=rotate(groups.map(g=>g.uid),group)
        else if(page==="proton")options.manager.adjust(key,step)
        else if(section===2)route.adjust(key,step)
        else if(section===3 || section===4)options.adjust(key,step)
        else if(section===5)art.adjust(key,step)
        focusById(key)
    }
    function pick(control) {
        if(!control?.browse || picking)return
        picking=control
    }
    function setField(field,path) {
        field.text=path
        if(field===executable && !managingLibrary && manual) {
            if(/\.exe$/i.test(path))options.chooseWindowsRuntime()
            else options.runtime="native"
            if(!titleText.trim() && path)nameField.text=path.split("/").pop().replace(/\.(exe|AppImage|sh)$/i,"").slice(0,180)
        }
        failed=false
        errorText=""
        focusControl(field)
    }
    function endPick(path) {
        const field=picking
        if(!field)return
        picking=null
        if(!existing && !path && !titleText && !executable.text && !folder.text && !category.text && !args.text && !environment.text && !application.text) {
            const old=emulation
            emulation=false
            if(!hasChanges){stack=[];go("newGame");return}
            emulation=old
        }
        if(path)setField(field,path)
        else focusControl(field)
    }
    function openScreenshot(index) {
        if(!galleryImages.length)return
        galleryOpen=true
        gallery.item.show(index)
        gallery.item.forceActiveFocus()
    }
    function navigate(button) {
        if(galleryOpen){gallery.item?.navigate(button);return}
        if(picking){picker.item?.navigate(button);return}
        if(writing){writer.item?.navigate(button);return}
        menu.navigate(button)
    }
    onVisibleChanged:if(!visible) {
        galleryOpen=false
        writing=picking=null
        options.manager.stop()
    }
    GameSheet {
        id:menu
        anchors.fill:parent
        visible:!root.writing
        enabled:!root.writing && !root.picking && !root.galleryOpen
        busy:root.busy
        full:true
        cinematic:!root.bindingPage && root.page!=="routing"
        consoleSettings:!cinematic
        atmosphere:consoleSettings?GameImages.landscape(root.game,true):""
        leadingDecision:root.page==="missingProton" || (root.page==="proton" && options.manager.decision)
        decisionProgress:leadingDecision && options.manager.busy && options.manager.stage!=="list"?options.manager.progress/100:-1
        centered:root.page==="recordKeys" || leadingDecision
        captureKey:root.page==="recordKeys"?root.recordShortcut:null
        visualFraction:root.bindingPage?.132:.21
        readonly property bool showCover:!centered && options.coverPage && !simple && !!root.game?.cover && !!root.game?.image
        readonly property bool showLimit:options.performancePage && options.gamescope && options.limit>0
        feature:root.bindingPage && !centered?bindingMark:showCover?poster:showLimit?budget:null
        Component {
            id:poster
            Item {
                GameArt {height:parent.height;width:Math.round(height*2/3);portrait:true;game:root.game}
            }
        }
        Component {
            id:budget
            GameFrameBudget {limit:options.limit;limits:options.limits;unit:menu.unit}
        }
        Component {
            id:bindingMark
            GamePadGlyph {
                unit:menu.unit*.85
                device:root.pad
                code:route.mark(root.shownInput)
                caption:code<0?route.brief(root.shownInput):""
            }
        }
        edgeShade:.71
        sceneMass:.91
        artworkTop:root.page==="menu"?.214:.197
        artworkHeight:showCover?.247:showLimit?.204:root.page==="menu"?.223:root.padPage?.284:root.page==="routing"?.21:.154
        artworkWidth:showLimit?.301:root.page==="menu"?.291:root.padPage?.264:.236
        statusIcon:root.cloudOnly ? "cloud" : root.page==="menu" && root.game?.installed ? "drive" : root.game?"game":""
        columnFraction:.487
        breadcrumb:I18n.tr(root.page==="menu" || root.page==="newGame"?"Library":"Game preferences")
        statusText:root.page==="menu" && root.cloudOnly ? root.services.join("  ·  ") : root.page==="menu" && root.game?.installed?I18n.tr("On this device"):root.titleText
        artwork:simple || feature?"":root.artwork
        landscape:!cinematic ? "" : !root.game ? GameImages.libraryScene : root.padPage || options.performancePage ? GameImages.landscape(root.game,true) : GameImages.landscape(root.artPreview || root.game)
        symbol:root.page==="missingProton"?"package":leadingDecision?options.manager.icon:centered?"keyboard":root.page==="newGame"?"grid":root.section===2?"game":"settings"
        title:root.heading
        description:root.description()
        rows:root.rows()
        readonly property bool canEdit:(options.subpage || ["section","menu","online","map","arguments","env"].includes(root.page)) && !root.working && !entries.moving
        reorderMode:entries.moving
        onMoveSelection:delta=>entries.move(delta)
        shortcut:!canEdit?"":entries.active?(selected?.position!==undefined?I18n.tr("Remove"):""):
                 selected?.control?.browse?I18n.tr("Edit as text"):root.hasChanges?I18n.tr("Restore"):""
        secondaryShortcut:canEdit?I18n.tr("Save"):""
        accept:entries.moving?I18n.tr("Done"):root.page==="recordKeys"?selected?.label || "":root.page==="about"?I18n.tr("Back"):selected?.control?.browse?I18n.tr("Browse"):I18n.tr("Select")
        onShortcutPressed:{
            if(entries.active)entries.remove()
            else if(selected?.control?.browse)root.writing=selected.control
            else if(root.hasChanges)root.open("restore")
        }
        onSecondaryPressed:root.requestSave()
        onMore:root.requestSave()
        onDismissed:root.back()
        onChoose:(key,delta)=>root.adjust(key,delta)
        onShoulder:next=>root.step(next)
    }
    Loader {
        id:writer
        anchors.fill:parent
        active:root.visible && !!root.writing
        focus:active
        sourceComponent:GameTextEntry {
            readonly property var draft:root.writing
            cinematic:!!root.game
            context:I18n.tr("Game preferences")
            scene:GameImages.landscape(root.artPreview || root.game)
            wordmark:root.artwork
            gameName:root.game?.name || ""
            fieldIcon:draft?.glyph || "edit"
            acceptLabel:I18n.tr(draft?.kind==="name"?"Next":"Save")
            title:draft?.label || ""
            initial:draft?.text || ""
            placeholder:draft?.hint || ""
            limit:draft?.maximumLength || 4096
            multiline:!!draft?.multiline
            allowEmpty:!draft?.kind || multiline || (draft.kind==="value" && entries.variables)
            keepWhitespace:multiline || draft?.kind==="value"
            validationError:entries.problem(draft,value)
            onAccepted:text=>{
                const field=draft
                root.writing=null
                if(field?.kind)entries.accept(field,text)
                else if(field)root.setField(field,text)
            }
            onCanceled:{root.writing=null;Qt.callLater(root.restoreFocus)}
        }
    }
    Loader {
        id:picker
        active:root.visible && !!root.picking
        anchors.fill:parent
        focus:active
        sourceComponent:ControllerFilePicker {
            readonly property string type:root.picking?.picker || ""
            consoleMode:true
            backdrop:GameImages.landscape(root.game) || GameImages.libraryScene
            kind:type==="folder"?"folder":"file"
            title:root.picking?.label || ""
            initial:root.picking?.text || ""
            filters:type==="video"?["*.webm","*.mp4","*.m4v"]:type==="image"?["*.jpeg","*.jpg","*.webp","*.png","*.avif"]:
                    type==="wine"?["wine","wine64"]:["*"]
            onCanceled:root.endPick("")
            onAccepted:path=>root.endPick(path)
        }
    }
    Loader {
        id:gallery
        active:root.galleryOpen
        anchors.fill:parent
        focus:active
        sourceComponent:GameGallery {
            images:root.galleryImages
            title:root.game?.name || ""
            onDismissed:{root.galleryOpen=false;root.focusById("gallery")}
        }
    }
}
