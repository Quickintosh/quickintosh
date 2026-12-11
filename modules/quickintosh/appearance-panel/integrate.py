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
# Appearance must not enable a colored menu-bar background. Keep the original
# Theme.setMode, MenuBarBackground and TopBarStyle behavior.
edit(name, 'anchors.topMargin: MediaCaptureState.controlCenterActive ? MenuBarMetrics.tooltipTop+26+MenuBarMetrics.panelGap:MenuBarMetrics.panelTop',
     'anchors.topMargin: controlPrivacyBadge.visible ? MenuBarMetrics.tooltipTop+26+MenuBarMetrics.panelGap:MenuBarMetrics.panelTop')
edit(name, '                    ControlPrivacy{', '                    ControlPrivacy{\n                        id:controlPrivacyBadge')
