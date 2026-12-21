pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// Keep the settings index and the visible rows together. The index contains
// translated labels, never account names, device identifiers or file paths.
QtObject {
    id:catalog
    required property var panel
    readonly property var prefs:panel.prefs
    readonly property var host:panel.host
    readonly property var selected:panel.menu.selected
    readonly property string section:panel.section
    readonly property var category:categories.find(row=>row.id===section)
    readonly property var categories:[
        {id:"pad",icon:"game",label:I18n.tr("Controllers and players"),disabled:panel.playing,
         description:I18n.tr("Connect controllers, change player order and customize buttons.")},
        {id:"display",icon:"monitor",label:I18n.tr("Display and sound"),
         description:I18n.tr("Choose your screen, speakers, microphone and music equalizer.")},
        {id:"appearance",icon:"image",label:I18n.tr("Personalization"),
         description:I18n.tr("Choose game backgrounds, logos and video previews.")},
        {id:"access",icon:"text",label:I18n.tr("Accessibility"),
         description:I18n.tr("Adjust text, motion, vibration and controller shortcuts.")},
        {id:"connectivity",icon:"wifi",label:I18n.tr("Network and devices"),
         description:I18n.tr("Manage connections, headphones and nearby devices.")},
        {id:"library",icon:"grid",label:I18n.tr("Library and downloads"),
         description:I18n.tr("Connect stores and manage games and background downloads.")},
        {id:"streaming",icon:"cloud",label:I18n.tr("Cloud gaming"),
         description:I18n.tr("Connect your accounts and adjust streaming quality, controls and audio.")},
        {id:"events",icon:"bell",label:I18n.tr("Captures and notifications"),
         description:I18n.tr("Choose which alerts to show during play and set up game clips.")},
        {id:"community",icon:"user",label:I18n.tr("Profile and privacy"),
         description:I18n.tr("Manage profiles, privacy and friends.")},
        {id:"system",icon:"sliders",label:I18n.tr("System"),
         description:I18n.tr("Customize startup, shortcuts and the game panel.")},
        {id:"exit",icon:"log-out",label:I18n.tr("Exit QuickGaming"),
         description:I18n.tr("Return to the desktop with your previous performance settings.")}
    ]
    readonly property string title:category?.label || I18n.tr(({tv:"Play on TV",tvConfirm:"Forget all TVs?",clear:"Clear cache",results:"Search results",
        language:"Language and region",prompts:"On-screen buttons",keyboard:"On-screen keyboard",
        notices:"Game notifications",performance:"Session status",libraryStatus:"Library diagnostics"})[section] || "Console settings")
    readonly property string icon:category?.icon || (section==="results"?"search":section==="libraryStatus"?"info":section==="clear"?"trash":
        section==="notices"?"bell":section==="performance"?"cpu":section==="language"?"globe":
        section==="keyboard"?"keyboard":section==="prompts"?"game":selected?.icon || "settings")
    function deviceTitle(key) {
        return key==="wifi"?"Wi-Fi":key==="bluetooth"?"Bluetooth":I18n.tr(key==="microphone"?"Microphone":"Sound")
    }
    function toggle(id,name,preference,icon="") {
        return GamePresentation.toggle(id,name,preference,icon)
    }
    function seconds(ms) {
        return Number(ms/1000).toLocaleString(Qt.locale(I18n.localeName),"f",ms%1000?1:0)+" s"
    }
    function info(id,label,icon,value) {
        return {id:id,label:I18n.tr(label),icon:icon,value:String(value),disabled:true,terminal:true}
    }
    function onOff(enabled) {return I18n.tr(enabled?"On":"Off")}
    function list(key) {
        switch(key) {
        case "display": {
            const screen=panel.output
            const rows=[{id:"screen",label:I18n.tr("Main display"),icon:"monitor",value:prefs.gamingMonitor || I18n.tr("Active display")},
                {id:"resolution",label:I18n.tr("Resolution"),icon:"layout",disabled:panel.playing || !screen},
                {id:"frequency",label:I18n.tr("Refresh rate"),icon:"clock",disabled:panel.playing || !screen}]
            rows.push({id:"safe",label:I18n.tr("Adjust TV screen"),value:GamePresentation.percent+"%",icon:"crosshair"})
            if(BrightnessController.available)rows.push({id:"brightness",icon:"sun",label:I18n.tr("Brightness"),
                value:Math.round(BrightnessController.value*100)+"%",stepper:true})
            rows.push({id:"sound",icon:"volume-2",label:I18n.tr("Sound"),value:panel.sink ? panel.outputName(panel.sink):""},
                {id:"microphone",icon:"mic",label:I18n.tr("Microphone")},
                {id:"equalizer",icon:"headphones",label:I18n.tr("Equalizer")})
            return rows
        }
        case "appearance": {
            const rows=[toggle("art","Use game artwork as background","gamingBackdrop","image"),
                toggle("logo","Use game logos","gamingLogo","text"),
                toggle("galleryArt","Screenshot gallery","gamingGallery","grid"),
                toggle("video","Play silent previews","gamingVideos","play")]
            if(prefs.gamingVideos)rows.push({id:"delay",label:I18n.tr("Start after"),stepper:true,icon:"clock",
                value:seconds(prefs.gamingPreviewDelay)},toggle("loop","Repeat preview","gamingLoop","repeat"))
            rows.push(toggle("launch","Game launch screen","gamingOpening","game"),
                {id:"customize",label:I18n.tr("Customize game panel"),icon:"sliders"},
                {id:"prompts",label:I18n.tr("On-screen buttons"),icon:"game",value:GamePresentation.style(prefs.gamingPromptFamily)})
            return rows
        }
        case "library":
            return [{id:"accounts",shop:"accounts",icon:"user",label:I18n.tr("Store libraries")},
                {id:"sources",shop:"sources",icon:"globe",label:I18n.tr("Download sources")},
                {id:"priority",shop:"priority",icon:"list",label:I18n.tr("Origin order")},
                {id:"storage",shop:"disk",icon:"folder",label:I18n.tr("Storage")},
                {id:"preferences",shop:"preferences",icon:"download",label:I18n.tr("Download settings")},
                {id:"refresh",label:I18n.tr("Find installed games"),icon:"refresh-cw",disabled:panel.library.busy,
                 value:panel.library.busy ? I18n.tr("Loading…"):panel.library.failed ? I18n.tr("Try again"):String(panel.library.games.length),terminal:true},
                {id:"density",icon:"layout",label:I18n.tr("Cover size"),stepper:true,value:I18n.tr(["Small","Medium","Large"][prefs.gamingDensity] || "Medium")},
                toggle("posters","Posters","gamingPosters","grid"),
                {id:"clear",icon:"image",label:I18n.tr(panel.failed?"Try again":"Artwork cache"),disabled:!panel.failed && panel.count<=0,
                 value:panel.failed?"":panel.bytes<0 ? I18n.tr("Loading…"):Number(panel.bytes/1048576).toLocaleString(Qt.locale(I18n.localeName),"f",1)+" MiB"},
                toggle("web","Automatic artwork from Steam","gamingOnline","cloud"),
                {id:"libraryStatus",icon:"info",label:I18n.tr("Library diagnostics")}]
        case "clear":
            return [{id:"cancel",label:I18n.tr("Cancel")},{id:"confirm",label:I18n.tr("Clear cache")}]
        case "tvConfirm":
            return [{id:"tvCancel",label:I18n.tr("Cancel"),icon:"back"},
                {id:"tvReset",label:I18n.tr("Forget all TVs"),icon:"trash"}]
        case "tv": {
            const state=panel.tvState
            const rows=[{id:"tvPower",label:I18n.tr(state.active?"Stop streaming":"Start streaming"),icon:"monitor"}]
            if(state.active) {
                rows.push(info("tvHost","Computer","wifi",state.address || "—"))
                rows.push({id:"tvCode",label:I18n.tr("Moonlight PIN"),icon:"game",stepper:true,
                    value:panel.tvPin.split("").join("  ")})
                rows.push({id:"tvPair",label:I18n.tr("Pair Device"),icon:"check"})
                if(state.clients)rows.push({id:"tvForget",label:I18n.tr("Forget all TVs"),icon:"trash",value:String(state.clients)})
            }
            rows.push({id:"tvAuto",label:I18n.tr("Remote Server"),icon:"wifi",value:onOff(state.enabled)})
            rows.push({id:"tvMode",label:I18n.tr("Remote Control"),icon:"game",stepper:true,value:I18n.tr(["Full Control","View Only","Keyboard Only","Mouse Only","Gamepads Only","Keyboard and Mouse"][state.options?.mode || 0])})
            return rows
        }
        case "connectivity":
            return [{id:"wifi",label:"Wi-Fi",icon:"wifi",value:NetworkManager.active?.ssid || onOff(NetworkManager.wifiEnabled)},
                {id:"tv",label:I18n.tr("Remote Play"),icon:"monitor"},
                {id:"bluetooth",label:"Bluetooth",icon:"bluetooth",value:onOff(BluetoothState.enabled)},
                {id:"pad",label:I18n.tr("Controllers and players"),icon:"game",disabled:panel.playing,value:String(Controllers.devices.length)}]
        case "access": {
            const noPad=!panel.pad || panel.playing
            return [{id:"size",label:I18n.tr("Text size"),icon:"text",stepper:true,value:Math.round(prefs.textScale*100)+"%"},
                toggle("contrast","Increase Contrast","increaseContrast","eye"),
                toggle("reduce","Reduce Motion","reduceMotion","play"),
                toggle("solid","Reduce Transparency","reduceTransparency","layout"),
                {id:"hand",label:I18n.tr("Confirm, hold and repeat"),icon:"game",inspect:"access",disabled:noPad},
                {id:"keyboard",label:I18n.tr("On-screen keyboard"),icon:"keyboard"},
                {id:"navigation",label:I18n.tr("Stick navigation"),icon:"sliders",inspect:"navigation",disabled:noPad},
                {id:"vibration",label:I18n.tr("Mute all vibration"),icon:"bell-off",toggle:Controllers.muted,disabled:!Controllers.connected}]
        }
        case "events":
            return [{id:"recording",label:I18n.tr("Replay and recording"),icon:"video",value:host.capture.period(host.capture.duration)},
                {id:"gallery",label:I18n.tr("Game clips"),icon:"image"},
                toggle("alerts","Show game notifications","gamingAlerts","bell"),
                {id:"notices",label:I18n.tr("Game notifications"),icon:"sliders"},
                toggle("activities","Show controller activity during games","gameActivities","game")]
        case "notices":
            return [toggle("desktop","App notifications","gamingNoticeDesktop","bell"),
                toggle("messages","Messages and friend requests","gamingNoticeContacts","message-circle"),
                toggle("awards","Achievements","gamingNoticeAwards","award"),
                toggle("downloads","Downloads","gamingNoticeTransfers","download"),
                {id:"duration",label:I18n.tr("Display time"),icon:"clock",stepper:true,value:seconds(prefs.gamingNoticeDuration)},
                {id:"corner",label:I18n.tr("Position on screen"),icon:"monitor",stepper:true,
                    value:I18n.tr(["Top right","Top left","Bottom right","Bottom left"][prefs.gamingNoticePosition] || "Top right")}]
        case "community":
            return [{id:"me",label:I18n.tr("My profile"),icon:"user",social:"me",value:host.community.person.name || ""},
                {id:"profiles",label:I18n.tr("Profiles"),icon:"users",social:"profiles"},
                {id:"privacy",label:I18n.tr("Privacy"),icon:"shield",social:"privacy"},
                {id:"friends",label:I18n.tr("Friends"),icon:"users",social:"home"},
                {id:"blocked",label:I18n.tr("Blocked"),icon:"user-x",social:"blocked"}]
        case "system":
            return [toggle("guide","Hold Guide to open QuickGaming","gamingGuide","game"),
                {id:"customize",label:I18n.tr("Customize game panel"),icon:"sliders"},
                {id:"performance",label:I18n.tr("Session status"),icon:"cpu"},
                {id:"language",label:I18n.tr("Language and region"),icon:"globe",value:GamePresentation.language(I18n.lang)},
                {id:"exit",label:I18n.tr("Exit QuickGaming"),icon:"log-out"}]
        case "prompts":
            return GamePresentation.promptRows()
        case "language": {
            const locale=ShellConfig.options.general.language || "auto"
            return GamePresentation.languages.map(lang=>({
                id:"locale."+lang,label:GamePresentation.language(lang),locale:lang,terminal:true,
                icon:lang===locale?"check":"globe",value:lang===locale?I18n.tr("In use"):""
            })).concat([{id:"clock",label:I18n.tr("Clock"),icon:"clock",stepper:true,value:I18n.tr(prefs.gamingClock12?"12 hours":"24 hours")},
                {id:"keyboard",label:I18n.tr("Keyboard"),icon:"keyboard"}])
        }
        case "keyboard":
            return GamePresentation.keyboardRows()
        case "libraryStatus": {
            const library=panel.library
            return [info("config","Game settings","sliders",I18n.tr(library.configurationAvailable?"Available":"Unavailable")),
                info("history","Favorites and history","heart",I18n.tr(library.historyAvailable?"Available":"Unavailable")),
                info("titles","Library","grid",library.failed?"—":library.games.filter(g=>!g.media && !g.hidden).length),
                {id:"refresh",label:I18n.tr(library.busy?"Loading…":"Find installed games"),icon:"refresh-cw",disabled:library.busy,terminal:true},
                {id:"cancel",label:I18n.tr("Back"),icon:"back",terminal:true}]
        }
        case "performance":
            return [info("protected","Window isolation","shield",onOff(host.session.protectedView)),
                info("boost","Performance request","cpu",onOff(host.session.boost)),
                info("manager","Controller service","game",onOff(Controllers.connected)),
                info("games","Running games","play",host.running.games.length),
                info("active","Downloads","download",host.commerce.working.length),
                {id:"cancel",label:I18n.tr("Back"),icon:"back",terminal:true}]
        default:return []
        }
    }

    function terms(value) {
        return value.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[-‐‑–]/g," ").trim()
    }
    function results() {
        const words=terms(panel.query).split(/\s+/).filter(Boolean)
        const rows=[]
        for(const cat of categories) {
            if(cat.disabled || cat.id==="exit")continue
            if(words.every(w=>terms(cat.label).includes(w)))rows.push({
                id:cat.id,option:cat.id,target:cat.id==="pad"?"":cat.id,label:cat.label,icon:cat.icon})
            if(cat.id==="pad")continue
            const options=cat.id==="streaming"?panel.library.cloud.searchOptions():list(cat.id)
            for(const opt of options) {
                if(opt.disabled || ["pad","exit"].includes(opt.id))continue
                const text=terms(opt.label)
                if(words.every(w=>text.includes(w)))rows.push({
                    id:cat.id+"."+opt.id,option:opt.id,target:cat.id,label:opt.label,detail:cat.label,icon:opt.icon || cat.icon})
            }
        }
        for(const [target,title] of [["notices","Game notifications"],["keyboard","On-screen keyboard"],["language","Language and region"],["prompts","On-screen buttons"]]){
            for(const opt of list(target))if(words.every(w=>terms(opt.label).includes(w)))rows.push({
                id:target+"."+opt.id,option:opt.id,target,label:opt.label,detail:I18n.tr(title),icon:opt.icon})
        }
        // A query such as “repe” should find Repetición before a label
        // that contains the same letters in the middle, in any language.
        function rank(row) {
            const label=terms(row.label)
            return label===words.join(" ")?0:label.startsWith(words[0] || "")?1:2
        }
        rows.sort((a,b)=>rank(a)-rank(b))
        return rows.length ? rows:[{id:"search",label:I18n.tr("Search again"),icon:"search"}]
    }
    readonly property var options:!section ? categories:section==="results"?results():list(section)
    readonly property string help:{
        const key=selected?.id
        if(section==="tvConfirm")return I18n.tr("Disconnect all TVs and require a new PIN next time.")
        if(section==="tv"){
            if(panel.tvBusy)return I18n.tr("Connecting to the streaming service…")
            if(panel.tvState.error==="input")return I18n.tr("Controller access unavailable. Check /dev/uinput and sign in again.")
            if(panel.tvState.error==="pin")return I18n.tr("Request a new PIN on one TV and try again.")
            if(panel.tvState.error)return I18n.tr("Check screen capture and close any other Sunshine server.")
            if(key==="tvAuto")return I18n.tr("Starts after graphical login. Turn off to stop sharing.")
            if(key==="tvMode")return I18n.tr("Changes restart the stream for all devices.")
            if(panel.tvState.paired)return I18n.tr("TV paired. Select QuickGaming in Moonlight.")
            if(key==="tvCode")return I18n.tr("Left and right change the digit. Confirm to advance or go back to correct it.")
            if(panel.tvState.active)return I18n.tr("Select this PC in Moonlight. Already paired? Open QuickGaming on your TV. Otherwise enter the PIN shown there.")
        }
        if(section==="tv" || key==="tv")return I18n.tr("Use Moonlight on your phone, TV or computer. Connect multiple controllers on a supported client.")
        if(!section)return selected?.description || ""
        if(section==="results")return (key==="search" ? I18n.tr("No matching settings")+"\n":"")+"“"+panel.query+"”"
        if(section==="clear" || key==="clear")return I18n.tr("Up to 256 MiB. Clearing removes downloaded images and previews. Your game files, local artwork and settings stay intact.")
        if(key==="web")return I18n.tr("Send only the selected Steam App ID and language. Manual downloads remain available when off.")
        if(key==="guide")return I18n.tr("On the desktop, hold Xbox, PS or Home for a moment.")
        if(section==="prompts" || key==="prompts")return I18n.tr("Follow your controller or choose a button style. This does not change your bindings.")
        if(key==="clock")return I18n.tr("Use this format throughout QuickGaming.")
        if(section==="language" && selected?.locale)return I18n.tr("Changing the language also applies to the Quickintosh desktop. Games can use their own settings.")
        if(section==="keyboard" || key==="keyboard")return key==="repeatDelete"?I18n.tr("This also applies to the desktop keyboard."):
            I18n.tr("Type with the D-pad or stick. Passwords keep the case you choose.")
        if(key==="resolution" || key==="frequency")return I18n.tr("Check the picture before you confirm. Changes also apply to the desktop.")
        if(key==="safe")return I18n.tr("Keep the edges of QuickGaming visible on your TV. This does not resize games.")
        if(key==="screen")return I18n.tr("Applies the next time you enter QuickGaming.")
        if(key==="equalizer")return I18n.tr("The equalizer applies to music played by QuickGaming.")
        if(key==="recording")return I18n.tr("Enable replay from the game panel. Set its duration and recording quality here.")
        if(key==="alerts" || section==="notices")return prefs.gamingAlerts?I18n.tr("Show the sender during play. The panel keeps the full history."):
            I18n.tr("In-game alerts are off. You can still choose what will appear when you turn them on.")
        if(section==="libraryStatus"){
            if(!panel.library.configurationAvailable)return I18n.tr("Check games.json before launching games. Your library settings could not be read.")
            if(!panel.library.historyAvailable)return I18n.tr("Favorites and recent games are unavailable. Your file has been preserved.")
            return I18n.tr(panel.library.failed?"Check your library settings. No changes have been made.":"Refresh the library after installing a game or connecting a store.")
        }
        if(section==="performance")return I18n.tr("The desktop settings are restored when you exit QuickGaming.")
        if(section==="library")return I18n.tr("Games from your own stores come first. You can choose another available source.")
        if(key==="video" && prefs.reduceMotion)return I18n.tr("Previews are paused while Reduce Motion is on.")
        if(key==="art" && (prefs.increaseContrast || prefs.reduceTransparency))return I18n.tr("Backgrounds are off with your accessibility settings.")
        return category?.description || ""
    }
}
