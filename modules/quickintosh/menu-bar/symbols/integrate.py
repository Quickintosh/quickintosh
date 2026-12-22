"""Supply missing action artwork without changing menu commands or translated labels."""
from pathlib import Path
import json
import shutil
import sys

here = Path(__file__).parent
root = Path(sys.argv[1])
menus = root / "ui/topbar/menubar"
icons = {}
for line in (here / "actions.txt").read_text().splitlines():
    path, labels = line.split(" ", 1)
    name = Path(path).name + ".png"
    assert (here / "png" / name).is_file(), name
    for label in labels.split("|"):
        icons[label] = name
dest = root / "assets/icons/menu-actions"
shutil.copytree(here / "png", dest)
for name in ("NOTICE", "LICENSE"):
    shutil.copyfile(here / name, root / ("menu-actions-" + name))


def edit(path, old, new):
    s = path.read_text()
    if s.count(old) != 1:
        raise ValueError(f"{path}: expected one {old}")
    path.write_text(s.replace(old, new))


metrics = root / "services/MenuBarMetrics.qml"
edit(metrics, "int controlPadding: 4", "int controlPadding: 8\n    readonly property int actionMenuWidth: 300")
edit(metrics, "int controlGap: 8", "int controlGap: 2")
status = root / "ui/topbar/statusarea/StatusArea.qml"
# Add breathing room only when the assistant directly precedes the clock.
edit(status, "id: _clockWrap", """id: _clockWrap
            Layout.leftMargin: aiBtn.visible && !ShellConfig.options.topbar.weatherVisible ? 4 : 0""")
for button in ("spotlightBtn", "aiBtn"):
    anchor = f"id: {button}\n            width:"
    edit(status, anchor + "24", anchor + "16 + 2 * MenuBarMetrics.controlPadding")
anchor = 'objectName:"menubar-target-ccOpened"\n            width:'
edit(status, anchor + "24", anchor + "16 + 2 * MenuBarMetrics.controlPadding")
# Keep the shared half-height radius. Give the Apple mark a wider capsule
# without changing the layout of custom text and image logos.
edit(menus / "MenuBar.qml", "Layout.preferredWidth:logo.implicitWidth+2*MenuBarMetrics.controlPadding",
     "Layout.preferredWidth:!logo.isText ? 48 : logo.implicitWidth+2*MenuBarMetrics.controlPadding")
edit(menus / "applemenu/AppleMenu.qml", "let width=260", "let width=MenuBarMetrics.actionMenuWidth")
popup = menus / "globalmenu/PopupMenu.qml"
edit(popup, "let width=300", "let width=MenuBarMetrics.actionMenuWidth")
edit(popup, "    id: root\n", """    id: root
    readonly property var actionImages: (""" + json.dumps(icons, ensure_ascii=False) + """)
    readonly property var localizedImages: {
        const table = {}
        for (const label in actionImages) {
            table[normalize(label)] = actionImages[label]
            for (const suffix of ["", "…", "..."])
                table[normalize(I18n.tr(label + suffix))] = actionImages[label]
        }
        return table
    }
    function normalize(label) {
        return String(label || "").replace(/(…|[.]{3})$/, "").trim().toLowerCase()
    }
""")
edit(popup, "                                    VectorImage {\n                                        visible: menuRow.modelData.nativeChecked !== true", """                                    Image {
                                        readonly property string actionImage: menuRow.modelData.icon ? "" :
                                            root.localizedImages[root.normalize(menuRow.modelData.label)] || ""
                                        visible: menuRow.modelData.nativeChecked !== true && !!actionImage
                                        Layout.preferredWidth: 14
                                        Layout.preferredHeight: 14
                                        source: actionImage ? Quickshell.shellDir + "/assets/icons/menu-actions/" + actionImage : ""
                                        smooth: true
                                        mipmap: true
                                        layer.enabled: true
                                        layer.smooth: true
                                        layer.mipmap: true
                                        layer.textureSize: Qt.size(96, 96)
                                        layer.effect: ShaderEffect {
                                            property var source
                                            property color tint: actionLabel.color
                                            fragmentShader: Quickshell.shellDir + "/components/bar-tint.frag.qsb"
                                        }
                                    }
                                    VectorImage {
                                        visible: menuRow.modelData.nativeChecked !== true && (!!menuRow.modelData.icon ||
                                            !root.localizedImages[root.normalize(menuRow.modelData.label)])""")
edit(popup, 'objectName:"menubar-action-label"', 'id: actionLabel\n                                        objectName:"menubar-action-label"')
edit(popup, 'colorizationColor: menuRow.isDisabled ? Qt.rgba(1, 1, 1, 0.35) : "#FFFFFF"', 'colorizationColor: actionLabel.color')
