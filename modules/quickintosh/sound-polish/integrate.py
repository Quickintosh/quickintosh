"""Shared menubar speaker PNGs, direct Sound navigation and live volume labels."""
from pathlib import Path
import re, shutil, sys
root=Path(sys.argv[1]);here=Path(__file__).parent
p=root/'components/SoundLevelIcon.qml';s=p.read_text().replace('import QtQuick\n','import QtQuick\nimport QtQuick.Effects\n',1).replace(' property bool quiet:false',' property color tintColor:"white"\n property bool quiet:false',1)
s=s.replace(' property color tintColor:', ' property bool pixelAligned:false\n property color tintColor:',1)
s=s.replace('  anchors.centerIn:parent','  x:root.pixelAligned ? Math.round((parent.width-width)/2*Screen.devicePixelRatio)/Screen.devicePixelRatio:(parent.width-width)/2\n  y:root.pixelAligned ? Math.round((parent.height-height)/2*Screen.devicePixelRatio)/Screen.devicePixelRatio:(parent.height-height)/2',1)
s=s.replace('width:root.size*512/368;height:width','width:root.pixelAligned ? Math.round(root.size*512/368*Screen.devicePixelRatio/2)*2/Screen.devicePixelRatio:root.size*512/368;height:width',1)
s=s.replace('sourceSize:Qt.size(', 'sourceSize:root.pixelAligned ? Qt.size(Math.round(width*Screen.devicePixelRatio),Math.round(height*Screen.devicePixelRatio)):Qt.size(',1)
s=s.replace('  smooth:true;mipmap:true','  smooth:true;mipmap:!root.pixelAligned\n  layer.enabled:root.tintColor!==Qt.rgba(1,1,1,1)\n  layer.textureSize:root.pixelAligned ? Qt.size(Math.round(width*Screen.devicePixelRatio),Math.round(height*Screen.devicePixelRatio)):Qt.size(0,0)\n  layer.effect:MultiEffect{colorization:1;colorizationColor:root.tintColor}',1);p.write_text(s)
p=root/'ui/topbar/statusarea/volume/Volume.qml';s=p.read_text()
if 'import qs.components\n' not in s:s='import qs.components\n'+s
start=s.index('        VectorImage {');end=s.index('\n        MouseArea {',start)
s=s[:start]+'''        SoundLevelIcon {
            objectName:'menubar-sound-png'
            anchors.fill:parent;size:14
            pixelAligned:true
            muted:root.muted || root.volume===0
            level:root.volume<.33 ? 'low':root.volume<.66 ? 'medium':'high'
            tintColor:TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen:null,'right')
        }
'''+s[end:]
s=re.sub(r'    function volumeIconName\(\) \{.*?\n    \}\n','',s,flags=re.S);p.write_text(s)
p=root/'ui/topbar/statusarea/volume/VolumePanel.qml';s=p.read_text();old='SettingsLauncher.open("GeneralPage")';assert s.count(old)==1;s=s.replace(old,'SettingsLauncher.open("sound")');at=s.rfind('        MouseArea {',0,s.index('SettingsLauncher.open("sound")'));assert at>=0;s=s[:at]+s[at:].replace('        MouseArea {','        MouseArea {\n            objectName:"sound-settings-shortcut"',1);p.write_text(s)
p=root/'services/ShellConfig.qml';s=p.read_text();anchor='property bool batteryVisible:';assert s.count(anchor)==1;s=s.replace(anchor,'property bool volumeVisible:true\n                '+anchor,1);p.write_text(s)
p=root/'ui/topbar/statusarea/StatusArea.qml';s=p.read_text();start=s.index('objectName:"menubar-target-volumeOpened"');end=s.index('        Volume {',start);block=s[start:end];assert block.count('visible:true')==1;s=s[:start]+block.replace('visible:true','visible:ShellConfig.options.topbar.volumeVisible',1)+s[end:];p.write_text(s)
shutil.copyfile(here/'LiveSettingsAudio.qml',root/'settingsapp/LiveSettingsAudio.qml')
p=root/'settingsapp/qmldir';p.write_text(p.read_text()+'\nLiveSettingsAudio LiveSettingsAudio.qml\n')
p=root/'settingsapp/SettingsRow.qml';s=p.read_text().replace(" property string value:''"," property string value:''\n property bool liveVolume:false\n property bool livePercentage:false\n property string valueIdentity:''",1)
a=s.index(' Component{id:slider;Item{');s=s[:a]+(here/'PercentageSlider.inc').read_text()+'}\n';p.write_text(s)
p=root/'settingsapp/SettingsContent.qml';s=p.read_text()
s=s.replace(" property string pageId:'general'"," property string pageId:'general'\n LiveSettingsAudio{id:liveAudio;active:root.pageId==='sound' && root.visible && !!QsWindow.window?.visible}",1)
s,n=re.subn(r" Timer\{interval:2000;repeat:true;running:root.pageId==='sound'.*?\n",'',s);assert n==1,n
s=s.replace('const audio=stateData.audio || {}','const audio=liveAudio.snapshot',1)
s=s.replace("const list=name==='audio-output' ? stateData.audio.outputs:stateData.audio.inputs", "const list=name==='audio-output' ? liveAudio.snapshot.outputs:liveAudio.snapshot.inputs")
anchor='      label:modelData.label;';assert s.count(anchor)==1
s=s.replace(anchor,"      objectName:'settings-row-'+modelData.id\n      liveVolume:modelData.action==='audio-volume'\n      livePercentage:liveVolume || (modelData.action==='pref' && modelData.group==='notifications' && modelData.key==='soundVolume')\n      valueIdentity:modelData.action==='audio-volume' ? String(modelData.target==='output' ? liveAudio.snapshot.output.id:liveAudio.snapshot.input.id):modelData.id\n"+anchor,1)
p.write_text(s)

# Visibility belongs beside the other Menu Bar items, not in Sound/Appearance.
p=root/'ui/settings/pages/TopBarPage.qml';s=p.read_text()
anchor='            checked: ShellConfig.options.topbar.showSystemTray';assert s.count(anchor)==1
start=s.rfind('        ConfigSwitch {',0,s.index(anchor));assert start>=0
end=s.index('\n        }',s.index(anchor))+len('\n        }')
s=s[:end]+'''

        ConfigSwitch {
            objectName: "menubar-tray-reveal"
            text: I18n.tr("Show system tray icons only on arrow click")
            description: I18n.tr("Keep the arrow visible even with few icons.")
            enabled: ShellConfig.options.topbar.showSystemTray
            checked: ShellConfig.options.topbar.trayOnArrowOnly
            onToggled: value => ShellConfig.options.topbar.trayOnArrowOnly = value
        }'''+s[end:]
s=s[:start]+'''        ConfigSwitch {
            objectName: "menubar-volume-visibility"
            text: I18n.tr("Show Sound in Menu Bar")
            checked: ShellConfig.options.topbar.volumeVisible
            onToggled: value => ShellConfig.options.topbar.volumeVisible = value
        }

'''+s[start:]
p.write_text(s)

shutil.copyfile(here/'wave.png',root/'settingsapp/wave.png')
for asset in ('checkbox-checked.png', 'checkbox-unchecked.png','checkbox-LICENSE'):
    shutil.copyfile(here/asset,root/'settingsapp'/asset)
shutil.copyfile(here/'AudioAppIcon.qml',root/'settingsapp/AudioAppIcon.qml')
shutil.copyfile(here/'AudioShare.qml',root/'settingsapp/AudioShare.qml')
shutil.copyfile(here/'AudioShareDestination.qml',root/'settingsapp/AudioShareDestination.qml')
for name in ('AudioApps', 'AudioShareSession'):
    shutil.copyfile(here/f'{name}.qml',root/f'services/{name}.qml')
    p=root/'services/qmldir'
    p.write_text(p.read_text()+f'\nsingleton {name} {name}.qml\n')
shutil.copyfile(here/'SoundAction.qml',root/'settingsapp/SoundAction.qml')
shutil.copytree(here/'windows',root/'settingsapp/windows',dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('*.h','*.c','__pycache__'))
for name in ('monitor_audio.py','InputMonitor.qml'):
    shutil.copyfile(here/name,root/'settingsapp'/name)
shutil.copyfile(here/'soundfx.py',root/'settingsapp/soundfx.py')
shutil.copyfile(here/'DeviceEffects.qml',root/'settingsapp/DeviceEffects.qml')
shutil.copyfile(here/'ApplicationMixer.qml',root/'settingsapp/ApplicationMixer.qml')
p=root/'settingsapp/qmldir';p.write_text(p.read_text()+'\nAudioAppIcon AudioAppIcon.qml\nAudioShare AudioShare.qml\nAudioShareDestination AudioShareDestination.qml\nSoundAction SoundAction.qml\nApplicationMixer ApplicationMixer.qml\nDeviceEffects DeviceEffects.qml\nInputMonitor InputMonitor.qml\n')
p=root/'settingsapp/SettingsContent.qml';s=p.read_text();anchor='  Repeater{\n   model:ScriptModel{values:root.sections;objectProp: id}'
# Append the mixer after the existing settings cards, inside the main column.
pos=s.rfind('  Repeater{',0,s.index('values:root.sections'))
assert pos>=0
s=s[:pos]+"\n  AudioShare{visible:root.pageId==='audio-share';active:visible && !!QsWindow.window?.visible}\n  Loader{Layout.fillWidth:true;active:root.pageId==='sound-advanced';visible:active;sourceComponent:ApplicationMixer{active:visible && !!QsWindow.window?.visible}}\n"+s[pos:]
p.write_text(s)

# Cover the speaker and its percentage without taking over either click.
volume_dir = root/'ui/topbar/statusarea/volume'
shutil.copyfile(here/'VolumeWheel.qml', volume_dir/'VolumeWheel.qml')
p = volume_dir/'Volume.qml'
s = p.read_text()
anchor = '    signal toggleVolume(int xPos)'
assert s.count(anchor) == 1
p.write_text(s.replace(anchor, anchor+'\n    VolumeWheel { sink: root.sink; margin: 4 }'))
directory = volume_dir/'qmldir'
directory.chmod(directory.stat().st_mode | 0o200)
directory.write_text(directory.read_text().rstrip()+'\nVolumeWheel VolumeWheel.qml\n')

# The shell owns the router lifetime. No login authorization is persisted.
p = root/'shell.qml'
s = p.read_text()
anchor = 'id: appRoot'
assert s.count(anchor) == 1
p.write_text('import Quickshell.Services.Pipewire as AudioGraph\n'+s.replace(anchor, anchor+'''
    Connections {
        target: AudioGraph.Pipewire.nodes
        function onValuesChanged() { restoreEffects.restart() }
    }
    Timer {
        id:restoreEffects
        running:true
        interval:1100
        property var endpoints:null
        onTriggered:{
            const nodes=AudioGraph.Pipewire.nodes.values.filter(n=>n.audio && !n.isStream)
            if(endpoints && nodes.length===endpoints.length && nodes.every(n=>endpoints.includes(n)))return
            if(effectRestore.running){restart();return}
            endpoints=nodes
            monitorRetry.stop()
            effectRestore.running=true
        }
    }
    Timer {
        id:monitorRetry
        property int attempt:0
        interval:attempt?1200:50
        onTriggered:if(monitorRestore.running)restart();else monitorRestore.running=true
    }
    Process {
        id:monitorRestore
        command:["python3",Quickshell.shellPath("settingsapp/monitor_audio.py")]
        stdinEnabled:true
        onStarted:{write(JSON.stringify({op:"restore"}));stdinEnabled=false}
        onExited:code=>{
            stdinEnabled=true
            if(code && monitorRetry.attempt++<4)monitorRetry.restart()
        }
    }
    Process {
        id:effectRestore
        command:["python3",Quickshell.shellPath("settingsapp/soundfx.py")]
        stdinEnabled:true
        onStarted:{write(JSON.stringify({op:"restore"}));stdinEnabled=false}
        onExited:{
            stdinEnabled=true
            monitorRetry.attempt=0
            monitorRetry.restart()
        }
    }
    Timer { id: retryAudio; interval: 5000; onTriggered: shareRouter.running = true }
    Process {
        id: shareRouter
        command: ["python3", Quickshell.shellPath("intelligence/share_audio.py"), "--service"]
        running: true
        stdinEnabled: true
        onExited: code => { if (code !== 0) retryAudio.restart() }
    }
'''))
