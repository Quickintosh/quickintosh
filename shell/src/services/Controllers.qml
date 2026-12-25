pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: root
    property bool enabled: false
    property bool locked: true
    // Only the active QuickGaming surface supplies a console presentation.
    property var consolePanel: null
    property bool settingsClient: false
    property bool settingsFocused: false
    property bool inspecting: false
    property string page: ""
    property bool gameWindowReady: false
    onGameWindowReadyChanged: if(!gameWindowReady && page==="overlay" && !directSection)popPage()
    property string directSection: ""
    // There are only three gaming surfaces. Keeping the parent mounted while
    // drilling in preserves focus, filters, and unsaved edits without reloading.
    property var pageTrail: []
    property int requestedDevice: 0
    property bool setupRequested:false
    property string requestedSection:""
    property var backendDevices: []
    readonly property string prefix: status.prefix || localPrefix
    readonly property string localPrefix: String(Math.random())+Date.now()
    readonly property var registry: ControllerPower.resolve(backendDevices,prefix)
    readonly property var devices: registry.pads
    readonly property var accessories: registry.accessories
    // A snapshot can change battery or profile without affecting membership.
    // Keep the same QML delegates (and their focus) until a device is removed.
    readonly property ListModel playerRows: ListModel {}
    function updatePlayerRows() {
        const ids=devices.slice().sort((a,b)=>a.player-b.player).map(d=>d.id)
        for(let i=playerRows.count-1;i>=0;i--)
            if(!ids.includes(playerRows.get(i).padId))playerRows.remove(i)
        for(let row=0;row<ids.length;row++) {
            let found=row
            while(found<playerRows.count && playerRows.get(found).padId!==ids[row])found++
            if(found===playerRows.count)playerRows.insert(row,{padId:ids[row]})
            else if(found!==row)playerRows.move(found,row,1)
        }
    }
    onDevicesChanged:if(playerRows)updatePlayerRows()
    readonly property var primary: devices.find(p=>p.player===1) || devices[0] || null
    property var profiles: []
    property var history: []
    property bool logging: false
    property bool muted: false
    property bool storageReady: true
    property int preview: 0
    property var status: ({})
    property var axes: []
    property var physicalAxes: []
    property var calibratedAxes: []
    property var adjusted: []
    property var gyro: []
    property double gyroFrame:0
    property double accelFrame:0
    signal gyroSample(var values)
    signal accelSample(var values)
    property var accel: []
    property var touch: []
    property var hats: []
    property string method: "controller"
    property string desktopArea: ""
    property string quickMenu: ""
    property var surfaces: []
    property bool externalGame: false
    property bool uncertainHandoff: false
    property bool launchPending: false
    readonly property var activeScope: {
        let best=null
        for(const item of surfaces) {
            if(item && item.active && item.scope && (!best || item.priority>=best.priority)) best=item
        }
        return best
    }
    readonly property bool surfaceFocused: !!activeScope && !page && !quickMenu
    readonly property bool externalSettings: !settingsClient && applicationId.toLowerCase()==="org.quickintosh.settings"
    readonly property bool protectedGame: !!gameId || externalGame || uncertainHandoff || launchPending
    function registerScope(item) {
        surfaces=surfaces.filter(s=>s && s!==item).concat([item])
    }
    function unregisterScope(item) {
        surfaces=surfaces.filter(s=>s && s!==item)
    }
    function leaveDesktop() {
        desktopArea=""
        quickMenu=""
    }
    function quickAllowed(d) {
        return !!d && !d.conflict && !d.steam && !busy && !locked && !protectedGame &&
            !settingsClient && !preview && ["observe","navigate","shortcuts"].includes(route)
    }
    function canIdentify(d) {
        return supportsFeedback(d) && d.rumble && !muted && masterVibration>0 && d.vibration>0
    }
    function identify(d) {
        if (quickAllowed(d) && canIdentify(d)) send({type:"quick",id:d.id,identify:true})
    }
    function quickProfile(d,index) {
        if(quickAllowed(d) && index>=0 && index<=profiles.length)
            send({type:"named",action:"select",id:d.id,profile:index ? profiles[index-1].id : ""})
    }
    function nextProfile() {
        if(!deviceId || !profiles.length || locked || busy || protectedGame && !exclusive) return
        const next=(profiles.findIndex(item=>item.id===pad.profile)+1)%profiles.length
        namedAction("select",{profile:profiles[next].id})
    }
    property bool waitingForGame:false
    function dispatch(code,player) {
        if(waitingForGame && !locked && enabled && !busy) {
            if([0,1,11,12,13,14].includes(code))action(code,player)
            return
        }
        if(locked || !enabled || busy || overlayBlocked) return
        method="controller"
        if(quickMenu) { menuAction(code);return }
        if(code===110) { nextProfile();return }
        if(code>=114 && code<=120) {
            if(preview || controlPage || launchPending)return
            if(code===119 && !page && activeScope?.owner) {
                const node=activeScope.navigator.current
                if(!activeScope.field && (node instanceof TextInput || node instanceof TextEdit))
                    activeScope.edit(node)
                return
            }
            gamingAction(code)
            return
        }
        if(code>=104) { systemAction(code);return }
        if(page) { action(code,player);return }
        if(!desktop) return
        if(code===5) { systemAction(5);return }
        if(surfaceFocused) activeScope.navigate(code)
    }
    signal menuAction(int code)
    signal destination(string name)
    signal controllerSettingsRequested(string destination)
    signal quickGamingRequested()
    signal gamingAction(int code)
    signal revealIsland()
    signal showSwitcher(bool individual)
    property bool typing: false
    readonly property bool editingText: typing || (!!activeScope && !!activeScope.field)
    property string gameId: ""
    property string gameProfile: ""
    property bool managed: false
    property bool exclusive: false
    // Streaming clients acknowledge that they stopped forwarding inputs.
    // Never borrow InputPlumber ownership or grant access to a local game.
    property bool streamMenu:false
    readonly property bool streamingNavigation:streamMenu && !!gameId && !managed && !launchPending &&
        !settingsClient && (page==="overlay" || page==="library")
    // Opening the controls sheet from Games must keep both the active
    // profile and the destination of a "Controller in this mode" rule.
    readonly property string profileContext: gameId || externalGame || page==="library" ||
        page==="overlay" || pageTrail.includes("library") || pageTrail.includes("overlay") ? "gaming" : "desktop"
    property string requestedContext:""
    onProfileContextChanged: Qt.callLater(syncContext)
    function syncContext() {
        if(!busy && requestedContext!==profileContext) sync()
    }
    readonly property bool overlayBlocked: protectedGame && !exclusive && !streamingNavigation
    property bool internalCursor: SettingsPreferences.accessibility.controllerCursor
    signal cursor(real dx,real dy)
    signal changeOverlay(bool enabled)
    property string applicationId: ""
    readonly property string accent: String(Theme.accent).slice(-6)
    function sendAccent() {
        if(enabled && !locked && !settingsClient && manager.running && connected && /^[a-fA-F0-9]{6}$/.test(accent))
            send({type:"accent",color:"#"+accent})
    }
    onAccentChanged:sendAccent()
    property string currentTitle: ""
    property var pressed: ({})
    property int selected: -1
    property int captain: -1
    property string remote: ""
    property bool busy: false
    property bool requested: false
    property string lastFailure: ""
    property bool panelAxes:false
    property bool listeningForInput:false
    property var recordedButtons:({})
    property int axisHeld:-1
    onPanelAxesChanged: {
        axisHeld=-1
        if(repeatTest.axis) repeatTest.cancel()
        if(route==="test" && remote==="test" && !busy && !locked)
            send({type:"panelAxes",enabled:panelAxes})
    }
    function panelPress(key,device) {
        // Keep a stable way out of the editor even when the profile being
        // inspected disables every other binding. Preview uses the old pair.
        const code=key<2 && device?.swap && !preview ? 1-key : key
        rawMove(code)
    }
    function startRepeat(code,axis) {
        if((code<11 || code>14) && (code!==2 || !editingText || !SettingsPreferences.accessibility.controllerDelete)) return
        repeatTest.axis=axis
        repeatTest.started=Date.now()
        repeatTest.direction=code
        repeatTest.schedule((driver || pad)?.repeatDelay || 380)
    }
    function eligible(d) {return !!d && !d.steam && d.mapped!==false && !d.conflict}
    readonly property var driver: devices.find(p=>p.id===captain) || null
    readonly property var inspected: devices.find(p=>p.id===selected) || null
    readonly property var pad: (controlPage || page==="overlay" ? inspected : null) ||
        driver || devices.find(p=>eligible(p)) || inspected || devices[0] || null
    readonly property int deviceId: pad?.id || 0
    readonly property bool connected: channel.connected
    readonly property bool desktop: SettingsPreferences.accessibility.controllerNavigation
    // This shortcut does not enable desktop navigation or claim the test route.
    readonly property bool guideShortcut: manager.running && SettingsPreferences.accessibility.gamingGuide &&
        !settingsClient && !externalSettings && !locked && !launchPending && !managed && !exclusive && !page && !quickMenu
    onGuideShortcutChanged: Qt.callLater(syncContextShortcut)
    function syncContextShortcut() {
        if(!busy && !settingsClient && guideSent!==guideShortcut)sync()
    }
    property bool guideSent: false
    readonly property bool controlPage: page==="controllers" || settingsClient && inspecting && settingsFocused
    readonly property bool navigation: page==="library" || page==="overlay" || !!quickMenu ||
        (!page && desktop && (settingsClient ? settingsFocused : surfaceFocused))
    readonly property string route: locked ? "suspended" : (streamingNavigation || waitingForGame) ? "navigate" : protectedGame ? "direct" :
        controlPage ? "test" : navigation ? "navigate" :
        desktop && !settingsClient && !externalSettings ? "shortcuts" : "observe"
    readonly property var labels: labelsFor(pad)
    signal action(int button,int player)
    signal physicalButton(int button)
    signal rawButton(int button,bool down)
    signal rawMove(int button)
    signal scroll(real value)
    signal accessory(var pad,bool added)
    signal notification(string title,string message,int progress)
    signal feedbackResult(bool ok,bool active,int id)
    signal failure()
    signal returnRequested()
    signal profileSaved(int id,string key,string operation)
    signal profileRule(int id,string scope,string target,string key)
    signal imported()
    signal configured(int id)
    signal exported(string name,var values)
    signal systemAction(int action)
    readonly property var layouts: [
        ["","Automatic",""],["dualshock","DualShock 4","PlayStation"],["dualsense","DualSense","PlayStation"],
        ["edge","DualSense Edge","PlayStation"],["xbox","Xbox Series X|S","Xbox"],["elite","Xbox Elite","Xbox"],
        ["switch","Switch Pro","Nintendo"],["joyLeft","Joy-Con (L)","Nintendo"],["joyRight","Joy-Con (R)","Nintendo"],
        ["joyPair","Joy-Con (L + R)","Nintendo"],["steam","Steam Controller","Steam"],
        ["symmetric","Symmetric","Generic"],["asymmetric","Asymmetric","Generic"],
        ["arcade","Arcade","Arcade"],["wheel","Wheel","Wheel"],["joystick","Joystick","Joystick"],
        ["xbox360","Xbox 360","Xbox"],["xboxOne","Xbox One","Xbox"],["dualshock3","DualShock 3","PlayStation"],
        ["adaptive","Xbox Adaptive Controller","Xbox"],["access","PlayStation Access","PlayStation"],
        ["switch2","Switch 2 Pro","Nintendo"],["gamecube","GameCube","Nintendo"],
        ["gameSirG7","GameSir G7 SE","Xbox"],["ultimate2","8BitDo Ultimate 2 Wireless","Xbox"],
        ["pro2","8BitDo Pro 2","Nintendo"],["f310","Logitech F310","Generic"]
    ]
    function artworkKey(layout) {
        return ({asymmetric:"xbox",switch:"switchPro",f310:"symmetric"})[layout] || layout
    }
    function layoutFor(d,family) {
        const f=family || d?.family || "Generic"
        const exact=layouts.find(row=>row[0] && row[0]===(d?.layout || d?.detectedLayout) &&
            (row[2]===f || (!d?.layout && (d?.hardware===f || !d?.hardware))))
        if(exact) return exact[0]
        const name=(d?.original || d?.name || "").toLowerCase()
        if(f==="PlayStation") return name.includes("edge") ? "edge" : name.includes("access") ? "access" :
            /dualshock ?3|playstation\(r\)3|ps3/.test(name) ? "dualshock3" : /dualshock|ps4/.test(name) ? "dualshock" : "dualsense"
        if(f==="Xbox") return name.includes("elite") ? "elite" : name.includes("adaptive") ? "adaptive" :
            name.includes("360") ? "xbox360" : /xbox[ -]one/.test(name) ? "xboxOne" : "xbox"
        if(f==="Nintendo" && /joy.con/.test(name)) return /left|\(l\)/.test(name) ? "joyLeft" : /right|\(r\)/.test(name) ? "joyRight" : "joyPair"
        return layouts.find(row=>row[2]===f)?.[0] || "symmetric"
    }
    function layoutIndex(d) {
        const custom=d?.layout || (d?.hardware && d.hardware!==d.family ? layoutFor(d) : "")
        return Math.max(0,layouts.findIndex(item=>item[0]===custom))
    }
    function layoutFamily(layout) {
        return layouts.find(item=>item[0]===layout)?.[2] || "Generic"
    }
    readonly property int masterVibration: status.masterVibration ?? 100
    function supportsFeedback(d) {
        return !!(d?.rumble || d?.triggerRumble) && !d.conflict && !d.steam && d.hardware!=="Wheel" && d.family!=="Wheel"
    }
    function labelsFor(device) {
        const layout=device?.layout || device?.detectedLayout
        if(layout==="joyLeft" && !device?.buttons?.includes(11)) return ["←","↓","↑","→"]
        if(layout==="joyRight" && device?.axes?.includes(0) && !device.axes.includes(2))return ["A","X","B","Y"]
        if(!device?.layout && device?.labels?.length===4) return device.labels
        if(layout==="gamecube")return ["A","X","B","Y"]
        if(layout==="wheel")return ["×","○","□","△"]
        if(layout==="f310" || layout==="gameSirG7" || layout==="ultimate2")return ["A","B","X","Y"]
        if(device?.family==="PlayStation") return ["×","○","□","△"]
        if(device?.family==="Nintendo") return ["B","A","Y","X"]
        if(device?.family==="Generic") return ["↓","→","←","↑"]
        return ["A","B","X","Y"]
    }
    function defaultAction(device,b) {
        return b<2 && device?.swap ? 1-b : b===2 ? device?.west ?? 2 : b===3 ? device?.north ?? 3 : b
    }
    // During inspection the manager sends raw buttons. panelPress applies
    // only the A/B swap. Custom shortcuts must never hide a recovery prompt.
    function promptButton(device,action) {
        if(managed && exclusive && page && route==="direct") {
            for(let b=0;b<=15;b++)if(managedAction(b)===action)return b
            return -1
        }
        if(route!=="test")return physicalFor(device,action)
        if(!device)return -1
        const physical=action<2 && device.swap && !preview ? 1-action:action
        return !device.buttons || device.buttons.includes(physical) ? physical:-1
    }
    function physicalFor(device,action) {
        if(!device) return -1
        const buttons=device.buttons || [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14]
        for(const b of buttons) {
            if((device.bindings?.[b]?.tap ?? defaultAction(device,b))===action) return b
        }
        return -1
    }
    // Prompt style can change the printed glyph but not physical mapping,
    // calibration, raw input or assistance during controller inspection.
    readonly property string promptStyle:GameMode.quickGaming && route!=="test" ?
        SettingsPreferences.accessibility.gamingPromptFamily:"auto"
    function promptName(code,device) {
        const style=promptStyle
        return ["Xbox","PlayStation","Nintendo","Generic"].includes(style) && code<=10 ?
            nameFor(code,{family:style}):nameFor(code,device)
    }
    function nameFor(code,device) {
        const d=device || pad
        const layout=d?.layout || d?.detectedLayout
        if(layout==="edge" && (code===21 || code===22))return code===21 ? "Fn L" : "Fn R"
        if(layout==="switch2" && code===21)return "C"
        if((layout==="joyLeft" || layout==="joyRight") && d?.buttons?.includes(0) && d?.axes?.includes(0)) {
            if(code===6) return layout==="joyLeft" ? "−":"+"
            if(code===9 || code===10)return code===9?"SL":"SR"
        }
        const shoulders=layout==="gamecube" ? ["L","Z"] : d?.family==="PlayStation" ? ["L1","R1"] : d?.family==="Nintendo" ? ["L","R"] : ["LB","RB"]
        const keys=layout==="gamecube" ? ["−","⌂","Start"] : layout==="xbox360" || layout==="f310" ? ["Back",layout==="xbox360"?"Xbox":"⌂","Start"] : layout==="dualshock3" ? ["Select","PS","Start"] :
            d?.family==="Nintendo" ? ["−","⌂","+"] : ["−","⌂","☰"]
        return labelsFor(d).concat(keys,["L3","R3"],shoulders,["↑","↓","←","→",
            "★","P1","P2","P3","P4",I18n.tr("Touchpad")])[code] || I18n.tr("Button")+" "+(code+1)
    }
    function triggerName(n,d) {
        if(d?.family==="PlayStation")return n===2?"L2":"R2"
        if(d?.family==="Nintendo")return n===2?"ZL":"ZR"
        return n===2?"LT":"RT"
    }
    function named(id) { return profiles.find(p=>p.id===id)?.name || I18n.tr("Default") }
    ControllerTimer {
        id: exitTest
        onDue: if (root.route==="test" && !root.busy && root.pressed[1]) {
            root.recovered=true
            root.returnRequested()
        }
    }
    ControllerTimer {
        id: repeatTest
        property int direction: -1
        property bool axis:false
        property double started:0
        onDue: {
            if(root.route!=="test" || root.busy || root.preview ||
               (axis ? root.axisHeld!==direction : !root.pressed[direction]) ||
               (direction===2 && (!root.editingText || !SettingsPreferences.accessibility.controllerDelete))) return
            const rate=(root.driver || root.pad)?.repeatRate || 95
            schedule(Date.now()-started>1500 ? Math.max(40,Math.round(rate*2/3)) : rate)
            root.rawMove(direction)
        }
    }
    property bool recovered: false
    onLockedChanged: { if (locked) { page=""; leaveDesktop(); clearInput() } else Qt.callLater(sendAccent) }
    onProtectedGameChanged: if(protectedGame) leaveDesktop()
    onDesktopChanged: if(!desktop) leaveDesktop()
    onPageChanged: {
        if(page!=="overlay")directSection=""
        if(page) quickMenu=""
        else pageTrail=[]
        if(page!=="controllers") {setupRequested=false;requestedDevice=0;requestedSection=""}
    }
    onRouteChanged: { clearInput(); sync() }
    onDeviceIdChanged: {
        clearInput()
        if (route==="test" && deviceId && !busy) send({type:"select",id:deviceId})
    }
    function clearInput() {
        recovered=false
        recordedButtons=({})
        axisHeld=-1
        exitTest.cancel()
        repeatTest.cancel()
        gyroFrame=accelFrame=0
        axes=[]; physicalAxes=[]; calibratedAxes=[]; adjusted=[]; gyro=[]; accel=[]; touch=[]; hats=[]; pressed=({})
    }
    // All external launch paths resolve the foreground before opening any UI.
    // Internal navigation (including the return after a game closes) skips it.
    function openQuickGaming() {
        if (!enabled || locked || settingsClient || launchPending) return
        quickMenu=""
        quickGamingRequested()
    }
    function open(name,section="") {
        if(!enabled || locked) return
        // Launch requests, background processes and the home screen are not games.
        const utility=name==="overlay" && ["inbox","bluetooth"].includes(section) && !protectedGame
        if((name==="overlay" || (overlayBlocked && name)) && !gameWindowReady && !utility)return
        if(managed && gameId && !exclusive && name) {changeOverlay(true);return}
        if (!["library","controllers","overlay",""].includes(name)) return
        if(name==="controllers" && !settingsClient && !GameMode.quickGaming &&
                !page && !protectedGame && !overlayBlocked) {
            quickMenu=""
            const route=requestedDevice ? "controllers:"+requestedDevice+":"+
                (setupRequested ? "setup" : requestedSection || "device") : "controllers"
            requestedDevice=0
            setupRequested=false
            requestedSection=""
            controllerSettingsRequested(route)
            return
        }
        const target=overlayBlocked && name ? "overlay":name
        if(page===target) return
        if(target==="overlay")directSection=utility ? section : ""
        const existing=pageTrail.indexOf(target)
        if(!target || target==="library" || existing!==-1 || overlayBlocked) {
            // Reveal a retained parent before removing it from the stack.
            page=target
            pageTrail=(target && !overlayBlocked && existing>=0) ? pageTrail.slice(0,existing) : []
        } else {
            if(page) pageTrail=pageTrail.concat([page])
            page=target
        }
    }
    function popPage() {
        while(pageTrail.length && pageTrail[pageTrail.length-1]==="overlay" && !gameWindowReady)
            pageTrail=pageTrail.slice(0,-1)
        if(protectedGame || !pageTrail.length) {page="";return}
        open(pageTrail[pageTrail.length-1])
    }
    function inspect(device,setup,section="") {
        if(locked || !enabled || protectedGame) return
        requestedDevice=device?.id || 0
        if(requestedDevice) selected=requestedDevice
        setupRequested=!!setup && !!requestedDevice
        requestedSection=requestedDevice && ["profiles","feedback","advanced","navigation","access","buttons"].includes(section)?section:""
        open("controllers")
    }
    function take(id,previous) {
        if (!devices.some(p=>p.id===id && eligible(p)) || locked || busy || preview) return
        const request={type:"take",id:id}
        if(previous!==undefined)request.previous=Math.max(0,previous)
        send(request)
    }
    function send(msg) {
        if (!connected) return
        msg.version=1
        channel.write(JSON.stringify(msg)+"\n")
        channel.flush()
    }
    function configure(fields,confirm) {
        if (pad && !locked && !busy) send(Object.assign({type:"profile",id:pad.id,preview:!!confirm},fields))
    }
    function device(fields) {
        if (pad && !locked && !busy) send(Object.assign({type:"device",id:pad.id},fields))
    }
    function namedAction(action,fields) {
        if (pad && !locked && !busy) send(Object.assign({type:"named",action:action,id:pad.id},fields || {}))
    }
    function sync() {
        if (!connected || !enabled) return
        if (settingsClient && (locked || route==="observe") && !requested) return
        const desired=settingsClient && locked ? "observe":route
        requested=desired!=="observe"
        requestedContext=profileContext
        busy=false
        guideSent=guideShortcut
        const request={type:"route",route:desired,id:desired==="test"?deviceId:Math.max(0,captain),
            context:profileContext,game:gameId,app:applicationId,profile:gameProfile}
        if(guideSent) request.guide=true
        send(request)
    }
    // The guard has a single verified composite. It reports UI actions,
    // not SDL instance IDs. Do not borrow a profile from a different pad.
    readonly property var managedPad:{
        if(!managed || !exclusive || devices.length!==1)return null
        const d=devices[0]
        if(d.steam || d.mapped===false || d.origin==="HHD" || d.origin==="joycond")return null
        if(d.origin==="InputPlumber" && d.composite)return d
        // Some targets expose only an emulated Xbox/PS device. In this
        // case only an explicit profile selected for this game is certain.
        return gameProfile && gameProfile===d.profile && eligible(d)?d:null
    }
    function managedAction(button) {
        // Guide, accept, back, directions and triggers must stay reachable.
        // A UI direction may originate from an axis rather than a button.
        const standard=button===15?6:button
        if(!managedPad || ![2,3,4,6,7,8,9,10,15].includes(button))return standard
        const rules=managedPad.bindings || {}
        const rule=rules[button]
        if(!rule || Object.keys(rule).length!==1 || !Number.isInteger(rule.tap) ||
           Object.values(rules).some(entry=>entry.with===button))return standard
        // Only terminal QuickGaming actions are meaningful here. A virtual
        // menu, text field or modal must retain its own physical controls.
        if(quickMenu || editingText || preview || rule.tap<114 || rule.tap>120)return standard
        return rule.tap
    }
    function managedInput(button,down) {
        if(locked || !enabled || !managed || !exclusive || !page || !down || !Number.isInteger(button))return
        if(button===5){page="";return}
        if(busy || launchPending || controlPage || preview || route!=="direct" || remote!=="direct")return
        if((button<0 || button>15) && ![101,102,116,119].includes(button))return
        dispatch(managedAction(button),managedPad?.player || pad?.player || 1)
    }
    function read(line) {
        let m
        try { m=JSON.parse(line) } catch (_) { return }
        if (m.version!==1) return
        if (m.devices) {
            let prior=devices, previous=prior.find(p=>p.id===m.changed)
            status=m
            if(!m.logging) history=history.filter(event=>event.button===undefined)
            profiles=m.profiles || []
            muted=!!m.muted
            logging=!!m.logging
            storageReady=m.profileStorage!==false
            if(preview!==(m.preview || 0)) clearInput()
            preview=m.preview || 0
            remote=m.route
            backendDevices=m.devices
            captain=m.navigator || -1
            if(m.type==="navigationChanged") clearInput()
            if(selected>0 && !devices.some(p=>p.id===selected)) selected=-1
            const added=devices.find(p=>p.id===m.changed)
            if (!locked && m.type==="deviceAdded" && added) accessory(added,true)
            if (!locked && m.type==="deviceRemoved" && previous) accessory(previous,false)
            if(m.type==="routingChanged" || m.type==="snapshot") {
                if(remote==="observe") {
                    busy=false
                    if((route!=="observe" || (guideShortcut && m.guide===false)) && enabled && !locked &&
                       (!settingsClient || settingsFocused)) Qt.callLater(sync)
                } else if(m.mine===true) {
                    busy=false
                    if(m.type==="routingChanged" && route==="test" && remote==="test" && panelAxes)
                        send({type:"panelAxes",enabled:true})
                }
                else if(m.mine===false || remote!==route) {
                    requested=false
                    busy=route!=="observe"
                    clearInput()
                }
            }
        }
        if(locked) return
        if(m.type==="profileSaved") profileSaved(m.id,m.profile,m.action)
        if(m.type==="profileRule") profileRule(m.id,m.scope,m.target,m.profile)
        if(m.type==="imported") imported()
        if(m.type==="configured" && m.mine) configured(m.changed)
        if(m.type==="export") exported(m.name,m.values)
        if(m.type==="diagnostics" && m.ok) { history=m.history || []; logging=!!m.logging }
        if(m.type==="feedback")feedbackResult(!!m.ok,!!m.active,m.id || deviceId)
        if(m.type==="busy" || (m.type==="feedback" || m.type==="diagnostics") && !m.ok) {
            if(m.type==="busy") {busy=true;requested=false}
            lastFailure=m.reason || m.type
            if(lastFailure==="storage") send({type:"snapshot"})
            failure()
        }
        if(m.type==="telemetry" && route==="test" && deviceId===m.id) {
            physicalAxes=m.physicalAxes || []
            calibratedAxes=m.calibratedAxes || []
            axes=m.axes || []
            adjusted=m.adjusted || []
            const newGyro=m.gyro || [],newAccel=m.accel || []
            // Older managers only publish changed values. An axis or a
            // touch event does not make a cached gyro reading a new sample.
            const freshGyro=m.gyroFrame!==undefined ? m.gyroFrame!==gyroFrame :
                newGyro.some((v,i)=>v!==gyro[i])
            const freshAccel=m.accelFrame!==undefined ? m.accelFrame!==accelFrame :
                newAccel.some((v,i)=>v!==accel[i])
            gyroFrame=m.gyroFrame || 0
            accelFrame=m.accelFrame || 0
            gyro=newGyro
            accel=newAccel
            if(freshGyro && pad?.motion && gyro.length===3 && gyro.every(Number.isFinite))gyroSample(gyro)
            if(freshAccel && pad?.accelerometerActive && accel.length===3 && accel.every(Number.isFinite))accelSample(accel)
            hats=m.hats || []
            touch=m.touch || []
        }
        const panelSource=route==="test" && !busy && panelAxes && !preview && (driver ? captain===m.id : deviceId===m.id)
        if(panelSource && m.type==="panelAxis") {
            if(m.down) {
                method="controller"
                axisHeld=m.button
                rawMove(m.button)
                if(axisHeld===m.button)startRepeat(m.button,true)
            } else if(axisHeld===m.button) {
                axisHeld=-1
                if(repeatTest.axis) repeatTest.cancel()
            }
        }
        if(panelSource || (route==="navigate" && !busy && (captain<0 || captain===m.id))) {
            if(m.type==="stick" || m.type==="cursor" || m.type==="scroll") method="controller"
            if(m.type==="scroll") scroll(m.value)
            if(m.type==="cursor" || m.type==="stick" && internalCursor) cursor(m.dx,m.dy)
            else if(m.type==="stick" && Math.abs(m.dy)>3) scroll(m.dy/16)
        }
        if(m.type==="assist" && route==="test" && !busy && !preview && m.id===captain) {
            method="controller"
            panelPress(m.button,driver)
        }
        if(route==="test" && !busy && deviceId===m.id) {
            if(m.type==="physical" && !preview) physicalButton(m.button)
            if(m.type==="recovery" && preview===m.id && status.originalButtons) rawMove(m.button)
        }
        if(m.type==="quickGaming" && guideShortcut && !busy && (route==="observe" || route==="direct") &&
                remote===route && eligible(devices.find(p=>p.id===m.id)) && (captain<0 || m.id===captain)) {
            captain=m.id
            method="controller"
            openQuickGaming()
            return
        }
        if(m.type!=="input") return
        if(route==="test" && !busy && deviceId===m.id) {
            const recovering=preview===m.id && status.originalButtons
            const canNavigate=(!driver || captain===m.id || !!preview) && eligible(pad)
            // A button captured as data owns both edges, even if listening
            // ends while it is held. Never turn its release into navigation.
            const consumed=m.down ? listeningForInput : recordedButtons[m.button] || !pressed[m.button]
            if(m.down && consumed) recordedButtons[m.button]=true
            if(!m.down) delete recordedButtons[m.button]
            let next=Object.assign({},pressed)
            next[m.button]=m.down
            pressed=next
            rawButton(m.button,!!m.down)
            if(m.button===1 && !recovering && canNavigate) {
                if(m.down && !consumed) { recovered=false; exitTest.schedule(850) }
                else exitTest.cancel()
            }
            if(consumed) return
            // The fixed recovery button is delivered on release, once. A long
            // press consumes the release even after the underlying page changes.
            if(((m.down && m.button!==1) || (!m.down && m.button===1 && !recovered)) &&
                    !recovering && canNavigate) {
                method="controller"
                panelPress(m.button,pad)
                if(m.down) startRepeat(m.button,false)
            } else if(!m.down && !repeatTest.axis && m.button===repeatTest.direction) repeatTest.cancel()
        }
        if((route==="navigate" || route==="shortcuts") && m.down && !busy) {
            const device=devices.find(p=>p.id===m.id)
            if(!device || device.steam || (m.repeat && m.button===2 && (!editingText || !SettingsPreferences.accessibility.controllerDelete))) return
            if(captain<0) captain=m.id
            if(m.id!==captain) return
            dispatch(m.button,device.player)
        }
    }
    Process {
        id: manager
        command: ["@@controllers@@/bin/quickintosh-controllers"]
        onExited: code => { if(code===3 && root.enabled) channel.connected=true }
        stdout: SplitParser { onRead:data=>{ if(data==="ready") channel.connected=true } }
    }
    Timer {
        id: retry
        // A service that cannot start is tried less and less often.
        property int failures: 0
        interval: Math.min(60000, 1500 * Math.pow(2, Math.max(0, failures - 3)))
        running: root.enabled && !channel.connected
        repeat: true
        triggeredOnStart: true
        onTriggered: {
            if (!root.enabled || channel.connected) return
            failures++
            if (!root.settingsClient && !manager.running) manager.running=true
            else channel.connected=true
        }
    }
    Socket {
        id: channel
        path: Quickshell.env("XDG_RUNTIME_DIR")+"/qi-pads-"+(Quickshell.env("WAYLAND_DISPLAY") || "headless").split("/").pop()
        onConnectedChanged: {
            if(connected) {retry.failures=0;root.sync();root.sendAccent()}
            else { root.backendDevices=[]; root.status=({});root.history=[];root.logging=false;root.requested=false; root.remote="";root.clearInput();root.busy=false }
        }
        parser: SplitParser { onRead:data=>root.read(data) }
    }
}
