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
s=s.replace('x: 48 + typedMetrics.width +', 'x: searchField.x + searchField.leftPadding + typedMetrics.width +')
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
