pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.services

ColumnLayout {
    id: root
    Layout.fillWidth: true
    spacing: 18
    signal transfer(string operation)
    signal notice(string text)
    readonly property var device: Controllers.pad
    readonly property bool hasProfiles: Controllers.profiles.length>0
    readonly property var names: Controllers.profiles.map(p=>p.name)
    readonly property bool writable: Controllers.storageReady && !Controllers.preview
    // The full-screen page uses the same profile commands and bindings as Settings.
    property bool presenting:visible
    readonly property bool ready: presenting && enabled && !Controllers.busy && !Controllers.locked &&
        !!device && Controllers.remote==="test" && Controllers.route==="test"
    property int tab: 0
    property string chosen: ""
    property string operation: "create"
    property string draft: ""
    property string context: "device"
    property string target: ""
    property string assigned: ""
    property bool loaded: false
    readonly property string ruleTarget: needsTarget ? target.trim() : ""
    readonly property bool needsTarget: context==="game" || context==="app"
    readonly property var operations: hasProfiles ? ["create","rename","duplicate"] : ["create"]
    readonly property var operationLabels: ({create:"Save current settings", rename:"Rename profile", duplicate:"Duplicate profile"})
    readonly property var saveLabels: ({create:"Create",rename:"Rename",duplicate:"Duplicate"})
    readonly property bool confirmDelete: deletion.running
    readonly property bool canSubmit: writable && !!draft.trim() &&
        (operation==="create" || (!!chosen && (operation!=="rename" || draft.trim()!==Controllers.named(chosen))))

    function chooseInitial() {
        chosen=device?.profile || Controllers.profiles[0]?.id || ""
        draft=""
        operation="create"
        context="device"
        target=""
        tab=0
        deletion.stop()
    }
    onPresentingChanged: if(presenting) chooseInitial()
    onTabChanged: {deletion.stop();refreshRule()}
    onContextChanged: {target="";refreshRule()}
    onRuleTargetChanged: refreshRule()
    onReadyChanged: refreshRule()
    onChosenChanged: {
        deletion.stop()
        if(operation==="rename") draft=Controllers.named(chosen)
    }
    onOperationChanged: draft=operation==="rename" ? Controllers.named(chosen) : ""
    function refreshRule() {
        loaded=false
        assigned=""
        query.stop()
        if(ready && tab===1 && (!needsTarget || ruleTarget.length>0)) query.restart()
    }
    function apply(action, id) {
        if(!ready) return
        deletion.stop()
        const key=id===undefined ? chosen : id
        if(action==="reset") Controllers.namedAction(action,{profile:device.profile})
        else if(action==="associate") {
            if(!loaded || !writable) return
            loaded=false
            Controllers.namedAction(action,{profile:key,scope:context,target:ruleTarget})
        } else if(operations.includes(action)) {
            if(canSubmit) Controllers.namedAction(action,{profile:action==="create"?"":key,name:draft.trim()})
        } else Controllers.namedAction(action,{profile:key})
    }
    function removeProfile() {
        if(!chosen || !writable) return
        if(!deletion.running) {deletion.restart();return}
        apply("delete")
    }
    Timer { id:deletion;interval:6500 }
    Timer {
        id:query
        interval:root.needsTarget ? 180:1
        onTriggered:if(root.ready && root.tab===1)
            Controllers.send({type:"profileRule",id:root.device.id,scope:root.context,target:root.ruleTarget})
    }
    Connections {
        target: Controllers
        enabled: root.presenting
        function onProfilesChanged() {
            if(!root.hasProfiles && (root.chosen || root.tab!==0)) root.chooseInitial()
            else if(!root.hasProfiles) return
            else if(!Controllers.profiles.some(p=>p.id===root.chosen))
                root.chosen=Controllers.profiles[0].id
        }
        function onProfileSaved(id,key,operation) {
            if(id!==root.device?.id) return
            // This message precedes the snapshot that includes the new ID.
            root.chosen=key
            root.operation="create"
            root.draft=""
            root.tab=0
            root.notice(I18n.tr(operation==="import"?"Profile imported":"Profile saved"))
        }
        function onProfileRule(id,scope,target,key) {
            if(!root.ready || root.tab!==1 || id!==root.device?.id ||
                scope!==root.context || target!==root.ruleTarget) return
            root.assigned=key
            root.loaded=true
        }
        function onStatusChanged() {
            if(Controllers.status.type==="profileChanged" || Controllers.status.type==="routingChanged")
                Qt.callLater(root.refreshRule)
        }
        function onFailure() {
            if(root.tab===1 && !root.loaded) query.stop()
        }
    }
    ControllerTabs {
        visible:root.hasProfiles
        labels:[I18n.tr("In use"),I18n.tr("Rules"),I18n.tr("Manage")]
        selected:root.tab
        onChoose:index=>root.tab=index
    }
    ControllerCard {
        visible:root.tab===0
        footer:root.hasProfiles ? I18n.tr("Choose Automatic to use the rules again.") :
            I18n.tr("Save your current button, stick and feedback settings to reuse them on another controller.")
        ControllerRow {
            label:"Active profile"
            routeIcon:"../settings-png/games.png"
            value:Controllers.named(root.device?.profile)
        }
        ControllerRow {
            visible:root.hasProfiles
            label:"Until disconnected"
            kind:"choice"
            controllerLiteral:true
            choices:[I18n.tr("Automatic")].concat(root.names)
            selection:Controllers.profiles.findIndex(p=>p.id===root.device?.override)+1
            onPicked:i=>root.apply("select",Controllers.profiles[i-1]?.id || "")
        }
    }
    ControllerCard {
        visible:root.tab===1
        title:I18n.tr("Automatic profiles")
        ControllerRow {
            label:"Apply to"
            kind:"choice"
            readonly property var modes:["device","current","desktop","gaming","global","game","app"]
            choices:["This controller","Controller in this mode","Desktop","QuickGaming","Global","Game","Application"]
            selection:modes.indexOf(root.context)
            onPicked:i=>root.context=modes[i]
        }
        ControllerRow {
            visible:root.needsTarget
            label:root.context==="app"?"Application ID":"Game ID"
            kind:"field"
            controllerLive:true
            maximumLength:400
            value:root.target
            onEdited:text=>root.target=text
        }
        ControllerRow {
            label:"Current rule"
            value:!root.loaded ? (root.needsTarget && !root.ruleTarget ? I18n.tr("Enter an ID"):I18n.tr("Checking…")) :
                root.assigned ? Controllers.named(root.assigned):I18n.tr("None")
        }
        ControllerRow {
            label:"Use profile"
            kind:"choice"
            controllerLiteral:true
            choices:root.names
            selection:Controllers.profiles.findIndex(p=>p.id===root.chosen)
            onPicked:i=>root.chosen=Controllers.profiles[i].id
        }
        ControllerRow {
            label:"Save rule"
            kind:"button"
            buttonText:"Apply"
            available:root.writable && root.loaded && !!root.chosen && root.assigned!==root.chosen
            onActivated:root.apply("associate")
        }
        ControllerRow {
            visible:root.loaded && !!root.assigned
            label:"Remove rule"
            kind:"button"
            buttonText:"Remove"
            onActivated:root.apply("associate","")
        }
    }
    ControllerCard {
        visible:root.tab===2
        ControllerRow {
            label:"Profile"
            kind:"choice"
            controllerLiteral:true
            choices:root.names
            selection:Controllers.profiles.findIndex(p=>p.id===root.chosen)
            onPicked:i=>root.chosen=Controllers.profiles[i].id
        }
        ControllerRow {
            label:"Export profile"
            kind:"button"
            buttonText:"Export"
            onActivated:root.transfer("export")
        }
        ControllerRow {
            label:"Delete profile"
            kind:"button"
            buttonText:root.confirmDelete?"Confirm":"Delete"
            available:root.writable && !!root.chosen
            description:root.confirmDelete ? I18n.tr("Remove %1 and its automatic rules?").arg(Controllers.named(root.chosen)):""
            onActivated:root.removeProfile()
        }
    }
    ControllerCard {
        visible:root.tab===2 || !root.hasProfiles
        title:I18n.tr(root.hasProfiles ? "Edit profiles":"New profile")
        ControllerRow {
            visible:root.hasProfiles
            label:"Action"
            kind:"choice"
            choices:root.operations.map(key=>root.operationLabels[key])
            selection:root.operations.indexOf(root.operation)
            onPicked:i=>root.operation=root.operations[i]
        }
        ControllerRow {
            label:"Profile name"
            kind:"field"
            controllerLive:true
            value:root.draft
            maximumLength:60
            onEdited:text=>root.draft=text
        }
        ControllerRow {
            label:root.operation==="create"?"Save current settings":Controllers.named(root.chosen)
            kind:"button"
            buttonText:root.saveLabels[root.operation]
            available:root.canSubmit
            onActivated:root.apply(root.operation)
        }
        ControllerRow {
            label:"Import profile"
            kind:"button"
            buttonText:"Import"
            available:root.writable
            onActivated:root.transfer("import")
        }
    }
    ControllerCard {
        visible:root.tab===0
        ControllerRow {
            label:"Restore defaults"
            kind:"button"
            buttonText:"Reset"
            available:root.writable
            description:I18n.tr("Try the defaults for 15 seconds before saving.")
            onActivated:root.apply("reset")
        }
    }
}
