pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// Diagnostics share the desktop probe, recording lifetime and safe exporter.
// A row can be focused to read a long value without changing the device.
GameSheet {
    id:view
    required property var ui
    readonly property var host:ui.host
    readonly property var device:ui.device
    readonly property var backend:host.diagnostics
    readonly property var status:Controllers.status
    readonly property string missing:I18n.tr("Unavailable")
    readonly property bool connected:host.activeClient && backend.available && Controllers.route==="test" && Controllers.status.mine
    readonly property bool routingPage:ui.page==="routing"
    readonly property string base:routingPage?"route":""
    readonly property bool shared:!!device && (device.steam || device.conflict)
    readonly property var tester:host.tester
    readonly property var sticks:tester.unlocked.filter(n=>n<2)
    readonly property var triggers:tester.unlocked.filter(n=>n>=2)
    readonly property bool triggerView:!sticks.length
    readonly property bool travel:false
    readonly property bool calibration:false
    readonly property bool chart:level==="live" && device?.mapped!==false && (sticks.length || triggers.length)
    readonly property var circles:[[],[]]
    function analog(index){return Controllers.triggerName(index,device)}
    readonly property bool hasPhoto:!chart && !!device && ["","hardware","caps","route","live"].includes(level)
    readonly property var labels:({"":"Diagnostics",hardware:"Hardware",caps:"Capabilities",
        route:"Routing and conflicts",permissions:"Permissions",events:"Temporary history",
        report:"Sanitized report",live:"Live inputs",services:"Services"})
    property string level:base
    property int offset:0
    readonly property int chunk:5
    readonly property var recent:level==="events"?Controllers.history.slice(-64).reverse():[]
    readonly property bool canLog:connected && !!device && device.id===Controllers.deviceId
    full:true
    externalHeader:true
    inheritBackground:true
    dismissOnBackground:false
    visualFraction:chart?.244:hasPhoto?.254:.109
    feature:chart?liveView:null
    Component {id:liveView;GamePadGraph {tuning:view}}
    columnFraction:.478
    rowHeight:rows.length>7?58:rows.length>6?62:rows.length>5?68:76
    retainRow:true
    fallbackRow:level==="events"?"record":""
    artwork:hasPhoto?ControllerPhotos.source(host.photo?.artwork || ""):""
    symbol:({permissions:"shield",events:"rotate-ccw",report:"file",route:"radio",services:"cpu",live:"chart"})[level] || "game"
    title:I18n.tr(level==="route"?"Input and Steam Input":labels[level])
    description:summary()
    accept:selected?.toggle!==undefined?I18n.tr(selected.toggle?"Disable":"Enable"):selected?.id==="save"?I18n.tr("Export"):""
    shortcut:level==="events" && connected?I18n.tr("Refresh"):""
    rows:items()
    customNavigation:code=>{
        if(code===1 || code===6){host.back();return true}
        if(level==="events" && [9,10,13,14].includes(code) && recent.length>chunk){
            shift([9,13].includes(code)?-1:1)
            return true
        }
        return false
    }
    onShortcutPressed:backend.refresh()
    onDismissed:host.back()
    onChoose:(key,delta)=>{
        if(selected?.id!==key || selected.disabled || selected?.informational)return
        if(!level)open(key)
        else if(key==="explain" && shared)explainConflict()
        else if(key==="output" && level==="route"){open("services");focusRow("probe")}
        else if(key==="record" && canLog)backend.recordInputs(!Controllers.logging)
        else if(key==="clear" && connected)backend.clearEvents()
        else if(key==="older")shift(delta || 1)
        else if(key==="probe" && connected)backend.probe()
        else if(key==="save" && connected && status.version)backend.report()
        else if(key==="back")host.back()
    }
    function explainConflict() {
        const id=device.id
        ui.dialog={decision:true,photos:ui.portraits([device]),device:id,
            title:I18n.tr("Input managed by another service"),
            description:I18n.tr("Quickintosh skips duplicate commands on this controller. Keep the current service or review the input source."),
            rows:[{id:"keep",label:device.steam?I18n.tr("Keep Steam Input"):I18n.tr("Keep current settings")},{id:"details",label:I18n.tr("Hardware")}],
            valid:()=>shared && id===device?.id && connected,
            action:key=>{if(key==="details")open("hardware")}}
    }
    function open(key) {
        if(!Object.keys(labels).includes(key))return
        offset=0
        level=key
        backend.section=key==="events"?"Recent events":key==="services" || !device?"Services":"Controller details"
        if(key==="events" && !device)backend.refresh()
        focusRow(key==="report"?"save":"")
    }
    function backLevel() {
        if(level===base)return false
        const key=level
        open(base)
        focusRow(routingPage ? key==="hardware"?"explain":"output" :key)
        return true
    }
    function focusRow(key) {
        index=selectable(Math.max(0,rows.findIndex(r=>r.id===key)))
        lastRow=selected?.id || ""
        Qt.callLater(reveal)
    }
    function shift(step) {
        const pages=Math.max(1,Math.ceil(recent.length/chunk))
        offset=((Math.floor(offset/chunk)+step+pages)%pages)*chunk
        focusRow("older")
    }
    onRecentChanged:if(offset>=recent.length && offset>0)offset=0
    onDeviceChanged:if(!device && !routingPage && ["hardware","caps","route","live"].includes(level))backLevel()
    function row(key,label,icon,value="",extra={}) {
        return Object.assign({id:key,label:I18n.tr(label),icon:icon,value:value},extra)
    }
    function detailRow(key,label,value,icon="info") {
        return row(key,label,icon,value===undefined || value===null || value===""?missing:String(value),
            {informational:true,terminal:true})
    }
    function yes(ok) {return I18n.tr(ok?"Available":"Unavailable")}
    function digits(n) {return Number.isInteger(n) && n>0?n.toString(16).toUpperCase().padStart(4,"0"):"—"}
    function summary() {
        if(!level)return backend.trouble?I18n.tr(backend.trouble):
            [device?.name,I18n.tr(device?.connection || ""),device?.origin].filter(Boolean).join("  ·  ") || backend.health(connected)
        if(level==="permissions")return status.permissions>0?
            I18n.tr("Reconnect the controller in your active session. Check the device permissions if the problem persists."):
            I18n.tr("Quickintosh checks access without changing system permissions.")
        if(level==="events" && selected?.id==="clear")return I18n.tr("Remove the recent events from memory. This doesn’t change the profile.")
        if(level==="events")return I18n.tr("Up to 64 events are kept in memory. Button details are erased when you leave this page.")
        if(level==="report")return I18n.tr("The report includes all connected controllers. You can choose where to save it.")
        if(level==="live")return I18n.tr("Raw and calibrated values appear side by side. These readings aren’t saved.")
        if(level==="route" && (device?.conflict || device?.steam))
            return I18n.tr("Another service handles this input. Quickintosh will not send it twice.")
        if(level==="services" && selected?.id==="probe")return I18n.tr("Check whether the optional service can route input safely.")
        if(selected?.value && String(selected.value).length>18 && !["model","origin"].includes(selected.id))return selected.label+"\n"+selected.value
        if(level==="hardware")return selected?.id==="model" && device?.original?.length>26?device.original:I18n.tr("These identifiers describe the controller model and its connection.")
        if(level==="caps")return I18n.tr("The driver reports these features. Some need a physical check.")
        if(level==="route")return I18n.tr("Review the input source, active profile and navigation player.")
        return I18n.tr(backend.trouble || "Controller service")
    }
    function hardware() {
        if(!device)return []
        return [
            detailRow("model","Model",device.original,"game"),detailRow("maker","Manufacturer",device.manufacturer,"package"),
            detailRow("ids","Vendor / Product",digits(device.vendor)+" / "+digits(device.product),"tag"),
            detailRow("guid","GUID",device.model,"key"),
            detailRow("link","Connection",I18n.tr(device.connection || "Unavailable"),"radio"),
            detailRow("driver","Driver",device.driver,"cpu"),detailRow("protocol","Protocol",device.protocol,"terminal"),
            detailRow("origin","Input source",device.origin,"layers"),
            detailRow("type","Device type",[I18n.tr(device.virtual?"Virtual device":"Physical device"),
                device.composite?I18n.tr("Composite device"):""].filter(Boolean).join(" · "),"game")]
    }
    function capabilities() {
        if(!device)return []
        return [detailRow("buttons","Buttons / axes",[device.buttons?.length || 0,device.axes?.length || 0].join(" / "),"game"),
            detailRow("inputs","Raw buttons / axes / hats",[device.rawButtons,device.rawAxes,device.hats].map(n=>n ?? "—").join(" / "),"sliders"),
            detailRow("rumble","Vibration",yes(device.rumble),"radio"),
            detailRow("triggers","Trigger vibration",yes(device.triggerRumble),"target"),
            detailRow("rgb","Lighting",device.led || device.playerLed?
                [device.led?"RGB":"",device.playerLed?I18n.tr("Player number"):""].filter(Boolean).join(" · "):missing,"sun"),
            detailRow("gyro","Gyroscope",yes(device.gyro),"move"),detailRow("accel","Accelerometer",yes(device.accelerometer),"chart"),
            detailRow("touch","Touchpads",device.touchpads || 0,"layout"),
            detailRow("power","Battery",device.battery>=0?device.battery+"%  ·  "+(device.source || "SDL"):missing,"battery")]
    }
    function routing() {
        const driver=Controllers.devices.find(d=>d.id===Controllers.captain)
        return [
            detailRow("backend","Input source",device?.origin,"layers"),
            detailRow("route","Routing",I18n.tr(Controllers.remote || "Unavailable"),"radio"),
            detailRow("nav","Navigation player",driver?I18n.tr("Player %1").arg(driver.player):I18n.tr("Automatic"),"users"),
            detailRow("mapping","Mapping",I18n.tr(device?.mapped===false?"Raw joystick":device?.mappingSource || "SDL"),"sliders"),
            detailRow("profile","Active profile",Controllers.named(device?.profile),"user"),
            shared ? row("explain","Input conflicts","shield",I18n.tr("Externally managed")) :
                detailRow("managed","Input conflicts",I18n.tr("None detected"),"shield"),
            row("output","InputPlumber","radio",I18n.tr(backend.plumbing || "Check")),
            detailRow("dupes","Suppressed duplicates",status.duplicates,"copy"),
            detailRow("identity","Device identity",I18n.tr(device?.persistent?"Persistent":"Temporary"),"key")]
    }
    function services() {
        const sdl=backend.sdl
        return [
            detailRow("service","Controller service",backend.health(Controllers.connected && status.ready),"game"),
            detailRow("sdl","SDL",sdl?[Math.floor(sdl/1000000),Math.floor(sdl/1000)%1000,sdl%1000].join("."):missing,"cpu"),
            detailRow("monitor","Device monitoring",status.monitor?"udev":missing,"chart"),
            detailRow("user","Session verification",status.sessionVerified?"logind":missing,"shield"),
            detailRow("watch","Session monitoring",backend.health(status.sessionWatcher),"eye"),
            detailRow("profiles","Profile storage",backend.health(status.profileStorage),"folder"),
            row("probe","InputPlumber","radio",I18n.tr(backend.plumbing || "Check"),{disabled:!connected || backend.probing,terminal:true})]
    }
    function live() {
        if(!device || !connected)return [row("back","Back","back","",{terminal:true,rotation:180})]
        const pressed=Object.keys(Controllers.pressed).filter(key=>Controllers.pressed[key]).map(b=>Controllers.nameFor(Number(b),device))
        const result=[detailRow("down","Buttons",pressed.join(" · ") || "—","game")]
        const raw=device.mapped===false
        const axes=raw?Controllers.physicalAxes:Controllers.axes
        const labels=["LX","LY","RX","RY","LT","RT"]
        for(const i of (raw?axes.map((_,i)=>i):device.axes || [])){
            const v=axes[i],adjusted=raw?Controllers.calibratedAxes[i]:Controllers.adjusted[i]
            const format=n=>Number.isFinite(n)?n.toLocaleString(Qt.locale(I18n.localeName),"f",3):"—"
            result.push(detailRow("axis"+i,raw?I18n.tr("Axis %1").arg(i+1):labels[i] || I18n.tr("Axis %1").arg(i+1),
                format(v)+"   /   "+format(adjusted),"move"))
        }
        if(device.touchpads)result.push(detailRow("contacts","Touchpad",Controllers.touch.length,"layout"))
        return result
    }
    function events() {
        const list=[]
        if(device)list.push(row("record","Record inputs while visible","radio","",{toggle:Controllers.logging,disabled:!canLog}))
        for(const [i,e] of recent.slice(offset,offset+chunk).entries()){
            const who=Controllers.devices.find(p=>p.player===e.player)
            const detail=[I18n.tr(e.event),e.button!==undefined?Controllers.nameFor(e.button,who):"",e.player?"P"+e.player:""].filter(Boolean)
            list.push({id:"event"+i,icon:e.button!==undefined?"game":"chart",label:detail.join("  ·  "),
                       value:I18n.date(e.time,"HH:mm:ss"),informational:true,terminal:true})
        }
        if(!recent.length)list.push(detailRow("empty","No recent events","—","info"))
        if(recent.length>chunk)list.push(row("older","Recent events","list",
            (offset/chunk+1)+" / "+Math.ceil(recent.length/chunk),{stepper:true}))
        if(status.clearHistory && recent.length)list.push(row("clear","Clear history","trash","",{disabled:!connected,terminal:true}))
        if(!device || !connected)list.push(row("back","Back","back","",{terminal:true,rotation:180}))
        return list
    }
    function items() {
        if(level==="hardware")return hardware()
        if(level==="caps")return capabilities()
        if(level==="live")return live()
        if(level==="route")return routing()
        if(level==="services")return services()
        if(level==="events")return events()
        if(level==="permissions")return [
            detailRow("denied","Blocked permissions",status.permissions,"shield"),
            detailRow("store","Profile storage",backend.health(status.profileStorage),"folder"),
            detailRow("light","Lighting",device?.reversibleRGB || device?.reversiblePlayer?yes(true):I18n.tr("Readback unavailable"),"sun"),
            detailRow("grab","Exclusive input",I18n.tr(Controllers.exclusive?"Active":"Inactive"),"locked"),
            detailRow("session","Session verification",status.sessionVerified?"logind":missing,"user")]
        if(level==="report")return [
            detailRow("features","Capabilities",I18n.tr("Included"),"check-circle"),
            detailRow("services","Services",I18n.tr("Included"),"check-circle"),
            detailRow("denied","Blocked permissions",I18n.tr("Included"),"check-circle"),
            detailRow("personal","Names and identifiers",I18n.tr("Excluded"),"locked"),
            detailRow("events","Input history",I18n.tr("Excluded"),"locked"),
            detailRow("paths","Local paths",I18n.tr("Excluded"),"locked"),
            row("save","Export report","file","",{disabled:!connected || !status.version,terminal:true})]
        const entries=[]
        if(device)entries.push(row("hardware","Hardware","cpu"),row("caps","Capabilities","layers"),
            row("live","Live inputs","chart","",{disabled:!connected}),row("route","Routing and conflicts","radio"))
        entries.push(row("permissions","Permissions","shield",status.permissions?String(status.permissions):""),
            row("services","Services","sliders"),row("events","Temporary history","rotate-ccw"),
            row("report","Sanitized report","file"))
        return entries
    }
}
