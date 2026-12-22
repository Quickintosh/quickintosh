"""Desktop widget placement grid with a selectable pitch (issue #6).

Runs after tahoe-ui, which gives WidgetState its final placement functions.
Widget dimensions keep deriving from cell and gap; only the positions a drag or
drop snaps to use the selected pitch. Saved positions are never rewritten on
load, so a layout made on the coarse grid stays where it is until moved.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])

def save(name,text):
 p=root/name
 if p.is_symlink():p.unlink()
 elif p.exists():p.chmod(p.stat().st_mode|0o200)
 p.write_text(text)
def edit(name,old,new,count=1):
 s=(root/name).read_text()
 if s.count(old)!=count:raise ValueError(f'{name}: expected {count} anchors for {old[:70]!r}, found {s.count(old)}')
 save(name,s.replace(old,new))
def replace_function(name,signature,new):
 s=(root/name).read_text()
 if s.count(signature)!=1:raise ValueError(f'{name}: expected one {signature!r}')
 start=s.index(signature);start=s.rindex('\n',0,start)+1
 depth=0;i=s.index('{',start)
 while True:
  depth+={'{':1,'}':-1}.get(s[i],0)
  if depth==0:break
  i+=1
 save(name,s[:start]+new.rstrip('\n')+s[i+1:])

state='services/WidgetState.qml'
edit(state,'    property alias allowCtrlFreePlacement:widgetsAdapter.allowCtrlFreePlacement',
     '    property alias allowCtrlFreePlacement:widgetsAdapter.allowCtrlFreePlacement\n    property alias widgetGrid:widgetsAdapter.widgetGrid')
edit(state,'            property bool allowCtrlFreePlacement:true',
     '            property bool allowCtrlFreePlacement:true\n            property string widgetGrid:"fine"')
edit(state,'    readonly property int step: root.cell + root.gap','''    readonly property int step: root.cell + root.gap
    // Positions snap to this pitch in logical pixels. Coarse is the original
    // one-cell grid; every grid shares the same origin.
    readonly property var gridSteps: ({coarse:root.step, fine:16, finer:4})
    readonly property string placementGrid: root.gridSteps[root.widgetGrid] ? root.widgetGrid : "fine"
    readonly property int placementStep: root.gridSteps[root.placementGrid]
    function gridAlign(value) {
        return Math.round(value / root.placementStep) * root.placementStep
    }''')

replace_function(state,'    function collides(list, skipId, x, y, w, h) {','''    function obstacles(list, skipId) {
        const rects = []
        if (root.avoidDesktopIcons && typeof DesktopFiles !== "undefined") {
            for (const icon of DesktopFiles.layout || [])
                rects.push({x:icon.x - root.desktopOffsetX, y:icon.y - root.desktopOffsetY, w:icon.w, h:icon.h})
        }
        for (const o of list) {
            if (o.id === skipId || o.locked === true) continue
            const d = root.desktopSize(o)
            rects.push({x:root.widgetX(o.x, d.w), y:root.widgetY(o.y, d.h), w:d.w, h:d.h})
        }
        return rects
    }

    function blocked(rects, x, y, w, h, spacing) {
        const s = spacing || 0
        for (const r of rects) {
            if (x < r.x + r.w + s && x + w + s > r.x && y < r.y + r.h + s && y + h + s > r.y) return true
        }
        return false
    }

    function collides(list, skipId, x, y, w, h) {
        return root.blocked(root.obstacles(list, skipId), x, y, w, h)
    }''')

replace_function(state,'    function freeSlot(list, skipId, size) {','''    function freeSlot(list, skipId, size) {
        const d = root.desktopSize(size)
        const rects = root.obstacles(list, skipId)
        // New widgets fill whole cells first, keeping the standard spacing.
        const cols = Math.max(1, Math.floor(root.areaWidth / root.step))
        const rows = Math.max(1, Math.floor(root.areaHeight / root.step))
        for (let c = 0; c < cols; c++) {
            for (let r = 0; r < rows; r++) {
                const x = Math.max(root.widgetLeft, c * root.step), y = r * root.step
                if (x + d.w > root.areaWidth || y + d.h > root.areaHeight) continue
                if (!root.blocked(rects, x, y, d.w, d.h)) return { x: x, y: y }
            }
        }
        // Then any space left between freely arranged widgets.
        return root.nearestFree(list, skipId, size, root.widgetLeft, 0)
    }''')

# The nearest free grid position either keeps the target coordinate of an axis
# or touches an (inflated) obstacle edge or the area bound on it: otherwise one
# grid step towards the target would be free and closer. Testing only those
# candidates is exact and stays fast on a fine grid. Ties keep column order.
replace_function(state,'    function nearestFree(list, skipId, size, x, y) {','''    function nearestFree(list, skipId, size, x, y) {
        const d = root.desktopSize(size), p = root.placementStep
        const rects = root.obstacles(list, skipId)
        const cols = Math.max(1, Math.floor(root.areaWidth / p))
        const rows = Math.max(1, Math.floor(root.areaHeight / p))
        const lastCol = Math.min(cols - 1, Math.floor((root.areaWidth - d.w) / p))
        const lastRow = Math.min(rows - 1, Math.floor((root.areaHeight - d.h) / p))
        if (lastCol < 0 || lastRow < 0) return { x: root.widgetLeft, y: 0 }
        function axis(target, last, origin, size, extent, low, high, spacing) {
            const positions = new Set()
            const add = index => {
                const at = Math.max(origin, Math.max(0, Math.min(last, index)) * p)
                if (at + size <= extent) positions.add(at)
            }
            add(Math.floor(target / p)); add(Math.ceil(target / p)); add(0); add(last)
            for (const r of rects) {
                add(Math.ceil((high(r) + spacing) / p))
                add(Math.floor((low(r) - spacing - size) / p))
            }
            return Array.from(positions)
        }
        for (const spacing of [root.gap, 0]) {
            const xs = axis(x, lastCol, root.widgetLeft, d.w, root.areaWidth, r => r.x, r => r.x + r.w, spacing)
            const ys = axis(y, lastRow, 0, d.h, root.areaHeight, r => r.y, r => r.y + r.h, spacing)
            const candidates = []
            for (const cx of xs) {
                for (const cy of ys) candidates.push({ x: cx, y: cy, dist: (cx - x) * (cx - x) + (cy - y) * (cy - y) })
            }
            candidates.sort((a, b) => a.dist - b.dist || a.x - b.x || a.y - b.y)
            for (const c of candidates) {
                if (!root.blocked(rects, c.x, c.y, d.w, d.h, spacing)) return { x: c.x, y: c.y }
            }
        }
        return { x: root.widgetLeft, y: 0 }
    }''')

# Drops (snap) and moves use the selected pitch instead of whole cells.
edit(state,'Math.round(x / root.step) * root.step','root.gridAlign(x)',2)
edit(state,'Math.round(y / root.step) * root.step','root.gridAlign(y)',2)
text=(root/state).read_text()
if text.count('root.step')!=5:raise ValueError(f'{state}: unexpected cell-step placement left ({text.count("root.step")})')

# The gallery drag preview shows where a Control drop really lands, computing
# the target once per pointer move.
layer='ui/desktop/DesktopLayer.qml'
snap='WidgetState.snap(dragSpec,dragSpec.x-WidgetState.desktopSize(dragSpec).w/2,dragSpec.y-WidgetState.desktopSize(dragSpec).h/2)'
edit(layer,'                readonly property var dragSpec:WidgetState.galleryDrag\n',
     '                readonly property var dragSpec:WidgetState.galleryDrag\n'
     '                readonly property var target:dragSpec ? '+snap[:-1]+',!!dragSpec.free):null\n')
edit(layer,'                x:dragSpec ? '+snap+'.x:0\n                y:dragSpec ? '+snap+'.y:0\n',
     '                x:target ? target.x:0\n                y:target ? target.y:0\n')
