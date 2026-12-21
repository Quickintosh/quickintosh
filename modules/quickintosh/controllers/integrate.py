from pathlib import Path
import sys
import json

root = Path(sys.argv[1])
here = Path(__file__).parent
services = root/'services'
(services/'Controllers.qml').write_text((here/'Controllers.qml').read_text().replace('@manager@', sys.argv[2]))
catalog = json.loads((here/'photos/catalog.json').read_text())
(services/'ControllerPhotos.qml').write_text((here/'ControllerPhotos.qml').read_text()
    .replace('@photos@',sys.argv[6] if len(sys.argv)>6 else 'quickintosh-controller-photos')
    .replace('@total@',str(len(catalog)+1))
    .replace('@titles@',json.dumps({k:v['title'] for k,v in catalog.items()})))
for source in ('BatterySources.js','ControllerPower.qml','ControllerTimer.qml'):
    (services/source).write_text((here/source).read_text())
with (services/'qmldir').open('a') as file:
    file.write('\nControllerTimer ControllerTimer.qml\nsingleton Controllers Controllers.qml\nsingleton ControllerPower ControllerPower.qml\nsingleton ControllerPhotos ControllerPhotos.qml\n')

path = root/'services/ControlCatalog.qml'
text = path.read_text()
line = next(line for line in text.splitlines() if 'id: "gameModeWidget"' in line)
path.write_text(text.replace(line, line+'\n'+line.replace('gameModeWidget','controllersWidget').replace('Game Mode','Game Controllers')))
folder = root/'ui/topbar/statusarea/controlcenter'
path = folder/'ControlPreview.qml'
path.write_text(path.read_text().replace("gameModeWidget:'game'", "controllersWidget:'game',gameModeWidget:'game'"))
path = folder/'ControlCenter.qml'
text = path.read_text()
start = text.rindex('Repeater {', 0, text.index('id: gameModeWidget'))
end = text.index('Repeater {', start+10)
block = text[start:end].replace('gameModeWidget','controllersWidget')
assert 'GameMode.toggle()' in block
block = block.replace('GameMode.toggle()', 'root.controllerExpanded=true').replace('GameMode.enabled','(Controllers.devices.length > 0)')
icon = block[block.index("GalleryPngIcon {"):block.index("MouseArea {")]
block = block.replace(icon,'''PadUI.AccessoryRing {
                                    anchors.centerIn:parent
                                    width:parent.width-19
                                    height:width
                                    accessory:Controllers.primary || ({gamepad:true,battery:-1})
                                    ink:Controllers.primary ? Theme.accent : "white"
                                    light:!!Controllers.primary
                                    track:Controllers.primary ? "#24000000" : "#30ffffff"
                                }
                                Rectangle {
                                    visible: !!Controllers.devices.length
                                    width:20;height:20;radius:10
                                    color:Theme.accent
                                    x:parent.width-width-3;y:3
                                    Text {anchors.centerIn:parent;text:Controllers.devices.length;font.pixelSize:12;font.weight:Font.DemiBold;color:"white"}
                                }
                                ''').replace("MouseArea {",'''MouseArea {
                                    objectName:"controller-tile"
                                    Accessible.role: Accessible.Button
                                    Accessible.name: Controllers.devices.length+" "+I18n.tr("Connected controllers")''')
text=text[:end]+block+text[end:]
text=text.replace("property bool opened: false",'''property bool opened: false
    property bool controllerExpanded: false''',1).replace("onOpenedChanged: {","onOpenedChanged: {\n        if (!opened) controllerExpanded=false",1)
text=text.replace("root.subOpened || root.playerExpanded) ? WlrKeyboardFocus","root.subOpened || root.playerExpanded || root.controllerExpanded) ? WlrKeyboardFocus")
text=text.replace("id: ccWindow",'''id: ccWindow
                Loader {
                    id: controllerLoader
                    active: root.controllerExpanded && root.opened
                    anchors.right:parent.right
                    anchors.top:parent.top
                    anchors.rightMargin:10
                    anchors.topMargin:ccContent.y
                    width:Math.min(344,parent.width-20)
                    height:Math.max(0,Math.min(item?.implicitHeight || 0,parent.height-y-14))
                    z:40
                    focus:active
                    sourceComponent: Component {
                        PadUI.ControllerQuickPanel {
                            id: quick
                            backdrop:ccBackdrop
                            onBack:root.controllerExpanded=false
                            onClosePanel:root.closing()
                            transformOrigin:Item.TopRight
                            Component.onCompleted:reveal.start()
                            ParallelAnimation {
                                id:reveal
                                NumberAnimation { target:quick; property:"opacity";from:0;to:1;duration:ShellMotion.fade() }
                                NumberAnimation { target:quick;property:"scale";from:.96;to:1;duration:ShellMotion.spatial();easing.type:Easing.OutCubic }
                            }
                        }
                    }
                }''',1)
text=text.replace("id: ccContent\n","id: ccContent\n                    visible: !root.controllerExpanded\n",1)
path.write_text(text)
path = services/'WidgetRegistry.qml'
text = path.read_text()
anchor = 'readonly property var types: ['
assert anchor in text
path.write_text(text.replace(anchor, anchor+"""
        {type:"gamepads",title:I18n.tr("Accessory Batteries"),file:"ControllerBatteries",sizes:["s","m","l"],icon:"notch/battery.svg",tint:"#30b158"},""",1))
(root/'ui/widgets/types/ControllerBatteries.qml').write_text((here/'ControllerBatteries.qml').read_text())

from island import install as install_island
install_island(root)

path = services/'SettingsPreferences.qml'
text = path.read_text()
anchor = 'property bool reduceMotion:false'
assert anchor in text
path.write_text(text.replace(anchor,anchor+'''
    property bool controllerNavigation:false
    property bool controllerCursor:false
    property bool controllerDelete:true
    property bool gamingAlerts:false
    property string gamingShortcuts:""
    property bool gamingBackdrop:true
    property string gamingHub:""
    property string gamingHubPhoto:""
    property bool gamingLogo:true
    property bool gamingOnline:false
    property bool gamingVideos:false
    property bool gamingOpening:true
    property bool gamingGuide:true
    property bool gamingLoop:false
    property int gamingPreviewDelay:1500
    property int gamingDensity:1
    property bool gamingPosters:true
    property bool gamingGallery:true
    property bool gameActivities:false
    property int gamingReplaySeconds:30
    property int gamingCaptureHeight:1080
    property int gamingCaptureFps:30
    property bool gamingCaptureAudio:false
    property string gamingPromptFamily:"auto"
    property string gamingKeyLang:"auto"
    property string gamingKeyLayout:"QWERTY"
    property bool gamingKeyLower:false
    property bool gamingAutoShift:false
    property bool gamingClock12:false
    property int gamingSafePercent:100
    property int gamingNoticeDuration:2800
    property int gamingNoticePosition:0
    property bool gamingNoticeDesktop:true
    property bool gamingNoticeContacts:true
    property bool gamingNoticeAwards:true
    property bool gamingNoticeTransfers:true
    property bool gamingCaptureTimer:false
    property bool gamingCaptureQuiet:true
    property string gamingCaptureDirectory:""
    property string gamingCaptureFolderId:""
    property string gamingMonitor:""''',1))

folder = root/'ui/topbar/statusarea/spotlight'
path = folder/'SpotlightWindow.qml'
text = path.read_text()
anchor = 'id: win\n'
assert text.count(anchor)==1
path.write_text(text.replace(anchor,anchor+'''
                PadUI.ControllerScope {
                    id:spotlightPad
                    area:"spotlight"
                    scope:win.contentItem
                    active:root.opened && !win.closing && win.visible
                    priority:65
                    autoSelect:false
                    onDismissed:win.closeGracefully()
                    handler: button=>{
                        if(button===3) {spotlightPad.edit(searchField);return true}
                        if(button===1) {win.closeGracefully();return true}
                        if(win.gridMode && !win.showingShellOutput) {grid.navigatePad(button);return true}
                        if(button===11 || button===12 || button===101 || button===102)
                            win.currentIdx=Math.max(0,Math.min(win.answers.length-1,win.currentIdx+(button===11?-1:button===12?1:button===101?-5:5)))
                        if(button===0 && win.answers[win.currentIdx]) {
                            const item=win.answers[win.currentIdx]
                            if(item.dummy && item.targetPrefix) searchField.applyPrefix(item.targetPrefix)
                            else results.activateIndex(win.currentIdx)
                        }
                        return true
                    }
                }
''',1))

path = folder/'SpotlightCategoryGrid.qml'
text = path.read_text()
anchor = 'property string activeCategory: ""'
assert anchor in text
text = text.replace(anchor,anchor+'''
    property int padIndex: -1
    onFilteredItemsChanged: padIndex=-1
    onVisibleChanged: padIndex=-1
    function navigatePad(button) {
        if (button===9 || button===10) {
            let categories=[""].concat(availableCategories)
            activeCategory=categories[(categories.indexOf(activeCategory)+categories.length+(button===9?-1:1))%categories.length]
            return
        }
        if (!filteredItems.length) return
        if (button===0 && padIndex>=0) { activate(filteredItems[padIndex]); return }
        const delta=button===11?-columns:button===12?columns:button===13?-1:button===14?1:0
        if (!delta && button!==0) return
        padIndex=padIndex<0 ? 0 : Math.max(0,Math.min(filteredItems.length-1,padIndex+delta))
        let row=rowModel.findIndex(r=>r.items.includes(filteredItems[padIndex]))
        if (row>=0) scrollArea.positionViewAtIndex(row,ListView.Contain)
    }
''',1)
anchor = 'id: tile\n'
assert anchor in text
path.write_text(text.replace(anchor,anchor+'''
                                    Rectangle {
                                        anchors.fill: parent
                                        radius: 14
                                        color: "transparent"
                                        border.color: Theme.accent
                                        border.width: 3
                                        visible: root.padIndex>=0 && root.filteredItems[root.padIndex]===tile.modelData
                                    }
''',1))
(root/'Calibration.qml').write_text((here/'Calibration.qml').read_text())
with (root/'qmldir').open('a') as file:
    file.write('\nCalibration Calibration.qml\n')

(root/'PadGeometry.js').write_text((here/'PadGeometry.js').read_text())
(root/'PadView.qml').write_text((here/'PadView.qml').read_text())
with (root/'qmldir').open('a') as file:
    file.write('PadView PadView.qml\n')

for component in ('ControllerTravel','RawCalibration','PadInputs','PadRegion','PadCallout','PadSidebar','AccessoryRing','ControllerEvents','ControllerActivity','ControllerBanner','ControllerQuickPanel','ControllerGlyph','ControllerPrompt','GameKeys','ControllerFilePicker','SpatialFocus','ControllerChoice','ControllerCursor','ControllerScope','ControllerMenu','ControllerDesktop'):
    (root/(component+'.qml')).write_text((here/(component+'.qml')).read_text())
    with (root/'qmldir').open('a') as file:
        file.write(f'{component} {component}.qml\n')

for component in ('ControllerCard','ControllerTabs','ControllerRouteProbe','ControllerDiagnostics','ControllerRow','ControllerPanel','ControllerButtons','ControllerWizard','ControllerOptions','ControllerProfiles'):
    (root/(component+'.qml')).write_text((here/(component+'.qml')).read_text().replace('@python@',sys.argv[3]))
    with (root/'qmldir').open('a') as file:
        file.write(f'{component} {component}.qml\n')
(root/'tahoedock/controller_files.py').write_text((here/'controller_files.py').read_text())
(root/'tahoedock/controller_report.py').write_text(Path(sys.argv[4]).read_text())
(root/'tahoedock/controller_profiles.py').write_text(Path(sys.argv[5]).read_text())

path=root/'settingsapp/catalog.json'
pages=json.loads(path.read_text())
pages.insert(next(i for i,p in enumerate(pages) if p["id"]=="mouse")+1, {
    "id":"controllers","title":"Game Controllers","group":6,"icon":"../settings-png/games.png",
    "keywords":"gamepad controller joystick xbox playstation nintendo steam sdl controle mando jogos juegos",
    "terms":["Set up controller","Sticks and triggers","Buttons","Test vibration","Profiles","QuickGaming","Diagnostics"]
})
path.write_text(json.dumps(pages,ensure_ascii=False,indent=1)+'\n')
path=services/'SettingsCatalog.qml'
text=path.read_text()
assert "'trackpad','mouse','printers'" in text
path.write_text(text.replace("'trackpad','mouse','printers'","'trackpad','mouse','controllers','printers'"))
path=root/'settings.qml'
text=path.read_text()
text=text.replace("SettingsCatalog.resolve(wanted)", "SettingsCatalog.resolve(resolveControllerRoute(wanted))")
text=text.replace("const next=SettingsCatalog.resolve(id)", "const next=SettingsCatalog.resolve(resolveControllerRoute(id))")
anchor="source:window.route==='accounts'"
assert anchor in text
text=text.replace(anchor,"source:window.route==='controllers' ? Quickshell.shellDir+'/ControllerSettings.qml':window.route==='accounts'")
text=text.replace("function back(){if(wallpaperPage", "function back(){if(route==='controllers' && loader.item?.canGoBack){loader.item.back();return}if(wallpaperPage")
text=text.replace("readonly property bool canBack:!!wallpaperPage", "readonly property bool canBack:route==='controllers' && !!loader.item?.canGoBack || !!wallpaperPage")
path.write_text(text)
(root/'ControllerSettings.qml').write_text((here/'ControllerSettings.qml').read_text())

(root/'tahoedock/plumber.py').write_text((here/'backends/plumber.py').read_text())

from setting_style import install as install_settings_style
install_settings_style(root)
from navigation import install
install(root)
