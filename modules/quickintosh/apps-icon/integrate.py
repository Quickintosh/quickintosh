"""Use the selected Apps mark in the menu and both Spotlight controls."""
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent
for name in ('apps.png', 'app-store.png', 'app-store-dark.png', 'app-store-clear.png', 'app-store-tinted.png',
             'finder.png', 'finder-dark.png', 'finder-material.png', 'finder-tinted.png'):
    shutil.copyfile(here / name, root / 'assets/icons' / name)


def edit(relative, old, new):
    path = root / relative
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError(f'{path}: expected one {old!r}')
    path.write_text(text.replace(old, new))


anchor = 'property JsonObject appearance: JsonObject {'
edit('services/ShellConfig.qml', anchor, anchor + '\n                property var applicationIcons: ({})\n                property string appsIconSource: ""\n                property string appStoreIconSource: ""')
menu = 'ui/topbar/menubar/applemenu/AppleMenu.qml'
edit(menu, 'icon: "dropdown/store.svg"',
     'icon: "apps.png"')
edit(menu, 'source: _mr.icon !== "" ?', 'source: _mr.icon === "apps.png" ? LayeredIcons.appsSymbol : _mr.icon !== "" ?')
edit(menu, 'sourceSize:Qt.size(32,32)\n            layer.enabled: true',
     '''sourceSize: _mr.icon === "apps.png" ? Qt.size(128,128) : Qt.size(32,32)
            smooth: true
            mipmap: _mr.icon === "apps.png"
            layer.smooth: true
            layer.mipmap: _mr.icon === "apps.png"
            layer.textureSize: _mr.icon === "apps.png" ? Qt.size(96,96) : Qt.size(0,0)
            layer.enabled: _mr.icon !== "apps.png" || !LayeredIcons.customApps''')
spot = 'ui/topbar/statusarea/spotlight/SpotlightWindow.qml'
# Leave the existing vector controls and their animations intact for all other actions.
edit(spot, 'VectorImage { anchors.centerIn:parent;width:btn.iconSize;',
     '''Image {
            visible: btn.action === "applications"
            anchors.centerIn: parent
            width: Math.round(btn.iconSize * 0.72)
            height: width
            source: LayeredIcons.appsSymbol
            smooth: true
            mipmap: true
            sourceSize: Qt.size(192,192)
            layer.smooth: true
            layer.mipmap: true
            layer.textureSize: Qt.size(96,96)
            opacity: actionVector.opacity
            layer.enabled: !LayeredIcons.customApps
            layer.effect: MultiEffect { colorization: 1; colorizationColor: btn.textColor }
            id: appsSymbol
        }
        VectorImage { id: actionVector; visible: !appsSymbol.visible; anchors.centerIn:parent;width:btn.iconSize;''')
edit(spot, 'iconSrc:Qt.resolvedUrl(Quickshell.shellDir+"/assets/icons/spotlight/applications.svg")', 'iconSrc:""')
for retired in ('dropdown/store.svg', 'spotlight/applications.svg'):
    (root / 'assets/icons' / retired).unlink(missing_ok=True)
