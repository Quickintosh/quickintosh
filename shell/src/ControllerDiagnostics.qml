pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.components
import qs.services

ColumnLayout {
    id: root
    required property bool available
    required property bool active
    readonly property var device: Controllers.pad
    readonly property var status: Controllers.status
    readonly property string missing: I18n.tr("Unavailable")
    readonly property int sdl: status.sdl || 0
    readonly property var sections: (device ? ["Controller details","Services","Recent events"] : ["Services","Recent events"])
    property string section: "Services"
    readonly property string plumbing: plumber.status
    readonly property bool logging: active && available && !!device && section==="Recent events"
    property int recordingFor:0
    readonly property bool probing:plumber.running
    readonly property string trouble: !Controllers.connected || status.ready===false ? "Controller service unavailable" :
        status.permissions>0 ? "Controller access denied" : device?.conflict ? "Externally managed" :
        !Controllers.storageReady ? "The profile file could not be read." : ""
    signal report()
    Layout.fillWidth:true
    spacing:18
    function health(ready) { return ready ? I18n.tr("Active") : missing }
    function refresh() {
        if(active && available) Controllers.send({type:"diagnostics"})
    }
    function recordInputs(enable) {
        if(enable && !logging)return
        recordingFor=enable?Controllers.deviceId:0
        if(Controllers.connected && Controllers.route==="test" && Controllers.remote==="test" && !Controllers.busy)
            Controllers.send({type:"diagnostics",logging:enable})
    }
    function clearEvents() {
        if(active && available && status.clearHistory)
            Controllers.send({type:"diagnostics",clear:true})
    }
    function probe() { plumber.check() }
    onActiveChanged: {
        if(active) {
            section=device ? "Controller details" : "Services"
        }
    }
    onDeviceChanged:if(!device && section==="Controller details")section="Services"
    onLoggingChanged: {
        if(logging) refresh()
        else if(recordingFor || Controllers.logging)recordInputs(false)
    }
    Component.onDestruction:if(recordingFor)recordInputs(false)
    Connections {
        target:Controllers
        function onDeviceIdChanged(){
            if(root.recordingFor && root.recordingFor!==Controllers.deviceId)root.recordInputs(false)
        }
        function onRawButton(){
            if(root.logging && Controllers.logging && !changes.running)changes.start()
        }
        function onLoggingChanged(){
            if(!Controllers.logging)root.recordingFor=0
            else if(!root.logging && root.recordingFor)root.recordInputs(false)
        }
    }
    Timer {
        id:changes
        interval:150
        onTriggered:if(root.logging && Controllers.logging)root.refresh()
    }
    ControllerRouteProbe { id:plumber; active:root.active && !Controllers.locked }
    ControllerTabs {
        labels:root.sections.map(name=>I18n.tr(name))
        selected:root.sections.indexOf(root.section)
        onChoose:index=>root.section=root.sections[index]
    }
    ControllerCard {
        visible:!!root.trouble
        ControllerRow {
            label:root.trouble
            description:root.trouble==="Controller access denied" ? "Reconnect the controller in your active session. Check the device permissions if the problem persists." :
                        root.trouble==="Externally managed" ? "Another service handles this input. Quickintosh will not send it twice." :
                        !Controllers.storageReady ? "Back up the profile file before repairing it." : "Quickintosh will try to reconnect automatically."
        }
    }
    ControllerCard {
        visible:root.section==="Controller details"
        ControllerRow { label:"Model";value:root.device?.original || root.missing }
        ControllerRow { label:"Manufacturer";value:root.device?.manufacturer || root.missing }
        ControllerRow { label:"Vendor / Product";value:[root.device?.vendor,root.device?.product].map(i=>(i || 0).toString(16).padStart(4,"0")).join(" / ") }
        ControllerRow { label:"GUID";value:root.device?.model || root.missing }
        ControllerRow { label:"Connection";value:root.device?.connection ? I18n.tr(root.device.connection) : root.missing }
        ControllerRow { label:"Driver";value:root.device?.driver || root.missing }
        ControllerRow { label:"Protocol";value:root.device?.protocol || root.missing }
        ControllerRow { label:"Input source";value:root.device?.origin || root.missing }
        ControllerRow {
            label:"Device type"
            value:[root.device?.virtual ? I18n.tr("Virtual device") : I18n.tr("Physical device"),root.device?.composite ? I18n.tr("Composite device") : ""].filter(Boolean).join(" · ")
        }
        ControllerRow { label:"Device identity";value:I18n.tr(root.device?.persistent?"Persistent":"Temporary") }
        ControllerRow { label:"Mapping";value:root.device?.mapped===false ? I18n.tr("Raw joystick"):I18n.tr(root.device?.mappingSource || "SDL") }
        ControllerRow { label:"Active profile";value:Controllers.named(root.device?.profile) }
    }
    ControllerCard {
        visible:root.section==="Controller details"
        title:I18n.tr("Capabilities")
        ControllerRow { label:"Buttons / axes";value:(root.device?.buttons?.length || 0)+" / "+(root.device?.axes?.length || 0) }
        ControllerRow { label:"Raw buttons / axes / hats";value:[root.device?.rawButtons || 0,root.device?.rawAxes || 0,root.device?.hats || 0].join(" / ") }
        ControllerRow { label:"Battery";value:root.device?.battery>=0 ? root.device.battery+"% · "+(root.device.source || "SDL") : root.missing }
        ControllerRow { label:"Touchpads";value:String(root.device?.touchpads || 0) }
        ControllerRow {
            label:"Sensors"
            value:[root.device?.gyro ? I18n.tr("Gyroscope") : "",root.device?.accelerometer ? I18n.tr("Accelerometer") : ""].filter(Boolean).join(" · ") || I18n.tr("None detected")
        }
        ControllerRow {
            label:"Device feedback"
            value:[root.device?.rumble ? I18n.tr("Vibration") : "",root.device?.triggerRumble ? I18n.tr("Triggers") : "",
                   root.device?.led ? "RGB" : "",root.device?.playerLed ? I18n.tr("Player number") : ""].filter(Boolean).join(" · ") || I18n.tr("None detected")
        }
    }
    ControllerCard {
        visible:root.section==="Services"
        ControllerRow { label:"Controller service";value:root.health(Controllers.connected && root.status.ready) }
        ControllerRow {
            label:"SDL"
            value:root.sdl ? [Math.floor(root.sdl/1000000),Math.floor(root.sdl/1000)%1000,root.sdl%1000].join(".") : root.missing
        }
        ControllerRow { label:"Device monitoring";value:root.status.monitor ? "udev" : root.health(false) }
        ControllerRow { label:"Session verification";value:root.status.sessionVerified ? "logind" : root.missing }
        ControllerRow { label:"Session monitoring";value:root.health(root.status.sessionWatcher) }
        ControllerRow { label:"Profile storage";value:root.health(root.status.profileStorage) }
        ControllerRow { label:"Routing";value:Controllers.remote ? I18n.tr(Controllers.remote) : root.missing }
        ControllerRow { label:"Input conflicts";value:I18n.tr(Controllers.devices.some(d=>d.conflict)?"Externally managed":"None detected") }
        ControllerRow { label:"Blocked permissions";value:String(root.status.permissions || 0) }
        ControllerRow { label:"Suppressed duplicates";value:String(root.status.duplicates || 0) }
        ControllerRow {
            label:"InputPlumber"
            description:root.plumbing || "Check whether the optional service can route input safely."
            kind:"button"
            available:!plumber.running && !Controllers.locked
            buttonText:"Check"
            onActivated:root.probe()
        }
    }
    ControllerCard {
        visible:root.section==="Recent events"
        ControllerRow {
            visible:!!root.device
            label:"Record inputs while visible"
            kind:"switch"
            available:root.available
            checked:Controllers.logging
            onToggled:v=>root.recordInputs(v)
        }
        ControllerRow {label:"Recent events";kind:"button";available:root.available;buttonText:"Refresh";onActivated:root.refresh()}
        ControllerRow {
            visible:!!root.status.clearHistory;label:"Temporary history";kind:"button"
            available:root.available && !!Controllers.history.length
            buttonText:"Clear history";onActivated:root.clearEvents()
        }
        Text {
            Layout.fillWidth:true
            color:Theme.textSecondary
            font.family:"SF Pro Text"
            font.pixelSize:Math.round(13*SettingsPreferences.accessibility.textScale)
            lineHeight:1.6
            wrapMode:Text.Wrap
            textFormat:Text.PlainText
            text:Controllers.history.slice(-64).reverse().map(e=>I18n.date(e.time,"HH:mm:ss")+"   "+I18n.tr(e.event)+(e.player?"   P"+e.player:"")+(e.button!==undefined?"   "+Controllers.nameFor(e.button):"")).join("\n") || I18n.tr("No recent events")
        }
    }
    ControllerCard {
        ControllerRow {
            label:"Sanitized report"
            description:"Excludes names, serial numbers, addresses and input history."
            kind:"button"
            available:Controllers.connected && !!root.status.version
            buttonText:"Export"
            onActivated:root.report()
        }
    }
}
