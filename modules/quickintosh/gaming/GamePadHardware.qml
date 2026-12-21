pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// Only device capabilities confirmed by the manager are adjustable. Sensor
// streams belong to ControllerOptions, shared by both settings surfaces.
GameSheet {
    id:view
    required property var ui
    readonly property var host:ui.host
    readonly property var device:ui.device
    readonly property var controls:host.controls
    readonly property var motion:controls.motion
    readonly property var light:controls.light
    readonly property bool lighting:ui.page==="lighting"
    readonly property bool extended:controls.extended
    readonly property bool reading:controls.reading
    readonly property bool available:!!device && host.controlsEnabled && host.activeClient && visible &&
        device.id===Controllers.deviceId && Controllers.route==="test" && Controllers.remote==="test"
    readonly property bool writable:available && !device.conflict && !device.steam
    readonly property bool calibrating:level==="bias"
    readonly property bool touchPage:["touch","gestures","gesture"].includes(level)
    readonly property bool paletteOpen:lighting && level==="palette"
    readonly property bool enabledLight:controls.customLight
    readonly property var presets:["#308dff","#a995fc","#f599c5","#fc8276","#ffc661","#70e2b6","#f4f6fa"]
    readonly property string profileColor:(light.color || "").toLowerCase()
    readonly property var colors:/^#[a-f0-9]{6}$/.test(profileColor) && !presets.includes(profileColor)
        ? presets.concat([profileColor]) : presets
    readonly property var names:["Blue","Purple","Pink","Red","Orange","Green","White"]
    readonly property var touchActions:controls.touchActions
    readonly property var gestureKeys:controls.gestureKeys
    readonly property var gestureNames:controls.gestureNames
    readonly property var modes:controls.modes.filter(m=>m!=="off")
    readonly property var sources:({color:"Color",accent:"Accent color",player:"Player number",battery:"Battery"})
    readonly property var effectLabels:({off:"Off",cursor:"Cursor",stick:"Right stick",gestures:"Gestures"})
    readonly property int surfaceCount:Math.min(8,device?.touchpads || 0)
    property int surfaceIndex:0
    property string gesture:"tap"
    property string level:""
    property var history:[]
    property string lastMode:""
    property string sensor:"gyro"
    property bool priorReadings:false
    property int colorIndex:0
    property string pickedColor:""
    property string calibrationResult:""
    property var pendingBias:null
    property var readings:[]
    full:true
    externalHeader:true
    inheritBackground:true
    dismissOnBackground:false
    columnFraction:.478
    rowHeight:rows.length>6?61:rows.length>5?65:75
    centered:calibrating || paletteOpen || level==="reset"
    decisionPicker:paletteOpen
    decisionAspect:paletteOpen ? .68 : .57
    visualFraction:lighting?.275:.213
    feature:paletteOpen?colorPicker:lighting || level==="reset"?null:wave
    artwork:lighting && !centered?ControllerPhotos.source(host.photo?.artwork || ""):""
    title:pageTitle()
    symbol:level==="reset"?"rotate-ccw":lighting?"sun":touchPage?"layout":"chart"
    description:guidance()
    rows:items()
    accept:paletteOpen?I18n.tr("Apply"):centered?selected?.label || "":selected?.stepper?I18n.tr("Adjust"):""
    busy:!available
    customNavigation:code=>{
        if(code===1 || code===6){host.back();return true}
        if(!available)return true
        if(controls.sampling){if(!code)host.back();return true}
        if(paletteOpen){
            if(code===13 || code===14 || code===9 || code===10){
                pickColor((colorIndex+colors.length+([13,9].includes(code)?-1:1))%colors.length)
            }else if(!code)applyColor()
            return true
        }
        return false
    }
    onDismissed:host.back()
    onChoose:(id,delta)=>change(id,delta)
    Component.onCompleted:{
        if(!device?.gyro && device?.accelerometer)sensor="accel"
        if(lighting && enabledLight)lastMode=light.mode
        if(!lighting && ui.touchReturn && ui.touchReturn===device?.id){
            ui.touchReturn=0
            openTouch()
            focusKey("click")
        }
    }
    onSensorChanged:readings=[]
    onReadingChanged:if(!reading)readings=[]
    onAvailableChanged:if(!available && controls?.sampling)controls.cancelBias()
    onSurfaceCountChanged:if(surfaceIndex>=surfaceCount)surfaceIndex=0
    Timer {
        running:view.calibrating && view.calibrationResult==="pending"
        interval:4000
        onTriggered:view.calibrationResult="unconfirmed"
    }
    Connections {
        target:view.controls
        function onCalibrationFinished(bias) {
            if(!view.calibrating)return
            view.pendingBias=bias
            view.calibrationResult=bias?"pending":"failed"
            if(!view.priorReadings)view.controls.endReadings()
        }
    }
    Connections {
        target:Controllers
        function onStatusChanged() {
            if(view.calibrationResult!=="pending" || !view.calibrating || !Controllers.status.mine ||
               Controllers.status.changed!==view.device?.id || Controllers.status.type!=="profileChanged")return
            const saved=Controllers.status.devices?.find(d=>d.id===view.device?.id)?.motionSettings?.bias
            view.calibrationResult=saved?.length===3 && view.pendingBias?.every((n,i)=>Math.abs(n-saved[i])<.000001)
                ?"saved":"unconfirmed"
            view.index=0
        }
        function onFailure(){
            if(view.calibrating && view.calibrationResult==="pending")view.calibrationResult="unconfirmed"
        }
        function onGyroSample(values){if(view.sensor==="gyro")view.record(values)}
        function onAccelSample(values){if(view.sensor==="accel")view.record(values)}
    }
    Component {id:wave;GamePadTrace {panel:view}}
    Component {
        id:colorPicker
        Item {
            Image {
                anchors.horizontalCenter:parent.horizontalCenter
                width:parent.width
                height:parent.height*.72
                source:ControllerPhotos.source(view.host.photo?.artwork || "")
                fillMode:Image.PreserveAspectFit
                sourceSize.width:Math.round(width*1.5)
                asynchronous:true
                smooth:true
                visible:status===Image.Ready
                id:photo
            }
            GameSymbol {
                visible:!photo.visible
                anchors.centerIn:photo
                iconName:"sun"
                size:Math.round(photo.height*.55)
                foreground:view.pickedColor || "white"
            }
            Row {
                id:swatches
                anchors.horizontalCenter:parent.horizontalCenter
                anchors.bottom:parent.bottom
                anchors.bottomMargin:parent.height*.02
                readonly property real slot:parent.width/(view.colors.length-.28)
                spacing:slot*.28
                Repeater {
                    model:view.colors
                    delegate:Rectangle {
                        id:swatch
                        required property int index
                        required property string modelData
                        readonly property bool selected:index===view.colorIndex
                        width:swatches.slot*.72
                        height:width
                        radius:width/2
                        color:modelData
                        scale:selected?1.09:1
                        Behavior on scale {NumberAnimation {duration:GameMotion.duration(180)}}
                        Rectangle {
                            anchors.fill:parent;anchors.margins:-swatch.width*.13
                            color:"transparent";radius:width/2
                            border.width:Math.max(2,view.unit*2)
                            border.color:"white";visible:swatch.selected
                        }
                        Accessible.role:Accessible.RadioButton
                        Accessible.name:view.colorName(index)
                        Accessible.checked:selected
                        Accessible.onPressAction:view.pickColor(index)
                        HoverHandler {cursorShape:Qt.PointingHandCursor}
                        TapHandler {onTapped:view.pickColor(swatch.index)}
                    }
                }
            }
        }
    }
    function colorName(i) {
        return names[i]?I18n.tr(names[i]):(colors[i] || profileColor).toUpperCase()
    }
    function pickColor(next) {
        colorIndex=next
        pickedColor=colors[next]
    }
    function applyColor() {
        if(!writable || !paletteOpen || !device.reversibleRGB || !colors.includes(pickedColor))return
        controls.applyLight({mode:"color",color:pickedColor})
        lastMode="color"
        backLevel()
    }
    function record(values) {
        if(lighting || !available || !reading || touchPage || !values || values.length!==3)return
        readings=readings.slice(-79).concat([values.slice()])
    }
    function pageTitle() {
        if(lighting)return I18n.tr(paletteOpen?"Lighting color":level==="reset"?"Restore lighting?":"Lighting")
        if(level==="gesture")return I18n.tr(gestureNames[gesture])
        if(calibrating)return I18n.tr(calibrationResult==="saved"?"Calibration saved":"Keep the controller still")
        return I18n.tr(({gyro:"Gyroscope",touch:"Touchpad",gestures:"Touchpad gestures",sensors:"Sensors"})[level] || "Motion and touchpad")
    }
    function guidance() {
        if(!device)return ""
        if(lighting){
            if(paletteOpen)return colorName(colorIndex)
            if(level==="reset")return I18n.tr("Return the lights to the system and clear this profile’s lighting settings?")
            if(!controls.lightControl)return I18n.tr("Quickintosh only changes lights when the previous state can be restored.")
            if(selected?.id==="lowBattery")return I18n.tr("The light turns red at 15% battery or less until you charge the controller.")
            if(selected?.id==="indicators")return I18n.tr("Show the player number independently of the profile color.")
            return I18n.tr("The controller driver confirms the applied color. System restores the previous lighting.")
        }
        if(calibrating){
            if(calibrationResult==="saved")return I18n.tr("The gyroscope offset is saved for this profile.")
            if(calibrationResult==="unconfirmed")return I18n.tr("Couldn’t confirm the calibration. Try again.")
            if(calibrationResult==="pending")return I18n.tr("Saving calibration…")
            if(calibrationResult==="failed")return I18n.tr("Keep the controller still and try again.")
            if(controls.sampling)return I18n.tr("Measuring…")+"  "+controls.samples.length+" / 40"
            return I18n.tr("Set the controller on a flat surface and leave it still.")
        }
        if(touchPage)return I18n.tr(level==="touch"?"Move a finger across the touchpad to check its position.":
            "Each gesture controls one action in Quickintosh.")
        if(level==="gyro")return I18n.tr("Use motion to move the pointer or navigate with the controller.")
        if(level==="sensors" && reading)return sensor==="accel"?"X · Y · Z   /   m/s²":"X · Y · Z   /   rad/s"
        return I18n.tr("Sensor readings stop when you leave this screen.")
    }
    function enter(next,key="") {
        history=history.concat([{level:level,key:selected?.id || ""}])
        level=next
        focusKey(key)
    }
    function focusKey(key) {
        index=selectable(Math.max(0,rows.findIndex(r=>r.id===key)))
        Qt.callLater(reveal)
    }
    function openTouch() {
        if(!surfaceCount || touchPage)return
        focusKey("touch")
        enter("touch")
    }
    function backLevel(){
        if(!level)return false
        if(calibrating){
            if(calibrationResult==="pending")return true
            controls.cancelBias()
            if(!priorReadings)controls.endReadings()
            calibrationResult=""
        }
        const before=history[history.length-1]
        history=history.slice(0,-1)
        level=before?.level || ""
        focusKey(before?.key || "")
        return true
    }
    function row(id,label,icon,value="",opts={}) {
        return Object.assign({id:id,label:I18n.tr(label),icon:icon,value:value},opts)
    }
    function flag(id,label,icon,value,allowed=true) {
        return row(id,label,icon,"",{toggle:!!value,disabled:!writable || !allowed})
    }
    function step(id,label,icon,value,allowed=true) {
        return row(id,label,icon,value,{stepper:true,disabled:!writable || !allowed})
    }
    function info(id,label,icon,value) {
        return row(id,label,icon,value,{disabled:true,informational:true,terminal:true})
    }
    function lights() {
        if(paletteOpen)return [row("apply","Apply","check")]
        if(level==="reset")return [row("cancel","Cancel",""),row("defaults","Restore","")]
        const rows=[]
        if(controls.lightControl) {
            rows.push(flag("allow","Enable lighting","sun",enabledLight),
                step("source","Light source","sliders",I18n.tr(sources[light.mode] || (light.mode==="system"?"System":"Off")),modes.length>1))
            if(device.reversibleRGB){
                const i=colors.indexOf(profileColor)
                rows.push(row("color","Profile color","disc",colorName(i),{tint:light.color,disabled:!writable}),
                    step("brightness","Brightness","sun",light.brightness+"%",enabledLight))
                if(controls.playerLights)rows.push(flag("indicators","Player indicator","game",enabledLight && controls.showPlayer,enabledLight))
                if(controls.batteryLights && light.mode!=="battery")rows.push(
                    flag("lowBattery","Warn about low battery","battery",enabledLight && light.lowBattery,enabledLight))
            }
        }
        rows.push(info("status","Device feedback","check-circle",!controls.lightControl?I18n.tr("Readback unavailable"):
            light.mode==="system"?I18n.tr("System"):device.ledAccepted?I18n.tr("Driver confirmed"):I18n.tr("Unconfirmed")))
        if(device.appliedColor && device.ledAccepted)rows.push(info("applied","Applied color","disc",
            device.appliedColor.toUpperCase()))
        if(controls.lightControl)rows.push(row("reset","Restore lighting","rotate-ccw","",{disabled:!writable}))
        else rows.push(row("return","Back","back","",{rotation:180,terminal:true}))
        return rows
    }
    function entryAction(key) {
        const code=controls.touchAction(key)
        return I18n.tr(touchActions.find(a=>a[0]===code)?.[1] || "Disabled")
    }
    function numbers(data) {
        if(!data?.length)return "—"
        return data.map(v=>Number(v).toLocaleString(Qt.locale(I18n.localeName),"f",2)).join("   ")
    }
    function items() {
        if(!device || !controls)return []
        if(lighting)return lights()
        if(calibrating){
            if(calibrationResult==="saved")return [row("return","Done","check")]
            if(calibrationResult==="pending" || controls.sampling)return [row("cancel","Cancel","","",{disabled:calibrationResult==="pending"})]
            return [row("sample",calibrationResult?"Try again":"Calibrate","target"),row("cancel","Cancel","")]
        }
        if(level==="sensors"){
            const result=[flag("read","Read motion sensors","radio",reading)]
            if(device.gyro && device.accelerometer)result.push(step("sensor","Chart","chart",I18n.tr(sensor==="gyro"?"Gyroscope":"Accelerometer")))
            for(const name of ["gyro","accel"]){
                if(name==="gyro"?!device.gyro:!device.accelerometer)continue
                const values=name==="gyro"?Controllers.gyro:Controllers.accel
                const live=name==="gyro"?device.motion:device.accelerometerActive
                const prefix=name==="gyro"?I18n.tr("Gyroscope"):I18n.tr("Accelerometer")
                const suffix=name==="gyro"?" rad/s":" m/s²"
                for(const [i,axis] of ["X","Y","Z"].entries())result.push({
                    id:name+i,icon:name==="gyro"?"move":"chart",label:prefix+" "+axis,terminal:true,
                    informational:true,disabled:true,value:live && Number.isFinite(values[i])?numbers([values[i]])+suffix:"—"})
            }
            result.push(row("return","Back","back","",{rotation:180,terminal:true}))
            return result
        }
        if(level==="gyro") {
            const result=[step("mode","Mode","move",I18n.tr(effectLabels[motion.mode])),
                step("hold","While holding","game",motion.hold<0?I18n.tr("Always"):Controllers.nameFor(motion.hold,device),motion.mode!=="off"),
                step("gain","Sensitivity","sliders",motion.gain+"%")]
            if(extended)result.push(flag("invertX","Invert X","move",motion.invertX))
            result.push(flag("invert","Invert Y","move",motion.invert),row("bias","Calibrate at rest","target","",{disabled:!writable}))
            return result
        }
        if(level==="touch"){
            const result=[step("touchMode","Mode","layout",I18n.tr(effectLabels[motion.touch]))]
            if(surfaceCount>1)result.push(step("surface","Touchpad","layout",String(surfaceIndex+1)+" / "+surfaceCount))
            if(extended){
                result.push(step("speed","Pointer speed","sliders",(motion.touchGain ?? 100)+"%",motion.touch==="cursor"),
                    flag("scroll","Two-finger scrolling","move",motion.scroll!==false,motion.touch!=="off"),
                    row("gestures","Gestures","move","",{disabled:!writable}))
            }
            if(device.buttons?.includes(20))result.push(row("click","Click","game",I18n.tr(host.editor.semantic.find(a=>
                a[0]===(device.bindings?.[20]?.tap ?? 20))?.[1] || "Default"),{disabled:!writable}))
            result.push(row("clearTouch","Restore touchpad","rotate-ccw","",{disabled:!writable}))
            return result
        }
        if(level==="gestures")return gestureKeys.map(key=>row(key,gestureNames[key],key==="tap" || key==="two"?"circle":"arrow",
            entryAction(key),{rotation:({left:90,right:-90,up:180})[key] || 0,disabled:!writable}))
        if(level==="gesture")return touchActions.map(a=>row(String(a[0]),a[1],ui.actionIcon(a[0]),
            (controls.touchAction(gesture))===a[0]?I18n.tr("In use"):"",{terminal:true}))
        const result=[]
        if(device.gyro || device.accelerometer)result.push(
            flag("read","Read motion sensors","radio",reading),
            row("sensors","Sensors","chart",reading?numbers(device.motion?Controllers.gyro:Controllers.accel):I18n.tr("Off")))
        if(device.gyro)result.push(row("gyro","Gyroscope","move",I18n.tr(effectLabels[motion.mode])),
            row("bias","Calibrate at rest","target","",{disabled:!writable}))
        if(surfaceCount)result.push(row("touch","Touchpad","layout",I18n.tr(effectLabels[motion.touch])))
        if(surfaceCount && extended)result.push(row("gestures","Gestures","move","",{disabled:!writable}))
        return result
    }
    function cycle(values,current,delta) {
        const start=values.indexOf(current)
        if(start<0)return delta<0?values[values.length-1]:values[0]
        return values[(start+delta+values.length)%values.length]
    }
    function lightingAction(key,step) {
        if(!controls.lightControl || !writable)return
        if(key==="allow"){
            if(enabledLight)lastMode=light.mode
            controls.applyLight({mode:enabledLight?"off":modes.includes(lastMode) && lastMode!=="system"?lastMode:modes[1]})
        }else if(key==="source") {
            const next=cycle(modes,light.mode,step)
            if(next!=="system")lastMode=next
            controls.applyLight({mode:next})
        }else if(key==="brightness")controls.applyLight({brightness:Math.min(100,Math.max(0,light.brightness+step))})
        else if(key==="indicators")controls.applyLight({indicators:!controls.showPlayer})
        else if(key==="lowBattery")controls.applyLight({lowBattery:!light.lowBattery})
        else if(key==="color"){
            pickColor(Math.max(0,colors.indexOf(profileColor)))
            enter("palette")
        }else if(key==="apply")applyColor()
        else if(key==="reset")enter("reset")
        else if(key==="defaults"){
            lastMode=""
            controls.applyLight({mode:"system",brightness:50,color:"#007aff"},true)
            backLevel()
        }
    }
    function change(key,delta) {
        if(!available || !selected || selected.id!==key || selected.disabled)return
        if(key==="return" || key==="cancel"){host.back();return}
        const amount=delta || 1
        if(lighting){lightingAction(key,amount);return}
        if(["sensors","gyro","gestures"].includes(key)){enter(key);return}
        if(key==="touch"){openTouch();return}
        if(key==="sensor"){sensor=sensor==="gyro"?"accel":"gyro";return}
        if(key==="surface"){surfaceIndex=(surfaceIndex+amount+surfaceCount)%surfaceCount;return}
        if(!writable)return
        if(key==="read"){controls.readSensors(!reading);return}
        if(key==="bias"){
            sensor="gyro"
            priorReadings=reading
            calibrationResult=""
            enter("bias");return
        }
        if(key==="sample"){calibrationResult="";controls.beginBias();return}
        if(key==="mode")controls.applyMotion({mode:cycle(["off","cursor","stick"],motion.mode,amount)})
        else if(key==="hold")controls.applyMotion({hold:cycle([-1].concat(device.buttons || []),motion.hold,amount)})
        else if(key==="gain")controls.applyMotion({gain:Math.min(400,Math.max(1,motion.gain+amount))})
        else if(key==="invert" || key==="invertX")controls.applyMotion({[key]:!motion[key]})
        else if(key==="touchMode")controls.applyMotion({touch:cycle(["off","cursor","gestures"],motion.touch,amount)})
        else if(key==="speed")controls.applyMotion({touchGain:Math.min(300,Math.max(10,(motion.touchGain ?? 100)+amount))})
        else if(key==="scroll")controls.applyMotion({scroll:motion.scroll===false})
        else if(key==="click"){const studio=ui;studio.touchReturn=device.id;host.open("buttons");studio.edit(20)}
        else if(key==="clearTouch")controls.clearTouch()
        else if(level==="gestures"){
            gesture=key
            enter("gesture",String(controls.touchAction(key)))
        }else if(level==="gesture"){
            controls.bindTouch(gesture,Number(key))
            backLevel()
        }
    }
}
