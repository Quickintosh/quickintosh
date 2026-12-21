pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.services

// The devices, test route and edit history stay with ControllerPanel. This
// surface owns only presentation and the extra console navigation states.
Item {
    id:studio
    required property var host
    readonly property string page:host.section
    readonly property var device:host.device
    readonly property bool simple:SettingsPreferences.accessibility.increaseContrast || SettingsPreferences.accessibility.reduceTransparency
    readonly property real unit:Math.max(.70,Math.min(width/1600,height/900,1.8))
    readonly property real textUnit:unit*Math.min(host.factor,1.48)
    readonly property real side:width*.058
    readonly property bool narrow:width<1170*textUnit
    readonly property bool setup:page==="setup" && !!device
    readonly property bool mapping:page==="buttons" && device?.mapped!==false && !!device && !editing
    readonly property bool tunable:!!device && (page==="feedback" || page==="test" && device.mapped!==false && !!device.axes?.length)
    readonly property var tuning:tuner.item
    readonly property bool hardwarePage:!!device && (page==="motion" || page==="lighting")
    readonly property var hardware:instruments.item
    readonly property bool profilePage:page==="profiles" && !!device
    readonly property var presets:profilePageLoader.item
    property var profileReturn:null
    property var navigationReturn:null
    property int touchReturn:0
    readonly property bool navigationPage:!!device && (page==="navigation" || page==="access")
    readonly property var navigation:navLoader.item
    readonly property bool diagnosticPage:page==="advanced" || page==="routing"
    readonly property var diagnosis:inspector.item
    readonly property bool pairingPage:page==="pair" || (host.overview && !device)
    readonly property var pairing:pairLoader.item
    readonly property bool ownsPage:pairingPage || !!picker || host.overview || mapping || setup || tunable || hardwarePage || navigationPage || diagnosticPage || profilePage || !!dialog || confirming
    readonly property bool split:!narrow && !["gaming"].includes(page)
    readonly property var photo:mapping ? diagram.item?.photo : setup ? wizard.item?.photo : product
    readonly property var lobby:cards.item
    property var picker:null
    readonly property var models:modelGrid.item
    readonly property var map:diagram.item
    readonly property var tabs:host.capabilities.filter(r=>["buttons","test","feedback","profiles"].includes(r.key))
    readonly property int tab:tabs.findIndex(r=>r.key===page)
    readonly property string player:I18n.tr("Player %1").arg(device?.player || 1)
    readonly property string detail:[I18n.tr(device?.connection || ""),device?.battery>=0 ? device.battery+"%" : "",player].filter(Boolean).join("  ·  ")
    readonly property string leftTitle:picker || pairingPage ? I18n.tr("Controllers") : host.overview && !lobby?.mode ? I18n.tr("Console settings") :
        page==="device" ? I18n.tr("Controllers and players") : setup ? I18n.tr("Set up controller") : I18n.tr("Controllers")
    readonly property string note:pairingPage ? device ? player:"QuickGaming" : picker ? I18n.tr("%1 of %2").arg((models?.page || 0)+1).arg(models?.pages || 1) : setup ? I18n.tr("%1 of %2").arg(host.assistant.step+1).arg(host.assistant.steps.length) :
        host.overview || !device ? I18n.tr("%1 connected").arg(Controllers.devices.length) : player
    readonly property var paired:page==="general" && !host.overview ?
        ControllerPower.pairedController(device,Controllers.devices,Controllers.prefix):null
    readonly property bool canTest:host.controlsEnabled && Controllers.canIdentify(device)
    readonly property string warning:Controllers.busy ? I18n.tr("Another panel is using the controller.") : !Controllers.storageReady ?
        I18n.tr("The profile file could not be read.") : host.message
    readonly property bool confirming:(!!Controllers.preview && Controllers.status.mine || restored) &&
        !!device && host.activeClient && !Controllers.locked
    readonly property var trial:confirmPage.item
    property bool restored:false
    property bool editing:false
    property var dialog:null
    property var modal:null
    readonly property var shortcuts:{
        if(Controllers.preview || host.capture || host.typing || warning)return []
        if(picker)return [[9,"Previous page"],[10,"Next page"],[2,"Automatic"],[3,"Generic"]]
        if(host.overview)return lobby?.shortcuts || []
        if(mapping)return map?.shortcuts || []
        if(setup)return wizard.item?.shortcuts || []
        if(page==="device")return [[2,"Identify",canTest],[3,"Set up controller",!device?.conflict && host.controlsEnabled]]
        if(page==="feedback")return [[2,"Test",canTest],[3,"Stop",host.controlsEnabled]]
        if(page==="buttons")return [[2,"Detect input",device?.mapped!==false && host.controlsEnabled],
            [3,"Restore",editing && host.controlsEnabled && host.editor.rule[host.editor.gesture]!==undefined]]
        return []
    }
    readonly property string confirmText:{
        if(host.capture || host.typing)return ""
        if(picker)return "Select"
        if(host.overview)return lobby?.accept || "Configure"
        if(mapping)return "Configure"
        if(setup)return wizard.item?.accept ?? "Continue"
        if(page==="test" && host.tester.step===0)return "Continue"
        if(host.navigator.adjusting)return "Done"
        return "Select"
    }
    function enterPage() {
        picker=null
        editing=false
        restored=false
        modal=null
        dialog=null
        if(page==="buttons")host.editor.gesture="tap"
        else if(page!=="profiles")profileReturn=null
        if(page!=="buttons" && navigationReturn && page!==navigationReturn.section)navigationReturn=null
        if(page!=="buttons" && page!=="motion")touchReturn=0
        showPage.restart()
    }
    function dismiss() {
        if(dialog) {
            modal=null
            dialog=null
            Qt.callLater(host.restoreFocus)
            return true
        }
        if(picker) {
            picker=null
            Qt.callLater(host.restoreFocus)
            return true
        }
        if(tuning && tuning.backLevel())return true
        if(hardware && hardware.backLevel())return true
        if(navigation && navigation.backLevel())return true
        if(pairing && pairing.backLevel())return true
        if(diagnosis && diagnosis.backLevel())return true
        if(presets && presets.backLevel())return true
        if(host.overview && lobby?.mode) {lobby.cancel();return true}
        if(setup && !host.assistant.step && host.assistant.hasChanges) {
            wizard.item?.confirmExit()
            return true
        }
        if(setup && host.assistant.step>0 && !host.assistant.submitting) {
            host.assistant.previous()
            return true
        }
        if(editing && page==="buttons") {
            editing=false
            host.navigator.current=null
            host.forceActiveFocus()
            return true
        }
        return false
    }
    function edit(code) {
        host.button=code
        editing=true
        host.navigator.current=null
        Qt.callLater(host.initialFocus)
    }
    function test(pad) {
        if(!pad || !assignmentReady() || !Controllers.canIdentify(pad) || dialog)return
        if(host.overview || page==="device" || page==="general") {
            const id=pad.id
            dialog={decision:true,photos:portraits([pad]),device:id,identify:true,
                title:I18n.tr("Identify controller"),
                description:I18n.tr("Testing vibration on %1…").arg(pad.name),
                rows:[{id:"done",label:I18n.tr("Done")},{id:"again",label:I18n.tr("Repeat"),disabled:true}],
                valid:()=>assignmentReady() && seated(pad),
                action:key=>{
                    if(key==="again" && device?.id===id)test(device)
                }}
            identifyDelay.restart()
        }
        Controllers.selected=pad.id
        Controllers.send({type:"feedback",id:pad.id,strength:25})
    }
    function actionIcon(code) {
        return ({0:"check",1:"back",2:"grid",3:"search",4:"sliders",5:"game",6:"info",7:"list",8:"package",
            9:"skip-back",10:"skip-forward",11:"arrow",12:"arrow",13:"arrow",14:"arrow",
            101:"skip-back",102:"skip-forward",103:"layers",104:"game",105:"sliders",106:"search",107:"inbox",
            108:"monitor",109:"grid",110:"user",111:"list",112:"game",113:"log-out",114:"home",115:"clock",
            116:"camera",117:"play",118:"skip-forward",119:"text",120:"skip-back"})[code] || "slash"
    }
    Timer {
        id:identifyDelay
        interval:700
        onTriggered: {
            if(!studio.dialog?.identify)return
            const rows=studio.dialog.rows.slice()
            rows[1]=Object.assign({},rows[1],{disabled:!studio.canTest})
            studio.dialog=Object.assign({},studio.dialog,{rows:rows,
                description:studio.dialog.answered ? studio.dialog.description:I18n.tr("Couldn’t confirm the vibration test.")})
        }
    }
    function finishTest(id,active) {
        if(!dialog?.identify || dialog.device!==id)return
        dialog=Object.assign({},dialog,{answered:true,description:active ?
            I18n.tr("Vibration requested for %1. If you didn’t feel it, check the vibration settings.").arg(device?.name || "") :
            I18n.tr("Couldn’t confirm the vibration test.")})
    }
    function disconnect() {
        if(!paired || !assignmentReady() || dialog || BluetoothState.isBusy(paired))return
        const target=paired,id=device.id,link=device.link
        dialog={decision:true,photos:portraits([device]),device:id,
            title:I18n.tr("Disconnect %1?").arg(device.name),
            description:I18n.tr("Use a keyboard or another controller to continue. Bluetooth pairing will be kept."),
            rows:[{id:"back",label:I18n.tr("Keep connected")},{id:"detach",label:I18n.tr("Disconnect")}],
            valid:()=>assignmentReady() && device?.id===id && device.link===link && paired===target &&
                      !!target && !BluetoothState.isBusy(target),
            action:key=>{if(key==="detach")BluetoothState.disconnectDevice(target)}}
    }
    function portraits(pads) {
        return pads.filter(Boolean).map(p=>Controllers.artworkKey(Controllers.layoutFor(p)))
                   .filter(key=>!!ControllerPhotos.source(key))
    }
    function assignmentReady() {
        return host.activeClient && host.controlsEnabled && Controllers.remote==="test" && !Controllers.preview
    }
    function seated(pad) {
        return !!pad && Controllers.devices.some(p=>p.id===pad.id && p.player===pad.player)
    }
    function assignTo(pad,number) {
        if(!assignmentReady() || !seated(pad) || number===pad.player || dialog)return
        const other=Controllers.devices.find(p=>p.player===number)
        const source=pad.player,partner=other?.id || 0
        const valid=()=>assignmentReady() && seated(pad) &&
            (Controllers.devices.find(p=>p.player===number)?.id || 0)===partner
        const apply=key=>{
            if(key!=="swap" || !valid())return
            Controllers.send({type:"device",id:pad.id,player:number,
                              expectedPlayer:source,expectedOccupant:partner})
            if(lobby?.order)lobby.cancel()
        }
        if(!other){apply("swap");return}
        dialog={decision:true,photos:portraits([pad,other]),title:I18n.tr("Swap players?"),
            description:I18n.tr("%1 becomes Player %2 and %3 becomes Player %4. Each keeps their settings.")
                .arg(pad.name).arg(number).arg(other.name).arg(source),
            rows:[{id:"swap",label:I18n.tr("Swap")},{id:"back",label:I18n.tr("Cancel")}],
            valid:valid,action:apply}
    }
    function passNavigation(pad) {
        if(!assignmentReady() || !seated(pad) || !Controllers.eligible(pad) || dialog)return
        const previous=Controllers.status.navigator || 0
        if(previous===pad.id) {if(lobby?.driver)lobby.cancel();return}
        const driver=Controllers.driver || Controllers.devices.find(d=>Controllers.eligible(d))
        const valid=()=>assignmentReady() && seated(pad) && (Controllers.status.navigator || 0)===previous &&
            Controllers.devices.some(p=>p.id===pad.id && Controllers.eligible(p)) && (!driver || seated(driver))
        dialog={decision:true,photos:portraits(driver?.id===pad.id ? [pad]:[driver,pad]),
            title:I18n.tr("Pass navigation?"),
            description:I18n.tr("Player %1 will control the menus. Games can still use the other controllers.").arg(pad.player),
            rows:[{id:"pass",label:I18n.tr("Pass to P%1").arg(pad.player)},{id:"back",label:I18n.tr("Cancel")}],
            valid:valid,action:key=>{
                if(key!=="pass" || !valid())return
                Controllers.take(pad.id,previous)
                if(lobby?.driver) {
                    Controllers.selected=pad.id
                    lobby.cancel()
                }
            }}
    }
    readonly property bool staleAssignment:!!dialog?.valid && !dialog.valid()
    onStaleAssignmentChanged:if(staleAssignment)Qt.callLater(()=>{
        if(staleAssignment)dismiss()
    })
    function showModels() {
        if(!device || !assignmentReady() || picker || dialog)return
        const index=setup ? host.assistant.layoutIndex : Controllers.layoutIndex(device)
        picker={device:device.id,setup:setup,initial:Controllers.layouts[index][0] || Controllers.layoutFor(device)}
    }
    function pickModel(key) {
        const index=Controllers.layouts.findIndex(row=>row[0]===key)
        if(!picker || device?.id!==picker.device || !assignmentReady() || index<0 || setup!==picker.setup)return
        if(setup) {
            if(host.assistant.step!==1 || host.assistant.instance!==picker.device)return
            host.assistant.layoutIndex=index
        } else if(page==="general" && Controllers.layoutIndex(device)!==index) {
            Controllers.device({layout:key})
        }
        dismiss()
    }
    function options(row) {
        if(!row.available || !host.controlsEnabled)return
        if(row.label==="Controller layout"){showModels();return}
        const color=row.kind==="color"
        const actions=editing && row.label==="Action"
        const gesture=editing && row.label==="Gesture"
        const caption=actions?"QuickGaming actions":row.label
        const help=actions?host.editor.instruction || "Choose what happens when you press this button.":gesture?
            "Choose how you want to activate this action.":row.description
        const pair=editing && ["Layer modifier","Hold first"].includes(row.label)
        const values=color ? ["#78b7ff","#b1a4ff","#ffa9da","#ff9080","#ffc76b","#73e2b0","#f4f6fa"] : row.choices
        const titles=["Blue","Purple","Pink","Red","Orange","Green","White"]
        if(!values.length)return
        dialog={title:I18n.tr(caption),description:I18n.tr(help),row:row,
            binding:editing,actions:actions,pair:pair,input:editing?host.button:-1,gesture:host.editor.gesture,
            candidates:pair ? values.slice():[],
            device:device?.id || 0,icon:color?"eyedropper":"sliders",
            index:color ? Math.max(0,values.indexOf(row.value)) : row.selection,
            rows:values.map((v,i)=>({id:String(i),label:color ? I18n.tr(titles[i]) : row.controllerLiteral ? v : I18n.tr(v),
                icon:actions?actionIcon(host.editor.semantic[i][0]):(color ? row.value===v : row.selection===i)?"check":
                    gesture?["check-circle","clock","repeat","layers","grid"][i]:"",
                value:color?v:editing && row.selection===i && !(row.label==="Layer modifier" && i===0)?I18n.tr("In use"):"",
                rotation:actions?({1:180,11:180,13:90,14:-90})[host.editor.semantic[i][0]] || 0:0,
                code:actions?host.editor.semantic[i][0]:-1}))}
    }
    function commit(key,delta) {
        const d=dialog
        if(delta || !d)return
        const row=d.row
        const n=Number(key)
        dismiss()
        if(d.valid && !d.valid())return
        if(d.action) { if(!d.device || d.device===device?.id)d.action(key);return }
        if(!row || !host.controlsEnabled || !row.available || d.device!==(device?.id || 0) || !d.rows[n])return
        if(d.binding && (host.button!==d.input || host.editor.gesture!==d.gesture))return
        if(d.actions && host.editor.semantic[n]?.[0]!==d.rows[n].code)return
        if(d.pair && d.candidates[n]!==row.choices[n])return
        if(row.kind==="color") row.edited(d.rows[n].value)
        else if(n<row.choices.length) row.picked(n)
    }
    function chooseTab(index) {
        if(!tabs.length || Controllers.preview || host.capture || host.typing || host.tester.step>=0)return
        const key=tabs[(index+tabs.length)%tabs.length].key
        if(page===key && editing) dismiss()
        else if(tab<0)host.open(key)
        else host.section=key
    }
    function handle(code) {
        if(dialog) {modal?.navigate(code);return true}
        if(picker){models?.navigate(code);return true}
        if(hardware){hardware.navigate(code);return true}
        if(navigation){navigation.navigate(code);return true}
        if(pairing){pairing.navigate(code);return true}
        if(diagnosis){diagnosis.navigate(code);return true}
        if(presets){presets.navigate(code);return true}
        if(code===5 && !setup && !mapping && !tuning) {Controllers.open("overlay");return true}
        if(host.overview && lobby) {lobby.handle(code);return true}
        if(setup && wizard.item) {wizard.item.handle(code);return true}
        if(tuning){tuning.navigate(code);return true}
        if(page==="test" && host.tester.step>=0) {
            if(code===1 && (host.tester.step!==0 || Controllers.method!=="controller")) {host.tester.cancel();return true}
            return false
        }
        if((code===9 || code===10) && tab>=0) {chooseTab(tab+(code===9?-1:1));return true}
        if(mapping && map){map.handle(code);return true}
        if(code===2 && ["device","general","feedback"].includes(page)) {test(device);return true}
        if(code===3 && page==="feedback") {if(host.controlsEnabled)host.controls.sendFeedback("both",0);return true}
        if(code===2 && page==="buttons" && device?.mapped!==false) {if(host.controlsEnabled)host.capture=true;return true}
        if(code===3 && editing && page==="buttons") {
            if(host.controlsEnabled && host.editor.rule[host.editor.gesture]!==undefined)host.editor.write(null)
            return true
        }
        if(code===3 && (page==="device" || page==="general") && !host.controlsEnabled)return true
        if(code===3 && page!=="device" && page!=="general")return true
        if(code===6 && page!=="device") {host.back();return true}
        return false
    }
    Rectangle {
        anchors.fill:parent
        color:studio.simple ? "#101522":"#171c31"
        Image {
            anchors.fill:parent
            source:!studio.simple && studio.visible ? studio.host.backdrop : ""
            sourceSize:Qt.size(5,4);fillMode:Image.Stretch;smooth:true
            opacity:studio.mapping ? .53:.55
        }
        Rectangle {
            anchors.fill:parent
            gradient:Gradient {
                orientation:Gradient.Horizontal
                GradientStop {position:0;color:"#1808101e"}
                GradientStop {position:.47;color:"#33060b18"}
                GradientStop {position:1;color:"#a0050a14"}
            }
        }
        Rectangle {
            anchors.fill:parent
            gradient:Gradient {
                GradientStop {position:0;color:"#90090b16"}
                GradientStop {position:.4;color:"#18050911"}
                GradientStop {position:.68;color:"#5a080b13"}
                GradientStop {position:1;color:"#e4070a12"}
            }
        }
        Rectangle {
            anchors.fill:parent
            color:studio.mapping ? "transparent":"#36060912"
            Rectangle {
                visible:studio.mapping;anchors.fill:parent
                gradient:Gradient {
                    orientation:Gradient.Horizontal
                    GradientStop {position:0;color:"#b2080c12"}
                    GradientStop {position:.5;color:"#142b4356"}
                    GradientStop {position:1;color:"#a3090d16"}
                }
            }
        }
    }
    // Keep the pad atmosphere behind the picker. Only its controls are
    // replaced so a game splash cannot flash between two options.
    component Caption:Text {
        color:"white";textFormat:Text.PlainText
        font.family:"SF Pro Text";font.pixelSize:Math.round(20*studio.textUnit);font.weight:Font.Medium
        elide:Text.ElideRight
    }
    component Hint:ControllerPrompt {
        foreground:"white";factor:Math.max(.86,1.12*studio.textUnit)
        actionable:true
        onActivated:studio.host.padAction(action)
    }
    Row {
        id:backButton
        z:2
        visible:!studio.dialog && !studio.presets?.typing && !studio.navigation?.typing
        x:studio.side;y:studio.height*.08-height/2;spacing:13*studio.unit
        opacity:backHover.hovered?.74:1
        Accessible.role:Accessible.Button;Accessible.name:I18n.tr("Back")
        Accessible.onPressAction:studio.host.back()
        HoverHandler {id:backHover;cursorShape:Qt.PointingHandCursor}
        TapHandler {onTapped:studio.host.back()}
        GameSymbol {iconName:"back";rotation:180;size:Math.round(26*studio.unit);anchors.verticalCenter:parent.verticalCenter}
        Caption {
            text:studio.leftTitle
            width:Math.min(implicitWidth,studio.width*(tabsBar.visible?.198:.51))
            font.pixelSize:Math.round(23*studio.textUnit);font.weight:Font.DemiBold
        }
    }
    Row {
        z:2
        visible:!studio.dialog && !studio.presets?.typing && !studio.navigation?.typing
        x:studio.width-width-studio.side;y:studio.height*.08-height/2;spacing:11*studio.unit
        GameSymbol {visible:!studio.pairingPage && !studio.picker && !studio.setup && !["device","general"].includes(studio.page);iconName:"game";size:Math.round(22*studio.unit);anchors.verticalCenter:parent.verticalCenter}
        Caption {text:studio.note;width:Math.min(implicitWidth,studio.width*.23)}
    }
    Row {
        id:tabsBar
        z:2
        visible:studio.tab>=0 && !studio.narrow && !studio.host.typing && !studio.dialog && !studio.tuning?.level && !studio.presets?.level && !studio.presets?.typing && !studio.editing && !studio.confirming
        anchors.horizontalCenter:parent.horizontalCenter
        y:studio.height*.08-height/2
        spacing:16*studio.unit
        Hint {action:9;caption:"";anchors.verticalCenter:parent.verticalCenter}
        Rectangle {
            width:Math.min(studio.width*.385,tabLabels.implicitWidth+10*studio.unit)
            height:Math.round(52*studio.unit)
            radius:height/2;color:"#62050b14";border.color:"#21ffffff"
            Row {
                id:tabLabels
                anchors.centerIn:parent
                scale:Math.min(1,(parent.width-8)/Math.max(1,width))
                Repeater {
                    model:studio.tabs.length
                    Rectangle {
                        id:pill
                        required property int index
                        readonly property var item:studio.tabs[index]
                        readonly property bool selected:studio.tab===index
                        width:tabName.implicitWidth+36*studio.unit;height:tabsBar.height-10*studio.unit
                        radius:height/2
                        color:selected ? "#30ffffff" : over.hovered ? "#16ffffff":"transparent"
                        border.color:selected ? "#42ffffff":"transparent"
                        Behavior on color {ColorAnimation {duration:GameMotion.duration(210)}}
                        Caption {
                            id:tabName
                            anchors.centerIn:parent
                            text:I18n.tr(pill.item?.key==="feedback" ? "Feedback" : pill.item?.name || "")
                            font.pixelSize:Math.round(18*studio.textUnit)
                            color:pill.selected ? "white":"#cbd0de"
                        }
                        Accessible.role:Accessible.PageTab;Accessible.selected:selected;Accessible.name:tabName.text
                        Accessible.onPressAction:studio.chooseTab(index)
                        HoverHandler {id:over;cursorShape:Qt.PointingHandCursor}
                        TapHandler {onTapped:studio.chooseTab(pill.index)}
                    }
                }
            }
        }
        Hint {action:10;caption:"";anchors.verticalCenter:parent.verticalCenter}
    }
    Item {
        id:scene
        visible:!studio.dialog && !studio.picker && !studio.confirming
        anchors.fill:parent
        NumberAnimation {
            id:showPage;target:scene;property:"opacity";from:.36;to:1
            duration:GameMotion.duration(270);easing.type:Easing.OutCubic
        }
        Loader {id:cards;anchors.fill:parent;active:studio.host.overview && !studio.pairingPage;sourceComponent:GamePadLobby {ui:studio}}
        Loader {id:pairLoader;anchors.fill:parent;active:studio.pairingPage;sourceComponent:GamePadPairing {ui:studio}}
        Loader {id:diagram;anchors.fill:parent;active:studio.mapping;sourceComponent:GamePadMap {ui:studio}}
        Loader {
            id:tuner
            anchors.fill:parent
            active:studio.tunable
            sourceComponent:GamePadTuning {ui:studio}
        }
        Loader {
            id:instruments
            anchors.fill:parent
            active:studio.hardwarePage
            sourceComponent:GamePadHardware {ui:studio}
        }
        Loader {
            id:navLoader
            anchors.fill:parent
            active:studio.navigationPage
            sourceComponent:GamePadNavigation {ui:studio}
        }
        Loader {
            id:inspector
            anchors.fill:parent
            active:studio.diagnosticPage
            sourceComponent:GamePadDiagnostics {ui:studio}
        }
        Loader {
            id:profilePageLoader
            anchors.fill:parent
            active:studio.profilePage
            sourceComponent:GamePadProfiles {ui:studio}
        }
        Loader {id:wizard;anchors.fill:parent;active:studio.setup;sourceComponent:GamePadSetup {ui:studio}}
        Column {
            visible:studio.split && !studio.ownsPage
            x:studio.side;y:studio.height*.5-height/2
            width:studio.width*.355
            spacing:18*studio.unit
            PadView {
                id:product
                visible:!!studio.device && studio.page!=="advanced" && studio.page!=="pair" && !studio.editing
                width:Math.min(parent.width,382*studio.unit);height:246*studio.unit
                consoleStyle:true;live:false
            }
            GameSymbol {
                visible:!product.visible && !studio.editing
                size:Math.round(90*studio.unit)
                iconName:studio.page==="pair" ? "bluetooth":"chart"
            }
            GamePadGlyph {
                visible:studio.editing
                width:parent.width;height:Math.round(115*studio.unit)
                device:studio.device;code:studio.host.button;unit:studio.unit
                prefix:studio.host.editor.prefix
            }
            Caption {
                width:parent.width
                font.family:"SF Pro Display";font.weight:Font.DemiBold
                font.pixelSize:Math.round(43*studio.textUnit)
                text:studio.editing ? I18n.tr(studio.host.editor.gesture==="chord"?"Combination":studio.host.editor.gesture==="layer"?"Second layer":"Configure button") : studio.host.heading
                wrapMode:Text.Wrap
                maximumLineCount:3
            }
            Caption {
                width:parent.width
                text:studio.editing && studio.host.editor.instruction ? I18n.tr(studio.host.editor.instruction) :
                    studio.editing ? I18n.tr("Profile %1").arg(Controllers.named(studio.device?.profile))+"  ·  "+I18n.tr("QuickGaming actions") :
                    studio.page==="device" ? studio.detail : studio.page==="pair" ? I18n.tr("Connect a controller via USB or Bluetooth") :
                    studio.page==="general" ? I18n.tr("Settings belong to this controller. To change the order, go to Controllers and players.") :
                    studio.page==="feedback" ? I18n.tr("Each test stops after 350 ms.") :
                    studio.page==="advanced" ? I18n.tr("Controller service") : studio.device?.name || ""
                color:"#d1d9e8";wrapMode:Text.Wrap;maximumLineCount:3
                font.pixelSize:Math.round(21*studio.textUnit)
            }
        }
    }
    Loader {
        id:modelGrid
        anchors.fill:parent
        active:!!studio.picker
        visible:active && !studio.dialog
        sourceComponent:GamePadModels {ui:studio}
    }
    Row {
        id:left
        visible:!studio.dialog && !studio.tunable && !studio.hardwarePage && !studio.navigationPage && !studio.diagnosticPage && !studio.pairingPage && !studio.profilePage && !studio.confirming
        x:studio.side;y:studio.height*.932-height/2
        spacing:Math.round(33*studio.unit)
        scale:Math.min(1,(right.x-x-18)/Math.max(1,width));transformOrigin:Item.Left
        Repeater {
            model:studio.shortcuts.filter(row=>row[2]!==false)
            Hint {
                required property var modelData
                action:modelData[0]
                caption:I18n.tr(modelData[1])
            }
        }
    }
    Row {
        id:right
        x:studio.width-studio.side-width;y:studio.height*.932-height/2
        spacing:Math.round(32*studio.unit)
        visible:!studio.host.typing && !studio.dialog && !studio.tunable && !studio.hardwarePage && !studio.navigationPage && !studio.diagnosticPage && !studio.pairingPage && !studio.profilePage && !studio.confirming
        Hint {action:1;caption:I18n.tr(Controllers.preview || studio.host.capture ? "Cancel":"Back")}
        Hint {
            visible:!!studio.confirmText;prominent:true
            action:(studio.setup && studio.host.assistant.testingButtons || studio.page==="test" && studio.host.tester.step===0) ? 6:0
            caption:I18n.tr(studio.confirmText)
        }
    }
    Loader {
        id:confirmPage
        anchors.fill:parent
        z:1
        active:studio.confirming
        focus:active
        visible:active
        sourceComponent:GameSheet {
            id:trialPage
            property int original:0
            property int seconds:15
            property double deadline:0
            property bool submitted:false
            full:true
            centered:true
            externalHeader:true
            inheritBackground:true
            dismissOnBackground:false
            decisionAspect:.2
            symbol:"rotate-ccw"
            title:studio.restored?I18n.tr("Settings restored"):
                studio.page==="buttons"?I18n.tr("Keep these buttons?"):I18n.tr("Keep changes?")
            description:studio.restored?I18n.tr("Time ran out. Your previous settings are active again."):
                Controllers.status.originalButtons?I18n.tr("Use your previous buttons to confirm or go back."):
                I18n.tr("Choose Keep before time runs out or your previous settings will return.")
            feature:studio.restored?null:remaining
            rows:studio.restored?[{id:"edit",label:I18n.tr("Edit again")},{id:"finish",label:I18n.tr("Done")}]:
                [{id:"save",label:I18n.tr("Keep")},{id:"undo",label:I18n.tr("Undo")}]
            accept:selected?.label || ""
            Component {
                id:remaining
                Caption {
                    horizontalAlignment:Text.AlignHCenter
                    verticalAlignment:Text.AlignVCenter
                    text:I18n.tr("%1 s").arg(trialPage.seconds)
                    font.family:"SF Pro Display"
                    font.pixelSize:Math.round(67*studio.unit)
                    font.weight:Font.DemiBold
                }
            }
            Timer {
                interval:180
                repeat:true
                running:trialPage.visible && !!Controllers.preview && !studio.restored
                onTriggered:trialPage.seconds=Math.max(0,Math.ceil((trialPage.deadline-Date.now())/1000))
            }
            function closeTrial(keep) {
                if(submitted)return
                if(studio.restored) {
                    studio.restored=false
                    if(!keep)studio.host.back()
                    return
                }
                if(!Controllers.preview || Controllers.preview!==original || !Controllers.status.mine)return
                submitted=true
                Controllers.send({type:"confirm",id:original,save:keep})
            }
            onChoose:key=>closeTrial(key==="save" || key==="edit")
            onDismissed:closeTrial(false)
            Component.onCompleted:{
                original=Controllers.preview
                const duration=Controllers.status.previewMs ?? 15000
                deadline=Date.now()+duration
                seconds=Math.ceil(duration/1000)
            }
        }
    }
    Connections {
        target:Controllers
        function onStatusChanged() {
            if(!Controllers.preview || Controllers.status.preview || !studio.trial || studio.trial.submitted || !studio.host.activeClient ||
                Controllers.status.type!=="profileChanged" || !Controllers.status.mine ||
                studio.trial.original!==Controllers.status.changed)return
            studio.restored=true
            studio.trial.index=0
        }
        function onFeedbackResult(ok,active,id){studio.finishTest(id,ok && active)}
        function onFailure(){
            if(studio.trial)studio.trial.submitted=false
            if(studio.dialog?.identify)studio.finishTest(studio.dialog.device,false)
        }
        function onDeviceIdChanged(){
            studio.picker=null
            studio.restored=false
            studio.profileReturn=null
            studio.navigationReturn=null
            studio.touchReturn=0
        }
        function onLockedChanged(){if(Controllers.locked)studio.restored=false}
    }
    onConfirmingChanged:if(!confirming)Qt.callLater(host.restoreFocus)
    Rectangle {
        anchors.horizontalCenter:parent.horizontalCenter
        y:studio.height*.932-height/2
        visible:!!studio.warning && !studio.dialog && !studio.confirming
        z:4
        width:Math.min(studio.width*.58,message.implicitWidth+44)
        height:message.height+20*studio.unit;radius:height/2
        color:"#f0111929";border.color:"#50ffffff"
        Caption {
            id:message;anchors.centerIn:parent
            text:studio.warning
            width:parent.width-32
            wrapMode:Text.Wrap;horizontalAlignment:Text.AlignHCenter
            Accessible.role:Accessible.AlertMessage
            font.pixelSize:Math.round(18*studio.textUnit)
        }
    }
}
