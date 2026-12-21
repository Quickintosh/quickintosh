"""Bind semantic controller actions to the assembled shell's existing UI.

Edits operate on the generated tree. Keep explicit anchors for each view, so
upstream layout changes fail the build instead of leaving a silent dead end.
"""
import re


def edit(path, replacements=(), *, actions=False):
    original = text = path.read_text()
    for needle, replacement in replacements:
        if text.count(needle) != 1:
            raise ValueError(f"{path.name}: expected one {needle!r}, got {text.count(needle)}")
        text = text.replace(needle, replacement)
    if actions:
        text = share_actions(text)
    if "PadUI." in text:
        text = text.replace("import ", "import qs as PadUI\nimport qs.services as PadServices\nimport ", 1)
    if text != original:
        # A local staging tree may use symlinks to immutable files in the Nix store.
        if path.is_symlink():
            path.unlink()
        path.write_text(text)


def share_actions(text):
    """Factor parameterless handlers out of MouseAreas on selected surfaces.

    A press and a controller action call the same local function. Pointer
    coordinates, drag handlers, preview events and window dismiss catchers
    aren't safe or meaningful on a controller and get explicit adapters.
    """
    tokens = re.compile(r"""//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|"""
                        r"""\b(MouseArea)\s*\{|([{}])|\b(onClicked|onPressAndHold)\s*:\s*""", re.S)
    stack, changes = [], []
    for token in tokens.finditer(text):
        area, brace, signal = token.groups()
        if area or brace == "{":
            stack.append(area)
        elif brace == "}" and stack:
            stack.pop()
        elif signal and stack and stack[-1]:
            start = token.end()
            name = "padActivate" if signal == "onClicked" else "padContext"
            if text[start:start+1] == "{":
                changes.append((token.start(), start, f"{signal}: {name}()\nfunction {name}() "))
            else:
                line = re.match(r"[^;{}\n]+",text[start:])
                if not line:
                    continue
                value = line[0].strip()
                if (not value or "=>" in value or "function" in value or value.endswith(")")
                        and value.startswith("if") and "(" not in value[value.index(")")+1:] or
                        re.search(r"\b(mouse|event|dragged|moved)\b", value)):
                    continue
                end = line.end()+start
                if text[end:end+1] == ";":
                    end += 1
                changes.append((token.start(),end,
                                f"{signal}: {name}()\nfunction {name}() {{ {value} }}\n"))
    for start, end, body in reversed(changes):
        text = text[:start]+body+text[end:]
    return text


def after(anchor, content):
    return anchor, anchor+"\n"+content+"\n"


def scope(anchor, area, item, active, dismiss, priority=40, extra=""):
    return after(anchor, f'''PadUI.ControllerScope {{
        area: "{area}"
        scope: {item}
        priority: {priority}
        active: {active}
        onDismissed: {{ {dismiss} }}
        {extra}
    }}''')


def install(root):
    status = root/"ui/topbar/statusarea"
    menus = root/"ui/topbar/menubar"
    widgets = root/"ui/widgets"
    dock = root/"tahoedock"
    edit(root/"shell.qml", [
        after("id: appRoot", """ControllerDesktop { shell:appRoot }"""),
        ("function gameMode(): void", """function padMenu(): void { if(Controllers.desktop && !Controllers.locked) Controllers.systemAction(109) }
        function gameMode(): void"""),
    ])
    edit(root/"settings.qml", [
        ("window.wallpaperPage?.sectionTitle || window.page?.title", "window.wallpaperPage?.sectionTitle || (window.route==='controllers' ? loader.item?.heading : '') || window.page?.title"),
        ("import QtQuick.Controls.Basic","import QtQuick.Controls.Basic\nimport QtQuick.Window"),
        after("id:window\n", '''property bool padSidebar:true
    Binding {target:Controllers;property:"settingsFocused";value:window.visible && !!window.contentItem.Window.window?.active}
    Connections {
        target:Controllers
        function onSystemAction(code) {
            if(!Controllers.settingsFocused || Controllers.locked)return
            if(code===112){window.navigate("controllers");return}
            const command=({5:"gamingOverlay",104:"gaming",105:"controlCenter",106:"spotlight",107:"notifications",109:"padMenu",111:"padMenu"})[code]
            if(command) SettingsState.open(["quickintosh","ipc","call","rice",command])
            else if(code===113) window.visible=false
        }
    }
    PadUI.ControllerScope {
        id:settingsPad
        area:"settings"
        active:Controllers.settingsFocused && (window.route!=="controllers" || window.padSidebar || !Controllers.pad)
        scope:loader
        autoSelect:!window.padSidebar
        onDismissed:window.enterSidebar()
        onTypingFinished: if(window.padSidebar) sidebar.forceActiveFocus()
        handler: code=>{
            if(code===3) {window.enterSidebar();settingsPad.edit(search);return true}
            if(code===9) {window.enterSidebar();return true}
            if(!window.padSidebar) return false
            sidebar.forceActiveFocus()
            if(code===11)sidebar.decrementCurrentIndex()
            else if(code===12)sidebar.incrementCurrentIndex()
            else if(code===101 || code===102)sidebar.currentIndex=Math.max(0,Math.min(sidebar.count-1,sidebar.currentIndex+(code===101?-6:6)))
            else if(code===0 || code===14 || code===10) {
                if(!sidebar.currentItem) return true
                sidebar.activateCurrent()
                window.padSidebar=false
                Qt.callLater(settingsPad.restore)
            } else if(code===1) {
                if(window.query) { search.clear();window.query="";window.revealCurrentPage() }
                else if(window.canBack) window.back()
                else window.visible=false
            }
            return true
        }
    }
    property string pendingController:""
    function resolveControllerRoute(id) {
        const route=String(id || "")
        pendingController=/^controllers:[0-9]+:[a-z]+$/.test(route) ? route : ""
        if(pendingController && window.route==="controllers") Qt.callLater(openControllerTarget)
        return pendingController ? "controllers" : id
    }
    function openControllerTarget() {
        if(!pendingController || window.route!=="controllers" || !loader.item?.select)return
        const parts=pendingController.split(":")
        const device=Controllers.devices.find(p=>p.id===Number(parts[1]))
        if(!device)return
        pendingController=""
        window.padSidebar=false
        const item=loader.item
        item.trail=[]
        item.section="overview"
        item.select(device.id)
        if(parts[2]==="setup" || item.capabilities.some(row=>row.key===parts[2]))item.open(parts[2])
    }
    Connections {
        target:Controllers
        function onDevicesChanged(){if(window.pendingController)Qt.callLater(window.openControllerTarget)}
    }
    function enterSidebar() {
        padSidebar=true
        settingsPad.navigator.engaged=false
        sidebar.forceActiveFocus()
    }
    Connections {
        target:loader
        function onLoaded() {
            if(window.route==="controllers") {window.padSidebar=false;Qt.callLater(window.openControllerTarget)}
            else if(settingsPad.owner) Qt.callLater(settingsPad.restore)
        }
    }
    Binding {
        target:Controllers; property:"inspecting"
        value:window.route==="controllers" && !window.padSidebar && (Controllers.devices.length>0 || loader.item?.section==="advanced")
    }
    Binding {target:Controllers;property:"typing";value:window.route==="controllers" && !!loader.item?.typing}
    Connections {
        target:window.route==="controllers" ? loader.item:null
        ignoreUnknownSignals:true
        function onSidebarRequested() {window.enterSidebar()}
    }'''),
        ("Component.onCompleted:{Quickshell.watchFiles=false;", """Component.onCompleted:{Controllers.settingsClient=true;Controllers.locked=false;Controllers.enabled=true;Quickshell.watchFiles=false;"""),
    ])
    edit(root/"ui/switcher/WindowSwitcher.qml", [
        after("id: root\n", '''property bool individual:false
    property bool fromController:false
    Connections {
        target: PadServices.Controllers
        function onShowSwitcher(individual) {
            if(root.opened)root.cancel()
            root.individual=individual
            root.fromController=true
            root.step(1)
            if(!root.opened) {root.fromController=false;root.individual=false}
        }
        function onLockedChanged() {if(PadServices.Controllers.locked) root.cancel()}
    }
    onOpenedChanged:if(!opened){fromController=false;individual=false}'''),
        ("        return list\n    }\n\n    function step(direction)", """        if (root.fromController && !root.individual) {
            const seen = new Set()
            return list.filter(window => {
                if (seen.has(window.cls)) return false
                seen.add(window.cls)
                window.caption = window.name
                return true
            })
        }
        return list
    }

    function step(direction)"""),
        ("revealTimer.restart()", "if(root.fromController) root.shown=true; else revealTimer.restart()"),
        ("idleTimer.restart()", "if(!root.fromController) idleTimer.restart()"),
        scope("id: panel\n", "switcher", "panel","root.opened","root.cancel()",90,'''autoSelect:false
        handler: code=>{
            if(code===1) root.cancel()
            else if(code===0) root.commit()
            else if(code===2 || code===6) {
                const next=!root.individual
                root.cancel()
                PadServices.Controllers.showSwitcher(next)
            } else if([9,10,11,12,13,14].includes(code)) root.step([9,11,13].includes(code)?-1:1)
            return true
        }''')
    ])
    edit(dock/"TahoeDockSurface.qml", [
        ("readonly property bool shown:", 'readonly property bool shown:PadServices.Controllers.desktopArea==="dock" || '),
        scope("id:dock\n","dock","tiles",'dock.visible && PadServices.Controllers.desktopArea==="dock"',
              'PadServices.Controllers.desktopArea=""',10,"wrap:true"),
        after("id:tile;entry:slot.modelData;", '''function padActivate() { activated(0) }
       function padContext() { contextRequested() }'''),
    ])
    if (dock/"DockMenu.qml").is_file():
        edit(dock/"DockMenu.qml", [
            scope("id: main\n","dockMenu","main","win.visible && !sub.visible","menu.controller.closeContextMenu()",82,"wrap:true"),
            scope("id: sub\n","dockSubmenu","sub","win.visible && sub.visible","win.expand(null, null)",83,"wrap:true"),
            after("id: row\n", """readonly property bool padAvailable: usable
                            function padActivate() {
                                if (!usable) return
                                delay.stop()
                                if (expandable) win.expand(row, modelData)
                                else panel.picked(modelData)
                            }"""),
            ("onClicked: {\n                                    delay.stop()\n                                    if (row.expandable) win.expand(row, row.modelData)\n                                    else panel.picked(row.modelData)\n                                }",
             "onClicked: row.padActivate()"),
        ])
    else:
        edit(root/"ui/dock/Dock.qml", [
            scope("id: _ctxMenu\n","dockMenu","_ctxMenu","dockRoot.menuVisible","dockRoot.closeContextMenu()",82,"wrap:true"),
            scope("id: _ctxSubmenu\n","dockSubmenu","_ctxSubmenu","dockRoot.submenuVisible","dockRoot.submenuVisible=false",83,"wrap:true"),
            after("id: menuItem\n", "function padActivate() { if(hasSubmenu) hoveredIn();else activated() }"),
        ])
    edit(dock/"DockStack.qml", [
        scope("id:card\n","stack","card","root.opened","root.closeRequested()",55),
        scope("id:preferences;parent:window.contentItem","stackPreferences","preferences.contentItem","preferences.visible","preferences.close()",86),
        after("id:entry\n", '''function padActivate() {root.activate(entry.item)}
        function padContext() {
            root.selectOnly(entry.itemIndex)
            const p=entry.mapToItem(window.contentItem,width/2,height/2)
            root.showFileMenu(entry.itemIndex,p.x,p.y)
        }'''),
        ("onClicked:preferences.open()", "function padActivate(){preferences.open()}\nonClicked:padActivate()"),
    ])
    edit(dock/"TrashConfirm.qml", [
        scope("id:keys;", "confirmation", "card","window.opened","window.cancelled()",120),
        ("onClicked:parent.triggered()", "function padActivate(){parent.triggered()}\nonClicked:padActivate()"),
    ])
    edit(menus/"globalmenu/GlobalMenuBar.qml", [
        scope('id: root\n',"menus","root",'root.visible && PadServices.Controllers.desktopArea==="menus"',
              'PadServices.Controllers.desktopArea=""',12,"wrap:true"),
        after("id: menuLabel\n", "function padActivate() {root.openMenu(index,mapToItem(null,0,height).x,modelData.items)}"),
        after("id: overflowBtn\n", "function padActivate() {root.openOverflow(mapToItem(null,0,height).x)}"),
    ])
    edit(menus/"globalmenu/PopupMenu.qml", [
        after("signal closeRequested()", "signal backRequested()"),
        scope("id:menuKeyboard;","menu","menuKeyboard","root.opened","root.closeRequested()","80+root.menuDepth",
              '''autoSelect:false
        handler: code=>{
            if(code===1 || code===13) {
                if(root.menuDepth>0) root.backRequested()
                else root.closeRequested()
            } else if(code===11 || code===12 || root.keyboardIndex<0) root.nextEnabled(code===11?-1:1)
            else if(code===0 || code===14) {
                const item=root.items[root.keyboardIndex]
                const row=menuItems.itemAt(root.keyboardIndex)
                if(item && !item.disabled && !item.separator) {
                    if(row && (item.submenu || item.nativeSubmenu)) {
                        const p=row.mapToItem(null,row.width,0)
                        root.openSub(root.keyboardIndex,p.x,p.y)
                    } else if(code===0) root.trigger(item)
                }
            }
            return true
        }'''),
        after("item.menuDepth=root.menuDepth+1","item.backRequested.connect(()=>root.subIndex=-1)"),
    ])
    edit(menus/"applemenu/AppleMenuWindow.qml", [
        scope("id: appleMenu\n","system","appleMenu","root.opened","root.closeRequested()",60,"wrap:true")
    ])
    edit(menus/"applemenu/AppleMenu.qml", [
        after("id: _mr\n",'''readonly property bool padAvailable:!dimmed
        function padActivate() {if(hasSub)root.recentShown=true;else if(!dimmed) activated()}'''),
        scope("id: recentSub\n","recent","recentSub","root.opened && root.recentShown","root.recentShown=false",61)
    ],actions=True)
    edit(menus/"applemenu/PowerConfirmWindow.qml", [
        scope("id: _content\n","power","_content","root.opened","root.cancelled()",125),
        after("id: _cancelArea\n","function padActivate(){root.cancelled()}"),
        after("id: _okArea\n","function padActivate(){root.confirmed(root.action)}")
    ])
    edit(menus/"applemenu/AboutWindow.qml", [
        scope("id: window\n","about","window.contentItem","root.opened","root.closeRequested()",75)
    ])
    edit(status/"systemtray/TrayContextMenuPanel.qml", [
        scope("id: panel\n","tray","panel","root.visible && panel.visible", "if(panel.index)root.select(panel.index-1,null);else root.closeRequested()", "80+panel.index"),
    ],actions=True)
    edit(status/"StatusSubMenuWindow.qml", [
        scope("id: menuContainer\n","popover","menuContainer","root.opened","root.closeRequested()",60)
    ])
    edit(root/"components/ConnectionMenu.qml", [
        scope("id: menu\n","connection","menu","menu.visible","menu.dismissed()",96,'''autoSelect:false
        handler: code=>{
            if(code===1)menu.dismissed()
            else if(code===0 && menu.current>=0)menu.choose(menu.current)
            else if(menu.options.length) {
                const index=menu.options.indexOf(menu.current)
                menu.current=menu.options[(index+menu.options.length+(code===11?-1:1))%menu.options.length]
            }
            return true
        }''')
    ])
    integrate_panels(status)
    integrate_desktop(root,widgets)


def integrate_panels(status):
    spotlight = status/"spotlight"
    edit(spotlight/"SpotlightWindow.qml", [
        # Retain the dedicated command in Actions and as a fallback when the
        # application source is disabled. Show just one result in unified search.
        after("var sys = ShellConfig.options.spotlight.sources.actions\n                        ? root.allActions.filter(function(a) {",
              '                            if (a.controllerPage === "library" && apps.some(ApplicationSearch.isQuickGaming)) return false'),
        after("readonly property var systemActions: [", '''        {title:"QuickGaming",description:I18n.tr("Game library"),icon:"game",controllerPage:"library",keywords:["gaming","game","jogos","juegos","games","quickgaming","quick gaming","modo de jogos","modo de juegos","gaming mode"]},
        {title:I18n.tr("Game Controllers"),description:I18n.tr("Set up controller"),icon:"game",controllerPage:"controllers",keywords:["gamepad","joystick","controle","mando","controller"]},
        {title:I18n.tr("Gaming Overlay"),description:I18n.tr("Game options"),icon:"game",controllerPage:"overlay",keywords:["overlay","gaming"]},''')
    ])
    edit(spotlight/"SpotlightResults.qml", [
        ("if (row.isApp) {", """if (row.modelData.controllerPage) {
                root.itemClicked(row.modelData)
                if (row.modelData.controllerPage==="library") Controllers.openQuickGaming()
                else Controllers.open(row.modelData.controllerPage)
            } else if (row.isApp) {""")
    ])
    center = status/"controlcenter"
    edit(center/"ControlCenter.qml", [
        scope("id: ccContent\n","controlCenter","ccContent.currentBack?.visible && ccContent.currentBack.panel || ccContent",
              "root.opened && ccWindow.visible && !ControlCatalog.galleryOpen && !root.controllerExpanded",
              "if(ccContent.currentBack?.visible)ccContent.currentBack.goBack();else root.closing()",55,
              '''onAuxiliary:code=>{if(code===6)ControlCatalog.galleryOpen=true}'''),
        after("id: flatSlider\n","function padStep(dx){moved(Math.max(0,Math.min(1,value+dx*.05)))}"),
        after("id: boxbutton\n", "readonly property bool padContainer:true"),
    ],actions=True)
    edit(center/"ControlGallery.qml", [
        scope("id: panel\n","controlGallery","panel","ControlCatalog.galleryOpen","ControlCatalog.galleryOpen=false",74),
        after("id: face\n","function padActivate(){controlBadge.activated()}"),
    ])
    for panel, delegate, model, left in [("CCWifiPanel","_nr","net","if (_nr.isActive) {"),
                                         ("CCBluetoothPanel","_dr","modelData","if (_dr.modelData.connected) {")]:
        path=center/"panels"/(panel+".qml")
        text=path.read_text()
        start=text.index("onClicked: function(mouse)")
        end=text.index("\n            }",text.index(left,start))+len("\n            }")
        handler=text[start:end]
        primary=handler[handler.index(left):]
        right=handler[:handler.index(left)]
        edit(path,[(handler,right+'''padActivate()
            }
            function padContext() {
                if(!'''+delegate+"."+model+''')return
                const p=mapToItem(root,width/2,height/2)
                root.openContextMenu('''+delegate+"."+model+''',p.x,p.y)
            }
            function padActivate() {
                '''+primary)],actions=True)
    for name in ("ThemeFan","ThemePill","EthernetPanel"):
        edit(center/"panels"/(name+".qml"),actions=True)
    for name in ("volume/VolumePanel","battery/BatteryPanel"):
        edit(status/(name+".qml"),actions=True)

    notifications=status/"notifcenter"
    edit(notifications/"NotifCenter.qml",[
        scope("id: panel\n","notifications","panel","root.opened && ncWin.visible","root.closing()",54),
        after("id: _wslot\n",'''function padContext(){
            _widgetMenu.target=modelData.id
            const p=mapToItem(_widgetMenu,width/2,height/2)
            _widgetMenu.openAt(p.x,p.y,WidgetState.menuEntries("notifCenter",modelData))
        }'''),
    ],actions=True)
    edit(notifications/"NotifItem.qml",[
        ("MouseArea{anchors.fill:parent;acceptedButtons:Qt.LeftButton;onClicked:{if(root.isStack)",
         "MouseArea{anchors.fill:parent;acceptedButtons:Qt.LeftButton;function padContext(){root.openOptions()}\nonClicked:{if(root.isStack)"),
    ],actions=True)
    edit(notifications/"NotifContextMenu.qml",[
        scope("id: _menuBox\n","notificationMenu","_menuBox","root.visible_","root.close()",88)
    ],actions=True)


def integrate_desktop(root,widgets):
    edit(widgets/"WidgetContextMenu.qml", [
        scope("id: panel\n","widgetMenu","panel","root.visible","root.close()",88,"wrap:true"),
        scope("id: subPanel\n","widgetSubmenu","subPanel","root.visible && subPanel.visible","root.subEntries=[]",89,"wrap:true"),
        after("id: row\n",'''readonly property bool padAvailable:!isDisabled && !isSeparator
                    function padActivate() {
                        if(hasChildren)menuPanel.rowHovered(modelData,y)
                        else menuPanel.picked(modelData.action)
                    }''')
    ])
    gallery = widgets/"WidgetGallery.qml"
    panel = "id:panel\n" if "id:panel\n" in gallery.read_text() else "id:panel;"
    edit(gallery, [
        scope(panel,"widgetsGallery","panel","root.opened","WidgetState.closeGallery()",76),
        after("id:face;", "function padActivate(){widgetBadge.activated()}"),
        ("onClicked:{root.category=modelData.type;list.positionViewAtBeginning()}",
         "function padActivate(){root.category=modelData.type;list.positionViewAtBeginning()}\nonClicked:padActivate()"),
        ("iconName:shared[modelData.type] ?", "iconName:modelData.type==='gamepads'?'game':shared[modelData.type] ?"),
    ])
    edit(root/"ui/desktop/DesktopLayer.qml", [
        scope("id: stage\n","widgets","stage",'win.visible && PadServices.Controllers.desktopArea==="widgets"',
              'PadServices.Controllers.desktopArea=""',11,
              '''handler:code=>{if(code===6){WidgetState.openGallery("desktop");return true}return false}'''),
        after("id: slot\n",'''function padContext(){
                menu.target={kind:"widget",id:modelData.id}
                const p=mapToItem(menu,width/2,height/2)
                menu.openAt(p.x,p.y,WidgetState.menuEntries("desktop",spec))
            }''')
    ])
    for name in ("MediaWidget","TimerWidget","StopwatchWidget","NotesWidget","TasksWidget",
                 "VolumeWidget","UtilityWidget","FocusWidget"):
        edit(widgets/"types"/(name+".qml"),actions=True)
    island=root/"rosa/overlays"
    edit(island/"IslandWindow.qml",[
        after("id: win\n",'''property bool padRequested:false
        Connections {
            target:win
            function onWideChanged() {if(!win.wide)win.padRequested=false}
        }
        Connections {
            target:NativeSettings.Controllers
            function onRevealIsland() {
                const target=Quickshell.screens.find(s=>s.name===Hyprland.focusedMonitor?.name) || Quickshell.screens[0]
                if(win.modelData!==target || !win.visible || !win.presentationWanted) return
                if(win.hub.kind==="peri" && win.hub.controllerEvent) {
                    win.padRequested=true
                    win.expandCompactActivity()
                }
                else if(IslandConfig.s("dashboardEnabled")) win.toggleDashboardFromPointer()
                else win.expandCompactActivity()
            }
        }'''),
        scope("property bool opened: false","island","win.contentItem",
              "win.visible && win.opened && win.wide && !win.dashboardRequested && !IslandBus.locked && (win.padRequested || !win.hub.controllerEvent && win.hovering)","win.padRequested=false;win.collapseActivity()",30,
              '''onAuxiliary:code=>{if(code===6)win.toggleDashboardFromPointer()}
            readonly property bool padHold:owner && !!win.hub.controllerEvent
            onPadHoldChanged:win.hub.hold("controller-"+win.modelData.name,padHold)
            Component.onDestruction:win.hub.hold("controller-"+win.modelData.name,false)''')
    ])
    edit(root/"island-shelf/ShelfButton.qml", [
        after("signal clicked()"," function padActivate(){if(enabled)clicked()}")
    ])
    edit(island/"IslandDashboard.qml",[
        scope("id: body\n","dashboard","panel.contentItem","panel.visible && panel.expanded",
              "if(panel.page!==0)panel.selectPage(0);else panel.dismissed()",58,
              '''handler:code=>{
                if(code!==9 && code!==10)return false
                const pages=[0]
                if(!ShelfNavigation.trayOnlyWithFiles || ShelfState.items.length)pages.push(6)
                if(ShelfNavigation.widgetsShown)pages.push(8)
                panel.selectPage(pages[(Math.max(0,pages.indexOf(panel.page))+pages.length+(code===9?-1:1))%pages.length])
                return true
            }''')
    ])
