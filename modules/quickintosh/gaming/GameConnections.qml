pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Pipewire
import qs.services

// Both the Settings tab and the game panel own an instance only while open.
// A pairing or Wi-Fi confirmation refers to the selected device, never to an
// index that can change between two scans.
FocusScope {
    id:network
    required property var panel
    required property bool full
    readonly property bool wireless:panel.section==="wifi"
    readonly property alias sheet:page
    readonly property var rows:page.rows
    readonly property var selected:page.selected
    readonly property var entry:keyboard.item
    readonly property bool typing:!!editing
    readonly property bool busy:operation.running || joining || removing
    readonly property bool nearby:!wireless && visible && enabled && discovering
    readonly property bool radio:wireless?NetworkManager.wifiEnabled:BluetoothState.enabled
    readonly property bool present:wireless?NetworkManager.wifiAvailable:!!BluetoothState.adapter
    readonly property string activeName:NetworkManager.active?.ssid || ""
    readonly property string aliasName:wireless?choice?.name || "":picked?.name || ""
    property var choice:null
    property var picked:null
    property var draft:null
    property var profile:null
    property var reply:null
    property string job:""
    property string lastKey:""
    property string testResult:""
    readonly property bool active:!!choice?.active && choice.name===activeName
    readonly property bool working:busy && !["details","change"].includes(job)
    property string editing:""
    property string previous:""
    property string mode:""
    property string result:""
    property string beforeSwitch:""
    property bool remember:false
    property bool discovering:false
    property bool watching:false
    property bool joining:false
    property bool waitingPair:false
    property string protection:"wpa-psk"
    property bool pendingDisconnect:false
    property bool removing:false
    readonly property bool paired:!!picked?.paired && BluetoothState.devices.includes(picked)
    readonly property string deviceInfo:picked && BluetoothState.batteryText(picked)?"power":"state"
    readonly property bool routing:mode==="output" || mode==="input"
    readonly property var endpoints:paired && picked.connected && (mode==="device" || routing)
        ? Pipewire.nodes.values.filter(n=>n?.audio && !n.isStream):[]
    readonly property var output:channel(true)
    readonly property var microphone:channel(false)
    // Never route by a friendly name. Multiple headsets can advertise the
    // same one and duplex profiles can produce multiple nodes per device.
    function channel(sink) {
        if(!endpoints.length)return null
        const addr=String(picked?.address || "").toUpperCase()
        if(!/^([\dA-F]{2}:){5}[\dA-F]{2}$/.test(addr))return null
        const prefix=(sink?"BLUEZ_OUTPUT.":"BLUEZ_INPUT.")+addr.replace(/:/g,"_")
        const matches=endpoints.filter(n=>{
            if(n.isSink!==sink)return false
            const key=String(n.name || "").toUpperCase()
            const mac=n.properties?.["api.bluez5.address"] || n.properties?.["bluez5.address"]
            return mac ? String(mac).toUpperCase()===addr : key===prefix || key.startsWith(prefix+".")
        })
        const current=sink?Pipewire.defaultAudioSink:Pipewire.defaultAudioSource
        return matches.includes(current)?current:matches.length===1?matches[0]:null
    }
    function route(sink,target) {
        if(!target || !endpoints.includes(target) || target.isSink!==sink)return
        const key=sink?"output":"input"
        if(target===(sink?Pipewire.defaultAudioSink:Pipewire.defaultAudioSource)) {
            if(routing)show("device",key)
            else show(key,"node:"+target.id)
            return
        }
        if(sink)Pipewire.preferredDefaultAudioSink=target
        else Pipewire.preferredDefaultAudioSource=target
        if(routing)show("device",key)
    }
    focus:true
    function navigate(button) {
        if(typing){entry?.navigate(button);return}
        page.navigate(button)
    }
    function show(name,key="") {
        if(!mode && name)previous=page.selected?.id || ""
        mode=name
        page.index=page.selectable(Math.max(0,page.rows.findIndex(r=>r.id===key)))
        if(!typing)page.forceActiveFocus()
        Qt.callLater(page.reveal)
    }
    function list() {
        const key=previous
        picked=null
        choice=null
        profile=null
        testResult=""
        result=""
        remember=false
        show("",key)
    }
    function back() {
        if(typing){closeInput();return}
        if(busy)return
        if(routing){show("device",mode);return}
        if(mode==="forgetDevice"){show("device","forget");return}
        if(mode==="confirmDevice"){show("device",pendingDisconnect?"detach":"pair");return}
        if(mode==="confirmNetwork"){show("network","connect");return}
        if(mode==="forgetNetwork"){show("network","forgetWifi");return}
        if(mode==="report"){show("network","check");return}
        if(mode){list();return}
        panel.back()
    }
    function closeInput() {
        editing=""
        page.forceActiveFocus()
    }
    function input(key,value) {
        closeInput()
        if(key==="hidden"){
            choice={name:value,mode:"wpa-psk",hidden:true}
            protection="wpa-psk"
            remember=false
            show("network")
        } else send(value)
    }
    function security(item) {
        const tag=item.security.toUpperCase()
        if(!tag || tag==="--")return "open"
        if(/802\.1X|ENTERPRISE|EAP/.test(tag))return "enterprise"
        if(tag.includes("OWE"))return "owe"
        if(tag.includes("WPA3"))return "sae"
        if(tag.includes("WPA"))return "wpa-psk"
        return "unsupported"
    }
    function label(key) {
        return key==="open" ? I18n.tr("Open network"):key==="wpa-psk"?"WPA2":key==="sae"?"WPA3":
            key==="owe"?"OWE":key==="enterprise"?"802.1X":I18n.tr("Unsupported network")
    }
    function selectNetwork(item,known) {
        const type=security(item)
        choice={name:item.ssid,address:item.bssid,mode:type,known:known,frequency:item.frequency,
            strength:item.strength,active:item.active,security:item.security}
        protection=type
        remember=false
        show("network")
        if(!NetworkManager.simulating && choice.address)request("details")
    }
    function request(task,key="",value=null) {
        if(!choice || choice.hidden || busy || !radio)return
        lastKey=key
        start({name:choice.name,address:choice.address,mode:protection,op:task,
            stamp:profile?.stamp || "",key:key,value:value,confirmed:task==="forget" && mode==="forgetNetwork"})
    }
    function start(payload) {
        job=payload.op
        draft=payload
        reply=null
        result=""
        joining=true
        operation.running=true
    }
    function finish(code) {
        const task=job, data=code===0 && reply?reply:{error:"unavailable"}
        draft=null
        joining=false
        job=""
        reply=null
        if(!wireless || !radio || !choice){list();return}
        if(["details","change"].includes(task) && !data.error){
            profile=data.stamp?data:null
            choice=Object.assign({},choice,{known:!!data.known,active:!!data.active})
            show("network",task==="change"?lastKey:"")
            return
        }
        if(task==="details" && data.error!=="changed" && data.error!=="ambiguous")return
        if(task==="check" && data.connectivity) {
            testResult=data.connectivity
            show("report")
            return
        }
        if(task!=="details" && task!=="check")NetworkManager.refresh()
        if(task==="forget" && data.forgotten){list();return}
        result=data.connected?data.warning || "ok":data.error || "failed"
        if((task==="forget" || task==="change") && result==="failed")result="notUpdated"
        show("status")
    }
    function begin() {
        if(!choice || operation.running || !radio)return
        if(!choice.known && !["open","owe"].includes(protection))editing="password"
        else send("")
    }
    function send(password) {
        if(!choice || busy || !radio)return
        result=""
        if(NetworkManager.simulating){
            if(choice.hidden){result="unsupported";return}
            NetworkManager.selectPreview(choice.name)
            list()
            return
        }
        // The helper consumes stdin once. Clear the payload immediately on
        // write, including error paths. There is no shell, file or CLI secret.
        start({name:choice.name,previous:beforeSwitch,op:choice.hidden?"hidden":choice.known?"saved":"join",
            address:choice.address,mode:protection,password:password,remember:remember})
    }
    function enter(key,delta) {
        if(busy)return
        const row=page.selected
        if(!row || row.id!==key || row.disabled)return
        if(routing && row.endpoint){route(mode==="output",row.endpoint);return}
        if(row.informational)return
        if(row.network){selectNetwork(row.network,row.known);return}
        if(row.device){picked=row.device;show("device",paired?deviceInfo:"pair");return}
        switch(key){
        case "toggle":
            if(radio){show("off");return}
            setRadio(true);break
        case "disable":setRadio(false);list();break
        case "scan":
            if(wireless)NetworkManager.rescan()
            else if(!discovering)discovering=true
            else BluetoothState.rescan()
            break
        case "hidden":editing="hidden";break
        case "security":{
            const modes=["wpa-psk","sae","open"]
            protection=modes[(modes.indexOf(protection)+(delta || 1)+modes.length)%modes.length]
            break
        }
        case "auto":if(profile)request("change",key,!profile.auto);break
        case "metered":if(profile)request("change",key,(profile.metered+(delta || 1)+3)%3);break
        case "check":if(active)request("check");break
        case "forgetWifi":if(profile)show("forgetNetwork");break
        case "removeNetwork":if(profile && mode==="forgetNetwork")request("forget");break
        case "save":remember=!remember;break
        case "connect":
            beforeSwitch=activeName
            if(beforeSwitch && beforeSwitch!==aliasName)show("confirmNetwork")
            else begin()
            break
        case "retry":result="";show("network");begin();break
        case "join":
            if(beforeSwitch!==activeName){result="changed";show("status");break}
            begin();break
        case "back":back();break
        case "cancel":list();break
        case "output":route(true,output);break
        case "input":route(false,microphone);break
        case "forget":show("forgetDevice");break
        case "removeDevice":
            if(!paired || picked.pairing || BluetoothState.isBusy(picked)){list();return}
            removing=true
            BluetoothState.forgetDevice(picked)
            break
        case "pair":case "detach":pendingDisconnect=key==="detach";show("confirmDevice");break
        case "attach":
            if(picked?.paired && !picked.connected){BluetoothState.connectDevice(picked);show("device",deviceInfo)}
            break
        case "confirm":
            if(!picked || !BluetoothState.devices.includes(picked)){list();return}
            if(pendingDisconnect && picked.paired && picked.connected)BluetoothState.disconnectDevice(picked)
            else if(!pendingDisconnect && !picked.paired && !picked.pairing){
                waitingPair=true
                picked.pair()
            }
            show("device",deviceInfo);break
        }
    }
    function setRadio(on) {
        if(wireless)NetworkManager.enableWifi(on)
        else if(BluetoothState.adapter)BluetoothState.adapter.enabled=on
    }
    function syncScan() {
        if(watching===nearby)return
        watching=nearby
        BluetoothState.setDiscovering(watching)
    }
    onNearbyChanged:syncScan()
    onWirelessChanged:{discovering=false;list()}
    onRadioChanged:if(!radio){discovering=false;if(!busy)list()}
    onPickedChanged:waitingPair=false
    onPairedChanged:if(!paired && (removing || routing || mode==="forgetDevice"))Qt.callLater(checkRemoval)
    function checkRemoval() {
        if(paired)return
        if(removing || routing || mode==="forgetDevice"){removing=false;list()}
    }
    Timer {
        interval:6500
        running:network.removing
        onTriggered:{
            network.removing=false
            if(network.paired){network.result="removeFailed";network.show("device",network.deviceInfo)}
            else network.list()
        }
    }
    Component.onDestruction:if(watching)BluetoothState.setDiscovering(false)
    Connections {
        target:network.picked
        function onPairedChanged(){
            if(!network.waitingPair || !network.picked?.paired)return
            network.waitingPair=false
            if(!network.picked.connected && !BluetoothState.isBusy(network.picked))BluetoothState.connectDevice(network.picked)
        }
    }
    // Process does not emit exited if exec fails. Never retain a secret in
    // the view after a failed launch. Activation itself has a bus timeout.
    Timer {
        interval:3500
        running:network.joining && !!network.draft
        onTriggered:{
            operation.running=false
            if(network.joining)network.finish(1)
        }
    }
    Process {
        id:operation
        command:["@python@",Quickshell.shellDir+"/tahoedock/game_network.py"]
        stdinEnabled:true
        onStarted:{
            if(!network.draft){operation.running=false;return}
            write(JSON.stringify(network.draft)+"\n")
            network.draft=null
        }
        stdout:StdioCollector {
            onStreamFinished:{
                try {network.reply=JSON.parse(text)}
                catch(_){network.reply=null}
            }
        }
        onExited:code=>{if(network.joining)network.finish(code)}
    }
    function message() {
        return I18n.tr(({ok:"Connected",failed:"Could not connect. Check the network and try again.",
            password:"Check the network password.",changed:"The network changed. Select it again.",
            invalid:"Check the network name.",permission:"NetworkManager denied this change.",
            unsupported:"Configure this network on the desktop.",missing:"Saved network unavailable.",
            ambiguous:"Multiple profiles match this network. Choose one on the desktop.",
            unsaved:"Connected for now. The network could not be saved.",
            notUpdated:"Could not update this network. Review the settings on the desktop.",
            unavailable:"The network service is unavailable."})[result] || "Could not connect. Check the network and try again.")
    }
    function info(id,label,value) {
        return {id:id,label:I18n.tr(label),value:value,terminal:true,disabled:!full || (id!=="state" && id!=="power"),informational:true,
            icon:({signal:"wifi",frequency:"radio",power:"battery",security:"locked",state:"check-circle"})[id] || "info"}
    }
    function bluetoothStatus(device) {
        if(!device)return I18n.tr("Device unavailable")
        if(device.pairing)return I18n.tr("Pairing…")
        if(BluetoothState.isConnecting(device))return I18n.tr("Connecting…")
        if(BluetoothState.isDisconnecting(device))return I18n.tr("Disconnecting…")
        if(!device.connected && BluetoothState.failedDevice===device)return I18n.tr("Could not connect to the device.")
        return I18n.tr(device.connected?"Connected":device.paired?"Paired":"Not paired")
    }
    readonly property bool retry:mode==="status" && ["failed","password"].includes(result) && !choice?.known &&
        !["open","owe"].includes(protection) && !!choice && activeName===beforeSwitch && radio
    function connectionResult() {
        return I18n.tr(({full:"Internet access verified.",limited:"Internet access is limited.",
            none:"No Internet access.",portal:"Open your browser on the desktop to sign in to this network."})[testResult] ||
            "NetworkManager could not check Internet access.")
    }
    function decisionTitle() {
        if(job==="check")return I18n.tr("Testing connection…")
        if(job==="forget")return I18n.tr("Forgetting network…")
        if(mode==="report")return I18n.tr("Connection test")
        if(mode==="forgetNetwork")return I18n.tr("Forget %1?").arg(aliasName)
        if(removing)return I18n.tr("Forgetting device…")
        if(working)return I18n.tr("Connecting…")
        if(mode==="forgetDevice")return I18n.tr("Forget %1?").arg(aliasName || "Bluetooth")
        if(routing)return I18n.tr(mode==="output"?"Audio output":"Audio input")
        if(mode==="status"){
            if(["notUpdated","permission","changed","ambiguous","unavailable"].includes(result))return aliasName || "Wi-Fi"
            return I18n.tr(result==="ok" || result==="unsaved"?"Connected":"Could not connect")
        }
        if(mode==="off")return I18n.tr(wireless?"Turn off Wi-Fi?":"Turn off Bluetooth?")
        if(mode==="confirmDevice")return I18n.tr(pendingDisconnect?"Disconnect %1?":"Pair %1?").arg(aliasName || "Bluetooth")
        if(mode==="confirmNetwork")return I18n.tr("Change network?")
        return aliasName || (wireless?"Wi-Fi":"Bluetooth")
    }
    function options() {
        const back={id:"back",icon:"back",label:I18n.tr("Back"),terminal:true}
        const cancel={id:"cancel",icon:"back",label:I18n.tr("Cancel"),terminal:true}
        const decline={id:"back",label:cancel.label,icon:cancel.icon,terminal:true}
        if(mode==="report")return [back]
        if(mode==="forgetNetwork")return [decline,{id:"removeNetwork",icon:"trash",label:I18n.tr("Forget"),disabled:!profile,terminal:true}]
        if(mode==="off")return [cancel,{id:"disable",label:I18n.tr(wireless?"Turn off Wi-Fi?":"Turn off Bluetooth?"),icon:"bell-off",terminal:true}]
        if(mode==="status")return retry?[{id:"retry",label:I18n.tr("Enter password"),terminal:true},back]:[back]
        if(mode==="confirmNetwork")return [back,{id:"join",label:I18n.tr("Connect"),icon:"wifi",terminal:true}]
        if(mode==="network" && choice) {
            const rows=[]
            if(active)rows.push(info("state","Status",I18n.tr("Connected")))
            const supported=choice.known || !["enterprise","unsupported"].includes(protection)
            if(!active && supported)rows.push({id:"connect",label:I18n.tr("Connect"),icon:"wifi",disabled:!radio})
            if(!active && !choice.known && supported)rows.push({id:"save",label:I18n.tr("Remember this network"),toggle:remember})
            rows.push(choice.hidden?{id:"security",label:I18n.tr("Security"),stepper:true,value:label(protection)}:
                info("security","Security",label(protection)))
            if(!choice.hidden && !active)rows.push(info("signal","Signal strength",choice.strength+"%"))
            if(choice.frequency)rows.splice(active?1:rows.length,0,info("frequency","Frequency",Number(choice.frequency/1000).toLocaleString(Qt.locale(I18n.localeName),"f",2)+" GHz"))
            if(profile)rows.push({id:"auto",icon:"refresh-cw",label:I18n.tr("Connect automatically"),toggle:profile.auto},
                {id:"metered",icon:"sliders",label:I18n.tr("Metered network"),stepper:true,
                    value:I18n.tr(["Automatic","Yes","No"][profile.metered])})
            if(active && !NetworkManager.simulating)rows.push({id:"check",icon:"globe",label:I18n.tr("Test connection")})
            if(profile)rows.push({id:"forgetWifi",icon:"trash",label:I18n.tr("Forget network")})
            if(!full || !rows.some(r=>!r.disabled))rows.push(back)
            return rows
        }
        if(mode==="forgetDevice")return [decline,
            {id:"removeDevice",icon:"trash",label:I18n.tr("Forget"),disabled:!paired,terminal:true}]
        if(routing){
            const sink=mode==="output"
            const current=sink?Pipewire.defaultAudioSink:Pipewire.defaultAudioSource
            return endpoints.filter(n=>n.isSink===sink).map(n=>({id:"node:"+n.id,endpoint:n,
                icon:current===n?"check":sink?"volume":"mic",label:n.description || n.name,terminal:true})).concat([back])
        }
        if(mode==="confirmDevice")return [back,{id:"confirm",icon:"bluetooth",disabled:!picked,
            label:I18n.tr(pendingDisconnect?"Disconnect device?":"Pair device"),terminal:true}]
        if(mode==="device") {
            if(!picked || !BluetoothState.devices.includes(picked))return [back]
            const state=BluetoothState.isBusy(picked) || picked.pairing || picked.blocked
            const rows=[]
            const battery=BluetoothState.batteryText(picked)
            if(battery)rows.push(info("power","Battery",battery))
            else rows.push(info("state","Status",bluetoothStatus(picked)))
            if(output)rows.push({id:"output",icon:"headphones",label:I18n.tr("Use for audio"),
                toggle:output===Pipewire.defaultAudioSink,disabled:state})
            if(microphone)rows.push({id:"input",icon:"mic",label:I18n.tr("Use for voice"),
                toggle:microphone===Pipewire.defaultAudioSource,disabled:state})
            rows.push({id:!picked.paired?"pair":picked.connected?"detach":"attach",icon:"bluetooth",
                label:I18n.tr(!picked.paired?"Pair device":picked.connected?"Disconnect":"Connect"),disabled:state})
            if(paired)rows.push({id:"forget",icon:"trash",label:I18n.tr("Forget device"),disabled:state || !picked.paired})
            return full && rows.some(r=>!r.disabled)?rows:rows.concat([back])
        }
        const rows=[{id:"toggle",icon:wireless?"wifi":"bluetooth",label:wireless?"Wi-Fi":"Bluetooth",toggle:radio,disabled:!present}]
        if(!radio || !present)return rows
        if(wireless) {
            for(const net of NetworkManager.networks) {
                const known=NetworkManager.networksKnown.some(n=>n.ssid===net.ssid)
                rows.push({id:"network:"+net.ssid,label:net.ssid,icon:net.active?"check":security(net)==="open"?"wifi":"locked",
                    value:net.active?I18n.tr("Connected"):known?I18n.tr("Saved"):net.strength+"%",network:net,known:known})
            }
            rows.push({id:"hidden",icon:"plus",label:I18n.tr("Other network")})
        } else {
            const all=BluetoothState.pairedDevices.concat(discovering?BluetoothState.otherDevices:[])
            for(const device of all)rows.push({id:"device:"+device.address,device:device,
                label:device.name || "Bluetooth",icon:device.connected?"check":"bluetooth",
                value:[device.paired?bluetoothStatus(device):I18n.tr("Pair"),BluetoothState.batteryText(device)].filter(Boolean).join(" · ")})
        }
        const scanning=wireless?NetworkManager.scanning:BluetoothState.isScanning
        rows.push({id:"scan",icon:"refresh-cw",disabled:scanning,terminal:true,
            label:I18n.tr(scanning?"Searching…":wireless?"Scan for networks":"Find nearby devices")})
        return rows
    }
    function help() {
        if(mode==="report")return [aliasName,connectionResult()].join(" · ")
        if(job==="check" || job==="forget")return aliasName
        if(mode==="forgetNetwork")return I18n.tr(choice?.active?
            "This device will disconnect. Games and downloads may be interrupted.":
            "You will need to set up this network again to connect.")
        if(removing)return ""
        if(mode==="forgetDevice")return I18n.tr("Pair this device again to use it in the future.")
        if(routing)return aliasName
        if(result==="removeFailed")return I18n.tr("Could not forget this device.")
        if(working)return I18n.tr("Connecting…")
        if(mode==="status" && retry)return I18n.tr("Check the password for %1 and try again.").arg(aliasName)
        if(mode==="status")return result==="ok"?aliasName:message()
        if(!present)return I18n.tr(wireless?"No Wi-Fi adapter available":"No Bluetooth adapter available")
        if(mode==="confirmNetwork")return I18n.tr("Switch from %1 to %2?").arg(beforeSwitch).arg(aliasName)
        if(mode==="off")return I18n.tr(wireless?"Downloads and online games may disconnect.":"Wireless controllers and headphones may disconnect.")
        if(wireless && choice) {
            if(profile || active)return [profile?I18n.tr("These settings apply only to your account."):I18n.tr("Connected"),
                active?I18n.tr("Signal strength")+" "+choice.strength+"%":""].filter(Boolean).join(" · ")
            if(choice.known)return I18n.tr("Use the saved network settings.")
            if(["enterprise","unsupported"].includes(protection))return I18n.tr("Configure this network on the desktop.")
            if(protection==="open")return I18n.tr("This network is open. Only connect if you recognize it.")
            return I18n.tr("Leave Remember off to connect only until you disconnect.")
        }
        if(!wireless && mode) {
            if(!picked || !BluetoothState.devices.includes(picked))return I18n.tr("Device unavailable")
            if(mode==="confirmDevice")return I18n.tr(pendingDisconnect?"Disconnect device?":"Confirm the name on the device before pairing.")
            if(picked.connected && BluetoothState.batteryText(picked))return I18n.tr("Connected via Bluetooth. Battery level reported by the device.")
            return picked.blocked?I18n.tr("This device is blocked on the desktop."):bluetoothStatus(picked)
        }
        if(!radio)return I18n.tr(wireless?"Turn on Wi-Fi to find a network.":"Turn on Bluetooth to connect a device.")
        if(wireless)return activeName || I18n.tr("Choose a network or enter its name.")
        return I18n.tr("Put the accessory in pairing mode, then look for nearby devices.")
    }
    GameSheet {
        id:page
        anchors.fill:parent
        visible:!keyboard.active
        full:network.full
        centered:full && (network.working || ["status","off","confirmDevice","confirmNetwork","forgetDevice","forgetNetwork","report"].includes(network.mode))
        retainRow:!network.mode || network.mode==="device" || network.routing || network.mode==="network"
        fallbackRow:network.mode==="device"?(full?network.deviceInfo:"back"):
            network.mode==="network"?(network.active?"check":"connect"):""
        consoleSettings:full
        alignPanelTop:!full
        visualFraction:.1
        breadcrumb:full ? I18n.tr("Console settings"):""
        statusText:full ? "QuickGaming":""
        heading:network.panel.host.activeTitle || "QuickGaming"
        title:network.decisionTitle()
        accept:centered ? selected?.label || "":""
        description:network.help()
        symbol:network.mode==="forgetNetwork"?"wifi-off":!network.wireless?(network.mode==="device" && (network.output || network.microphone)?"headphones":"bluetooth"):network.mode==="status" && !["ok","unsaved"].includes(network.result)?"wifi-off":"wifi"
        rows:network.options()
        rowHeight:!full || rows.length>7?51:rows.length>5?63:81
        busy:network.busy
        onChoose:(key,step)=>network.enter(key,step)
        onDismissed:network.back()
    }
    Loader {
        id:keyboard
        anchors.fill:parent
        active:network.typing
        focus:active
        sourceComponent:GameTextEntry {
            context:"Wi-Fi"
            inset:true
            secret:network.editing==="password"
            keepWhitespace:true
            limit:secret?256:32
            scene:GameImages.landscape(network.panel.host.browser?.release || network.panel.host.entry)
            title:secret?I18n.tr("Password for %1").arg(network.aliasName):I18n.tr("Network name")
            acceptLabel:I18n.tr(secret?"Connect":"Next")
            onAccepted:value=>network.input(network.editing,value)
            onCanceled:network.closeInput()
        }
    }
}
