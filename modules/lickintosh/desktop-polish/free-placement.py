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
edit(name,'if (saved[j].col < 0 || saved[j].row < 0 || saved[j].col >= stage.iconCols || saved[j].row >= stage.iconRows) return', '''if (saved[j].col < 0 || saved[j].row < 0) return
                        ''')
edit(name,'                        var key = saved[j].col + "," + saved[j].row','''                        const stored=WidgetState.snapDesktopIcons ? {col:Math.min(stage.iconCols-1,Math.round(saved[j].col)),row:Math.min(stage.iconRows-1,Math.round(saved[j].row))}: {col:Math.max(0,Math.min((stage.width-stage.iconPad*2-stage.iconW)/stage.iconW,saved[j].col)),row:Math.max(0,Math.min((stage.height-stage.iconPad*2-stage.iconH)/stage.iconH,saved[j].row))}
                        var key = stored.col + "," + stored.row''')
edit(name,'result[name] = { col: saved[j].col, row: saved[j].row }','result[name] = { col: stored.col, row: stored.row }')
edit(name,'                        if (taken[key]) return','                        if (WidgetState.snapDesktopIcons && taken[key]) return')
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
