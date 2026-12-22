"""Attach the native Spotlight browser to the final, adapted launcher."""
from pathlib import Path
import shutil
import sys

here = Path(__file__).parent
root = Path(sys.argv[1])
spot = root/'ui/topbar/statusarea/spotlight'


def save(path, text):
    if path.exists():
        path.chmod(path.stat().st_mode | 0o200)
    path.write_text(text)


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Expected one Spotlight anchor {old!r}, found {text.count(old)}')
    return text.replace(old, new)


def section(text, start, end, replacement):
    a = text.index(start)
    return text[:a] + replacement + text[text.index(end, a):]


module = spot/'qmldir'
types = module.read_text()
for source in sorted(here.glob('*.qml')):
    save(spot/source.name, source.read_text().replace('@QUICKLOOK_PYTHON@', sys.argv[2]))
    types += f'\n{source.stem} {source.name}\n'
save(module, types)
shutil.copyfile(here/'Library.js', spot/'Library.js')
shutil.copyfile(here/'inspect_file.py', root/'tools/spotlight-inspect.py')
config = root/'services/ShellConfig.qml'
anchor = 'property JsonObject spotlight: JsonObject {'
save(config, once(config.read_text(), anchor, anchor + '''
                property string layoutMode: "auto"
                property bool searchOrAsk: true
                property int listRows: 9
                property int gridRows: 4
                property int gridColumns: 7
                property bool suggestApps: true
                property bool suggestFiles: true
                property bool filePreviews: true
                property list<string> favoriteIds: []
                property list<string> recentIds: []
                property int usageReset: 0'''))

shell = root/'shell.qml'
anchor = 'function launchpad(): void { LauncherState.openApplications() }'
save(shell, once(shell.read_text(), anchor, anchor + """
        function searchOrAsk(): void {
            LauncherState.pendingAction = "ask"
            LauncherState.requested()
        }
        function spotlightFavorites(): void {
            LauncherState.pendingAction = "favorites"
            LauncherState.requested()
        }"""))

settings = root/'ui/settings/pages/SpotlightPage.qml'
anchor = '    ContentSection {'
save(settings, 'import "../../topbar/statusarea/spotlight/Library.js" as SpotlightLibrary\n' + settings.read_text().replace(anchor, '''    ContentSection {
        title: I18n.tr("Spotlight")
        ConfigSwitch {
            Layout.fillWidth: true
            text: I18n.lang === "pt_BR" ? "Buscar ou perguntar" : I18n.lang === "es" ? "Buscar o preguntar" : "Search or Ask"
            checked: ShellConfig.options.spotlight.searchOrAsk
            onToggled: value => ShellConfig.options.spotlight.searchOrAsk = value
        }
        SettingsRow {
            label: I18n.tr("View results as")
            kind: "choice"
            choices: ["Automatic", "Grid", "List"]
            selection: ["auto","grid","list"].indexOf(ShellConfig.options.spotlight.layoutMode)
            onPicked: index => ShellConfig.options.spotlight.layoutMode = ["auto","grid","list"][index]
        }
        SettingsRow {
            objectName: "spotlight-grid-columns"
            label: I18n.tr("Applications grid columns")
            kind: "choice"
            readonly property var counts: SpotlightLibrary.counts(SpotlightLibrary.gridColumns)
            choices: counts.map(String)
            selection: counts.indexOf(SpotlightLibrary.clampCount(ShellConfig.options.spotlight.gridColumns, SpotlightLibrary.gridColumns))
            onPicked: index => ShellConfig.options.spotlight.gridColumns = counts[index]
        }
        SettingsRow {
            objectName: "spotlight-grid-rows"
            label: I18n.tr("Applications grid rows")
            kind: "choice"
            readonly property var counts: SpotlightLibrary.counts(SpotlightLibrary.gridRows)
            choices: counts.map(String)
            selection: counts.indexOf(SpotlightLibrary.clampCount(ShellConfig.options.spotlight.gridRows, SpotlightLibrary.gridRows))
            onPicked: index => ShellConfig.options.spotlight.gridRows = counts[index]
        }
        ConfigSwitch {
            Layout.fillWidth: true
            text: I18n.tr("Suggest applications")
            checked: ShellConfig.options.spotlight.suggestApps
            onToggled: value => ShellConfig.options.spotlight.suggestApps = value
        }
        ConfigSwitch {
            Layout.fillWidth: true
            text: I18n.tr("Suggest files")
            checked: ShellConfig.options.spotlight.suggestFiles
            onToggled: value => ShellConfig.options.spotlight.suggestFiles = value
        }
        ConfigSwitch {
            Layout.fillWidth: true
            text: I18n.tr("Quick Look")
            checked: ShellConfig.options.spotlight.filePreviews
            onToggled: value => ShellConfig.options.spotlight.filePreviews = value
        }
        SettingsRow {
            kind: "button"
            label: I18n.tr("Favorites")
            buttonText: I18n.tr("Manage Favorites")
            onActivated: Quickshell.execDetached(["quickintosh", "ipc", "call", "rice", "spotlightFavorites"])
        }
        SettingsRow {
            kind: "button"
            label: I18n.tr("Application usage")
            buttonText: I18n.tr("Clear statistics")
            onActivated: {
                ShellConfig.options.spotlight.recentIds = []
                ++ShellConfig.options.spotlight.usageReset
            }
        }
    }

''' + anchor, 1))

path = spot/'SpotlightWindow.qml'
s = 'import "Library.js" as Library\nimport QtQuick.Controls.impl as Impl\n' + path.read_text()
s = once(s, 'function queueFileSearch(query){fileSearchWorker.queue(query)}', '''function queueFileSearch(query) {
        const allowed = ShellConfig.options.spotlight.sources.files
        fileSearchWorker.extensions = allowed ? spotlightLoader.item?.fileTypes || [] : []
        fileSearchWorker.excludes = Array.from(ShellConfig.options.spotlight.indexing.excludePaths)
        root.completedQuery = ""
        root.fileMatches = []
        fileSearchWorker.queue(allowed ? query : "")
    }''')
s = once(s, 'if(win && win.selectedAction==="files")win.refreshFiles(query)',
         'if(win && win.selectedAction==="files" && win.query === query)win.refreshFiles(query)')
s = once(s, 'mkdir -p ~/.cache/quickintosh && echo " + b64 + " | base64 -d > ~/.cache/quickshell/spotlight_app_usage.json',
         'mkdir -p ~/.cache/quickshell && echo " + b64 + " | base64 -d > ~/.cache/quickshell/spotlight_app_usage.json')
s = once(s, 'var counts = root.cloneMap(root.appUsage)', '''const prefs = ShellConfig.options.spotlight
        if (data.id) prefs.recentIds = [data.id].concat(Array.from(prefs.recentIds).filter(id=>id!==data.id)).slice(0,24)
        var counts = root.cloneMap(root.appUsage)''')
s = once(s, '    function sortAppsByUsage(apps)', '''    Connections {
        target: ShellConfig.options.spotlight
        function onUsageResetChanged() {
            if (!ShellConfig.ready) return
            root.appUsage = {}
            Quickshell.execDetached(["rm","-f",Quickshell.env("HOME")+"/.cache/quickshell/spotlight_app_usage.json"])
        }
    }
    function sortAppsByUsage(apps)''')
# Assign groups at build time using the stable behavior of each action.
for token, group in [('cmd: "sleep 0.5 && grim','capture'), ('cmd: "sleep 0.5 && geom','capture'),
                     ('cmd: "sleep 0.5 && hyprpicker','capture'), ('cmd: "~/.cache/quickshell/spotlight_lens','search'),
                     ('randomWallpaper: true','appearance'), ('clearClipboard: true','productivity'),
                     ('cmd: "hyprlock','power'), ('cmd: "systemctl','power'), ('cmd: I18n.tr("hyprshutdown','power'),
                     ('cmd: "hyprshutdown','power'), ('icon: "system-run", cmd:', 'custom')]:
    s = s.replace(token, 'group:"'+group+'", '+token)
s = once(s, 'readonly property bool gridMode: (selectedAction === "applications" || selectedAction === "files") && searchField.text === ""',
         '''readonly property bool gridMode: nav.gridMode
                readonly property var fileTypes: nav.formats
                readonly property string query: searchField.text
                readonly property var browser: nav''')
s = once(s, 'property list<var> answers: {', '''readonly property var answers: {
                    if (nav.apps) return nav.filterApps()
                    if (nav.actions && nav.filter) return rawAnswers.filter(row => Library.actionGroup(row) === nav.filter)
                    return rawAnswers
                }
                readonly property var rawAnswers: {''')
s = section(s, '                    if (action === "applications") {\n                        if (t === "") {',
            '                    if (action === "files")     return win.fileAnswers', '')
s = once(s, 'var tagged = { _section: sec.title }', '''if (typeof item.execute === "function") {
                                    flat.push(Object.assign(root.wrapApp(item,""), {_section:sec.title}))
                                    continue
                                }
                                var tagged = { _section: sec.title }''')
s = s.replace('calcRes.display', 'Library.formatNumber(calcRes.value, I18n.localeName ? Qt.locale(I18n.localeName) : Qt.locale())')
s = s.replace('calcRes2.display', 'Library.formatNumber(calcRes2.value, Qt.locale(I18n.localeName))')
s = once(s, 'isImage: cat === "Images",','''isImage: Library.matchesType(p, Library.extensions.images),
                        isVideo: Library.matchesType(p, Library.extensions.videos),''')
s = section(s, '                function refreshFiles(query) {', '                function clickAction(action)', '''
                function refreshFiles(query) {
                    const prefs = ShellConfig.options.spotlight
                    const indexed = query || nav.formats.length ? root.searchIndex(query,40) : root.fileIndex
                    const paths = Library.filePaths(RecentFiles.files,indexed,query,nav.formats,prefs.indexing.excludePaths)
                    win.fileAnswers = paths.map((path,i) => {
                        const row = win.makeFileEntry(path)
                        if (!query) row._section = prefs.suggestFiles && i < 6 ? I18n.tr("Suggestions") : I18n.tr("Recents")
                        return row
                    })
                    win.currentIdx = 0
                }
                Connections {
                    target: RecentFiles
                    function onFilesChanged() { if (nav.files && !searchField.text) win.refreshFiles("") }
                }

''')
s = once(s, 'function clickAction(action) {', """function clickAction(action) {
                    if (action === "favorites") {
                        win.clickAction("applications")
                        if (nav.apps) nav.filter = "favorites"
                        return
                    }
                    """)
s = once(s, 'function doClose() {','function doClose() {\n                    nav.reset()')
s = once(s, 'if (LauncherState.pendingAction === "") selectedAction = ""', 'nav.reset()\n                    if (LauncherState.pendingAction === "") selectedAction = ""')
s = once(s, '&& !win.clipboardMode && !searchField.hasPreedit;onActivated:win.closeGracefully()',
         '&& !win.clipboardMode && !nav.previewing && !nav.menuOpen && !searchField.hasPreedit;onActivated:nav.back()')
s = once(s, 'onDismiss: win.closeGracefully()', 'onDismiss: nav.back()')
s = once(s, 'width: win.clipboardMode ? Math.min(480, win.width - 24) : (win.gridMode || win.showingShellOutput) ? 680 : (win.actionsShown ? 340 : 540)',
         '''width: Math.min(win.width - 24, nav.previewing ? 760 : win.clipboardMode ? 540 :
                        (win.gridMode || win.showingShellOutput || nav.files || nav.apps) ? (nav.apps && !win.showingShellOutput ? nav.panelWidth : 680) : (win.actionsShown ? 340 : 540))''')
s = once(s, 'implicitHeight: win.clipboardMode ?', 'implicitHeight: nav.previewing ? Math.min(win.height - 64,600) : win.clipboardMode ?')
s = once(s, 'anchors.topMargin: win.clipboardMode ? Math.max(36, Math.min(200, win.height - height - 16)) : 200', 'anchors.topMargin: Math.max(36, Math.min(200, win.height - height - 16))')
s = once(s, '                    ClipboardPanel {', '''                    Loader {
                        id: quickPreview
                        anchors.fill: parent; z: 5
                        active: nav.previewing
                        sourceComponent: SpotlightPreview {
                            anchors.fill: parent
                            path: nav.previewPath
                            onStep: direction => nav.step(direction)
                            onBack: nav.back()
                            onLaunch: reveal => nav.openPath(path,reveal)
                        }
                    }
                    ClipboardPanel {''')
s = once(s, 'visible: !win.clipboardMode\n                        anchors.fill:', 'visible: !win.clipboardMode && !nav.previewing\n                        anchors.fill:')
s = once(s, 'Theme.pick(Theme.textPrimary, "#dfdfdf")', 'Theme.textPrimary')
s = s.replace('color: "#40555555"', 'color: Theme.separator').replace('color: "#22ffffff"', 'color: Theme.fillControl')
s = once(s, 'if (win.selectedAction !== "") return', 'if (root.askMode || win.selectedAction !== "" || nav.menuOpen) return')
s = once(s, '                                TextField {\n                                    id: searchField', '''                                SpotlightBrowser {
                                    id: nav
                                    anchors.right: parent.right; anchors.rightMargin: 9
                                    height: parent.height
                                    visible: (root.askMode || !!win.selectedAction) && !win.clipboardMode
                                    win: win; host: root; field: searchField; grid: grid; results: results
                                    z: 3
                                }
                                TextField {
                                    id: searchField''')
s = once(s, 'anchors.rightMargin: 14\n                                    font.family:', 'anchors.rightMargin: 14 + (nav.visible ? nav.width : 0)\n                                    font.family:')
s = once(s, 'root.queueFileSearch(text)', '''nav.expanded = false
                                        nav.explicitSelection = false
                                        win.currentIdx = 0
                                        root.queueFileSearch(text.startsWith(">") || nav.apps ? "" : text)''')
s = section(s, '                                        if (event.key === Qt.Key_Escape) {', '                                        if (event.key === Qt.Key_Tab) {',
            '                                        if (nav.key(event)) { event.accepted = true; return }\n')
s = section(s, '                                        if ((event.modifiers & Qt.ControlModifier) && event.key === Qt.Key_1)',
            '                                    }\n                                }\n                            }\n\n                            Rectangle {', '')
s = once(s, 'visible: !searchField.text.startsWith(">") && win.topHitLabel', 'visible: !nav.calculation && !searchField.text.startsWith(">") && win.topHitLabel')
s = once(s, '                                SpotlightBrowser {', '''                                Text {
                                    anchors.right: nav.left; anchors.rightMargin: 6
                                    anchors.verticalCenter: parent.verticalCenter
                                    font.family: "SF Pro Text"; font.pixelSize: 23; font.weight: Font.Medium
                                    color: Theme.textPrimary
                                    visible: !!nav.calculation && searchField.fitsAnnotation(searchField.textEnd, implicitWidth)
                                    text: nav.calculation ? "= " + nav.calculation.title : ""
                                }
                                SpotlightBrowser {''')
s = once(s, 'visible: win.gridMode || win.answers.length > 0', '''objectName: "results-divider"
                                visible: nav.browsing || win.answers.length > 0
                            }
                            SpotlightFilters {
                                nav: win.browser
                                visible: win.browser.browsing && !win.showingShellOutput
                                Layout.fillWidth: true; Layout.leftMargin: 11; Layout.rightMargin: 11
                                Layout.topMargin: 7; Layout.preferredHeight: 30
                            }
                            SpotlightButton {
                                Layout.alignment: Qt.AlignHCenter
                                objectName: "show-results"
                                Layout.topMargin: 9
                                Layout.bottomMargin: 6
                                visible: !!nav.calculation
                                text: I18n.tr("Show Results"); caption: text; symbol: "list"
                                onClicked: { nav.expanded = true; searchField.forceActiveFocus() }''')
s = section(s, '                                Layout.preferredHeight: win.showingShellOutput', '                                Behavior on Layout.preferredHeight',
            '''                                Layout.preferredHeight: Math.max(0,Math.min(win.height - 164,
                                    win.showingShellOutput ? 320 : nav.calculation ? 0 :
                                    win.gridMode ? (nav.apps ? 459 : nav.files ? 399 : 319) :
                                    win.answers.length ? Math.min(nav.apps ? nav.visibleRows * (44 + results.spacing) - results.spacing : nav.actions ? 319 : 400,results.implicitHeight + 16) : nav.browsing ? 70 : 0))
                                Text {
                                    visible: nav.browsing && !win.answers.length
                                    anchors.centerIn: parent; text: I18n.tr("No matching items")
                                    color: Theme.textSecondary; font.pixelSize: 13
                                }
''')
s = section(s,'                                    items:         win.preparedGrid','                                    fontFamily:       "SF Pro Text"',
            '''                                    items: win.gridMode ? win.answers : []
                                    browser: win.browser
                                    categoryOrder: []
                                    sectioned: nav.files && !searchField.text && nav.prefs.suggestFiles
                                    mode: nav.apps ? "apps" : nav.files ? "files" : "actions"
''')
s = once(s, 'showWhenEmpty:    win.selectedAction === "clipboard"', 'showWhenEmpty: nav.browsing\n                                    browser: win.browser')
s = once(s, 'sectioned:        win.selectedAction === "search"', 'sectioned: win.selectedAction === "search" || (nav.files && !searchField.text)')
s = once(s, 'answers:          win.answers', 'answers: win.gridMode || nav.calculation ? [] : win.answers')
s = once(s, 'case "applications": return LayeredIcons.appsSymbol', 'case "applications": return LayeredIcons.customApps ? LayeredIcons.appsSymbol : Qt.resolvedUrl("icons/apps.png")')
s = s.replace('review + "folder.png"', 'Qt.resolvedUrl("icons/folder.png")').replace('review + "layers.png"', 'Qt.resolvedUrl("icons/actions.png")')
s = once(s, 'default: return Quickshell.shellDir + "/assets/control-gallery/search.png"', 'default: return Qt.resolvedUrl("icons/search.png")')
s = section(s, '        Image {\n            visible: btn.action === "applications" || btn.action === "clipboard"', '        MouseArea { anchors.fill:parent;enabled:btn.active;', '''        Impl.IconImage {
            anchors.centerIn: parent
            // Account for the transparent margins of each PNG inside the 58 px buttons.
            width: ({applications:22, files:27, actions:24, clipboard:30})[btn.action] || 24
            height: width
            source: btn.action === "applications" && LayeredIcons.customApps ? LayeredIcons.appsSymbol :
                "icons/" + ({applications:"apps",files:"folder",actions:"actions",clipboard:"files"})[btn.action] + ".png"
            mipmap: true
            opacity: Math.max(0, Math.min(1, (btn.bud.r / 29 - 0.7) / 0.3))
            color: Library.symbolTint(btn.textColor, btn.action === "applications", LayeredIcons.customApps)
        }
''')
for name in ('files','actions'):
    s = s.replace('iconSrc:Qt.resolvedUrl(Quickshell.shellDir+"/assets/icons/spotlight/'+name+'.svg")','iconSrc:""')
s = s.replace('return "Applications"', 'return I18n.tr("Applications")').replace('return "Actions"', 'return I18n.tr("Actions")')
s = s.replace('return "Spotlight " + I18n.tr("Search")', 'return I18n.tr("Spotlight Search")')
s = once(s, 'Image {\n                                    id: searchIcon', 'Impl.IconImage {\n                                    id: searchIcon')
s = section(s, '                                    layer.enabled: !apps || !LayeredIcons.customApps',
            '                                }\n\n                                Text {',
            '                                    color: Library.symbolTint(root.textColor, apps, LayeredIcons.customApps)\n')
s = once(s, 'win.gridMode ? (nav.apps ? 459 : nav.files ? 399 : 319)', 'win.gridMode ? Math.min(nav.apps ? nav.visibleRows * 100 + 20 : nav.files ? 399 : 319, Math.max(70,Math.ceil(win.answers.length / grid.columns) * 100 + (nav.files ? 76 : 20)))')
s = s.replace('Theme.ink(parent, false)', 'Theme.textPrimary')
save(path,s)

path = spot/'SpotlightResults.qml'
s = 'import "Library.js" as Library\nimport QtQuick.Controls.impl as Impl\n' + path.read_text()
# Keep command dispatch in one place, even for offscreen results and grid items.
a = s.index('        function activate()')
b = s.index('        Text {', a)
dispatch = s[a:b].replace('function activate()', 'function run(data)').replace('row.modelData', 'data').replace('row.isApp', 'typeof data.execute === "function"')
dispatch = dispatch.replace('["sh", "-c", "echo -n \'" + data.value + "\' | wl-copy"]','["wl-copy",String(data.value)]')
s = s[:a] + '        function activate() { root.run(row.modelData) }\n\n' + s[b:]
s = section(s,'    function activateIndex(idx)', '    onCurrentIdxChanged:', '''    property var browser: null
    function activateIndex(idx) { if (answers[idx]) run(answers[idx]) }
''' + dispatch)
s = once(s, 'height:   50','height:   44')
s = once(s, 'width: 36; height: 36','width: 30; height: 30')
s = once(s, 'color:        row.isCurrent ? "#50ffffff" : "transparent"', 'color: row.isCurrent ? Qt.alpha(AppearanceState.wallpaperAccent,.34) : "transparent"')
s = once(s, 'visible:  row.isApp || !row.modelData.icon || !row.modelData.icon.endsWith(".svg")',
         'visible: row.isApp || !!row.modelData.isImage || !!row.modelData.isWallpaper || !!row.modelData.isEmoji')
s = section(s, '            VectorImage {', '        }\n\n        Text {\n            anchors.top:', '''
            Impl.IconImage {
                anchors.centerIn: parent
                visible: (!ico.visible || ico.status === Image.Error) && !row.modelData.isVideo
                width: 23; height: 23; mipmap: true
                readonly property bool appsGlyph: Library.symbol(row.modelData) === "apps"
                source: !visible ? "" : appsGlyph && LayeredIcons.customApps ? LayeredIcons.appsSymbol : "icons/"+Library.symbol(row.modelData)+".png"
                color: Library.symbolTint(Theme.textPrimary, appsGlyph, LayeredIcons.customApps)
            }
''')
s = once(s, 'color:          row.modelData.isTodoItem && row.modelData.todoDone ? "#80ffffff" : "#ffffff"',
         'color: row.modelData.isTodoItem && row.modelData.todoDone ? Theme.textSecondary : Theme.textPrimary')
s = s.replace('color:          "#80ffffff"', 'color: Theme.textSecondary').replace('anchors.topMargin:   8','anchors.topMargin:   5').replace('anchors.bottomMargin: 8','anchors.bottomMargin: 5')
s = s.replace('return "Calculatrice"', 'return I18n.tr("Calculatrice")').replace('return "Recherche"', 'return I18n.tr("Recherche")')
s = s.replace('return "Fond d\'écran"', 'return I18n.tr("Wallpaper")')
s = s.replace('if (row.isApp) return "Application"', 'if (row.isApp) return I18n.tr("Application")')
s = once(s, '            text: {\n                if (row.isApp)', '            textFormat: Text.PlainText\n            text: {\n                if (row.isApp)')
s = once(s, '            onEntered:  { root.hoveredIdx(row.index) }\n            onClicked: {', '''            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onPositionChanged: root.hoveredIdx(row.index)
            onClicked: event => {
                if (event.button === Qt.RightButton) {
                    root.browser?.context(this,event.x,event.y,row.modelData)
                    return
                }''')
s = once(s,'searchField.applyPrefix(row.modelData.targetPrefix)','root.browser?.activate(row.modelData)')
s = s.replace('Theme.ink(parent, false)', 'Theme.textPrimary')
save(path,s)

path = spot/'SpotlightCategoryGrid.qml'
s = 'import "Library.js" as Library\nimport QtQuick.Controls.impl as Impl\n' + path.read_text()
s = once(s,'    signal itemClicked(var data)','''    property var browser: null
    property alias offset: scrollArea.contentY
    function resetPosition() { scrollArea.positionViewAtBeginning() }
    function reveal(index) {
        const row = rowModel.findIndex(r => r.items.includes(filteredItems[index]))
        if (row >= 0) scrollArea.positionViewAtIndex(row,ListView.Contain)
    }
    signal itemClicked(var data)''')
s = once(s, 'function activate(data) {', 'function activate(data) {\n        if (browser) { browser.activate(data); return }')
s = once(s, '            id:categoryStrip', '            id:categoryStrip\n            visible: !root.browser')

s = once(s, 'visible: root.padIndex>=0 && root.filteredItems[root.padIndex]===tile.modelData',
         '''visible: root.browser ? root.browser.explicitSelection && root.browser.current === tile.modelData :
                                            root.padIndex>=0 && root.filteredItems[root.padIndex]===tile.modelData''')
s = once(s, 'border.color: Theme.accent', 'border.color: AppearanceState.wallpaperAccent')
s = once(s, 'function navigatePad(button) {', '''function navigatePad(button) {
        if (browser) {
            if (button === 0) browser.activate(browser.current)
            else if (button === 9 || button === 10) {
                const choices = browser.filters
                const position = choices.findIndex(t => t.key === browser.filter)
                browser.filter = choices[(position+choices.length+(button===9?-1:1))%choices.length].key
            } else {
                const delta = ({11:-columns,12:columns,13:-1,14:1})[button]
                if (delta) browser.select(browser.explicitSelection ? browser.win.currentIdx + delta : 0)
            }
            return
        }''')
s = once(s, '                                            id: ico', '                                            id: ico\n                                            visible: root.mode !== "actions"')
s = section(s, '                                        Text {\n                                            anchors.centerIn: parent\n                                            visible: ico.status', '                                    }\n\n                                    Text {\n                                        anchors.top:', '''
                                        Impl.IconImage {
                                            anchors.centerIn: parent; width: 38; height: 38
                                            visible: !ico.visible || ico.status === Image.Error
                                            readonly property bool appsGlyph: Library.symbol(tile.modelData) === "apps"
                                            source: !visible ? "" : appsGlyph && LayeredIcons.customApps ? LayeredIcons.appsSymbol : "icons/"+Library.symbol(tile.modelData)+".png"
                                            color: Library.symbolTint(Theme.textPrimary, appsGlyph, LayeredIcons.customApps); mipmap: true
                                        }
                                        Impl.IconImage {
                                            visible: root.mode === "apps" && !!root.browser?.favorites.includes(tile.modelData.id)
                                            anchors.right: parent.right; anchors.bottom: parent.bottom
                                            width: 15; height: 15; source: "icons/star.png"
                                            color: Theme.textPrimary; mipmap: true
                                        }
''')
s = once(s, '                                        onClicked:    root.activate(tile.modelData)', '''                                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                                        onClicked: event => {
                                            if (event.button === Qt.RightButton) root.browser?.context(this,event.x,event.y,tile.modelData)
                                            else root.activate(tile.modelData)
                                        }''')
s = once(s,'text:           tile.modelData.name || tile.modelData.title || ""', 'textFormat: Text.PlainText\n                                        text: tile.modelData.name || tile.modelData.title || ""')
s = s.replace('Theme.ink(parent, false)', 'Theme.textPrimary')
save(path,s)

# Use the Control Center tile material. Only the morph needs a custom silhouette.
window = spot/'SpotlightWindow.qml'
s = window.read_text()
s = once(s, 'BoxGlass {\n                    id: bgPanel', 'Item {\n                    id: bgPanel')
s = once(s, 'radius: 30; transparent: true; highlightEnabled: false; layer.enabled: true',
         '''readonly property real radius: Math.min(30, height/2)
                    BoxGlass {
                        objectName: "spotlight-control-glass"
                        anchors.fill: parent
                        radius: bgPanel.radius
                        color: "transparent"
                        light: "transparent"
                        visible: !splitGlass.visible
                    }''')
# Spotlight overrides the shared ready binding, so explicitly stop QML captures.
s = once(s, 'ready: !Theme.plainSurfaces && (root.opened || hideAnim.running || prewarming)',
         'ready: !nativeOverride && !Theme.plainSurfaces && (root.opened || hideAnim.running || prewarming)')
s = once(s, 'id: splitGlass', 'id: splitGlass\n                    visible: win.splitProgress > 0')
s = once(s, 'baseColor: root.glassColor', '''baseColor: registered?.nativeOverride && !Theme.plainSurfaces
                        ? Qt.alpha(Theme.window, Math.max(.01,Theme.glassValue("spotlight","tintAlpha")))
                        : Theme.plainSurfaces ? root.glassColor : Theme.glassTintFor("spotlight")''')
s = once(s, 'rimColor: Qt.rgba(1, 1, 1, 0.3)', 'rimColor: "transparent"')
s = once(s, 'signal openRequested()', '''signal openRequested()
    signal askAssistant(string draft, bool voice)
    property bool askMode: false''')
s = once(s, 'var a = LauncherState.pendingAction', '''var a = LauncherState.pendingAction
        root.askMode = a === "ask" && ShellConfig.options.spotlight.searchOrAsk
        if (a === "ask") a = "spotlight"''')
s = once(s, '                root.openRequested()\n', '''                root.askMode = WindowManager.macKeys && ShellConfig.options.spotlight.searchOrAsk
                root.openRequested()
''')
s = once(s, 'function doClose() {', 'function doClose() {\n                    root.askMode = false')
s = once(s, 'id: bgPanel', '''id: bgPanel
                    readonly property bool compactAsk: root.askMode && !win.selectedAction && !searchField.text''')
s = once(s, 'nav.previewing ? 760 :', 'bgPanel.compactAsk ? 320 : nav.previewing ? 760 :')
s = once(s, 'Layout.preferredHeight: 56\n\n                                Impl.IconImage', 'Layout.preferredHeight: bgPanel.compactAsk ? 44 : 56\n\n                                Impl.IconImage')
s = once(s, 'width: apps ? 18 : 24', 'width: (apps || bgPanel.compactAsk) ? 18 : 24')
s = s.replace('return I18n.tr("Spotlight Search")','return root.askMode ? nav.askLabel : I18n.tr("Spotlight Search")')
s = s.replace('font.pixelSize: 26\n                                    font.weight:    Font.Medium','font.pixelSize: bgPanel.compactAsk ? 14 : 26\n                                    font.weight:    Font.Medium')
s = once(s, 'font.pixelSize:      26','font.pixelSize:      bgPanel.compactAsk ? 14 : 26')
s = once(s, 'anchors.rightMargin:    8\n                                    font.family:    "SF Pro Text"', 'anchors.rightMargin:    nav.visible ? nav.width + 10 : 8\n                                    font.family:    "SF Pro Text"')
save(window,s)

status = spot.parent/'StatusArea.qml'
save(status, once(status.read_text(),'onClicked: root.toggleSpotlight()', '''acceptedButtons: Qt.LeftButton | Qt.RightButton
                onClicked: event => {
                    if (event.button === Qt.RightButton && ShellConfig.options.spotlight.searchOrAsk) {
                        LauncherState.pendingAction = "ask"
                        LauncherState.requested()
                    } else root.toggleSpotlight()
                }'''))

s = once(shell.read_text(), 'opened: appRoot.spotlightOpened', '''opened: appRoot.spotlightOpened
                onAskAssistant: (draft,voice) => {
                    if (AiConfig.provider === "chatgpt") {
                        if (voice) IntelligencePopupState.present("voice")
                        else IntelligencePopupState.draft(draft)
                    } else {
                        assistantWindow.pendingDraft = draft
                        assistantWindow.startVoice = voice
                        appRoot.aiOpened = true
                    }
                }''')
s = once(s, 'opened: appRoot.aiOpened', 'id: assistantWindow\n                opened: appRoot.aiOpened')
save(shell,s)
ai = spot.parent/'ai/AiWindow.qml'
s = once(ai.read_text(),'signal closing()', '''signal closing()
    property string pendingDraft: ""
    property bool startVoice: false''')
s = once(s, 'Qt.callLater(function() { inputArea.forceActiveFocus() })', '''Qt.callLater(function() {
                        if (root.pendingDraft) inputArea.text = root.pendingDraft
                        root.pendingDraft = ""
                        if (root.startVoice && root.opened) speech.start()
                        root.startVoice = false
                        inputArea.forceActiveFocus()
                    })''')
save(ai,s)
