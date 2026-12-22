from pathlib import Path
import sys
r=Path(sys.argv[1]);here=Path(__file__).parent

def write(name,s):
 p=r/name;p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():p.chmod(p.stat().st_mode|0o200)
 p.write_text(s.replace('};','}\n') if name.endswith('.qml') else s)
def edit(name,a,b):
 s=(r/name).read_text();assert a in s,(name,a[:70]);write(name,s.replace(a,b))
for a,b in [('MonitorState.qml','services/MonitorState.qml'),('DisplayLayout.js','services/DisplayLayout.js'),('MonitorsPage.qml','ui/settings/pages/MonitorsPage.qml'),('WallpaperSettings.qml','services/WallpaperSettings.qml'),('displays.py','tools/display-manager.py')]:write(b,(here/a).read_text().replace('@PYTHON@',sys.executable))
write('services/qmldir',(r/'services/qmldir').read_text()+'\nsingleton WallpaperSettings WallpaperSettings.qml\n')
edit('services/ShellConfig.qml','            property JsonObject wallpaper: JsonObject {','''            property JsonObject wallpaper: JsonObject {
                property var folders:[]
                property var favorites:[]
                property var perDisplay:({})
                property var perWorkspace:({})
                property string fit:'fill'
                property string backgroundColor:'#000000'
                property real dim:0
                property bool pauseFullscreen:true
                property bool pauseMaximized:false
                property bool videoEnabled:true
                property bool videoPauseBattery:false
                property bool shuffleEnabled:false
                property int shuffleSeconds:900
                property bool shuffleRandom:true
                property bool shuffleFavorites:false
                property bool showNames:false
                property int thumbnailSize:166
                property int transitionMs:350''')
# Scan multiple folders once; thumbnails remain lazy and bounded.
edit('services/WallpaperLibrary.qml',"send({action:'scan',group:'personal',directory:userDir})","send({action:'scan',group:'personal',directory:userDir,directories:ShellConfig.options.wallpaper.folders})")
edit('services/WallpaperLibrary.qml',' onUserDirChanged:if(loaded)refresh()'," onUserDirChanged:if(loaded)refresh()\n Connections{target:ShellConfig.options.wallpaper;function onFoldersChanged(){root.refresh()}}")
edit('tools/wallpaper-library.py',"entries = inventory(request['directory'])", "entries = list({i['path']:i for directory in [request['directory']]+request.get('directories',[]) for i in inventory(directory)}.values())")
# Real wallpapers use the same fit and per-screen choices as their glass fallback.
p='ui/topbar/statusarea/spotlight/SpotlightWindow.qml'
edit(p,'property string source: root.currentWallpaper',"property string source: GlassWallpaper.preview || WallpaperSettings.pathFor(screen.name) || root.currentWallpaper\n            readonly property string screenVideo:!WallpaperSettings.options.videoEnabled || GlassWallpaper.preview ? '' : WallpaperSettings.videoFor(screen.name) || (!WallpaperSettings.independent(screen.name) && GlassWallpaper.videoActive ? ShellConfig.options.wallpaper.videoPath:'')")
edit(p,'import QtQuick','import Quickshell.Services.UPower\nimport QtQuick')
edit(p,'color: "#000000"','color: ShellConfig.options.wallpaper.backgroundColor')
edit(p,'active: GlassWallpaper.videoActive','active: bgWin.screenVideo!==""')
edit(p,'item.source = Qt.binding(function() { return ShellConfig.options.wallpaper.videoPath })','item.source = Qt.binding(function() { return bgWin.screenVideo })')
edit(p,'item.paused = Qt.binding(function() { return GameMode.enabled })',"item.paused = Qt.binding(function() { return WallpaperVideo.pauseReason(bgWin.screen.name)!=='' })")
edit(p,'fillMode: Image.PreserveAspectCrop',"fillMode: ShellConfig.options.wallpaper.fit==='fit' ? Image.PreserveAspectFit:ShellConfig.options.wallpaper.fit==='stretch' ? Image.Stretch:ShellConfig.options.wallpaper.fit==='center' ? Image.Pad:Image.PreserveAspectCrop")
edit(p,'duration: 350','duration: ShellConfig.options.wallpaper.transitionMs')
edit(p,'interval: 360','interval: ShellConfig.options.wallpaper.transitionMs+10')
edit(p,'            Column {\n                anchors.centerIn: parent','            Rectangle{anchors.fill:parent;color:"black";opacity:ShellConfig.options.wallpaper.dim;z:2}\n            Column {\n                anchors.centerIn: parent')
edit('components/glass/LiquidGlassBackdrop.qml','path: root.wallpaperPath','path: WallpaperSettings.pathFor(root.monitorName) || root.wallpaperPath')
p='components/glass/WallpaperSlot.qml';s=(r/p).read_text().replace('import QtQuick','import QtQuick\nimport qs.services',1).replace('fillMode: Image.PreserveAspectCrop',"fillMode: ShellConfig.options.wallpaper.fit==='fit' ? Image.PreserveAspectFit:ShellConfig.options.wallpaper.fit==='stretch' ? Image.Stretch:ShellConfig.options.wallpaper.fit==='center' ? Image.Pad:Image.PreserveAspectCrop");write(p,s)
# Page enhancements retain the virtualized, demand-loaded gallery.
p='ui/settings/pages/WallpaperPage.qml';s=(r/p).read_text().replace("text:I18n.tr('Wallpaper')","text:'Wallpaper'")
s=s.replace('import QtQuick.Controls','import "../../../island-shelf"\nimport QtQuick.Dialogs\nimport qs.ui.settings.widgets\nimport QtQuick.Controls',1)
s=s.replace(" property string query:''", """ property string query:''
 property string display:''
 property bool advanced:false
 property string sorting:'name'
 readonly property var prefs:ShellConfig.options.wallpaper
 FileDialog{id:file;title:'Choose Wallpaper';nameFilters:['Images and Videos (*.jpg *.jpeg *.png *.webp *.gif *.avif *.mp4 *.webm *.mkv *.mov *.m4v)'];onAccepted:{const path=decodeURIComponent(selectedFile.toString().replace(/^file:\\/\\//,''));WallpaperSettings.apply(root.display,root.activeTarget,{path:path,video:/\\.(mp4|webm|mkv|mov|m4v)$/i.test(path)})}}
 FolderDialog{id:folder;title:'Add Wallpaper Folder';onAccepted:WallpaperSettings.addFolder(decodeURIComponent(selectedFolder.toString().replace(/^file:\\/\\//,'')))}""")
s=s.replace("if(group==='video')list=list.filter(item=>item.video)","if(group==='favorites')list=list.filter(item=>root.prefs.favorites.includes(item.path))\n  else if(group==='video')list=list.filter(item=>item.video)")
s=s.replace("const q=query.toLowerCase();return q ? list.filter(item=>item.name.toLowerCase().includes(q)):list","list=list.slice().sort((a,b)=>sorting==='recent' ? Number(b.version.split(':')[0])-Number(a.version.split(':')[0]):a.name.localeCompare(b.name));const q=query.toLowerCase();return q ? list.filter(item=>item.name.toLowerCase().includes(q)):list")
a=s.index(' function pathOf(');b=s.index(' ColumnLayout{',a)
s=s[:a]+''' function pathOf(target){return WallpaperSettings.previewPath(display,target)}
 readonly property string currentPath:root.pathOf(root.activeTarget)
 function apply(item){WallpaperSettings.apply(display,activeTarget,item)}
'''+s[b:]
s=s.replace("Text{text:'Wallpaper';font.family:'SF Pro Display';font.pixelSize:24;font.weight:Font.DemiBold;color:Theme.textPrimary;Layout.fillWidth:true}","TahoeCombo{Layout.fillWidth:true;contentItem:Text{text:parent.displayText;font.family:'SF Pro Text';font.pixelSize:13;color:Theme.textSecondary;verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight;objectName:'wallpaper-display-label'}model:['All Displays'].concat(Quickshell.screens.map(s=>s.name));onActivated:i=>root.display=i ? model[i]:''}\n   TahoeButton{text:'Add Background…';onClicked:file.open()}\n   TahoeButton{text:'Add Folder…';onClicked:folder.open()}")
# Selected-video cards use the existing bounded thumbnail worker, not the last
# static wallpaper and not an additional video decoder per preview.
s=s.replace("{key:'desktopLight',label:'Light'},{key:'desktopDark',label:'Dark'},",'',1)
s=s.replace('Layout.preferredHeight:Math.max(90,Math.min(130,width*.44))', 'Layout.preferredHeight:root.advanced && root.height<640 ? 90:Math.max(90,Math.min(130,width*.44))',1)
s=s.replace('Rectangle{\n      Layout.fillWidth:true;', 'CFClippingRect{\n      id:previewFrame\n      Layout.fillWidth:true;',1)
s=s.replace('Rectangle{\n     anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:5;height:99;', 'CFClippingRect{\n     anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:5;height:99;',1)
s=s.replace("anchors.fill:parent;radius:10;color:'transparent';border.width:root.activeTarget", "anchors.fill:parent;radius:12;color:'transparent';border.width:root.activeTarget",1)
s=s.replace("Image{anchors.fill:parent;source:root.pathOf(modelData.key) ? QuickLookState.urlFor(root.pathOf(modelData.key)):'';", "readonly property string selectedPath:root.pathOf(modelData.key)\n      readonly property bool selectedVideo:WallpaperSettings.isVideo(selectedPath)\n      onSelectedPathChanged:if(WallpaperSettings.isVideo(selectedPath))WallpaperLibrary.request(selectedPath)\n      Component.onCompleted:if(selectedVideo)WallpaperLibrary.request(selectedPath)\n      Image{anchors.fill:parent;source:parent.selectedVideo ? (WallpaperLibrary.thumbnails[parent.selectedPath] || ''):parent.selectedPath ? QuickLookState.urlFor(parent.selectedPath):'';")
s=s.replace("source:parent.selectedVideo ? (WallpaperLibrary.thumbnails[parent.selectedPath] || ''):parent.selectedPath ? QuickLookState.urlFor(parent.selectedPath):'';", "source:previewFrame.selectedVideo ? (WallpaperLibrary.thumbnails[previewFrame.selectedPath] || ''):previewFrame.selectedPath ? QuickLookState.urlFor(previewFrame.selectedPath):'';",1)
s=s.replace("{key:'video',label:'Videos'}","{key:'video',label:'Videos'},{key:'favorites',label:'Favorites'}")
s=s.replace("checked:root.group===modelData.key;onClicked:","checked:root.group===modelData.key;highlighted:checked;onClicked:",1)
s=s.replace("Math.floor(width/166)","Math.floor(width/root.prefs.thumbnailSize)")
s=s.replace('cellHeight:128','cellHeight:root.prefs.thumbnailSize*.65+(root.prefs.showNames ? 24:8)')
s=s.replace('height:99;radius:10','height:parent.height-(root.prefs.showNames ? 24:8);radius:10')
s=s.replace("onClicked:root.apply(modelData)","acceptedButtons:Qt.LeftButton|Qt.RightButton;onClicked:event=>{if(event.button===Qt.RightButton)WallpaperSettings.favorite(modelData.path);else root.apply(modelData)}")
s=s.replace("onClicked:event=>{if(event.button===Qt.RightButton)WallpaperSettings.favorite(modelData.path);else root.apply(modelData)}", "onClicked:event=>{if(event.button===Qt.RightButton)WallpaperSettings.favorite(modelData.path);else root.apply(modelData)}\n     Rectangle{anchors.right:parent.right;anchors.top:parent.top;anchors.margins:6;width:26;height:26;radius:13;visible:mouse.containsMouse || root.prefs.favorites.includes(modelData.path);color:'#90000000';Text{anchors.centerIn:parent;text:root.prefs.favorites.includes(modelData.path) ? '★':'☆';color:'white';font.pixelSize:18}MouseArea{anchors.fill:parent;onClicked:WallpaperSettings.favorite(modelData.path)}}")
s=s.replace("    Text{anchors.left:parent.left;anchors.right:parent.right;anchors.bottom:parent.bottom;", "    Text{visible:root.prefs.showNames;anchors.left:parent.left;anchors.right:parent.right;anchors.bottom:parent.bottom;")
a=s.index("  Text{Layout.fillWidth:true;text:root.shown.length+")
s=s[:a]+'''  RowLayout{Layout.fillWidth:true
   TahoeButton{text:'Options…';onClicked:root.advanced=!root.advanced}
   TahoeCombo{model:['Name','Newest'];onActivated:i=>root.sorting=i ? 'recent':'name'}
   Item{Layout.fillWidth:true}
   TahoeButton{visible:root.display!=='';text:'Use All Displays Settings';onClicked:WallpaperSettings.inherit(root.display)}
  }
  ScrollView{id:optionsScroll;visible:root.advanced;Layout.fillWidth:true;Layout.preferredHeight:Math.max(80,Math.min(240,root.height-560));clip:true
   padding:12
   background:Rectangle{radius:12;color:Theme.isLight ? '#f5f5f7':'#2B2B2D'}
   ColumnLayout{width:Math.max(0,optionsScroll.availableWidth-20);spacing:12
    RowLayout{Layout.fillWidth:true;Text{text:'Picture position';color:Theme.textPrimary;Layout.fillWidth:true}TahoeCombo{model:['Fill','Fit','Stretch','Center'];currentIndex:['fill','fit','stretch','center'].indexOf(root.prefs.fit);onActivated:i=>root.prefs.fit=['fill','fit','stretch','center'][i]}}
    RowLayout{Layout.fillWidth:true;Text{text:'Transition';color:Theme.textPrimary;Layout.fillWidth:true}TahoeCombo{model:['Instant','Fast','Smooth'];currentIndex:root.prefs.transitionMs===0 ? 0:root.prefs.transitionMs<400 ? 1:2;onActivated:i=>root.prefs.transitionMs=[0,350,700][i]}}
    ColorSetting{label:'Background Color';value:root.prefs.backgroundColor;onPicked:value=>root.prefs.backgroundColor=String(value)}
    RowLayout{Layout.fillWidth:true;Text{text:'Dim';color:Theme.textPrimary;Layout.fillWidth:true}TahoeSlider{Layout.preferredWidth:150;from:0;to:.8;value:root.prefs.dim;onMoved:root.prefs.dim=value}}
    RowLayout{Layout.fillWidth:true;Text{text:'Thumbnail size';color:Theme.textPrimary;Layout.fillWidth:true}TahoeSlider{Layout.preferredWidth:150;from:120;to:260;value:root.prefs.thumbnailSize;onMoved:root.prefs.thumbnailSize=Math.round(value)}}
    ConfigSwitch{text:'Show filenames';checked:root.prefs.showNames;onToggled:v=>root.prefs.showNames=v}
    Text{text:'Animated wallpaper performance';color:Theme.textPrimary;font.pixelSize:14;font.weight:Font.DemiBold}
    RowLayout{Layout.fillWidth:true;Text{text:'Video resolution';color:Theme.textPrimary;Layout.fillWidth:true}TahoeCombo{model:['Original','720p HD','1080p Full HD','1440p QHD','2160p 4K'];currentIndex:Math.max(0,[0,720,1080,1440,2160].indexOf(root.prefs.videoHeight));onActivated:i=>root.prefs.videoHeight=[0,720,1080,1440,2160][i]}}
    RowLayout{Layout.fillWidth:true;Text{text:'Video frame rate';color:Theme.textPrimary;Layout.fillWidth:true}TahoeCombo{model:['Original','15 FPS','24 FPS','30 FPS','60 FPS','120 FPS'];currentIndex:Math.max(0,[0,15,24,30,60,120].indexOf(root.prefs.videoFps));onActivated:i=>root.prefs.videoFps=[0,15,24,30,60,120][i]}}
    Text{visible:WallpaperVideo.busy || WallpaperVideo.error!=='';Layout.fillWidth:true;wrapMode:Text.WordWrap;text:WallpaperVideo.busy ? I18n.tr('Preparing optimized wallpaper…'):WallpaperVideo.error;color:Theme.textSecondary;font.pixelSize:12}
    WallpaperDiagnostics{}
    ConfigSwitch{text:'Play animated wallpapers';checked:root.prefs.videoEnabled;onToggled:v=>root.prefs.videoEnabled=v}
    ConfigSwitch{text:'Pause videos on battery';checked:root.prefs.videoPauseBattery;onToggled:v=>root.prefs.videoPauseBattery=v}
    ConfigSwitch{text:'Pause videos when maximized';checked:root.prefs.pauseMaximized;onToggled:v=>root.prefs.pauseMaximized=v}
    ConfigSwitch{text:'Pause videos in full screen';checked:root.prefs.pauseFullscreen;onToggled:v=>root.prefs.pauseFullscreen=v}
    RowLayout{Layout.fillWidth:true;ConfigSwitch{Layout.fillWidth:true;text:'Change wallpaper';checked:root.prefs.shuffleEnabled;onToggled:v=>root.prefs.shuffleEnabled=v}TahoeCombo{model:['15 seconds','1 minute','15 minutes','1 hour','1 day'];currentIndex:Math.max(0,[15,60,900,3600,86400].indexOf(root.prefs.shuffleSeconds));onActivated:i=>root.prefs.shuffleSeconds=[15,60,900,3600,86400][i]}}
    ConfigSwitch{Layout.fillWidth:true;text:'Random order';checked:root.prefs.shuffleRandom;onToggled:v=>root.prefs.shuffleRandom=v}
    ConfigSwitch{Layout.fillWidth:true;text:'Favorites only';checked:root.prefs.shuffleFavorites;onToggled:v=>root.prefs.shuffleFavorites=v}
    ShelfButton{Layout.alignment:Qt.AlignRight;text:'Restore playback defaults';onClicked:{root.prefs.videoHeight=0;root.prefs.videoFps=0;root.prefs.videoEnabled=true;root.prefs.videoPauseBattery=false;root.prefs.pauseFullscreen=true;root.prefs.pauseMaximized=false}}
    Repeater{model:root.prefs.folders;delegate:RowLayout{required property string modelData;Text{text:modelData;elide:Text.ElideMiddle;color:Theme.textSecondary;Layout.fillWidth:true}TahoeButton{text:'Remove';onClicked:WallpaperSettings.removeFolder(modelData)}}}
   }
  }
 }
}
'''
write(p,s)
# Instantiate the saved display profile on shell startup, not only on opening Settings.
edit('shell.qml','    id: appRoot','    id: appRoot\n    readonly property var displayManager:MonitorState')

# Match the wallpaper matte and dimming in the glass fallback as well.
p='components/glass/WallpaperSlot.qml';s=(r/p).read_text();s=s.replace('    property string path:',"    Rectangle{anchors.fill:parent;z:-1;visible:slot.path!==\"\" && slot.imageStatus===Image.Ready;color:ShellConfig.options.wallpaper.backgroundColor}\n    property string path:",1);write(p,s)
p='components/glass/LiquidGlassBackdrop.qml';s=(r/p).read_text();s=s.replace('        DesktopSnapshot {','        Rectangle{anchors.fill:parent;color:"black";opacity:ShellConfig.options.wallpaper.dim}\n        DesktopSnapshot {',1);write(p,s)

# Preserve the former inherited image once, before any desktop changes.
edit('services/ShellConfig.qml','property string lockscreenPath: ""',
     'property string lockscreenPath: ""\n                property bool independentLockBackground: false')
edit('services/ShellConfig.qml','        onLoaded: {\n            root.ready = true', '''        onLoaded: {
            const backgrounds = configAdapter.wallpaper
            if (!backgrounds.independentLockBackground) {
                if (!backgrounds.lockscreenPath) backgrounds.lockscreenPath = backgrounds.path
                backgrounds.independentLockBackground = true
                configurationSave.restart()
            }
            // Migrate once before publishing the first frame. Preserve output
            // overrides, playlists, favorites and the independent lock screen.
            const legacy = backgrounds.perWorkspace || {}
            if (Object.keys(legacy).length) {
                const first = legacy["1"] || {}
                const displays = Object.assign({}, backgrounds.perDisplay)
                for (const [output, choice] of Object.entries(first)) {
                    if (!choice || typeof choice !== "object") continue
                    const target = output ? Object.assign({}, displays[output]) : backgrounds
                    for (const field of ["path", "pathLight", "pathDark", "videoPath", "engine"]) {
                        if (choice[field] !== undefined) target[field] = choice[field]
                    }
                    if (output) displays[output] = target
                }
                backgrounds.perDisplay = displays
                backgrounds.perWorkspace = {}
                configurationSave.restart()
            }
            root.ready = true''')
edit('ui/lockscreen/LockContext.qml','''        const configured = ShellConfig.options.wallpaper.lockscreenPath
        if (configured.length > 0) return configured
        return ShellConfig.options.wallpaper.path''','''        return ShellConfig.options.wallpaper.lockscreenPath''')
edit('ui/settings/pages/LockScreenPage.qml','''        const p = ShellConfig.options.wallpaper.lockscreenPath
        return p.length > 0
            ? p
            : ShellConfig.options.wallpaper.path''','''        return ShellConfig.options.wallpaper.lockscreenPath''')
