"""Free desktop icon placement; persist fractional grid coordinates compatibly."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(name,old,new):
 p=root/name;s=p.read_text();assert old in s,(name,old[:60]);s=s.replace(old,new,1)
 if p.is_symlink():p.unlink()
 else:p.chmod(p.stat().st_mode|0o200)
 p.write_text(s)
edit('services/WidgetState.qml','    property alias iconPositions:', '    property alias snapDesktopIcons:widgetsAdapter.snapDesktopIcons\n    property alias iconPositions:')
edit('services/WidgetState.qml','            property list<var> iconPositions:', '            property bool snapDesktopIcons:true\n            property list<var> iconPositions:')
# Rename must preserve fractional coordinates as well.
edit('services/DesktopFiles.qml','{ label: "Sort By", children: [', '''{label:"Snap to Grid",action:"desktop-snap",checkable:true,checked:WidgetState.snapDesktopIcons},
            { label: "Sort By", children: [''')
edit('services/DesktopFiles.qml','        if (action === "new-folder")', '''        if(action==="desktop-snap"){WidgetState.snapDesktopIcons=!WidgetState.snapDesktopIcons;return}
        if (action === "new-folder")''')
name='ui/desktop/DesktopLayer.qml'
edit(name,'            anchors.rightMargin: 16','            anchors.rightMargin: 4')
edit(name,'            property var iconCells: ({})','''            Connections{target:WidgetState;function onSnapDesktopIconsChanged(){stage.relayout()}}
            property var iconCells: ({})''')
edit(name,'                var target = stage.cellFromCenter(centerX, centerY)','''                if(!WidgetState.snapDesktopIcons){
                    const origin=stage.iconCells[name],result={}
                    const dx=(stage.cellX(origin.col)+stage.iconW/2-centerX)/stage.iconW
                    const dy=(centerY-stage.cellY(origin.row)-stage.iconH/2)/stage.iconH
                    for(const member of group){const from=stage.iconCells[member];result[member]={col:Math.max(0,Math.min((stage.width-stage.iconPad*2-stage.iconW)/stage.iconW,from.col+dx)),row:Math.max(0,Math.min((stage.height-stage.iconPad*2-stage.iconH)/stage.iconH,from.row+dy))}}
                    return result
                }
                var target = stage.cellFromCenter(centerX, centerY)''')
# Full stage dimensions change when the output/workarea changes.
edit(name,'            onWidthChanged: stage.publishLayout()','            onWidthChanged: {stage.relayout();stage.publishLayout()}')
edit(name,'            onHeightChanged: stage.publishLayout()','            onHeightChanged: {stage.relayout();stage.publishLayout()}')
# Use one translation for the entire selection: clamping members separately
# compresses their spacing whenever the group crosses a display edge.
edit(name,'''                    const dx=(stage.cellX(origin.col)+stage.iconW/2-centerX)/stage.iconW
                    const dy=(centerY-stage.cellY(origin.row)-stage.iconH/2)/stage.iconH
                    for(const member of group){const from=stage.iconCells[member];result[member]={col:Math.max(0,Math.min((stage.width-stage.iconPad*2-stage.iconW)/stage.iconW,from.col+dx)),row:Math.max(0,Math.min((stage.height-stage.iconPad*2-stage.iconH)/stage.iconH,from.row+dy))}}''', '''                    let dx=(stage.cellX(origin.col)+stage.iconW/2-centerX)/stage.iconStepX
                    let dy=(centerY-stage.cellY(origin.row)-stage.iconH/2)/stage.iconStepY
                    let minCol=Infinity,maxCol=-Infinity,minRow=Infinity,maxRow=-Infinity
                    for(const member of group){const from=stage.iconCells[member];minCol=Math.min(minCol,from.col);maxCol=Math.max(maxCol,from.col);minRow=Math.min(minRow,from.row);maxRow=Math.max(maxRow,from.row)}
                    dx=Math.max(-minCol,Math.min(stage.iconCols-1-maxCol,dx))
                    dy=Math.max(-minRow,Math.min(stage.iconRows-1-maxRow,dy))
                    for(const member of group){const from=stage.iconCells[member];result[member]={col:from.col+dx,row:from.row+dy}}''')
# Spread the grid evenly across the full usable width/height instead of losing
# the remainder on the left/bottom. Free and snapped coordinates share a basis.
edit(name,'            anchors.leftMargin: WidgetState.desktopOffsetX','            anchors.leftMargin: 4')
edit(name,'            readonly property int iconCols: Math.max(1, Math.floor((stage.width - stage.iconPad * 2) / stage.iconW))','''            readonly property int iconCols: Math.max(1, Math.ceil((stage.width - stage.iconPad * 2) / stage.iconW))
            readonly property real iconStepX: Math.max(1,(stage.width-stage.iconPad*2-stage.iconW)/Math.max(1,stage.iconCols-1))
            readonly property real iconStepY: Math.max(1,(stage.height-stage.iconPad*2-stage.iconH)/Math.max(1,stage.iconRows-1))''')
edit(name,'            readonly property int iconRows: Math.max(1, Math.floor((stage.height - stage.iconPad * 2) / stage.iconH))','            readonly property int iconRows: Math.max(1, Math.ceil((stage.height - stage.iconPad * 2) / stage.iconH))')
edit(name,'return stage.width - stage.iconPad - (col + 1) * stage.iconW','return stage.width-stage.iconPad-stage.iconW-col*stage.iconStepX')
edit(name,'return stage.iconPad + row * stage.iconH','return stage.iconPad+row*stage.iconStepY')
edit(name,'Math.round((stage.width - stage.iconPad - centerX) / stage.iconW - 0.5)','Math.round((stage.width-stage.iconPad-stage.iconW/2-centerX)/stage.iconStepX)')
edit(name,'Math.round((centerY - stage.iconPad - stage.iconH / 2) / stage.iconH)','Math.round((centerY-stage.iconPad-stage.iconH/2)/stage.iconStepY)')

# Desktop label typography: native outline darkens every glyph edge. Keep SF Pro
# and use a single subtle shadow with resolution-independent glyph rendering.
name='ui/desktop/DesktopIcon.qml'
edit(name,'        style: Text.Outline','        style: Text.Raised')
edit(name,'        styleColor: Qt.rgba(0, 0, 0, 0.55)','        styleColor: Qt.rgba(0, 0, 0, 0.65)')
edit(name,'        font.pixelSize: 12','        font.pixelSize: 12\n        font.weight: Font.Medium')
edit(name,'        renderType: Text.NativeRendering','        renderType: Text.QtRendering')

# Rename uses the label's exact width/alignment and an opaque native-style field.
name='ui/desktop/DesktopIcon.qml'
edit(name,'        visible: root.selected','        visible: root.selected && !root.editing && !DockDrag.desktopDragging')
edit(name,'        anchors.topMargin: 2\n        anchors.left: parent.left\n        anchors.right: parent.right\n        height: 22','        anchors.topMargin: 2\n        anchors.horizontalCenter:parent.horizontalCenter\n        width:Math.min(root.width,Math.max(64,renameInput.contentWidth+12))\n        height:22')
edit(name,'        radius: 6\n        color: "#59000000"','        radius:4\n        color:Theme.isLight ? "#f7f7fa":"#303033"')
edit(name,'        border.color: "#60ffffff"','        border.color:"#3985ef"')
edit(name,'            color: "#ffffff"\n            selectionColor: "#a35cf0"','            color:Theme.isLight ? "#202124":"#f5f5f7"\n            horizontalAlignment:TextInput.AlignHCenter\n            selectionColor:"#3478f6"')

# A removal can emit rowsRemoved, countChanged and modelReset together.
name='ui/desktop/DesktopLayer.qml'
for event in ('CountChanged','ModelReset','RowsInserted','RowsRemoved'):
 edit(name,'function on'+event+'() { stage.relayout() }','function on'+event+'() { Qt.callLater(stage.relayout) }')
layer=(root/name).read_text()
start=layer.index('                var saved = WidgetState.iconPositions')
end=layer.index('                stage.iconCells = result',start)
edit(name,layer[start:end],'''                stage.previewTarget = ""
                const saved = new Map()
                for (const position of WidgetState.iconPositions) {
                    if (!saved.has(position.name)) saved.set(position.name, position)
                }
                const snap = WidgetState.snapDesktopIcons
                const taken = new Set()
                const result = Object.create(null)
                for (const name of names) {
                    const p = saved.get(name)
                    if (!p || p.col < 0 || p.row < 0) continue
                    const col = Math.min(stage.iconCols-1, snap ? Math.round(p.col) : p.col)
                    const row = Math.min(stage.iconRows-1, snap ? Math.round(p.row) : p.row)
                    const key = col + "," + row
                    if (snap && taken.has(key)) continue
                    taken.add(key)
                    result[name] = {col, row}
                }
                // Walk empty slots once, preserving the original column order.
                const rows = Math.max(1,stage.iconRows)
                let next = 0
                for (const name of names) {
                    if (result[name]) continue
                    while (taken.has(Math.floor(next/rows) + "," + next%rows)) ++next
                    result[name] = {col:Math.floor(next/rows), row:next%rows}
                    ++next
                }
''')
edit(name,'            property bool groupDragging: false','''            property bool groupDragging: false
            property string previewTarget: ""
            function updatePreview(name, x, y) {
                // In free mode selected icons follow groupDX/Y directly.
                if (!WidgetState.snapDesktopIcons) return
                const target = stage.cellFromCenter(x,y)
                const key = target.col + "," + target.row + ":" + name
                if (stage.previewTarget === key) return
                stage.previewTarget = key
                stage.preview = stage.computeDrop(name,x,y)
            }''')
edit(name,'stage.preview = stage.computeDrop(icon.fileName,','stage.updatePreview(icon.fileName,')
edit(name,'                stage.preview = ({})','                stage.previewTarget = ""\n                stage.preview = ({})')
