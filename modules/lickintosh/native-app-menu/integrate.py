from pathlib import Path
import sys
root=Path(sys.argv[1]);source=Path(__file__).parent
(root/'services/appmenu-broker.py').write_text((source/'broker.py').read_text())
(root/'services/NativeAppMenus.qml').write_text((source/'NativeAppMenus.qml').read_text().replace('@PYTHON@',sys.argv[2]))
p=root/'services/qmldir';p.write_text(p.read_text()+'\nsingleton NativeAppMenus NativeAppMenus.qml\n')
p=root/'ui/topbar/menubar/globalmenu/GlobalMenuService.qml';s=p.read_text();old='readonly property list<var> menus: root.menusFor(root.category)';assert old in s;s=s.replace(old,'readonly property list<var> menus: !root.desktopMode && NativeAppMenus.menus.length ? NativeAppMenus.menus:root.menusFor(root.category)',1);p.write_text(s)
p=root/'ui/topbar/menubar/globalmenu/PopupMenu.qml';s=p.read_text().replace('    function trigger(modelData) {','    function trigger(modelData) {\n        if(modelData.nativeAction!==undefined){root.subIndex=-1;root.closeRequested();NativeAppMenus.invoke(modelData.nativeOwner,modelData.nativeAction);return}',1);p.write_text(s)
p=root/'ui/topbar/menubar/globalmenu/GlobalMenuBar.qml';s=p.read_text().replace('        MenuCoordinator.claim(root)\n        popup.subIndex', '        const menu=GlobalMenuService.menus[index];if(menu && menu.nativeAction!==undefined)NativeAppMenus.open(menu.nativeOwner,menu.nativeAction)\n        MenuCoordinator.claim(root)\n        popup.subIndex',1);s=s.replace('            root.openIndex = -1\n        }\n        function onAppIdChanged()', '            if(root.openIndex>=0 && NativeAppMenus.menus.length){const menu=GlobalMenuService.menus[root.openIndex];if(menu)popup.items=menu.items;else root.openIndex=-1}else root.openIndex=-1\n        }\n        function onAppIdChanged()',1);p.write_text(s)
