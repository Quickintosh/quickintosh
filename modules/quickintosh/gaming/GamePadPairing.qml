pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// Discovery belongs to this visible page. A successful BlueZ call does not
// establish that a controller is usable. Configuration needs the SDL endpoint.
GameSheet {
    id:pair
    required property var ui
    readonly property var host:ui.host
    readonly property bool empty:host.overview && !ui.device
    readonly property bool allowed:visible && host.activeClient && host.controlsEnabled && !Controllers.preview
    readonly property var models:["dualsense","dualshock","xbox","switch"]
    readonly property var examples:({dualsense:"DualSense",dualshock:"DualShock 4",xbox:"Xbox Wireless Controller",switch:"Nintendo Switch Pro Controller"})
    readonly property var joyModes:["separate","together","external"]
    readonly property var joyLabels:["Separate","Pair with SDL","External service"]
    property string level:""
    property string guide:"dualsense"
    property var peer:null
    property int added:0
    property string previous:""
    property bool watching:false
    property bool requested:false
    readonly property bool scanning:allowed && ["nearby","confirm","waiting"].includes(level) && BluetoothState.enabled
    readonly property var joined:Controllers.devices.find(p=>p.id===added)
    readonly property var devices:level==="nearby" ? possibleDevices() : []
    readonly property string layout:level==="connected" && joined ? Controllers.layoutFor(joined) :
        level==="help" || level==="models" ? (selected?.model || guide) :
        deviceLayout(selected?.peer || peer)
    readonly property string photo:ControllerPhotos.source(Controllers.artworkKey(layout))
    full:true
    externalHeader:true
    inheritBackground:true
    dismissOnBackground:false
    centered:!["nearby","models","other","joy"].includes(level)
    decisionAspect:.55
    visualFraction:.27
    columnFraction:.478
    rowHeight:rows.length>6?61:76
    retainRow:true
    fallbackRow:"scan"
    shortcut:!level ? I18n.tr("More options"):""
    busy:level==="waiting"
    accept:centered ? selected?.label || "":""
    title:caption()
    description:hint()
    symbol:level==="denied"?"shield":level==="failed"?"bluetooth":"game"
    artwork:!centered && !["other","joy"].includes(level)?photo:""
    feature:centered && photo && !["denied","failed","waiting","enable"].includes(level)?portrait:null
    rows:choices()
    Component {
        id:portrait
        Image {
            source:pair.photo
            sourceSize.width:660
            fillMode:Image.PreserveAspectFit
            asynchronous:true
        }
    }
    function matches(d) {
        return ControllerPower.pairedController(d,Controllers.devices,Controllers.prefix)
    }
    function possibleDevices() {
        const used=Controllers.devices.map(d=>matches(d)).filter(Boolean)
        return BluetoothState.devices.filter(p=>p && !used.includes(p) &&
            (/gaming|joystick|gamepad/i.test(p.icon || "") ||
             /wireless controller|gamepad|game controller|pro controller|dualshock|dualsense|xbox|joy.con|8bitdo|gamesir/i.test(p.name || "")))
    }
    function deviceLayout(d) {
        const name=(d?.name || "").toLowerCase()
        if(name.includes("xbox"))return "xbox"
        if(name.includes("dualshock"))return "dualshock"
        if(name.includes("joy-con"))return name.includes("(r)")?"joyRight":"joyLeft"
        if(name.includes("pro controller"))return "switch"
        if(name.includes("dualsense"))return "dualsense"
        return guide
    }
    function caption() {
        switch(level) {
        case "nearby":return I18n.tr("Nearby controllers")
        case "models":return I18n.tr("How to connect")
        case "help":return I18n.tr("Connect a %1").arg(examples[guide])
        case "enable":return I18n.tr(BluetoothState.adapter?"Turn on Bluetooth?":"Bluetooth unavailable")
        case "confirm":return I18n.tr(peer?.paired?"Connect %1?":"Pair %1?").arg(peer?.name || "Bluetooth")
        case "waiting":return I18n.tr("Connecting…")
        case "connected":return I18n.tr("Controller connected")
        case "other":return I18n.tr("Connection help")
        case "joy":return I18n.tr("Joy-Con controllers")
        case "failed":return I18n.tr(peer?.connected?"Waiting for controller input":"The controller didn’t respond")
        case "denied":return I18n.tr("Controller access denied")
        default:return I18n.tr(empty?"Connect a controller":"Pair controller")
        }
    }
    function hint() {
        switch(level) {
        case "nearby":return I18n.tr(BluetoothState.isScanning && !devices.length ?
            "Searching…":"Choose the controller in pairing mode. Use Bluetooth to see unrecognized devices.")
        case "models":return I18n.tr("Choose your controller to see the pairing buttons.")
        case "help":return I18n.tr(({
            dualsense:"With the controller off and unplugged, hold Create and PS until the light bar flashes.",
            dualshock:"With the controller off and unplugged, hold SHARE and PS until the light bar flashes.",
            xbox:"On a Bluetooth model, turn on the controller and hold the Pair button for a few seconds.",
            switch:"Hold SYNC on the Pro Controller for at least one second."})[guide])
        case "enable":return I18n.tr(BluetoothState.adapter?"Bluetooth is needed to find nearby controllers.":"Connect a controller using a USB data cable or a wireless receiver.")
        case "confirm":return I18n.tr("Check the name and confirm on the controller if prompted.")
        case "waiting":return peer?.name || ""
        case "connected":return joined?[joined.name,I18n.tr("Player %1").arg(joined.player),joined.battery>=0?joined.battery+"%":""].filter(Boolean).join("  ·  "):""
        case "other":return I18n.tr("Use a USB data cable or pair the wireless receiver with the controller.")
        case "joy":return I18n.tr(Controllers.status.activeJoycons!==Controllers.status.joycons ?
            "The new setting takes effect the next time Quickintosh starts.":"Choose an external service if joycond or InputPlumber already pairs the controllers.")
        case "failed":return I18n.tr(peer?.connected?"Bluetooth is connected. Check controller permissions and drivers.":"Check the battery and pairing mode, or connect a USB data cable.")
        case "denied":return I18n.tr("Reconnect the controller or check device permissions.")
        default:return I18n.tr(empty ? "Connect over USB or Bluetooth. You can also continue with the keyboard.":
            "Put your controller in pairing mode. Select Search when it starts flashing.")
        }
    }
    function row(id,key,icon="",extra={}) {
        return Object.assign({id:id,label:I18n.tr(key),icon:icon,terminal:true},extra)
    }
    function choices() {
        const scan=row("scan","Search","bluetooth")
        const help=row("help","How to connect","game")
        const back=row("back","Back","back")
        const more=row("other","Connection help","info")
        switch(level) {
        case "other":return [help,row("bluetooth","Open Bluetooth","bluetooth"),
            row("joy","Joy-Con controllers","game",{disabled:!Controllers.status.joycons || !Controllers.storageReady}),
            row("diagnostics","Diagnostics","chart")]
        case "joy":return joyModes.map((mode,i)=>row(mode,joyLabels[i],Controllers.status.joycons===mode?"check":"game"))
        case "models":return models.map(key=>({id:key,model:key,label:examples[key],icon:"game",terminal:true})).concat([more])
        case "help":return [scan,row("models","Other models")]
        case "enable":return BluetoothState.adapter?[row("on","Turn on Bluetooth"),back]:[more,back]
        case "confirm":return [row("back","Cancel"),row("confirm",peer?.paired?"Connect":"Pair")]
        case "waiting":return []
        case "connected":return [row("configure","Configure","",{disabled:!joined}),row("done","Done")]
        case "failed":return [row("scan","Try again"),peer?.connected?row("diagnostics","Diagnostics"):more]
        case "denied":return [row("permissions","Permissions"),row("scan","Try again")]
        case "nearby":return devices.map(d=>({
            id:"peer-"+d.address,peer:d,icon:"game",label:d.name,terminal:true,
            value:I18n.tr(d.connected?"Connected":d.paired?"Connect":"Available"),
            disabled:!!d.pairing || BluetoothState.isBusy(d)
        })).concat([row("scan",BluetoothState.isScanning?"Searching…":"Search again","refresh-cw",{disabled:BluetoothState.isScanning}),
                   row("help","My controller isn't listed","info"),row("bluetooth","Open Bluetooth","bluetooth")])
        default:return empty?[row("scan","Pair over Bluetooth"),row("keyboard","Use keyboard")]:[scan,help]
        }
    }
    function show(next,key="") {
        if(level==="waiting" && next!=="waiting")deadline.stop()
        if(!next || next==="nearby") {peer=null;requested=false}
        level=next
        index=selectable(Math.max(0,rows.findIndex(r=>r.id===key)))
        lastRow=selected?.id || ""
        Qt.callLater(reveal)
    }
    function discover() {
        if(!BluetoothState.enabled){show("enable");return}
        if(scanning && !BluetoothState.isScanning)BluetoothState.rescan()
        show("nearby")
    }
    function backLevel() {
        if(!level)return false
        const from=level
        if(from==="confirm" || from==="waiting" || from==="failed")show(BluetoothState.enabled?"nearby":"",previous)
        else if(from==="joy")show("other","joy")
        else if(from==="models")show("help","models")
        else if(from==="help" && previous)show("nearby","help")
        else show("",from)
        return true
    }
    function completed(pad) {
        added=pad.id
        show("connected")
    }
    function checkLink() {
        if(!allowed || level!=="waiting")return
        if(!peer || !BluetoothState.devices.includes(peer)){show("failed");return}
        if(BluetoothState.failedDevice===peer){show("failed");return}
        if(peer.connected) {
            const pad=Controllers.devices.find(d=>matches(d)===peer)
            if(pad)completed(pad)
        } else if(peer.paired && !requested && !BluetoothState.isBusy(peer)) {
            requested=true
            BluetoothState.connectDevice(peer)
        }
    }
    function act(key) {
        if(!allowed || selected?.disabled || key!==selected?.id)return
        if(key==="scan"){
            if(empty) {
                const view=ui
                host.open("pair")
                Qt.callLater(()=>view.pairing?.discover())
            } else discover()
            return
        }
        if(key==="on"){
            if(BluetoothState.adapter)BluetoothState.adapter.enabled=true
            return
        }
        if(key==="keyboard" || key==="done"){show("");host.back();return}
        if(key==="help"){
            previous=level==="nearby"?"help":""
            show("help");return
        }
        if(key==="confirm"){
            if(!peer || !BluetoothState.devices.includes(peer) || peer.pairing || BluetoothState.isBusy(peer)){discover();return}
            requested=false
            show("waiting")
            deadline.restart()
            if(!peer.paired)peer.pair()
            else checkLink()
            return
        }
        if(key==="bluetooth"){host.navigate("bluetooth");return}
        if(key==="diagnostics" || key==="permissions"){
            const view=ui
            host.open("advanced")
            if(key==="permissions")Qt.callLater(()=>view.diagnosis?.open("permissions"))
            return
        }
        if(key==="configure" && joined){
            const id=joined.id,panel=host
            show("")
            if(panel.trail.length && panel.trail[panel.trail.length-1].name==="overview")panel.back()
            panel.select(id)
            return
        }
        if(key==="back"){host.back();return}
        if(models.includes(key)){guide=key;show("help");return}
        if(level==="joy" && joyModes.includes(key)){
            Controllers.send({type:"joycons",mode:key})
            return
        }
        if(selected?.peer) {
            peer=selected.peer
            previous=key
            show("confirm")
            return
        }
        if(["other","models","joy"].includes(key))show(key)
    }
    function syncDiscovery() {
        if(watching===scanning)return
        watching=scanning
        BluetoothState.setDiscovering(watching)
    }
    Timer {
        id:deadline
        interval:16000
        onTriggered:if(pair.level==="waiting")pair.show(Controllers.status.permissions>0?"denied":"failed")
    }
    Connections {
        target:pair.peer
        function onPairedChanged(){Qt.callLater(pair.checkLink)}
        function onConnectedChanged(){Qt.callLater(pair.checkLink)}
    }
    Connections {
        target:BluetoothState
        function onFailedDeviceChanged(){if(BluetoothState.failedDevice===pair.peer)pair.checkLink()}
        function onEnabledChanged(){
            if(BluetoothState.enabled && pair.level==="enable")pair.discover()
            else if(!BluetoothState.enabled && ["nearby","confirm","waiting"].includes(pair.level))pair.show("")
        }
        function onDevicesChanged(){
            if(["waiting","confirm"].includes(pair.level) && (!pair.peer || !BluetoothState.devices.includes(pair.peer)))pair.show("failed")
        }
    }
    Connections {
        target:Controllers
        function onAccessory(pad,added) {
            if(!pair.allowed || !added || pair.empty || !pad)return
            if(pair.level==="waiting") {pair.checkLink();return}
            if(!pair.level || pair.level==="nearby")pair.completed(pad)
        }
    }
    onJoinedChanged:if(level==="connected" && !joined)show("")
    onScanningChanged:syncDiscovery()
    onShortcutPressed:show("other")
    onDismissed:host.back()
    onChoose:(key,delta)=>{if(!delta)act(key)}
    Component.onDestruction:if(watching)BluetoothState.setDiscovering(false)
}
