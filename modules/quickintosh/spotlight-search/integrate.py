from pathlib import Path
import sys
root=Path(sys.argv[1]);here=Path(__file__).parent;p=root/'ui/topbar/statusarea/spotlight/SpotlightWindow.qml';s=p.read_text();s='import "Search.js" as FileSearch\n'+s
s=s.replace('readonly property var lowercaseFileIndex: root.fileIndex.map(function(path) { return path.toLowerCase() })','readonly property var searchableFileIndex:FileSearch.indexPaths(root.fileIndex)')
a=s.index('    function searchIndex(query, limit) {');z=s.index('\n    property bool _spotlightLoaded:',a)
s=s[:a]+'''    function searchIndex(query, limit) {
        return FileSearch.search(root.searchableFileIndex,query,limit)
    }
'''+s[z:]
p.chmod(p.stat().st_mode|0o200);p.write_text(s);(p.parent/'Search.js').write_text((here/'Search.js').read_text())

# Icon ends at 14+24=38px. A 12px gap puts the input at 50px;
# the empty placeholder starts 2px after that origin, at 52px.
p=root/'ui/topbar/statusarea/spotlight/SpotlightWindow.qml';s=p.read_text()
s=s.replace('id: searchField\n', 'id: searchField\n                                    leftPadding:0;rightPadding:0\n')
s=s.replace('anchors.leftMargin:     48\n', 'anchors.leftMargin:     52\n')
s=s.replace('anchors.leftMargin:  48\n', 'anchors.leftMargin:  50\n')
# One texture owns the search glyph. A VectorImage with an empty URL can
# retain its previous scene node even after a category has been cleared.
start = s.index('                                VectorImage {\n', s.index('Layout.preferredHeight: 56\n', s.index('id: bgPanel')))
end = s.index('\n                                Text {', start)
assert 'return b + "search.svg"' in s[start:end] and s[start:end].count('VectorImage {') == 1
s = s[:start] + '''                                Image {
                                    id: searchIcon
                                    objectName: "spotlight-search-icon"
                                    readonly property string category: searchField.text.startsWith(">") ? "actions" : win.selectedAction
                                    readonly property bool apps: category === "applications"
                                    anchors.verticalCenter: parent.verticalCenter
                                    anchors.left: parent.left
                                    anchors.leftMargin: 26 - width / 2
                                    width: apps ? 18 : 24
                                    height: width
                                    source: {
                                        const review = Quickshell.shellDir + "/island-shelf/icons/review/"
                                        switch (category) {
                                        case "applications": return LayeredIcons.appsSymbol
                                        case "files": return review + "folder.png"
                                        case "actions": return review + "layers.png"
                                        case "clipboard": return review + "clipboard.png"
                                        default: return Quickshell.shellDir + "/assets/control-gallery/search.png"
                                        }
                                    }
                                    fillMode: Image.PreserveAspectFit
                                    smooth: true
                                    mipmap: true
                                    sourceSize: apps ? Qt.size(192,192) : Qt.size(0,0)
                                    layer.enabled: !apps || !LayeredIcons.customApps
                                    layer.smooth: true
                                    layer.mipmap: apps
                                    layer.textureSize: apps ? Qt.size(96,96) : Qt.size(0,0)
                                    layer.effect: MultiEffect { colorization: 1; colorizationColor: Qt.rgba(root.textColor.r, root.textColor.g, root.textColor.b, 0.5) }
                                }
''' + s[end:]

# TextField's laid-out content includes spacing, combining marks and the
# off-screen part of scrolled input. Keep Tab independent of hint visibility.
def replace_once(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new, 1)


replace_once('visible:        searchField.text === ""', '''id: searchPlaceholder
                                    visible: searchField.text === "" && !searchField.hasPreedit''')
start = s.index('                                TextMetrics {\n                                    id:   typedMetrics')
end = s.index('                                Text {', start)
s = s[:start] + s[end:]
replace_once('x: 48 + typedMetrics.width + 2', '''id: completionHint
                                    x: searchField.textEnd + 2''')
replace_once('visible: text !== "" && searchField.activeFocus',
             'visible: text !== "" && searchField.fitsAnnotation(x, implicitWidth)')
replace_once('x: 48 + typedMetrics.width + 10', 'x: searchField.textEnd + 10')
replace_once('win.topHitLabel !== "" && searchField.activeFocus',
             'win.topHitLabel !== "" && searchField.fitsAnnotation(x, width)')
replace_once('id: searchField\n', '''id: searchField
                                    readonly property bool hasPreedit: inputMethodComposing || preeditText.length > 0
                                    readonly property real textEnd: x + leftPadding + Math.ceil(contentWidth)
                                    function fitsAnnotation(start, extent) {
                                        return activeFocus && !hasPreedit && start + Math.ceil(extent) <= x + width - rightPadding
                                    }
''')
replace_once('Keys.onPressed: function(event) {\n                                        if (event.key === Qt.Key_Escape)',
             '''Keys.onPressed: function(event) {
                                        if (searchField.hasPreedit) { event.accepted = false; return }
                                        if (event.key === Qt.Key_Escape)''')
p.write_text(s)

# Replace Qt's unstyled native edit popup only for this launcher's search field.
# Right-button handling leaves normal selection, IME and keyboard shortcuts intact.
anchor='                                    id: searchField\n'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''                                    objectName:'launcher-search-field'
                                    SearchEditMenu{id:searchEditMenu;field:searchField;parent:Overlay.overlay}
                                    MouseArea{anchors.fill:parent;acceptedButtons:Qt.RightButton;onPressed:event=>searchEditMenu.openAt(searchField,event.x,event.y)}
''',1)
p.write_text(s)
(p.parent/'SearchEditMenu.qml').write_text((here/'SearchEditMenu.qml').read_text())
directory=p.parent/'qmldir'
directory.chmod(directory.stat().st_mode|0o200)
directory.write_text(directory.read_text()+'\nSearchEditMenu SearchEditMenu.qml\n')

# Both modes expose a small prefix and use different usage priorities.
s = 'import "ApplicationSearch.js" as ApplicationSearch\n' + p.read_text()
for prefix, limit, arguments in [
    ("? DesktopEntries.applications.values\n", 5, "tl, root.appUsage"),
    ("return DesktopEntries.applications.values\n", 12, "t.toLowerCase(), null"),
]:
    start = s.index(prefix) + prefix.index("DesktopEntries")
    end = s.index(f".slice(0, {limit})", start) + len(f".slice(0, {limit})")
    assert s[start:end].count(".filter(") == s[start:end].count(".sort(") == 1
    s = s[:start] + f"ApplicationSearch.matches(DesktopEntries.applications.values, {arguments}, {limit})" + s[end:]
p.write_text(s)
(p.parent / "ApplicationSearch.js").write_text((here / "ApplicationSearch.js").read_text())
