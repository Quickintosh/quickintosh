pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// This view uses the same device, per-profile responses and IPC validation
// as the desktop panel. A measurement belongs to one physical instance.
GameSheet {
    id:view
    required property var ui
    readonly property var host:ui.host
    readonly property var device:ui.device
    readonly property var tester:host.tester
    readonly property int instance:device?.id || 0
    readonly property var axes:device?.axes || []
    readonly property var sticks:tester.unlocked.filter(i=>i<2)
    readonly property var triggers:tester.unlocked.filter(i=>i>=2)
    readonly property bool sound:ui.page==="feedback"
    readonly property bool ready:host.controlsEnabled && !!device && !Controllers.preview
    readonly property bool canPulse:ready && Controllers.supportsFeedback(device) && !Controllers.muted &&
        Controllers.masterVibration>0 && device.vibration>0
    readonly property bool measuring:!sound && (!!level || busy)
    readonly property bool centering:level==="neutral"
    readonly property bool travel:level==="range"
    readonly property bool calibration:centering || travel || level==="review"
    readonly property bool triggerView:level==="triggers" || level==="trigger" ||
        level==="curve" && group>=2 || calibration && triggerTest
    readonly property bool graph:!sound || level==="motors"
    readonly property var reading:tester.tuning[group]
    readonly property var measured:axes.filter(i=>triggerTest?i>=4:i<4)
    readonly property bool complete:measured.length>0 && measured.every(i=>
        (positive[i] || 0)>=.45 && (triggerTest || -(negative[i] || 0)>=.45))
    readonly property var limits:tester.calibration
    readonly property string profileName:Controllers.named(device?.profile)
    readonly property string stickName:I18n.tr(tester.names[group] || "Stick")
    readonly property bool activePad:visible && enabled && host.activeClient && !Controllers.locked &&
        !!instance && instance===Controllers.deviceId && Controllers.route==="test" && Controllers.remote==="test"
    property int group:0
    property string level:""
    property var history:[]
    property bool triggerTest:false
    property int samples:0
    property var centre:[]
    property var positive:[]
    property var negative:[]
    property var drift:[0,0]
    property var circles:[[],[]]
    property bool settling:false
    property bool testing:false
    property int held:-1
    property string motor:""
    property string requestedMotor:""
    property bool unstable:false
    full:true
    inheritBackground:true
    externalHeader:true
    dismissOnBackground:false
    centered:calibration || level==="restore"
    columnFraction:.478
    visualFraction:level==="curve" ? .24 : triggerView || level==="motors" ? .165 : sound ? .275 : .249
    feature:graph && level!=="restore"?plot:null
    artwork:!graph && device?ControllerPhotos.source(host.photo?.artwork || ""):""
    symbol:level==="restore"?"rotate-ccw":sound?"game":"move"
    title:headingText()
    description:helpText()
    busy:!ready
    rows:choices()
    rowHeight:rows.length>7?56:rows.length>5?63:rows.length>4?70:78
    shortcut:sound && canPulse?I18n.tr("Test"):""
    secondaryShortcut:sound?I18n.tr("Stop"):""
    accept:centered?selected?.label || "":selected?.stepper?I18n.tr("Adjust"):""
    customNavigation:code=>{
        if(code===1){host.back();return true}
        if(!activePad || !ready)return true
        if(code===6){host.back();return true}
        if(code===5 && !measuring){Controllers.open("overlay");return true}
        if(code===2 && sound){pulse(level==="motors" && selected?.motor?selected.id:device.rumble?"both":"triggers",2);return true}
        if(code===3 && sound){stopTest(-1);return true}
        return false
    }
    onDismissed:host.back()
    onChoose:(key,delta)=>run(key,delta)
    onShoulder:forward=>{if(!level)ui.chooseTab(ui.tab+(forward?1:-1))}
    onShortcutPressed:navigate(2)
    onSecondaryPressed:navigate(3)
    property bool initialized:false
    onSoundChanged:if(initialized)resetView()
    onInstanceChanged:if(initialized)resetView()
    onActivePadChanged:if(!activePad){stopTest(-1);settling=false;testing=false}
    Component.onCompleted:{initialized=true;resetView()}
    Component.onDestruction:stopTest(-1)

    Component {id:plot;GamePadGraph {tuning:view}}
    Timer {
        interval:33
        repeat:true
        running:view.activePad && (view.settling || view.travel || view.testing)
        onTriggered:view.sample()
    }
    Timer {
        interval:3500
        running:view.settling
        onTriggered:{
            view.settling=false
            view.unstable=true
            view.index=0
        }
    }
    Connections {
        target:Controllers
        function onFeedbackResult(ok,active,id) {
            if(id!==view.instance || !view.requestedMotor || !ok || !active || !view.activePad)return
            view.motor=view.requestedMotor
            view.requestedMotor=""
        }
        function onFailure() {
            view.requestedMotor=""
            if(!view.motor)view.held=-1
        }
    }
    Timer {id:pulseTimer;interval:350;onTriggered:{view.motor="";view.requestedMotor="";view.held=-1}}
    Timer {id:cooldown;interval:550}
    function stopTest(button) {
        if((!motor && !requestedMotor) || (button>=0 && button!==held))return
        if(instance===Controllers.deviceId && ready && Controllers.remote==="test")
            host.controls.sendFeedback("both",0)
        motor=""
        requestedMotor=""
        held=-1
        pulseTimer.stop()
    }
    function pulse(name,key) {
        if(!activePad || !canPulse || !name || cooldown.running)return
        const triggers=["leftTrigger","rightTrigger","triggers"].includes(name)
        if(triggers?!device.triggerRumble:!device.rumble)return
        requestedMotor=name
        cooldown.restart()
        held=key===0 && device.swap?1:key
        pulseTimer.restart()
        host.controls.sendFeedback(name,100)
    }
    function resetView(){
        if(!ui || !tester)return
        history=[]
        group=tester.unlocked[0] || 0
        triggerTest=false
        jump("")
    }
    function jump(next,key="") {
        stopTest(-1)
        testing=false
        settling=false
        unstable=false
        level=next
        index=selectable(Math.max(0,rows.findIndex(row=>row.id===key)))
        Qt.callLater(reveal)
        if(next==="drift"){drift=[0,0];samples=0;testing=true}
        if(next==="circles"){clearCircles();testing=true}
        if(next==="neutral"){samples=0;centre=[]}
        if(next==="range"){clearCircles();positive=Array(6).fill(0);negative=Array(6).fill(0)}
    }
    function enter(next) {
        history=history.concat([{level:level,key:selected?.id || "",group:group}])
        jump(next)
    }
    function backLevel(){
        if(!level)return false
        const entry=history[history.length-1]
        history=history.slice(0,-1)
        group=entry?.group ?? tester.unlocked[0] ?? 0
        jump(entry?.level || "",entry?.key || "")
        return true
    }
    function selectGroup(n) {
        if(!tester.unlocked.includes(n))return
        if(!level)index=selectable(Math.max(0,rows.findIndex(row=>row.id===(n<2?"stick"+n:"triggers"))))
        enter(n<2?"axis":"trigger")
        group=n
    }
    function analog(n) {return Controllers.triggerName(n,device)}
    function headingText() {
        if(!level)return I18n.tr(sound?"Vibration and feedback":"Sticks and triggers")
        if(level==="axis" || level==="trigger")return stickName
        if(level==="neutral")return I18n.tr(triggerTest?"Release the triggers":"Release the sticks")
        if(level==="range")return I18n.tr(triggerTest?"Test the triggers":"Rotate the sticks")
        return I18n.tr(({triggers:"Triggers",zones:"Dead zones",curve:"Response curve",compare:"Raw and adjusted",
            drift:"Drift",circles:"Circularity",motors:"Test motors",review:"Check calibration",restore:"Restore settings?"})[level] || "")
    }
    function helpText() {
        if(!level)return I18n.tr(sound?"Each pulse lasts up to 350 ms. Release the button to stop.":
            "Choose an input to compare raw movement with the response of this profile.")
        if(centering && unstable)return I18n.tr("Could not measure a stable center. Release the inputs and try again.")
        if(centering)return I18n.tr(settling?"Keep the controller still.":"Set the controller down and leave the inputs at rest.")
        if(travel)return I18n.tr(triggerTest?"Fully press each trigger, then release it.":
            "Move each stick all the way to the edge in every direction.")
        if(level==="review")return I18n.tr("Only the measured axes on this controller will change.")
        if(level==="trigger")return analog(group)+"  ·  "+profileName
        if(level==="compare")return stickName+"  ·  "+profileName
        if(level==="motors" && !canPulse)return I18n.tr("Vibration is unavailable or turned off.")
        return I18n.tr(({axis:"Compare the raw input and the adjusted response.",
            triggers:"Press and release each trigger. Adjust the beginning and end of its travel.",
            zones:"The inner zone ignores movement at rest. The outer limit sets where full output begins.",
            curve:"Compare physical movement with the output used for navigation.",
            circles:"Rotate the sticks to fill the markers and check the measured range.",
            drift:"Release the sticks. The test measures the largest offset over two seconds.",
            motors:"Hold the button for a short pulse. Wait between tests.",
            restore:"Reset the response curves, dead zones and navigation stick for this profile?"})[level] || "")
    }
    function row(id,icon,text,value="",extra={}) {
        return Object.assign({id:id,icon:icon,label:I18n.tr(text),value:value},extra)
    }
    function fixed(id,icon,text,value) {
        return row(id,icon,text,value,{terminal:true,disabled:true,informational:true})
    }
    function setting(id,icon,text,value) {
        return row(id,icon,text,value,{stepper:true})
    }
    function flag(id,icon,text,value,enabled=true){
        return row(id,icon,text,"",{toggle:!!value,disabled:!enabled})
    }
    function decisions(id,label,other="Cancel",enabled=true) {
        return [{id:id,label:I18n.tr(label),disabled:!enabled},{id:"cancel",label:I18n.tr(other)}]
    }
    function motors() {
        const result=[]
        for(const [id,title] of [["low","Low-frequency motor"],["high","High-frequency motor"],["both","Both motors"],
            ["leftTrigger","Left trigger"],["rightTrigger","Right trigger"],["triggers","Both triggers"]]){
            const pulse=id==="triggers" || id.endsWith("Trigger")
            const supported=pulse?device?.triggerRumble:device?.rumble
            result.push(row(id,pulse?"sliders":"radio",title,!supported?I18n.tr("Unsupported"):
                motor===id?I18n.tr("Testing…"):I18n.tr("Test"),{disabled:!supported || !canPulse,motor:true,terminal:true}))
        }
        return result.concat([row("stop","pause","Stop vibration","",{terminal:true})])
    }
    function curveName(){return I18n.tr(reading.custom?"Custom":reading.exponential?"Exponential":"Linear")}
    function pair(values){
        const offset=group*2
        if(values.length<=offset+1)return "—"
        return ["X","Y"].map((name,i)=>name+" "+Number(values[offset+i]).toLocaleString(Qt.locale(I18n.localeName),"f",2)).join("   ")
    }
    function choices(){
        if(!device || !tester)return []
        if(level==="motors")return motors()
        if(sound){
            const enabled=!Controllers.muted
            const rows=[flag("allow","radio","Allow vibration",enabled),
                row("master","sliders","Global intensity",Controllers.masterVibration+"%",{disabled:!enabled,stepper:true}),
                row("power","layers","Profile intensity",device.vibration+"%",{disabled:!enabled || !Controllers.masterVibration,
                    stepper:true,detail:device.profile?profileName:""})]
            if(device.rumble)rows.push(flag("feedback","game","Navigation feedback",device.haptic,enabled))
            rows.push(row("motors","game","Test motors"))
            if(host.capabilities.some(r=>r.key==="lighting"))rows.push(row("lighting","sun","Lighting"))
            return rows
        }
        if(!level){
            const rows=sticks.map(n=>row("stick"+n,"move",tester.names[n],tester.tuning[n].inner+"%"))
            if(triggers.length)rows.push(row("triggers","sliders","Triggers",triggers.map(n=>analog(n)).join(" · ")))
            if(sticks.length===2)rows.push(flag("switch","repeat","Swap navigation sticks",limits.right))
            rows.push(row("calibrate","target","Calibrate center and range"))
            if(sticks.length)rows.push(row("drift","chart","Drift and circularity"))
            rows.push(row("restore","rotate-ccw","Restore defaults"))
            return rows
        }
        if(level==="axis")return [
            row("zones","circle","Dead zones",reading.inner+"% – "+(100-reading.outer)+"%"),
            setting("gain","sliders","Sensitivity",reading.gain+"%"),
            row("curve","trending-up","Response curve",curveName()),
            flag("invertX","move","Invert X",reading.invertX),flag("invertY","move","Invert Y",reading.invertY),
            setting("noise","radio","Noise filter",reading.noise+"%"),row("compare","chart","Compare response")]
        if(level==="zones")return [
            setting("radial","circle","Shape",I18n.tr(reading.radial?"Radial":"Per axis")),
            setting("inner","target","Inner dead zone",reading.inner+"%"),
            setting("outer","move","Outer limit",(100-reading.outer)+"%"),
            row("drift","chart","Drift"),row("resetZones","rotate-ccw","Restore defaults")]
        if(level==="curve"){
            const rows=[setting("shape","trending-up","Response curve",curveName())]
            if(reading.custom)reading.points.forEach((v,i)=>rows.push(setting("point"+i,"circle",
                "At %1 of travel",v+"%")))
            for(let i=1;i<rows.length;i++)rows[i].label=rows[i].label.arg((i*25)+"%")
            rows.push(row("resetCurve","rotate-ccw","Reset curve"))
            return rows
        }
        if(level==="triggers")return triggers.map(n=>row("axis"+n,"sliders",tester.names[n],analog(n))).concat([
            row("calibrate","target","Calibrate triggers")])
        if(level==="trigger")return [setting("inner","target","Start of travel",reading.inner+"%"),
            setting("outer","move","End of travel",(100-reading.outer)+"%"),
            setting("gain","sliders","Sensitivity",reading.gain+"%"),
            setting("noise","radio","Noise filter",reading.noise+"%"),
            row("curve","trending-up","Response curve",curveName()),row("calibrate","target","Calibrate")]
        if(level==="compare")return [fixed("raw","move","Raw input",pair(Controllers.axes)),
            fixed("output","sliders","Adjusted input",pair(Controllers.adjusted)),
            row("zones","circle","Dead zones",reading.inner+"%"),row("curve","trending-up","Response curve",curveName())]
        if(level==="drift"){
            const rows=sticks.map(n=>fixed("drift"+n,"target",tester.names[n],samples?Number(drift[n]*100).toLocaleString(Qt.locale(I18n.localeName),"f",1)+"%":"—"))
            rows.push(row("again","refresh-cw",testing?"Measuring…":"Measure again",testing?Math.round(samples/60*100)+"%":"",{disabled:testing}),
                row("zones","sliders","Adjust dead zones"),row("circles","circle","Measure circularity"))
            return rows
        }
        if(level==="circles"){
            const rows=sticks.map(n=>fixed("range"+n,"move",tester.names[n],coverage(n)+" / 32"))
            rows.push(row("compare","chart","Compare response"),row("again","refresh-cw","Start over"),row("calibrate","target","Calibrate"))
            return rows
        }
        if(centering)return decisions("measure",settling?"Measuring…":"Measure center","Cancel",!settling)
        if(travel)return decisions("review","Review","Start over",complete)
        if(level==="review")return decisions("apply","Apply","Start over")
        if(level==="restore")return [{id:"cancel",label:I18n.tr("Cancel")},{id:"applyReset",label:I18n.tr("Restore")}]
        return []
    }
    function change(fields) {
        if(!tester.unlocked.includes(group))return
        tester.choose(group)
        tester.modify(fields)
    }
    function run(key,delta){
        if(!activePad || !ready || !selected || selected.id!==key || selected.disabled)return
        const step=delta || 1
        if(selected.motor){pulse(key,0);return}
        if(key==="stop"){stopTest(-1);return}
        if(key==="allow"){Controllers.send({type:"mute",enabled:!Controllers.muted});return}
        if(key==="master"){Controllers.send({type:"masterVibration",value:Math.max(0,Math.min(100,Controllers.masterVibration+step))});return}
        if(key==="power"){Controllers.configure({vibration:Math.max(0,Math.min(100,device.vibration+step))});return}
        if(key==="feedback"){Controllers.configure({haptic:!device.haptic});return}
        if(key==="lighting"){host.open("lighting");return}
        if(key==="switch"){tester.update({right:!limits.right});return}
        if(["stick0","stick1","axis2","axis3"].includes(key)){selectGroup(Number(key.slice(-1)));return}
        if(key==="shape"){
            const value=((reading.custom?2:reading.exponential?1:0)+step+3)%3
            change({exponential:value===1,custom:value===2});return
        }
        if(key.startsWith("point")){
            const points=reading.points.slice(),i=Number(key.slice(-1))
            points[i]=Math.min(points[i+1] ?? 100,Math.max(points[i-1] ?? 0,points[i]+step))
            change({points:points});return
        }
        if(["inner","outer","gain","noise"].includes(key)){
            const range=({inner:[0,40],outer:[0,30],gain:[50,200],noise:[0,10]})[key]
            change({[key]:Math.min(range[1],Math.max(range[0],reading[key]+step*(key==="outer"?-1:1)))});return
        }
        if(["radial","invertX","invertY"].includes(key)){change({[key]:!reading[key]});return}
        if(key==="resetCurve"){change({custom:false,exponential:false,points:[25,50,75]});return}
        if(key==="resetZones"){change({inner:0,outer:0,radial:false});return}
        if(key==="again"){jump(level);return}
        if(key==="applyReset"){
            backLevel()
            Controllers.configure({calibration:Object.assign({},tester.defaults,{center:limits.center,reach:limits.reach})},true)
            return
        }
        if(key==="cancel"){
            if(travel || level==="review")jump("neutral")
            else backLevel()
            return
        }
        if(key==="calibrate"){
            triggerTest=triggerView || !sticks.length
            enter("neutral");return
        }
        if(key==="measure"){unstable=false;samples=0;centre=[];settling=true;return}
        if(key==="review" && complete){jump("review");return}
        if(key==="apply" && complete && centre.length===6){
            const center=limits.center.slice(),reach=limits.reach.slice()
            for(const i of measured){
                center[i]=centre[i]
                reach[i]=Math.min(1.3,Math.max(positive[i],-negative[i]))
            }
            Controllers.device({travel:{center:center,reach:reach}})
            backLevel();return
        }
        if(["axis","curve","zones","compare","circles","drift","motors","triggers","restore"].includes(key)){
            const seen=history.findIndex(r=>r.level===key)
            if(seen>=0){
                const entry=history[seen]
                history=history.slice(0,seen)
                group=entry.group
                jump(entry.level,entry.key)
            } else enter(key)
        }
    }
    function clearCircles(){circles=[Array(32).fill(0),Array(32).fill(0)]}
    function coverage(n){return circles[n].filter(v=>v>0).length}
    function sample() {
        const values=Controllers.axes
        if(values.length!==6)return
        if(settling){
            if(measured.some(i=>!Number.isFinite(values[i]) || Math.abs(values[i])>.3 ||
                             centre.length && Math.abs(centre[i]-values[i])>.04)){
                samples=0
                centre=[]
                return
            }
            centre=values.map((value,i)=>samples?(centre[i]*samples+value)/(samples+1):value)
            if(++samples>=20)jump("range")
            return
        }
        if(travel){
            const wasReady=complete
            const highs=positive.slice(),lows=negative.slice()
            for(const i of measured){
                const amount=values[i]-centre[i]
                highs[i]=Math.max(highs[i],amount)
                lows[i]=Math.min(lows[i],amount)
            }
            positive=highs
            negative=lows
            if(!wasReady && complete)index=0
            if(triggerTest)return
        }
        if(level==="drift"){
            const next=drift.slice()
            for(const n of sticks)next[n]=Math.max(next[n],Math.hypot(values[2*n],values[2*n+1]))
            drift=next
            if(++samples>=60)testing=false
            return
        }
        if(level!=="circles" && !travel)return
        const arcs=circles.slice()
        let update=false
        for(const n of sticks){
            const x=values[n*2],y=values[n*2+1]
            const length=Math.hypot(x,y)
            if(length<.45)continue
            const bin=Math.min(31,Math.floor((Math.atan2(y,x)+Math.PI)*16/Math.PI))
            if(arcs[n][bin]>=length)continue
            arcs[n]=arcs[n].slice()
            arcs[n][bin]=length
            update=true
        }
        if(update)circles=arcs
    }
}
