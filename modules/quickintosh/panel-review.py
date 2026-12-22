"""Final panel bindings after the upstream UI and theme adapters."""
from pathlib import Path
import shutil
import sys

root, assets, arrow = map(Path, sys.argv[1:])
bar = 'ui/topbar/statusarea/'
glass = 'components/glass/'

def edit(name, old, new):
    path = root / name
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError((name, old))
    path.chmod(0o644)
    path.write_text(text.replace(old, new))

spot = bar + 'spotlight/SpotlightWindow.qml'
edit(spot, ' : panelCol.implicitHeight + 8', ''' :
                        !root.askMode && !win.selectedAction && !searchField.text && !nav.browsing && !win.showingShellOutput
                        ? 64 : panelCol.implicitHeight + 8''')
edit(spot, 'enabled: root.opened && !win.gridMode; NumberAnimation', 'enabled: root.opened && !win.gridMode && (searchField.text.length > 0 || nav.browsing); NumberAnimation')
# Retain the compiled scene, never the readiness bit from a previous mapping.
windows = glass + 'GlassWindows.qml'
edit(windows, 'onCapturingChanged:syncInventory()', '''onCapturingChanged:{
        syncInventory()
        if (!capturing) {latched=false; everLatched=false}
        else if (monitorObject && requiredSnapshot!==2147483647) restartGate(0)
    }''')
edit(windows, 'if (!root.everLatched)\n            root.latched = false', 'root.latched = false')
edit(windows,'if(root.expectedPending() || root.pending>0)', 'if(!root.capturing || GlassTracker.captureBlocked || root.expectedPending() || root.pending>0)')
back = glass + 'LiquidGlassBackdrop.qml'
edit(back,'readonly property bool captureSettled: warm &&', '''property int renderedPasses: 0
    readonly property bool spotlight: element === "spotlight"
    readonly property bool sourcesReady: ready && warm &&''')
edit(back,'    readonly property string shaderDir:', '''    readonly property bool captureSettled: sourcesReady && (!spotlight || renderedPasses >= 3)
    onSourcesReadyChanged: renderedPasses = 0
    // Synchronize the scene and both blur passes before Prism samples them.
    Connections {
        target: root.Window.window
        enabled: root.spotlight && root.sourcesReady && root.renderedPasses < 3
        function onFrameSwapped() {
            if (!root.sourcesReady || root.renderedPasses >= 3) return
            fb.scheduleUpdate()
            blurIntermediate.scheduleUpdate()
            blurFinal.scheduleUpdate()
            root.renderedPasses++
        }
    }
    readonly property string shaderDir:''')
edit(back,'if(ready)retained=true','if (!ready && spotlight) warm=false\n        if(ready)retained=true')
edit(glass+'GlassBackdrop.qml','if (!ready && !root.captureSettled)', 'if ((root.element==="spotlight" && !root.presentationActive) || (!ready && !root.captureSettled))')
edit(glass+'PrismSurface.qml','    ShaderEffect {','''    Rectangle {
        anchors.fill: parent
        visible: surface.section==="spotlight" && !surface.searchShape && !surface.settled
        radius: surface.cornerRadius
        color: Qt.alpha(Theme.window,0.18)
    }
    ShaderEffect {''')
# Percentage precedes the horizontal battery. Preserve both independent toggles.
battery = bar+'battery/Battery.qml'
text=(root/battery).read_text()
start=text.index('    Item {')
end=text.index('    Text {',start)
edit(battery,text[start:],text[end:text.rindex('}')]+text[start:end]+'}\n')
edit(battery,'spacing: 4','spacing: 5')
edit(battery,'width:  26','width:  32')
edit(battery,'width: 26; height: 26','width: 32; height: 26')
edit(battery,'batteryVisible && charge.present','batteryVisible && charge.present && (ShellConfig.options.topbar.batteryTextVisible || ShellConfig.options.topbar.batteryIconVisible)')
# Passive observation only. Never request a location or start the provider.
shutil.copyfile(arrow,root/'assets/icons/location-active.png')
edit('services/MediaCaptureState.qml',' property var cameraApps:[]',''' property bool locationInUse:false
 readonly property bool locationShown:locationInUse && PrivacyPreferences.enabled && PrivacyPreferences.controlCenter
 Process {
  id:locationCheck
  command:["busctl","--system","--auto-start=no","--timeout=1s","get-property","org.freedesktop.GeoClue2","/org/freedesktop/GeoClue2/Manager","org.freedesktop.GeoClue2.Manager","InUse"]
  stdout:StdioCollector{onStreamFinished:root.locationInUse=text.trim()==="b true"}
  onExited:code=>{if(code!==0)root.locationInUse=false}
 }
 Timer{running:PrivacyPreferences.enabled && PrivacyPreferences.controlCenter;repeat:true;triggeredOnStart:true;interval:2500;onTriggered:if(!locationCheck.running)locationCheck.running=true}
 property var cameraApps:[]''')
area=bar+'StatusArea.qml'
edit(area,'objectName:"menubar-target-ccOpened"\n            width:16','''objectName:"menubar-target-ccOpened"
            readonly property int extra:MediaCaptureState.locationShown ? 12 : 0
            Image {
                anchors.right:parent.right; anchors.rightMargin:MenuBarMetrics.controlPadding
                anchors.verticalCenter:parent.verticalCenter
                visible:MediaCaptureState.locationShown
                source:Quickshell.shellDir+"/assets/icons/location-active.png"
                width:9;height:9;mipmap:true
                Accessible.name:I18n.tr("Location")
                layer.enabled:true
                layer.effect:MultiEffect{colorization:1;colorizationColor:TopBarStyle.colorFor(QsWindow.window?.screen ?? null,"right")}
            }
            width:extra+16''')
edit(area,'width: 16\n                height: 16\n                source: Qt.resolvedUrl(Quickshell.shellDir + "/assets/icons/settings-png/controlcenter-menubar.png")','''anchors.horizontalCenterOffset:-controlCenterButton.extra/2
                width:16;height:16
                source:Qt.resolvedUrl(Quickshell.shellDir+"/assets/icons/settings-png/controlcenter-menubar.png")''')
edit(bar+'controlcenter/ControlCenter.qml','visible:MediaCaptureState.controlCenterActive &&','visible:(MediaCaptureState.controlCenterActive || MediaCaptureState.locationShown) &&')
edit(bar+'controlcenter/ControlPrivacy.qml',' RowLayout{id:contents;', ''' RowLayout{id:contents;
  Image{visible:MediaCaptureState.locationShown;source:Quickshell.shellDir+"/assets/icons/location-active.png";Layout.preferredWidth:11;Layout.preferredHeight:11;mipmap:true}
  Text{visible:MediaCaptureState.locationShown;text:I18n.tr("Location");color:Theme.textPrimary;font.pixelSize:12}
 ''')
edit(bar+'controlcenter/ControlPrivacy.qml','Rectangle{Layout','Rectangle{visible:!!root.entry;Layout')
lock='ui/lockscreen/LockControlCenter.qml'
for name in ['bluetooth','moon','sun','volume','volume-low']:
    shutil.copyfile(assets/(name+'.png'),root/('assets/icons/lock-network/'+name+'.png'))
edit(lock,'import QtQuick\n','import QtQuick\nimport QtQuick.Effects\n')
edit(lock,'    component BoxButton:', '''    readonly property bool wired: NetworkManager.primaryLinkKind==="ethernet"
    component LockGlyph: Image {
        property int size:24
        property color ink:"white"
        width:size;height:size;mipmap:true;fillMode:Image.PreserveAspectFit
        layer.enabled:true
        layer.effect:MultiEffect{colorization:1;colorizationColor:parent.ink}
    }
    component BoxButton:''')
edit(lock,'component LockGlyph: Image {','component LockGlyph: Image {\n        id:glyph')
edit(lock,'colorizationColor:parent.ink','colorizationColor:glyph.ink')
edit(lock,'property bool enabled: false','property bool selected: false')
for key in ['btOn','focusOn']:
    edit(lock,'enabled: root.'+key,'selected: root.'+key)
path=root/lock
s=path.read_text().replace('boxbutton.enabled','boxbutton.selected').replace('CFVI {','LockGlyph {')
for old,new in [('wifi/nm-signal-100-symbolic','wifi'),('bluetooth/bluetooth','bluetooth'),('dnd','moon'),('sun-small','sun'),('sun-huge','sun'),('volume/audio-volume-1','volume-low'),('volume/audio-volume-3','volume')]:
    src='"'+new+'"'
    if new=='wifi':src='(root.wired ? "ethernet":"wifi")'
    s=s.replace('icon: "'+old+'.svg"', 'source:Quickshell.shellDir+"/assets/icons/lock-network/" + '+src+' + ".png"')
s=s.replace('color: root.wifiOn ? Theme.accent','ink: root.wired || root.wifiOn ? Theme.accent').replace('color: root.btOn ? Theme.accent','ink: root.btOn ? Theme.accent').replace('color: root.focusOn ?', 'ink: root.focusOn ?')
s=s.replace('color: root.wifiOn ?', 'color: root.wired || root.wifiOn ?').replace('text: I18n.tr("Wi-Fi")','text: root.wired ? I18n.tr("Ethernet") : I18n.tr("Wi-Fi")').replace('text: root.wifiOn &&','text: root.wired ? I18n.tr("Connected") : root.wifiOn &&').replace('onClicked: NetworkManager.enableWifi','enabled: !root.wired\n            onClicked: NetworkManager.enableWifi')
s=s.replace('radius: 25','radius: 21').replace('anchors.leftMargin: 40','anchors.topMargin: 17\n            anchors.leftMargin: 40').replace('glassBackdrop: root.glassBackdrop\n            focusPolicy','glassBackdrop: root.glassBackdrop\n            focusPolicy')
for label in ['Display']:
    s=s.replace('        CFSlider {',f'''        CFText {{x:14;y:8;font.pixelSize:12;font.bold:true;text:I18n.tr("{label}");color:"white"}}
        CFSlider {{''',1) if label=='Display' else s
i=s.rindex('        CFSlider {')
s=s[:i]+s[s.index('        CFText {x:14'):s.index('        CFSlider {')].replace('"Display"','"Sound"')+s[i:]
path.write_text(s)
