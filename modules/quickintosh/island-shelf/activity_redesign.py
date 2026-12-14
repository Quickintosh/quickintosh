"""Install new event surfaces without changing protected call/media/CPU/privacy/shot views."""
from pathlib import Path
import json,ast,re

def write(path,text):
 if path.is_symlink():path.unlink()
 path.write_text(text)

def remove_caps_outline(text):
 marker=text.find('property real lit: Keyboard.caps ? 1 : 0')
 if marker<0:return text
 start=text.rfind('Rectangle {',0,marker)
 if start<0:raise ValueError('Caps Lock outline rectangle not found')
 opening=text.index('{',start);depth=1;end=opening+1
 while depth and end<len(text):
  if text[end]=='{':depth+=1
  elif text[end]=='}':depth-=1
  end+=1
 block=text[start:end]
 if depth or 'border.color: Colors.warn' not in block:raise ValueError('Unexpected Caps Lock outline structure')
 line=text.rfind('\n',0,start)+1
 return text[:line]+text[end:].lstrip('\n')

def integrate(root):
 root=Path(root)
 config=root/'rosa/services/IslandConfig.qml';text=config.read_text();text=text.replace('minimalGap:  { type: "int", def: 14,','minimalGap:  { type: "int", def: 6,');write(config,text)
 spec=json.loads((root/'island-shelf/icon_policy.json').read_text())
 generated=ast.literal_eval(re.search(r'generated:\((\{.*?\})\)',(root/'island-shelf/ShelfIcon.qml').read_text(),re.S)[1])
 missing=[icon for icon in spec['icons'] if icon not in generated or not (root/'island-shelf/icons/review'/(generated[icon]+'.png')).is_file()]
 if missing:raise ValueError('Missing activity icon assets: '+', '.join(missing))
 policy=root/'island-shelf/ActivityIconPolicy.qml';policy.chmod(0o644);policy.write_text(policy.read_text().replace('@ICON_SPEC@',json.dumps(spec)))
 p=root/'island-shelf/qmldir'
 p.write_text(p.read_text()+'\nActivityNotification ActivityNotification.qml\nActivitySurface ActivitySurface.qml\nActivityData ActivityData.qml\nsingleton ActivityIconPolicy ActivityIconPolicy.qml\nIconSettings IconSettings.qml\n')
 p=root/'rosa/overlays/Island.qml';s=p.read_text().replace('    id: root','''    id: root
    readonly property var shelfActivity:ShelfState.primaryActivity
    property int activityTrayCount:ShelfState.items.length
    Connections{target:ShelfState;function onItemsChanged(){const count=ShelfState.items.length;if(count>root.activityTrayCount && !VoiceCalls.active)root.flash("tray","",String(count),-1,true);root.activityTrayCount=count}}
''',1);s=s.replace('        if (root.restingClock)','        if(root.shelfActivity)return root.shelfActivity.kind || \"task\";\n        if (root.restingClock)',1)
 # Managed downloads expose measured progress; directory watchers only expose busy/done.
 anchor='        if (IslandConfig.on("download") && root.downloadPhase !== "")'
 assert s.count(anchor)==1
 s=s.replace(anchor,'        if (IslandConfig.on("download") && root.shelfActivity?.kind === "download")return "download";\n'+anchor,1)
 # Translate only the demo fixtures, preserving localized call action matching.
 for original, english in {
  'Нічний експрес': 'Night Express',
  'Остров · демо': 'Island · Demo',
  'Остров': 'Quickintosh',
  'Так выглядит уведомление: заголовок, текст в две строки и цвет приложения.': 'A notification with a title, two lines of text and an app color.',
  'Почта': 'Mail',
  '#general · Лёша': '#general · Alex',
  'Кто сегодня на рейд в девять?': 'Who is joining the raid at nine?',
  'Саша': 'Sam',
  'Мы уже на месте, ты где?': 'We are here already. Where are you?',
  'Привет! Ты сегодня свободен?': 'Hey! Are you free today?',
  'Система': 'System',
  'Батарея почти разряжена': 'Low battery',
  'Осталось 4% — подключи зарядку.': '4% remaining. Connect your charger.',
  'Лёша прислал фото': 'Alex sent a photo',
  'Смотри, какой закат 🔥': 'Look at that sunset!',
  'Мама': 'Mom',
  'Чай': 'Tea',
  'Можно в кино в восемь 🎬': 'How about a movie at eight?',
  'Я уже взял билеты, не опаздывай!': 'I already got tickets. See you there!',
 }.items():
  s=s.replace(f'"{original}"',f'"{english}"')
 write(p,s)
 p=root/'rosa/overlays/IslandPill.qml';s=p.read_text()
 s=s.replace('    id: pill','''    id: pill
    ActivityData{id:eventData;kind:pill.flashing ? pill.flashKind:pill.kind;label:pill.flashText;fraction:pill.flashFraction;demo:pill.activityDemo;context:pill.activityContext;notification:pill.activityNotification}
    property var activityDemo:({})
    property var activityContext:({})
    property var activityNotification:({})
    readonly property bool newEvent:eventData.supported
    readonly property color eventTint:eventData.value.color || "white"
    ActivitySurface{id:eventSurface;objectName:'activity-compact';interactive:false;anchors.centerIn:parent;activity:eventData.value;width:pill.width;height:pill.height;visible:pill.newEvent;onAction:(name,value)=>eventData.action(name)}
''',1)
 s=s.replace('implicitWidth: pill.kind === "voice" ?', 'implicitWidth: pill.newEvent ? eventSurface.preferredCompactWidth:pill.kind === "voice" ?',1)
 s=s.replace('visible:pill.persistentIndicator','visible:!pill.newEvent && pill.persistentIndicator',1)
 # The legacy painting root has properties before anchors in some source versions.
 a=s.index('    Item {',s.index('    onFlashKindChanged:'))
 s=s[:a]+s[a:].replace('    Item {','    Item {\n        visible:!pill.newEvent',1)
 write(p,s)
 p=root/'rosa/overlays/IslandWindow.qml';s=remove_caps_outline(p.read_text())
 s=s.replace('    id: win', """    id: win
    property double notificationDismissAt: 0
    property bool notificationWheelUsed: false
    function dismissCompactNotification() {
        const now = Date.now()
        if (win.wide || win.hub.kind !== 'notif' || now - notificationDismissAt < 350) return
        notificationDismissAt = now
        win.hub.doneNotif()
    }
""",1)
 compact_tap='            TapHandler {\n                acceptedButtons:Qt.LeftButton\n                onPressedChanged: win.pressed = pressed'
 compact_drag="""            DragHandler {
                target:null
                enabled:win.hub.kind==='notif' && !win.wide && !win.blocked && !win.dashboardRequested && !win.dashboardCover && !win.seeking
                xAxis.enabled:false;yAxis.enabled:true;dragThreshold:4
                acceptedButtons:Qt.LeftButton
                property real releaseOffset:0
                readonly property real dismissDistance:Math.max(4,Math.min(8,pill.height*.2))
                onTranslationChanged:if(active)releaseOffset=activeTranslation.y
                onActiveChanged:{if(active)releaseOffset=0;else if(releaseOffset < -dismissDistance)win.dismissCompactNotification()}
            }
"""
 if s.count(compact_tap)!=1:raise ValueError('Compact notification input anchor changed')
 s=s.replace(compact_tap,compact_drag+compact_tap,1)
 wheel_anchor='                    const dy = ev.angleDelta.y;'
 compact_wheel="""                    // The last notification can disappear before ScrollEnd arrives.
                    if (ev.phase === Qt.ScrollEnd) win.notificationWheelUsed = false
                    if (win.hub.kind === 'notif' && !win.wide && !win.dashboardRequested && !win.dashboardCover) {
                        if (ev.phase === Qt.ScrollBegin) win.notificationWheelUsed = false
                        if (ev.phase === Qt.ScrollEnd) {win.notificationWheelUsed = false; return}
                        const upward = ev.pixelDelta.y || ev.angleDelta.y
                        if (upward > 0) {
                            if (ev.phase === Qt.NoScrollPhase || !win.notificationWheelUsed) win.dismissCompactNotification()
                            if (ev.phase !== Qt.NoScrollPhase) win.notificationWheelUsed = true
                            ev.accepted = true
                            return
                        }
                    }
"""
 if s.count(wheel_anchor)!=1:raise ValueError('Compact wheel input anchor changed')
 s=s.replace(wheel_anchor,compact_wheel+wheel_anchor,1)
 s=s.replace('    readonly property string wideKind: {','    readonly property string wideKind: {\n        if(!["clock","voice","media","sys","shot","gta","jarvis",""].includes(win.hub.kind))return win.hub.kind;',1)
 s=s.replace('target: win.hub.kind === "voice" || pill.compactMedia ? pill.implicitWidth', 'target: pill.newEvent || win.hub.kind === "voice" || pill.compactMedia ? pill.implicitWidth',1)
 s=s.replace('readonly property bool droppyCompact:IslandConfig.s("interactionPreset")==="droppy" && !win.wide && !win.seeking','readonly property bool droppyCompact:(pill.newEvent || (IslandConfig.s("interactionPreset")==="droppy" && !win.wide)) && !win.seeking',1)
 s=s.replace('target: win.big ? IslandConfig.s("mediaBigHeight")','target: pill.newEvent ? (win.wideKind==="notif" ? Math.max(88,body.want+24):64):win.big ? IslandConfig.s("mediaBigHeight")',1)
 s=s.replace('target: win.wideKind === "shot" ? Math.max(500, IslandConfig.s("wideWidth"))','target: pill.newEvent ? 320:win.wideKind === "shot" ? Math.max(500, IslandConfig.s("wideWidth"))',1)
 s=s.replace('Math.min(IslandConfig.s("radius"), surface.height / 2)','pill.newEvent ? (win.wide && win.wideKind==="notif" ? 16:surface.height/2):win.wideKind==="voice" ? surface.height/2 : Math.min(IslandConfig.s("radius"), surface.height / 2)',1)
 s=s.replace('            id: sparks','            id: sparks\n            visible:!pill.newEvent',1)
 s=s.replace('visible: IslandConfig.s("goo") && count > 0', 'visible: !pill.newEvent && IslandConfig.s("goo") && count > 0',1)
 s=s.replace('visible: !IslandConfig.s("goo") ||', 'visible: pill.newEvent || !IslandConfig.s("goo") ||')
 s=s.replace('            id: dropHost','            id: dropHost\n            visible:!pill.newEvent',1)
 s=s.replace('visible: IslandConfig.s("sheen")','visible: !pill.newEvent && IslandConfig.s("sheen")')
 s=s.replace('            IslandRim {','            IslandRim {\n                visible:!pill.newEvent',1)
 s=s.replace('readonly property bool want: IslandConfig.on("timer") && Timers.anyRunning','readonly property bool want: !pill.newEvent && IslandConfig.on("timer") && Timers.anyRunning',1)
 s=s.replace('running: Keyboard.caps && win.visible','running: !pill.newEvent && Keyboard.caps && win.visible',1)
 s=s.replace('opacity: lit * (0.35 + 0.45 * breath)','opacity: pill.newEvent ? 0:lit * (0.35 + 0.45 * breath)',1)
 s=s.replace('opacity: 0.16 * win.chimeGlow','opacity: pill.newEvent ? 0:0.16 * win.chimeGlow',1)
 s=s.replace('onPressedChanged: win.pressed = pressed\n                onTapped: {','onPressedChanged: win.pressed = pressed\n                onTapped: {\n                    if(win.hub.kind==="tray"){win.dashboardRequested=true;NativeSettings.ShelfState.reveal(6);return}',1)
 s=s.replace('                    id: pill','                    id: pill\n                    activityDemo:win.hub.demo\n                    activityContext:win.hub.shelfActivity || ({title:win.hub.kind===\"download\" ? win.hub.downloadPath:win.hub.taskLine,result:win.hub.kind===\"download\" ? win.hub.downloadPhase:win.hub.taskResult})\n                    activityNotification:({title:win.hub.notifSummary,appName:win.hub.notifApp,body:win.hub.notifBody,image:win.hub.notifImage,icon:win.hub.notifIconUrl})',1)
 # Forward the same managed activity to the compact left satellite.
 anchor='                kind: win.hub.leftKind'
 assert s.count(anchor)==1
 s=s.replace(anchor,anchor+'\n                context:win.hub.leftKind=== "download" && win.hub.shelfActivity?.kind=== "download" ? win.hub.shelfActivity:({})',1)
 # Expanded and compact event views must consume the same managed activity.
 body_anchor='                    id: body\n                    kind: win.wideKind'
 assert s.count(body_anchor)==1
 s=s.replace(body_anchor,body_anchor+'\n                    activityContext:pill.activityContext',1)
 write(p,s)
 p=root/'rosa/overlays/IslandBody.qml';s=p.read_text().replace('import QtQuick\n','import QtQuick\nimport "../../island-shelf"\n',1)
 s=s.replace('    id: body','''    id: body
    property var activityContext:null
    ActivityData{id:eventData;kind:body.kind;label:body.kind==='notif' ? body.notifSummary:body.kind==='clip' ? body.clipText:body.headline;context:body.activityContext || ({title:body.cmd.line || '',result:body.cmd.ok===false ? 'bad':'ok'});fraction:body.fraction;demo:body.demo;notification:({title:body.notifSummary,appName:body.notifApp,body:body.notifBody,image:body.notifImage,icon:body.notifIcon,canReply:!!body.notifLive && body.notifLive.hasInlineReply})}
''',1)
 s=s.replace('        sourceComponent: {','        sourceComponent: {\n            if(eventData.supported)return newEventCard;',1)
 s=s.replace('    Component { id:voiceCard;', '''    Component{id:newEventCard;ActivitySurface{activity:eventData.value;presentation:'expanded';property real wantH:implicitHeight;onAction:(name,value)=>{if(name==='reply' && body.notifLive){body.notifLive.sendInlineReply(value);body.notifReply(false);body.notifDone()}else if(name==='editing')body.notifReply(value==='true');else if(name==='dismiss' && body.kind==='notif'){body.notifReply(false);body.notifDone()}else eventData.action(name)};onActivate:{if(body.kind==='tray')eventData.action('open');if(body.kind==='notif' && body.notifLive){for(const action of body.notifLive.actions || [])if(action.identifier==='default'){action.invoke();body.notifDone();break}}}}}
    Component { id:voiceCard;''',1)
 write(p,s)

 p=root/'rosa/services/Vpn.qml';s=p.read_text().replace('    id: root','''    id: root
    property double activityConnectedAt:up ? Date.now():0
    property double activityNow:Date.now()
    onUpChanged:{activityConnectedAt=up ? Date.now():0;activityNow=Date.now()}
    readonly property int activitySeconds:up && activityConnectedAt>0 ? Math.max(0,Math.floor((activityNow-activityConnectedAt)/1000)):0
    readonly property string activityElapsed:Math.floor(activitySeconds/60)+":"+String(activitySeconds%60).padStart(2,"0")
    Timer{interval:1000;repeat:true;running:root.up;onTriggered:root.activityNow=Date.now()}
''',1);write(p,s)

 p=root/'rosa/overlays/IslandSlot.qml';s=p.read_text();write(root/'rosa/overlays/LegacyActivitySlot.qml',s)
 q=root/'rosa/overlays/qmldir';write(q,q.read_text()+'\nLegacyActivitySlot 1.0 LegacyActivitySlot.qml\n')
 write(p,'''import QtQuick
import "../../island-shelf"
Item{
 id:slot
 property string kind:''
 property color tint:'white'
 property real size:28
 property bool live:true
 property string taskGlyph:''
 property string result:''
 property string icon:''
 property real load:0
 property real progress:-1
 property var context:({})
 width:size;height:size
 ActivityData{id:eventData;kind:slot.kind;fraction:slot.progress;context:Object.assign({result:slot.result,progress:slot.progress},slot.context);label:slot.result==='ok' ? qsTr('Completed'):''}
 ActivitySurface{anchors.fill:parent;visible:slot.kind!=='sys';presentation:'satellite';activity:eventData.value}
 Loader{anchors.fill:parent;active:slot.kind==='sys';sourceComponent:Component{LegacyActivitySlot{kind:slot.kind;tint:slot.tint;size:slot.size;live:slot.live;load:slot.load}}}
}
''')
