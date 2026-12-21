"""Install the dedicated clipboard after focus, glass and Settings adapters."""
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent
spot = root/'ui/topbar/statusarea/spotlight'


def save(path, text):
    path.chmod(path.stat().st_mode | 0o200)
    path.write_text(text)


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Clipboard integration anchor {old!r} occurs {text.count(old)} times')
    return text.replace(old, new)


def section(text, first, last, replacement):
    a = text.index(first)
    b = text.index(last, a)
    return text[:a] + replacement + text[b:]


for source in here.glob('*.qml'):
    directory = root/'components' if source.stem == 'ClipboardClear' else spot
    (directory/source.name).write_text(source.read_text().replace('@PYTHON@', sys.executable))
    module = directory/'qmldir'
    save(module, module.read_text() + f'\n{source.stem} {source.name}\n')
shutil.copytree(here/'icons', spot/'icons', dirs_exist_ok=True)

path = root/'services/ShellConfig.qml'
anchor = 'property JsonObject clipboard: JsonObject {'
save(path, once(path.read_text(), anchor, anchor + '''
                    property bool enabled: true
                    property int retentionMinutes: 480'''))

path = spot/'SpotlightWindow.qml'
s = path.read_text()
s = section(s, '    readonly property string clipDir:', '        var lensScript =', '''
    ClipboardHistory {
        id: clipboardStore
        launcherOpen: root.opened
        presented: root.opened && spotlightLoader.item?.clipboardMode === true
        onCloseForPaste: spotlightLoader.item?.closeGracefully()
    }

    Component.onCompleted: {
        if (ShellConfig.ready) root.refreshWallpaperList()
''')
s = section(s, '        var textB64 ', '    readonly property var systemActions:', r'''
        clipScriptWriteProc.command = ["bash", "-c",
            "mkdir -p ~/.cache/quickshell && echo " + root.toBase64(lensScript) +
            " | base64 -d > ~/.cache/quickshell/spotlight_lens.sh && chmod +x ~/.cache/quickshell/spotlight_lens.sh"]
        clipScriptWriteProc.running = true
    }
    Process { id: clipScriptWriteProc }

''')
s = once(s, '            root.refreshClipHistory()\n', '')
s = once(s, 'cmd: "rm -rf ~/.cache/quickshell/spotlight_clip/*"', 'clearClipboard: true')
s = once(s, 'case "clipboard": return review + "clipboard.png"', 'case "clipboard": return Qt.resolvedUrl("icons/files.png")')
s = once(s, '                property var    clipAnswers:    []',
         '                readonly property bool clipboardMode: selectedAction === "clipboard"')
s = once(s, 'if (action === "clipboard") return win.clipAnswers', 'if (action === "clipboard") return []')
s = once(s, '                    clipAnswers      = []\n', '')
s = once(s, 'if (action === "clipboard") { searchField.text="";root.refreshClipHistory(); win.refreshClipboard(searchField.text) }',
         '''if (action === "clipboard") {
                        searchField.text = ""
                        clipboardPanel.begin()
                    } else searchField.forceActiveFocus()''')
s = section(s, '                function refreshClipboardIfVisible()', '                property string shellOutput:', '''
                function focusInput() {
                    if (win.clipboardMode) clipboardPanel.focusSearch()
                    else searchField.forceActiveFocus()
                }

''')
s = once(s, '                    searchField.forceActiveFocus()\n                    showAnim.start()',
         '                    win.focusInput()\n                    showAnim.start()')
s = once(s, 'if(root.opened && !win.closing)searchField.forceActiveFocus()', 'if(root.opened && !win.closing)win.focusInput()')
s = once(s, 'enabled:root.opened && !win.closing && !searchField.hasPreedit', 'enabled:root.opened && !win.closing && !win.clipboardMode && !searchField.hasPreedit')
s = once(s, 'if (win.selectedAction === "clipboard") { win.refreshClipboard(""); return }',
         'if (win.clipboardMode) return')
s = once(s, 'if (win.selectedAction === "clipboard") win.refreshClipboard(t)', 'if (win.clipboardMode) return')
s = once(s, 'width: (win.gridMode || win.showingShellOutput)', 'width: win.clipboardMode ? Math.min(480, win.width - 24) : (win.gridMode || win.showingShellOutput)')
s = once(s, 'enabled:root.opened && !win.gridMode;', 'enabled:root.opened && !win.gridMode && !win.clipboardMode;')
s = once(s, 'implicitHeight: panelCol.implicitHeight + 8', 'implicitHeight: win.clipboardMode ? clipboardPanel.implicitHeight : panelCol.implicitHeight + 8')
s = once(s, 'radius: 30; transparent: true;', 'radius: win.clipboardMode ? 21 : 30; transparent: true;')
s = once(s, 'anchors.topMargin:        200', 'anchors.topMargin: win.clipboardMode ? Math.max(36, Math.min(200, win.height - height - 16)) : 200')
s = once(s, '                    MouseArea {\n                        anchors.fill: parent\n                        hoverEnabled: true',
         '''                    ClipboardPanel {
                        id: clipboardPanel
                        visible: win.clipboardMode
                        anchors.fill: parent
                        store: clipboardStore
                        onDismiss: win.closeGracefully()
                        onCategory: name => win.clickAction(name)
                    }
                    MouseArea {
                        visible: !win.clipboardMode
                        anchors.fill: parent
                        hoverEnabled: true''')
s = once(s, '                                    onItemClicked:    function(data) {',
         '''                                    onItemClicked:    function(data) {
                                        if (data.clearClipboard) {
                                            win.clickAction("clipboard")
                                            clipboardPanel.request("clear")
                                            return
                                        }''')
s = once(s, 'visible: btn.action === "applications"', 'visible: btn.action === "applications" || btn.action === "clipboard"')
s = once(s, 'source: LayeredIcons.appsSymbol', 'source: btn.action === "clipboard" ? "icons/files.png" : LayeredIcons.appsSymbol')
s = once(s, 'layer.enabled: !LayeredIcons.customApps', 'layer.enabled: btn.action === "clipboard" || !LayeredIcons.customApps')
s = once(s, 'iconSrc:Qt.resolvedUrl(Quickshell.shellDir+"/assets/icons/spotlight/clipboard.svg")', 'iconSrc:""')
save(path, s)

path = spot/'SpotlightResults.qml'
s = path.read_text()
a = s.index('            } else if (row.modelData.clipImage) {')
b = s.index('            } else if (row.modelData.', s.index('} else if (row.modelData.clipFile)', a) + 1)
save(path, s[:a]+'''            } else if (row.modelData.clearClipboard) {
                root.itemClicked(row.modelData)
'''+s[b:])

path = root/'ui/settings/pages/SpotlightPage.qml'
s = 'import Quickshell\nimport Quickshell.Io\n' + path.read_text()
anchor = '            checked: ShellConfig.options.spotlight.clipboard.enableText'
a = s.rindex('        ConfigSwitch {', 0, s.index(anchor))
s = s[:a]+'''        ConfigSwitch {
            Layout.fillWidth: true
            text: I18n.tr("Clipboard history")
            checked: ShellConfig.options.spotlight.clipboard.enabled
            onToggled: value => ShellConfig.options.spotlight.clipboard.enabled = value
        }
        SettingsRow {
            label: I18n.tr("Keep history for")
            kind: "choice"
            choices: ["30 minutes", "8 hours", "7 days"]
            selection: [30, 480, 10080].indexOf(ShellConfig.options.spotlight.clipboard.retentionMinutes)
            onPicked: index => ShellConfig.options.spotlight.clipboard.retentionMinutes = [30, 480, 10080][index]
        }
        TahoeButton {
            Layout.alignment: Qt.AlignRight
            text: I18n.tr("Clear History", "clipboard")
            onClicked: { clearDialog.parent = root.Overlay.overlay; clearDialog.open() }
            ClipboardClear { id: clearDialog; onConfirmed: clearProcess.running = true }
            Process {
                id: clearProcess
                command: ["@PYTHON@", Quickshell.shellPath("tools/clipboard-history.py"), "clear"]
                onExited: code => {
                    if (code) Quickshell.execDetached(["notify-send", I18n.tr("Clipboard"), I18n.tr("Couldn't update clipboard history.")])
                }
            }
        }
'''.replace('@PYTHON@', sys.executable)+s[a:]
save(path, s)
