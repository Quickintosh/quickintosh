"""Join controller events to the existing compact and expanded Island."""
from navigation import edit, after


def install(root):
    overlay = root/"rosa/overlays"
    shelf = root/"island-shelf"
    sources = overlay/"IslandSources.qml"
    text = sources.read_text()
    start = text.index('    property int lastBt: -1')
    end = text.index('    function periFlash()',start)
    edit(sources, [
        (text[start:end], '    property alias controllerEvents:padEvents\n    PadUI.ControllerEvents { id:padEvents; hub:src.hub }\n\n'),
        after("function periFlash() {", """
        const source=Peripherals.lowest
        if(!source)return
        const match=NativeCapture.ControllerPower.upower([source],NativeCapture.Controllers.prefix)[0]
        if(match?.link && NativeCapture.Controllers.devices.some(d=>d.link===match.link))return""")
    ])
    edit(overlay/"Island.qml", [
        ("IslandSources { hub: root }","property alias controllerEvents: sources.controllerEvents\n    IslandSources { id:sources; hub: root }"),
        after('property string flashKind: ""','''    property var controllerEvent:null
    property var bluetoothEvent:null
    Connections { target:root; function onFlashKindChanged() {
        if (root.flashKind!=="peri") root.controllerEvent=null
        if (root.flashKind!=="bt") root.bluetoothEvent=null }
    }'''),
        ("function flash(kind, glyph, text, fraction, force) {",
         "function flash(kind, glyph, text, fraction, force, context) {"),
        ('        root.flashKind = kind;', '''        root.controllerEvent = kind==="peri" && context?.controller ? context : null
        root.bluetoothEvent = kind==="bt" && context?.bluetoothEvent ? context : null
        root.flashKind = kind;''')
    ])
    edit(overlay/"IslandBody.qml", [
        ('if(eventData.supported)return newEventCard;', '''if(body.kind==="peri" && body.activityContext?.controller) return gamepadCard
            if(eventData.supported)return newEventCard;'''),
        ('Component{id:newEventCard;', '''Component {
        id: gamepadCard
        PadUI.ControllerActivity { activity:body.activityContext; onDismissed:body.dismissed() }
    }
    Component{id:newEventCard;''')
    ])
    edit(overlay/"IslandPill.qml", [
        ("readonly property bool newEvent:eventData.supported", """readonly property bool newEvent:eventData.supported
    readonly property bool controllerNotice:newEvent && !!activityContext?.controller
    readonly property real controllerScale:Native.SettingsPreferences.accessibility.textScale
    property real controllerMaxWidth:600
    Loader {
        anchors.fill:parent
        active:pill.controllerNotice
        sourceComponent:PadUI.ControllerBanner {
            objectName:"controller-compact"
            activity:pill.activityContext
        }
    }"""),
        ("visible:pill.newEvent;onAction:", "visible:pill.newEvent && !pill.controllerNotice;onAction:"),
        ("implicitWidth: pill.newEvent ? eventSurface.preferredCompactWidth:",
         """implicitWidth: pill.controllerNotice ? Math.min(pill.controllerMaxWidth,Math.round(
        Math.max(450,Math.min(585,341+(pill.activityContext.title || "").length*9.3))*pill.controllerScale)) :
        pill.newEvent ? eventSurface.preferredCompactWidth:""")
    ])
    edit(overlay/"IslandWindow.qml", [
        ("activityDemo:win.hub.demo", """activityDemo:win.hub.demo
                    controllerMaxWidth:Math.max(1,win.modelData.width-32)"""),
        ('readonly property int pillH: IslandConfig.s("pillHeight")', '''readonly property int pillH: pill.controllerNotice ?
            Math.round(90*pill.controllerScale) : IslandConfig.s("pillHeight")'''),
        ('readonly property int dotSize: stage.pillH', 'readonly property int dotSize: IslandConfig.s("pillHeight")'),
        ('readonly property int gap: win.attachedNotch ? 0 : win.inBar',
         '''readonly property int gap: win.attachedNotch ? 0 : pill.controllerNotice ?
            Math.max(IslandConfig.s("offsetY"),BarConfig.s("barHeight",win.modelData.name)+14) : win.inBar'''),
        ('color: Colors.alpha(win.bodyColor, IslandConfig.s("fill") / 100)\n                topLeftRadius:',
         '''color: pill.controllerNotice ? (NativeSettings.SettingsPreferences.accessibility.reduceTransparency ||
                    NativeSettings.SettingsPreferences.accessibility.increaseContrast ? "#000000":"#fb090b10") :
                    Colors.alpha(win.bodyColor, IslandConfig.s("fill") / 100)
                topLeftRadius:''' ),
        ('shadowBlur: 0.62\n                    shadowVerticalOffset: 4',
         'shadowBlur: pill.controllerNotice ? 0.95:0.62\n                    shadowVerticalOffset: pill.controllerNotice ? 9:4'),
        ('if (!IslandConfig.s("autoWide") || !win.bigEvent)',
         'if (!IslandConfig.s("autoWide") || !win.bigEvent || win.hub.controllerEvent)'),
        ('''(win.hub.flashKind !== "" && win.bigEvent && IslandConfig.s("autoWide"))''',
         '''(win.hub.flashKind !== "" && win.bigEvent && IslandConfig.s("autoWide") && !win.hub.controllerEvent)'''),
        ("activityContext:win.hub.shelfActivity ||","""activityContext:win.hub.kind==="peri" && win.hub.controllerEvent ? win.hub.controllerEvent :
                        win.hub.kind==="bt" && win.hub.bluetoothEvent ? win.hub.bluetoothEvent : win.hub.shelfActivity ||"""),
        ("target: pill.newEvent ? 320:", """target: pill.newEvent ? (win.hub.controllerEvent ? Math.min(Math.max(pill.implicitWidth,Math.round(458*pill.controllerScale)),win.modelData.width-16) : 320):"""),
        ('''target: pill.newEvent ? (win.wideKind==="notif" ? Math.max(88,body.want+24):64)''',
         '''target: pill.newEvent ? (win.hub.controllerEvent ? Math.max(112,body.want+24) : win.wideKind==="notif" ? Math.max(88,body.want+24):64)'''),
        ('''win.wide && win.wideKind==="notif" ? Math.min(32,surface.height/2)''',
         '''win.wide && (win.wideKind==="notif" || win.hub.controllerEvent) ? Math.min(32,surface.height/2)'''),
        ('''["media","notif"].includes(win.wideKind) ? wideSpan.target''',
         '''["media","notif"].includes(win.wideKind) || win.hub.controllerEvent ? wideSpan.target''')
    ])
    edit(shelf/"ActivityData.qml", [
        ("if(kind==='osd'){", """if(kind==='peri' && context.controller){
   d.controller=true
   d.title=context.title
   d.label=context.label
   d.value=context.value
   d.color=context.color
  } else if(kind==='bt' && context.bluetoothEvent) {
   d.title=context.title
   d.label=d.title
   d.subtitle=I18n.tr(context.connected?'Connected':'Disconnected')
   d.value=context.connected && context.battery>=0 ? context.battery+'%':''
   d.color=context.connected?'#30d158':'#a1a1a6'
  } else if(kind==='osd'){""")
    ])
    edit(shelf/"ActivitySurface.qml", [
        ("""ShelfIcon{objectName:'activity-leading-icon';visible:!root.notification""",
         """GalleryPngIcon {visible:!!root.activity.controller;anchors.centerIn:parent;size:root.glyphSize+3;iconName:'game';foreground:root.accent}
   ShelfIcon{objectName:'activity-leading-icon';visible:!root.activity.controller && !root.notification""")
    ])
