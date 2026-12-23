pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.services
import qs.components
import qs.settingsapp

ColumnLayout {
    id: root
    required property string section
    required property var bindingCatalog
    readonly property bool extended:!!Controllers.status.motionOptions
    readonly property var touchActions:bindingCatalog.filter(a=>a[0]<15 || [101,102].includes(a[0]) || a[0]>=114)
    readonly property var gestureNames:({tap:"Tap",two:"Two-finger tap",left:"Swipe left",
        right:"Swipe right",up:"Swipe up",down:"Swipe down"})
    readonly property var gestureKeys:Object.keys(gestureNames)
    readonly property var gestureDefaults:({tap:0,two:-1,left:13,right:14,up:11,down:12})
    readonly property var device: Controllers.pad
    readonly property var motion: device?.motionSettings || ({bias:[0,0,0],gain:100,invert:false,mode:"off",hold:-1,touch:"off"})
    readonly property var light: device?.lighting || ({mode:"system",color:"#007aff",brightness:50})
    readonly property bool lightControl: !!(device?.reversibleRGB || device?.reversiblePlayer)
    readonly property bool customLight:!["system","off"].includes(light.mode)
    readonly property bool playerLights:!!(device?.lightOptions && device.reversiblePlayer && device.reversibleRGB)
    readonly property bool batteryLights:!!(device?.lightOptions && device.reversibleRGB && device.batteryLight)
    readonly property bool showPlayer:light.indicators ?? (light.mode==="player")
    readonly property var modes: device?.reversibleRGB
        ? ["system","color","accent","player","battery","off"].filter(m=>m!=="battery" ||
              (device.lightOptions ? batteryLights : device.battery>=0) || light.mode==="battery")
        : ["system","player","off"]
    property bool pendingReplace: false
    property string pendingPath: ""
    readonly property bool profileActive:section==="profiles" && (visible || Controllers.consolePanel?.controls===root)
    readonly property bool transferring:io.running || !!pendingPath
    property var importPreview:null
    property int fileDevice:0
    signal reviewImport(bool valid)
    onProfileActiveChanged:if(!profileActive)cancelFiles()
    function cancelFiles() {
        fileDevice=0
        pendingPath=""
        importPreview=null
    }
    function importCopy() {
        if(!importPreview || fileDevice!==device?.id || !profileView.ready || !profileView.writable)return
        const item=importPreview
        importPreview=null
        Controllers.namedAction("import",{name:item.name,values:item.values})
    }
    readonly property alias profiles:profileView
    property var samples: []
    property bool sampling: false
    property int readingId:0
    property bool resumeReadings:false
    readonly property bool reading:!!(device?.motion || device?.accelerometerActive)
    readonly property bool monitoring:section==="motion" && (visible || Controllers.consolePanel?.controls===root) &&
        Controllers.connected && !Controllers.busy && !Controllers.locked && !Controllers.preview &&
        Controllers.route==="test" && Controllers.remote==="test" && !!device && !device.conflict && !device.steam
    signal calibrationFinished(var bias)
    readonly property string backend: Quickshell.shellDir+"/tahoedock/controller_files.py"
    signal notice(string text)
    spacing:18
    onSectionChanged: if(section!=="motion")endReadings()
    onMonitoringChanged:if(!monitoring)endReadings()
    function readSensors(active) {
        if(!monitoring || !device.gyro && !device.accelerometer)return
        readingId=active?device.id:0
        if(!active)cancelBias()
        Controllers.send({type:"motion",id:device.id,enabled:active})
    }
    function endReadings() {
        const id=readingId
        readingId=0
        resumeReadings=false
        cancelBias()
        if(id && device?.id===id && Controllers.remote==="test" && Controllers.route==="test" &&
           Controllers.connected && !Controllers.busy && !Controllers.locked)
            Controllers.send({type:"motion",id:id,enabled:false})
    }
    function applyMotion(change,replace=false) {
        if(!device || device.conflict || device.steam || sampling)return
        // Saving a profile stops the manager's sensors. Resume a live view
        // only if it still belongs to the same page and controller.
        resumeReadings=monitoring && reading && readingId===device.id
        Controllers.configure({motionSettings:replace?change:Object.assign({},motion,change)})
    }
    function touchAction(key) {
        return motion.gestures?.[key] ?? gestureDefaults[key]
    }
    function bindTouch(key,action) {
        if(!extended || !gestureKeys.includes(key) || !touchActions.some(a=>a[0]===action))return
        const gestures=Object.assign({},motion.gestures || {},{[key]:action})
        const swipe=!["tap","two"].includes(key)
        applyMotion({gestures:gestures,touch:swipe?"gestures":motion.touch==="off"?"cursor":motion.touch})
    }
    function clearTouch() {
        const next=Object.assign({},motion,{touch:"off"})
        for(const property of ["scroll","touchGain","gestures"])delete next[property]
        applyMotion(next,true)
    }
    function cancelBias(){sampling=false;samples=[]}
    function beginBias() {
        if(!monitoring || !device.gyro || sampling)return
        samples=[]
        sampling=true
        if(!device.motion)readSensors(true)
    }
    function rejectBias(){
        cancelBias()
        notice(I18n.tr("Keep the controller still and try again."))
        calibrationFinished(null)
    }
    function measure(values) {
        if(!sampling || !monitoring || !device.motion || readingId!==device.id)return
        if(values.some(v=>Math.abs(v)>.5)){rejectBias();return}
        samples=samples.concat([values.slice()])
        if(samples.length<40)return
        const mean=[0,1,2].map(i=>samples.reduce((sum,s)=>sum+s[i],0)/samples.length)
        if(samples.some(s=>s.some((v,i)=>Math.abs(v-mean[i])>.12))){rejectBias();return}
        cancelBias()
        applyMotion({bias:mean})
        calibrationFinished(mean)
    }
    function applyLight(change,replace=false) {
        if(!lightControl || device.steam || device.conflict)return
        Controllers.configure({lighting:replace?change:Object.assign({},light,change)})
    }
    function sendFeedback(motor,level) { Controllers.send({type:"feedback",id:device.id,motor:motor,strength:level}) }
    function files(operation,path,payload,replace) {
        if(io.running) return
        if(operation!=="report" && (!profileActive || !profileView.ready || fileDevice!==device?.id))return
        io.operation=operation
        io.payload=JSON.stringify(payload || {})
        io.command=["@@gamingPython@@/bin/python3",backend,operation,path,replace?"replace":"new"]
        io.running=true
    }
    Process {
        id:io
        property string operation
        property string payload
        stdinEnabled:true
        onStarted: {write(payload+"\n");payload=""}
        stdout:StdioCollector {
            onStreamFinished:{
                if(io.operation!=="import" || !text || !root.profileActive || root.fileDevice!==root.device?.id)return
                try {
                    const item=JSON.parse(text)
                    if(item?.version!==3 || !item?.name || !item?.values)throw new Error()
                    root.importPreview=item
                    root.reviewImport(true)
                }catch(_){root.reviewImport(false)}
            }
        }
        onExited:code=>{
            if(operation!=="report" && (!root.profileActive || root.fileDevice!==root.device?.id))return
            if(operation==="import"){
                if(code!==0)root.reviewImport(false)
            }else root.notice(I18n.tr(code===0?"File processed":"Action unavailable"))
        }
    }
    onReviewImport:valid=>{if(!valid && visible)notice(I18n.tr("Incompatible profile"))}
    signal selectFile(string operation)
    function selectedFile(operation,path,replace) {
        if(transferring || operation!=="report" && !profileView.ready)return
        importPreview=null
        fileDevice=device?.id || 0
        if(operation==="export") {
            pendingPath=path
            pendingReplace=replace
            profileView.apply("export")
        } else if(operation==="report") files("report",path,Controllers.status,replace)
        else files("import",path)
    }
    Timer {
        running:!!root.pendingPath
        interval:5000
        onTriggered:{
            root.cancelFiles()
            root.notice(I18n.tr("Action unavailable"))
        }
    }
    Connections {
        target:Controllers
        enabled:root.profileActive
        function onFailure(){root.pendingPath=""}
        function onExported(name,values) {
            if(!root.pendingPath) return
            root.files("export",root.pendingPath,{version:3,name:name,values:values},root.pendingReplace)
            root.pendingPath=""
        }
    }
    Timer {
        running:root.sampling
        interval:6000
        onTriggered:root.rejectBias()
    }
    Connections {
        target:Controllers
        function onGyroSample(values){root.measure(values)}
        function onDeviceIdChanged(){
            if(root.readingId!==Controllers.deviceId)root.endReadings()
            if(root.fileDevice!==Controllers.deviceId)root.cancelFiles()
        }
        function onFailure(){
            root.resumeReadings=false
            if(root.sampling)root.rejectBias()
        }
        function onStatusChanged() {
            if(!root.resumeReadings || !Controllers.status.mine || Controllers.status.type!=="profileChanged" ||
                Controllers.status.changed!==root.readingId)return
            root.resumeReadings=false
            Qt.callLater(()=>{
                if(root.monitoring && root.readingId===root.device.id && !root.reading)root.readSensors(true)
            })
        }
    }
    component Flag: ControllerRow {
        required property string key
        property bool confirm:false
        kind:"switch"
        checked:!!root.device?.[key]
        onToggled:value=>Controllers.configure({[key]:value},confirm)
    }
    component Amount: ControllerRow {
        required property string key
        property string unit:"%"
        kind:"slider"
        minimum:0;maximum:100;step:1
        number:root.device?.[key] ?? minimum
        value:Math.round(number)+unit
        onCommitted:amount=>Controllers.configure({[key]:Math.round(amount)})
    }
    ControllerCard {
        visible:root.section==="feedback"
        footer:I18n.tr("Each test stops after 350 ms.")
        ControllerRow { label:"Mute all vibration";kind:"switch";checked:Controllers.muted;onToggled:value=>Controllers.send({type:"mute",enabled:value}) }
        ControllerRow {
            label:"Global intensity";kind:"slider";available:!Controllers.muted
            minimum:0;maximum:100;step:1;number:Controllers.masterVibration;value:number+"%"
            onCommitted:v=>Controllers.send({type:"masterVibration",value:Math.round(v)})
        }
        Amount { label:"Profile intensity";key:"vibration";available:!Controllers.muted && Controllers.masterVibration>0 }
        Flag { label:"Navigation feedback";key:"haptic";visible:!!root.device?.rumble;available:!Controllers.muted }
        Repeater {
            model:[["low","Low-frequency motor"],["high","High-frequency motor"],["both","Both motors"],
                ["leftTrigger","Left trigger"],["rightTrigger","Right trigger"],["triggers","Both triggers"]]
            ControllerRow {
                required property int index
                required property var modelData
                visible:index<3?!!root.device?.rumble:!!root.device?.triggerRumble
                label:modelData[1];kind:"button";buttonText:"Test"
                available:!Controllers.muted && Controllers.masterVibration>0 && root.device?.vibration>0
                onActivated:root.sendFeedback(modelData[0],100)
            }
        }
        ControllerRow { label:"Stop vibration";kind:"button";buttonText:"Stop";onActivated:root.sendFeedback("both",0) }
    }
    ControllerCard {
        visible:root.section==="lighting"
        footer:I18n.tr("Quickintosh only changes lights when the previous state can be restored.")
        ControllerRow {
            label:"Light source";kind:"choice"
            available:root.lightControl
            choices:root.modes.map(m=>({system:"System",color:"Color",accent:"Accent color",player:"Player number",battery:"Battery",off:"Off"})[m])
            selection:root.modes.indexOf(root.light.mode)
            onPicked:i=>root.applyLight({mode:root.modes[i]})
        }
        ControllerRow { visible:root.light.mode==="color" && !!root.device?.reversibleRGB;label:"Color";kind:"color";value:root.light.color;onEdited:text=>root.applyLight({color:text}) }
        ControllerRow { visible:!!root.device?.reversibleRGB && !["off","system"].includes(root.light.mode);label:"Brightness";kind:"slider";minimum:0;maximum:100;step:1;number:root.light.brightness;value:number+"%";onCommitted:v=>root.applyLight({brightness:Math.round(v)}) }
        ControllerRow {
            visible:root.playerLights
            label:"Player indicator";kind:"switch";available:root.customLight
            checked:root.customLight && root.showPlayer
            onToggled:v=>root.applyLight({indicators:v})
        }
        ControllerRow {
            visible:root.batteryLights && root.light.mode!=="battery"
            label:"Warn about low battery";kind:"switch";available:root.customLight
            checked:root.customLight && !!root.light.lowBattery
            onToggled:v=>root.applyLight({lowBattery:v})
        }
        ControllerRow {
            label:"Device feedback"
            value:!root.lightControl?I18n.tr("Readback unavailable"):root.light.mode==="system"?I18n.tr("System"):
                I18n.tr(root.device?.ledAccepted?"Driver confirmed":"Unconfirmed")
        }
        ControllerRow {
            visible:!!root.device?.appliedColor
            label:"Applied color"
            value:root.device?.appliedColor || ""
        }
    }
    ControllerCard {
        visible:root.section==="motion"
        ControllerRow {
            visible:!!(root.device?.gyro || root.device?.accelerometer)
            label:"Read motion sensors";kind:"switch";available:root.monitoring && !root.sampling
            checked:!!(root.device?.motion || root.device?.accelerometerActive)
            onToggled:v=>root.readSensors(v)
        }
        ControllerRow { visible:!!root.device?.motion;label:"Gyroscope";value:Controllers.gyro.map((n,i)=>(n-root.motion.bias[i]).toFixed(2)).join("  ")+" rad/s" }
        ControllerRow { visible:!!root.device?.accelerometerActive;label:"Accelerometer";value:Controllers.accel.map(n=>n.toFixed(1)).join("  ")+" m/s²" }
        ControllerRow {
            visible:!!root.device?.motion
            label:"Calibrate at rest";kind:"button";available:!root.sampling
            buttonText:root.sampling?"Measuring…":"Calibrate"
            onActivated:root.beginBias()
        }
        ControllerRow { visible:!!root.device?.gyro;label:"Sensitivity";kind:"slider";minimum:1;maximum:400;step:1;number:root.motion.gain;value:number+"%";onCommitted:v=>root.applyMotion({gain:Math.round(v)}) }
        ControllerRow { visible:!!root.device?.gyro && root.extended;label:"Invert X";kind:"switch";checked:!!root.motion.invertX;onToggled:v=>root.applyMotion({invertX:v}) }
        ControllerRow { visible:!!root.device?.gyro;label:"Invert Y";kind:"switch";checked:root.motion.invert;onToggled:v=>root.applyMotion({invert:v}) }
        ControllerRow {
            visible:!!root.device?.gyro
            label:"Gyroscope";kind:"choice"
            choices:["Off","Cursor","Right stick"]
            selection:["off","cursor","stick"].indexOf(root.motion.mode)
            onPicked:i=>root.applyMotion({mode:["off","cursor","stick"][i]})
        }
        ControllerRow {
            visible:!!root.device?.gyro && root.motion.mode!=="off"
            label:"While holding";kind:"choice"
            choices:[I18n.tr("Always")].concat((root.device?.buttons || []).map(i=>Controllers.nameFor(i)))
            selection:(root.device?.buttons || []).indexOf(root.motion.hold)+1
            onPicked:i=>root.applyMotion({hold:i?root.device.buttons[i-1]:-1})
        }
        ControllerRow {
            visible:root.device?.touchpads>0
            label:"Touchpad";kind:"choice";choices:["Off","Cursor","Gestures"]
            selection:["off","cursor","gestures"].indexOf(root.motion.touch)
            onPicked:i=>root.applyMotion({touch:["off","cursor","gestures"][i]})
        }
        ControllerRow {
            visible:root.extended && root.device?.touchpads>0 && root.motion.touch==="cursor"
            label:"Pointer speed";kind:"slider";minimum:10;maximum:300;step:1
            number:root.motion.touchGain ?? 100;value:number+"%"
            onCommitted:v=>root.applyMotion({touchGain:Math.round(v)})
        }
        ControllerRow {
            visible:root.extended && root.device?.touchpads>0 && root.motion.touch!=="off"
            label:"Two-finger scrolling";kind:"switch";checked:root.motion.scroll!==false
            onToggled:v=>root.applyMotion({scroll:v})
        }
        Repeater {
            model:root.section==="motion" && root.extended && root.device?.touchpads>0 && root.motion.touch!=="off"
                ? root.gestureKeys : []
            ControllerRow {
                required property string modelData
                visible:root.motion.touch==="gestures" || ["tap","two"].includes(modelData)
                label:root.gestureNames[modelData];kind:"choice"
                choices:root.touchActions.map(a=>a[1])
                selection:root.touchActions.findIndex(a=>a[0]===root.touchAction(modelData))
                onPicked:i=>root.bindTouch(modelData,root.touchActions[i][0])
            }
        }
        ControllerRow {
            visible:root.extended && root.device?.touchpads>0
            label:"Restore touchpad";kind:"button";buttonText:"Restore"
            onActivated:root.clearTouch()
        }
        Rectangle {
            visible:root.device?.touchpads>0
            Layout.fillWidth:true;implicitHeight:94;radius:12
            color:Qt.alpha(Theme.textPrimary,.09)
            Repeater {
                model:Controllers.touch
                Rectangle {
                    required property var modelData
                    width:14;height:14;radius:7;color:Theme.accent
                    x:modelData.x*(parent.width-width);y:modelData.y*(parent.height-height)
                }
            }
        }
    }
    ControllerCard {
        visible:root.section==="navigation"
        ControllerRow {
            label:"Navigate Quickintosh with a controller";kind:"switch"
            checked:SettingsPreferences.accessibility.controllerNavigation
            onToggled:value=>SettingsPreferences.accessibility.controllerNavigation=value
        }
        ControllerRow {
            label:"Navigation player";kind:"button"
            readonly property bool current:Controllers.captain===root.device?.id
            available:!current && Controllers.eligible(root.device)
            buttonText:current?I18n.tr("Player %1").arg(root.device?.player || 1):"Take control"
            onActivated:Controllers.take(root.device.id)
        }
        Amount { label:"Stick threshold";key:"threshold";minimum:25;maximum:90 }
        Flag { label:"Invert Y";key:"invert" }
        ControllerRow { label:"Right stick";kind:"switch";checked:!!root.device?.calibration?.right;onToggled:v=>Controllers.configure({calibration:Object.assign({},root.device.calibration,{right:v})}) }
        ControllerRow { label:"Use stick as cursor";kind:"switch";checked:SettingsPreferences.accessibility.controllerCursor;onToggled:v=>SettingsPreferences.accessibility.controllerCursor=v }
    }
    ControllerCard {
        visible:root.section==="access"
        Flag { label:"Swap confirm and back";key:"swap";confirm:true }
        Flag { label:"Sticky modifier";key:"sticky" }
        Flag { visible:root.device?.sequential!==undefined;label:"Sequential combinations";key:"sequential" }
        Flag { visible:root.device?.doubleForHold!==undefined;label:"Double tap instead of holding";key:"doubleForHold" }
        Amount { visible:root.device?.doubleTapMs!==undefined;label:"Double tap window";key:"doubleTapMs";minimum:150;maximum:650;step:10;unit:" ms" }
        Amount { visible:root.device?.holdMs!==undefined;label:"Hold duration";key:"holdMs";minimum:300;maximum:1600;step:20;unit:" ms" }
        Amount { label:"Repeat delay";key:"repeatDelay";minimum:180;maximum:1200;step:10;unit:" ms" }
        Amount { label:"Repeat interval";key:"repeatRate";minimum:40;maximum:500;step:5;unit:" ms" }
        ControllerRow { label:"Hold to delete";kind:"switch";checked:SettingsPreferences.accessibility.controllerDelete;onToggled:v=>SettingsPreferences.accessibility.controllerDelete=v }
        ControllerRow { label:"Reduce Motion";kind:"switch";checked:SettingsPreferences.accessibility.reduceMotion;onToggled:v=>SettingsPreferences.accessibility.reduceMotion=v }
        ControllerRow { label:"Increase Contrast";kind:"switch";checked:SettingsPreferences.accessibility.increaseContrast;onToggled:v=>SettingsPreferences.accessibility.increaseContrast=v }
        ControllerRow { label:"Reduce Transparency";kind:"switch";checked:SettingsPreferences.accessibility.reduceTransparency;onToggled:v=>SettingsPreferences.accessibility.reduceTransparency=v }
    }
    ControllerCard {
        visible:root.section==="profiles" && !!root.importPreview
        title:I18n.tr("Import profile?")
        ControllerRow {
            label:"Profile name";value:root.importPreview?.name || ""
            description:"Importing creates a separate copy and keeps your current profile."
        }
        ControllerRow {
            label:"Import copy";kind:"button";buttonText:"Import"
            available:profileView.ready && profileView.writable && !root.transferring
            onActivated:root.importCopy()
        }
        ControllerRow {
            label:"Cancel";kind:"button";buttonText:"Cancel"
            onActivated:root.cancelFiles()
        }
    }
    ControllerProfiles {
        id:profileView
        visible:root.section==="profiles"
        presenting:root.profileActive
        onTransfer:operation=>root.selectFile(operation)
        onNotice:text=>root.notice(text)
    }
    function report() {
        selectFile("report")
    }
}
