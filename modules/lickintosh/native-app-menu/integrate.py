"""Install the native registrar bridge over the integrated Finder menu layer."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
source = Path(__file__).parent
(root / 'services/appmenu-broker.py').write_text((source / 'broker.py').read_text())
(root / 'services/NativeAppMenus.qml').write_text(
    (source / 'NativeAppMenus.qml').read_text().replace('@PYTHON@', sys.argv[2]))
p = root / 'services/qmldir'
p.write_text(p.read_text() + '\nsingleton NativeAppMenus NativeAppMenus.qml\n')
base = root / 'ui/topbar/menubar/globalmenu'


def edit(name, old, new):
    p = base / name
    text = p.read_text()
    if text.count(old) != 1:
        raise ValueError(f'Native app menu integration anchor: {name}: {old[:70]}')
    p.write_text(text.replace(old, new, 1))


edit('GlobalMenuService.qml',
     'readonly property list<var> menus: root.menusFor(root.category)',
     'readonly property list<var> menus: !root.desktopMode && NativeAppMenus.menus.length ? NativeAppMenus.menus : root.menusFor(root.category)')
edit('PopupMenu.qml', '    function trigger(modelData) {', '''    function trigger(modelData) {
        if (modelData.nativeAction !== undefined) {
            root.subIndex = -1
            root.closeRequested()
            NativeAppMenus.invoke(modelData.nativeOwner, modelData.nativeAction)
            return
        }''')
edit('GlobalMenuBar.qml', '        MenuCoordinator.claim(root)\n        popup.subIndex', '''        const menu = GlobalMenuService.menus[index]
        if (menu && menu.nativeAction !== undefined)
            NativeAppMenus.open(menu.nativeOwner, menu.nativeAction)
        MenuCoordinator.claim(root)
        popup.subIndex''')
edit('GlobalMenuBar.qml', '            root.openIndex = -1\n        }\n        function onAppIdChanged()', '''            if (root.openIndex >= 0 && NativeAppMenus.menus.length) {
                const menu = GlobalMenuService.menus[root.openIndex]
                if (menu) popup.items = menu.items
                else root.openIndex = -1
            } else root.openIndex = -1
        }
        function onAppIdChanged()''')
edit('GlobalMenuBar.qml', 'hidden.push({ label: GlobalMenuService.menus[i].label, submenu: GlobalMenuService.menus[i].items })',
     'hidden.push(Object.assign({}, GlobalMenuService.menus[i], { submenu: GlobalMenuService.menus[i].items }))')
edit('PopupMenu.qml', '    function openSub(index, x, y) {\n', '''    function openSub(index, x, y) {
        const item = root.items[index]
        if (item && item.nativeSubmenu) NativeAppMenus.open(item.nativeOwner, item.nativeAction)
''')
edit('PopupMenu.qml', '    onSubIndexChanged: {', '''    onItemsChanged: {
        if (root.subIndex >= 0 && root.items[root.subIndex])
            root.subItems = root.items[root.subIndex].submenu || []
    }
    onSubIndexChanged: {''')
edit('PopupMenu.qml', 'property bool hasSubmenu: !!(menuRow.modelData.submenu && menuRow.modelData.submenu.length > 0)',
     'property bool hasSubmenu: !!menuRow.modelData.nativeSubmenu || !!(menuRow.modelData.submenu && menuRow.modelData.submenu.length > 0)')
edit('PopupMenu.qml', 'visible: menuRow.hasSubmenu || menuRow.hasAction',
     'visible: menuRow.hasSubmenu || menuRow.hasAction || !!menuRow.modelData.nativeShortcut')
edit('PopupMenu.qml', ': (menuRow.modelData.chord ? ShortcutSymbols.formatChord(menuRow.modelData.chord) : ShortcutSymbols.format(menuRow.modelData.mods, menuRow.modelData.key))',
     ': (menuRow.modelData.nativeShortcut || (menuRow.modelData.chord ? ShortcutSymbols.formatChord(menuRow.modelData.chord) : ShortcutSymbols.format(menuRow.modelData.mods, menuRow.modelData.key)))')
edit('PopupMenu.qml', '                                    VectorImage {', '''                                    CFText {
                                        visible: menuRow.modelData.nativeChecked === true
                                        Layout.preferredWidth: 14
                                        horizontalAlignment: Text.AlignHCenter
                                        text: "✓"
                                        font.pixelSize: 13
                                    }
                                    VectorImage {
                                        visible: menuRow.modelData.nativeChecked !== true''')
