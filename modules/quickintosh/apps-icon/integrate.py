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
edit('services/ShellConfig.qml', anchor, anchor + '\n                property bool classicAppsIcon: false')
menu = 'ui/topbar/menubar/applemenu/AppleMenu.qml'
edit(menu, 'icon: "dropdown/store.svg"',
     'icon: ShellConfig.options.appearance.classicAppsIcon ? "dropdown/store.svg" : "apps.png"')
edit(menu, 'sourceSize:Qt.size(32,32)\n            layer.enabled: true',
     '''sourceSize: _mr.icon === "apps.png" ? Qt.size(128,128) : Qt.size(32,32)
            smooth: true
            mipmap: _mr.icon === "apps.png"
            layer.smooth: true
            layer.mipmap: _mr.icon === "apps.png"
            layer.textureSize: _mr.icon === "apps.png" ? Qt.size(96,96) : Qt.size(0,0)
            layer.enabled: true''')
spot = 'ui/topbar/statusarea/spotlight/SpotlightWindow.qml'
# Leave the existing vector controls and their animations intact for all other actions.
edit(spot, 'VectorImage { anchors.centerIn:parent;width:btn.iconSize;',
     '''Image {
            visible: btn.action === "applications" && !ShellConfig.options.appearance.classicAppsIcon
            anchors.centerIn: parent
            width: Math.round(btn.iconSize * 0.72)
            height: width
            source: Quickshell.shellDir + "/assets/icons/apps.png"
            smooth: true
            mipmap: true
            sourceSize: Qt.size(192,192)
            layer.smooth: true
            layer.mipmap: true
            layer.textureSize: Qt.size(96,96)
            opacity: actionVector.opacity
            layer.enabled: true
            layer.effect: MultiEffect { colorization: 1; colorizationColor: btn.textColor }
            id: appsSymbol
        }
        VectorImage { id: actionVector; visible: !appsSymbol.visible; anchors.centerIn:parent;width:btn.iconSize;''')
anchor = 'var b = Qt.resolvedUrl(Quickshell.shellDir + "/assets/icons/")\n                                        var t = searchField.text'
edit(spot, anchor, 'if (appsFilter.visible) return ""\n                                        ' + anchor)
anchor = 'VectorImage {\n                                    anchors.verticalCenter: parent.verticalCenter\n                                    anchors.left:           parent.left\n                                    anchors.leftMargin:     14\n                                    width: 24; height: 24'
edit(spot, anchor, '''Image {
                                    id: appsFilter
                                    visible: win.selectedAction === "applications" && !searchField.text.startsWith(">")
                                             && !ShellConfig.options.appearance.classicAppsIcon
                                    anchors.centerIn: filterVector
                                    width: 18; height: 18
                                    source: Quickshell.shellDir + "/assets/icons/apps.png"
                                    smooth: true
                                    mipmap: true
                                    sourceSize: Qt.size(192,192)
                                    layer.smooth: true
                                    layer.mipmap: true
                                    layer.textureSize: Qt.size(96,96)
                                    layer.enabled: true
                                    layer.effect: MultiEffect { colorization: 1; colorizationColor: Qt.rgba(root.textColor.r, root.textColor.g, root.textColor.b, 0.5) }
                                }

                                ''' + anchor + '\n                                    id: filterVector')
