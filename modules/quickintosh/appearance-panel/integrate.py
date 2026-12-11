"""Two-choice appearance panel and coherent menu-bar appearance defaults."""
from pathlib import Path
import shutil, sys
root = Path(sys.argv[1]); here = Path(__file__).parent

def edit(name, old, new):
    p = root/name; s = p.read_text()
    assert s.count(old) == 1, (name, old[:100], s.count(old))
    p.write_text(s.replace(old, new, 1))

shutil.copyfile(here/'ThemeFan.qml', root/'ui/topbar/statusarea/controlcenter/panels/ThemeFan.qml')
(root/'assets/control-gallery').chmod((root/'assets/control-gallery').stat().st_mode | 0o200)
shutil.copyfile(here/'assets/back.png', root/'assets/control-gallery/back.png')
name = 'ui/topbar/statusarea/controlcenter/ControlCenter.qml'
edit(name, '    property bool themeOpened: false', '    property real themePanelHeight: 180\n    property bool themeOpened: false')
edit(name, 'Math.max((box*(_lastVisibleRow+1)) + (boxMargin*(_lastVisibleRow+1)) + boxMargin, (themeOpened || themeClosing) ? 640 : 0)',
     '(themeOpened || themeClosing) ? Math.ceil(root.themePanelHeight) : (box*(_lastVisibleRow+1)) + (boxMargin*(_lastVisibleRow+1)) + boxMargin')
edit(name, 'height: 640\n                        z: 120', 'height: implicitHeight\n                        z: 120')
edit(name, 'open: root.themeOpened\n                        glassBackdrop: ccBackdrop',
     'open: root.themeOpened\n                        Component.onCompleted: root.themePanelHeight = implicitHeight\n                        onImplicitHeightChanged: root.themePanelHeight = implicitHeight\n                        onBackRequested: root.themeOpened = false\n                        glassBackdrop: ccBackdrop')
edit(name, '''ThemeGlyph {
                                            anchors.centerIn: parent
                                            kind: Theme.isDark ? "dark" : (Theme.isLight ? "light" : "glass")
                                            size: 24
                                            col: "#fff"
                                        }''', '''GalleryPngIcon {
                                            anchors.centerIn: parent
                                            iconName: Theme.isLight ? 'sun' : 'moon'
                                            size: 24
                                            foreground: '#fff'
                                        }''')
edit(name, 'text: Theme.isDark ? I18n.tr("Sombre") : (Theme.isLight ? I18n.tr("Clair") : "Liquid Glass")',
     'text: Theme.isLight ? I18n.tr("Light") : I18n.tr("Dark")')
# Apply bar colors when deliberately changing appearance, while allowing later
# explicit bar customization to work. No per-frame writes or wallpaper polling.
edit('services/Theme.qml', '    function setMode(m) {\n        ShellConfig.options.appearance.mode = m\n    }', '''    function setMode(m, resetBar) {
        if ((m === 'light' || m === 'dark') && (root.rawMode !== m || resetBar === true)) {
            ShellConfig.options.topbar.backgroundEnabled = true
            ShellConfig.options.topbar.backgroundColor = m === 'light' ? '#ffffff' : '#000000'
            ShellConfig.options.topbar.backgroundOpacity = Math.max(.65, ShellConfig.options.topbar.backgroundOpacity)
            ShellConfig.options.topbar.foregroundMode = 'auto'
        }
        ShellConfig.options.appearance.mode = m
    }''')
# Existing installations with an explicit appearance and no custom bar fill get
# the correct default immediately; glass mode and custom fills remain intact.
edit('components/MenuBarBackground.qml', "readonly property color paint:cfg.backgroundEnabled ? cfg.backgroundColor:'#000000'",
     "readonly property color paint:cfg.backgroundEnabled ? cfg.backgroundColor:Theme.isLight ? '#ffffff':'#000000'")
edit('components/MenuBarBackground.qml', 'readonly property real paintOpacity:cfg.backgroundEnabled ? cfg.backgroundOpacity:0',
     "readonly property real paintOpacity:cfg.backgroundEnabled ? cfg.backgroundOpacity:Theme.mode==='glass' ? 0:.65")
edit('components/MenuBarBackground.qml', 'visible:(cfg.backgroundEnabled || cfg.blurEnabled) && root.y+root.height>0',
     "visible:(cfg.backgroundEnabled || cfg.blurEnabled || Theme.mode!=='glass') && root.y+root.height>0")
edit('services/TopBarStyle.qml', "        const name=screen ? screen.name", "        if(Theme.mode!=='glass')return Theme.isLight ? '#17171a':'#fafafa'\n        const name=screen ? screen.name")
