pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Window
import qs.services

// One registered scope owns input at a time. Parents retain their selection
// while a higher priority menu, keyboard or child panel handles navigation.
Item {
    id: region
    required property Item scope
    required property bool active
    required property string area
    property int priority: 40
    property var handler: null
    property var field: null
    property bool registered: false
    property bool wrap: false
    property bool autoSelect: true
    property alias navigator: navigation
    readonly property bool padIgnore: true
    readonly property bool owner: active && Controllers.activeScope===region && !Controllers.page &&
        !Controllers.quickMenu && Controllers.route==="navigate" && !Controllers.busy && !!scope
    signal dismissed()
    signal auxiliary(int code)
    signal typingFinished()
    width: 0
    visible: false
    height: 0
    function manage() {
        if(!registered) return
        if(active) Controllers.registerScope(region)
        else {
            field=null
            Controllers.unregisterScope(region)
        }
    }
    Component.onCompleted: {registered=true;manage()}
    Component.onDestruction: if(registered && Controllers) Controllers.unregisterScope(region)
    onActiveChanged: manage()
    onScopeChanged: if(owner) Qt.callLater(restore)
    Timer {
        id: initial
        property int attempts:0
        interval:60
        repeat:true
        onTriggered: {
            if(!region.owner || navigation.engaged || ++attempts>8) {stop();return}
            region.restore()
        }
    }
    onOwnerChanged: {
        if(owner && Controllers.method==="controller" && autoSelect) {initial.attempts=0;initial.restart();Qt.callLater(restore)}
        else if(!owner) field=null
    }
    function restore() {
        if(!owner || field || !autoSelect || Controllers.method!=="controller") return
        const nodes=navigation.targets()
        navigation.select(nodes.includes(navigation.current)?navigation.current:nodes[0])
    }
    function edit(item) {
        if(!item || !item.visible || !item.enabled || item.readOnly) return
        item.forceActiveFocus(Qt.OtherFocusReason)
        field=item
    }
    function finish() {
        field=null
        typingFinished()
    }
    function navigate(code) {
        if(!owner) return false
        if(field) {keyboard.item?.navigate(code);return true}
        if(cursor.handle(code)) return true
        if(handler && handler(code)) return true
        return navigation.navigate(code)
    }
    Connections {
        target:Controllers
        enabled:region.owner && !region.field
        function onScroll(value) {
            if(!navigation.scroll(value)) region.navigate(value>0?12:11)
        }
        function onMethodChanged() {
            if(Controllers.method==="controller") region.restore()
            else navigation.engaged=false
        }
    }
    SpatialFocus {
        id:navigation
        scope:region.scope
        enabled:region.owner && !region.field
        wrap:region.wrap
        outline:Theme.accent
        duration:ShellMotion.duration(120)
        onTextRequested: item=>region.edit(item)
        onReturned:region.dismissed()
        onAuxiliary:code=>region.auxiliary(code)
    }
    ControllerCursor { id:cursor; navigator:navigation;active:navigation.enabled }
    Loader {
        id:keyboard
        readonly property bool padIgnore:true
        parent:region.scope?.Window.window?.contentItem || region
        active:region.owner && !!region.field
        z:10000
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom:parent.bottom
        anchors.bottomMargin:10
        width:Math.max(1,Math.min(940,parent.width-20))
        sourceComponent:GameKeys {
            field:region.field
            multiline:field instanceof TextEdit
            keyHeight:Math.floor(Math.max(20,Math.min(48*SettingsPreferences.accessibility.textScale,
                ((keyboard.parent?.height || 540)*.55-46)/rowCount-6,width/18)))
            onDone:region.finish()
        }
    }
}
