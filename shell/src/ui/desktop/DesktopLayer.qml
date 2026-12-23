import qs.startup as Startup
import qs as PadUI
import qs.services as PadServices
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import qs.services
import qs.ui.widgets
import qs.components
import qs.components.glass

Scope {
    id: root
    Connections {
        target: WorkspaceWatcher
        function onChanged() {
            if (WidgetState.galleryZone === "desktop" || WidgetState.resizingId !== "") {
                if (WidgetState.editingZone === "desktop") WidgetState.editingId = ""
                WidgetState.closeGallery()
            }
        }
    }
    Component.onCompleted:{KeepAwake.claimOwner(root);ShelfState.claimStatistics(root)}
    Component.onDestruction:{KeepAwake.releaseOwner(root);ShelfState.releaseStatistics(root)}

    PanelWindow {
    visible: !Startup.Gate.pending

        id: win
        Shortcut{sequence:"Escape";context:Qt.ApplicationShortcut;enabled:WidgetState.resizingId!=="";onActivated:WidgetState.resizingId=""}
        mask: DesktopInputMask {output:win.screen}

        screen: Quickshell.screens[0]

        WlrLayershell.namespace: "quickshell:desktop"
        WlrLayershell.layer:GameMode.enabled ? WlrLayer.Bottom:WidgetState.resizingId!=="" || WidgetState.galleryZone==="desktop" ? WlrLayer.Top:WlrLayer.Bottom
        WlrLayershell.keyboardFocus:GameMode.enabled ? WlrKeyboardFocus.None: QuickLookState.returnToDesktop || WidgetState.resizingId!=="" ? WlrKeyboardFocus.Exclusive : DesktopFiles.renaming !== "" || WidgetState.typing ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.OnDemand
        exclusionMode: ExclusionMode.Ignore
        color: "transparent"
        anchors { top: true; right: true; bottom: true; left: true }

        IdleInhibitor {
            window: win
            enabled: KeepAwake.enabled
        }

        GlassBackdrop {
            visible:!GameMode.enabled
            id:desktopWidgetBackdrop; element:"widgets"
            needed:WidgetState.desktop.length>0 || WidgetState.galleryZone!=="" || WidgetState.galleryDrag!==null || WidgetState.resizingId!==""
            Component.onCompleted:WidgetState.desktopBackdrop=desktopWidgetBackdrop
            Component.onDestruction:if(WidgetState.desktopBackdrop===desktopWidgetBackdrop)WidgetState.desktopBackdrop=null
            captureWindows: false
            gateEnabled: false
            showDesktopWidgets: false
        }

        Item {
            id: stage

PadUI.ControllerScope {
        area: "widgets"
        scope: stage
        priority: 11
        active: win.visible && PadServices.Controllers.desktopArea==="widgets"
        onDismissed: { PadServices.Controllers.desktopArea="" }
        handler:code=>{if(code===6){WidgetState.openGallery("desktop");return true}return false}
    }
            visible:!GameMode.enabled
            Connections{target:DesktopFiles;function onDesktopFocusedChanged(){if(DesktopFiles.desktopFocused)stage.forceActiveFocus()}}
            property var pendingFileDrops:({})
            function placeImported(paths,point) {
                const names=paths.map(path=>DesktopFiles.nameOfPath(path));const taken=[];const overrides={}
const skip={}
                for(const name of names)skip[name]=true
                for(const name of names){
                    const col=Math.min(stage.iconCols-1,Math.max(0,Math.round((stage.width-stage.iconPad-point.x)/stage.iconW-.5)))
                    const row=Math.min(stage.iconRows-1,Math.max(0,Math.round((point.y-stage.iconPad-stage.iconH/2)/stage.iconH)))
                    const spot=stage.nearestFreeCell(skip,col,row,taken);taken.push(spot);overrides[name]=spot
                }
                stage.commitCells(overrides);if(paths.length)DesktopFiles.selectMany(paths)
            }
            Connections {
                target:QuickLookState
                function onTransferred(paths,token){
                    const point=stage.pendingFileDrops[token];if(!point)return
                    const next=Object.assign({},stage.pendingFileDrops);delete next[token];stage.pendingFileDrops=next
                    stage.placeImported(paths,point)
                }
                function onTransferFailed(token){const next=Object.assign({},stage.pendingFileDrops);delete next[token];stage.pendingFileDrops=next}
            }
            focus: true
            Connections{target:WidgetState;function onResizingIdChanged(){if(WidgetState.resizingId!=="")Qt.callLater(()=>stage.forceActiveFocus())}}

            Keys.onPressed: function(event) {
                if(!WidgetState.showDesktopIcons){event.accepted=false;return}
                if(DesktopFiles.renaming!=="" || WidgetState.typing){event.accepted=false;return}
                if(event.matches(StandardKey.Copy)){DesktopFiles.copySelection(false);event.accepted=true;return}
                if(event.matches(StandardKey.Cut)){DesktopFiles.copySelection(true);event.accepted=true;return}
                if(event.matches(StandardKey.Paste)){DesktopFiles.pasteSelection();event.accepted=true;return}
                if(event.matches(StandardKey.Undo)){DesktopFiles.undoFiles(false);event.accepted=true;return}
                if(event.matches(StandardKey.Redo)){DesktopFiles.undoFiles(true);event.accepted=true;return}
                if(event.modifiers===Qt.ControlModifier && event.key===Qt.Key_D){DesktopFiles.duplicateSelection();event.accepted=true;return}
                if(event.modifiers===(Qt.ControlModifier|Qt.ShiftModifier) && event.key===Qt.Key_N){DesktopFiles.newFolder();event.accepted=true;return}
                if(event.modifiers===Qt.ControlModifier && event.key===Qt.Key_H){WidgetState.showHidden=!WidgetState.showHidden;event.accepted=true;return}
                if(event.modifiers===Qt.NoModifier && (event.key===Qt.Key_Return || event.key===Qt.Key_Enter)){if(DesktopFiles.selection.length===1)DesktopFiles.renaming=DesktopFiles.selection[0];event.accepted=true;return}
                if(event.modifiers===Qt.ControlModifier && event.key===Qt.Key_O && DesktopFiles.selection.length){for(const path of DesktopFiles.selection)DesktopFiles.open(path,DesktopFiles.nameOfPath(path));event.accepted=true;return}
                if(event.key===Qt.Key_F2 && DesktopFiles.selection.length===1){DesktopFiles.renaming=DesktopFiles.selection[0];event.accepted=true;return}

                if(event.key===Qt.Key_Escape && WidgetState.resizingId!==""){WidgetState.resizingId="";event.accepted=true;return}
                if(event.matches(StandardKey.SelectAll) && DesktopFiles.renaming==="" && !WidgetState.typing){
                    const paths=[]
                    for(let i=0;i<DesktopFiles.model.count;i++)paths.push(DesktopFiles.model.get(i,"filePath"))
                    DesktopFiles.selectMany(paths);event.accepted=true
                }
            }
            Keys.onSpacePressed: function(event) {
                if(DesktopFiles.renaming!=="" || WidgetState.typing || !DesktopFiles.selection.length){event.accepted=false;return}
                let paths=DesktopFiles.selection.slice();let index=0
                if(paths.length===1){const chosen=paths[0];paths=[];for(let i=0;i<DesktopFiles.model.count;i++)paths.push(DesktopFiles.model.get(i,"filePath"));index=Math.max(0,paths.indexOf(chosen))}
                QuickLookState.show(paths,index,"desktop");event.accepted=true
            }
            Keys.onDeletePressed: function(event) {
                if (DesktopFiles.renaming !== "" || WidgetState.typing || DesktopFiles.selection.length === 0) {
                    event.accepted = false
                    return
                }
                DesktopFiles.trashMany(DesktopFiles.selection.slice())
                DesktopFiles.clearSelection()
                event.accepted = true
            }

            Connections {
                target: DesktopFiles
                function onSelectionChanged() {
                    if (DesktopFiles.selection.length > 0 && DesktopFiles.renaming === "" && !WidgetState.typing)
                        {WidgetState.resizingId="";DesktopFiles.desktopFocused=true;stage.forceActiveFocus()}
                }
            }
            anchors.fill: parent
            anchors.topMargin: WidgetState.desktopOffsetY
            anchors.leftMargin: WidgetState.desktopOffsetX
            anchors.rightMargin: 4
            anchors.bottomMargin: 0

            readonly property real iconW: WidgetState.iconSize+WidgetState.iconSpacing
            readonly property real iconH: Math.max(WidgetState.iconSize+WidgetState.iconSpacing+4,WidgetState.iconSize+52)
            readonly property real iconPad: 8
            readonly property int iconCols: Math.max(1, Math.floor((stage.width - stage.iconPad * 2+8) / (stage.iconW+8)))
            readonly property real iconStepX: Math.max(1,(stage.width-stage.iconPad*2-stage.iconW)/Math.max(1,stage.iconCols-1))
            readonly property real iconStepY: Math.max(1,(stage.height-stage.iconPad*2-stage.iconH)/Math.max(1,stage.iconRows-1))
            readonly property int iconRows: Math.max(1, Math.floor((stage.height - stage.iconPad * 2+8) / (stage.iconH+8)))

            onIconWChanged: Qt.callLater(stage.relayout)
            onIconHChanged: Qt.callLater(stage.relayout)
            Connections{target:WidgetState;function onSnapDesktopIconsChanged(){stage.relayout()}}
            property var iconCells: ({})
            property var iconPaths: ({})
            property bool groupDragging: false
            property string previewTarget: ""
            function updatePreview(name, x, y) {
                // In free mode selected icons follow groupDX/Y directly.
                if (!WidgetState.snapDesktopIcons) return
                const target = stage.cellFromCenter(x,y)
                const key = target.col + "," + target.row + ":" + name
                if (stage.previewTarget === key) return
                stage.previewTarget = key
                stage.preview = stage.computeDrop(name,x,y)
            }
            property var preview: ({})
            property real groupDX: 0
            property real groupDY: 0

            function fileNames() {
                var names = []
                for (var i = 0; i < DesktopFiles.model.count; i++) names.push(DesktopFiles.model.get(i, "fileName"))
                return names
            }

            function relayout() {
                var names = stage.fileNames()
                var paths = {}
                for (var n = 0; n < DesktopFiles.model.count; n++) paths[DesktopFiles.model.get(n, "fileName")] = DesktopFiles.model.get(n, "filePath")
                stage.iconPaths = paths
                stage.previewTarget = ""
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
                stage.iconCells = result
            }

            function cellX(col) {
                return stage.width-stage.iconPad-stage.iconW-col*stage.iconStepX
            }

            function cellY(row) {
                return stage.iconPad+row*stage.iconStepY
            }

            function cellFromCenter(centerX, centerY) {
                return {
                    col: Math.min(stage.iconCols - 1, Math.max(0, Math.round((stage.width-stage.iconPad-stage.iconW/2-centerX)/stage.iconStepX))),
                    row: Math.min(stage.iconRows - 1, Math.max(0, Math.round((centerY-stage.iconPad-stage.iconH/2)/stage.iconStepY)))
                }
            }

            function commitCells(overrides) {
                var list = []
                for (var name in stage.iconCells) {
                    var cell = overrides[name] || stage.iconCells[name]
                    list.push({ name: name, col: cell.col, row: cell.row })
                }
                for (var extra in overrides) {
                    if (stage.iconCells[extra] === undefined) list.push({ name: extra, col: overrides[extra].col, row: overrides[extra].row })
                }
                WidgetState.setIconPositions(list)
            }

            function selectedNames() {
                var names = []
                for (var name in stage.iconPaths) {
                    if (DesktopFiles.isSelected(stage.iconPaths[name])) names.push(name)
                }
                return names
            }

            function nearestAvoiding(blocked, col, row) {
                var best = null
                for (var c = 0; c < stage.iconCols; c++) {
                    for (var r = 0; r < stage.iconRows; r++) {
                        if (blocked[c + "," + r]) continue
                        var dist = (c - col) * (c - col) + (r - row) * (r - row)
                        if (best === null || dist < best.dist) best = { col: c, row: r, dist: dist }
                    }
                }
                return best || { col: col, row: row }
            }

            function computeDrop(name, centerX, centerY) {
                var group = stage.selectedNames()
                if (group.indexOf(name) < 0) group = [name]
                var inGroup = {}
                group.forEach(function(member) { inGroup[member] = true })
                var origin = stage.iconCells[name]
                if(!WidgetState.snapDesktopIcons){
                    const origin=stage.iconCells[name],result={}
                    let dx=(stage.cellX(origin.col)+stage.iconW/2-centerX)/stage.iconStepX
                    let dy=(centerY-stage.cellY(origin.row)-stage.iconH/2)/stage.iconStepY
                    let minCol=Infinity,maxCol=-Infinity,minRow=Infinity,maxRow=-Infinity
                    for(const member of group){const from=stage.iconCells[member];minCol=Math.min(minCol,from.col);maxCol=Math.max(maxCol,from.col);minRow=Math.min(minRow,from.row);maxRow=Math.max(maxRow,from.row)}
                    dx=Math.max(-minCol,Math.min(stage.iconCols-1-maxCol,dx))
                    dy=Math.max(-minRow,Math.min(stage.iconRows-1-maxRow,dy))
                    for(const member of group){const from=stage.iconCells[member];result[member]={col:from.col+dx,row:from.row+dy}}
                    return result
                }
                var target = stage.cellFromCenter(centerX, centerY)
                var occupant = {}
                for (var other in stage.iconCells) {
                    if (inGroup[other]) continue
                    occupant[stage.iconCells[other].col + "," + stage.iconCells[other].row] = other
                }
                var claimed = {}
                var overrides = {}
                var displaced = []
                var ordered = [name].concat(group.filter(function(member) { return member !== name }))
                ordered.forEach(function(member) {
                    var from = stage.iconCells[member]
                    var col = member === name ? target.col : Math.min(stage.iconCols - 1, Math.max(0, from.col + target.col - origin.col))
                    var row = member === name ? target.row : Math.min(stage.iconRows - 1, Math.max(0, from.row + target.row - origin.row))
                    var spot = claimed[col + "," + row] ? stage.nearestAvoiding(claimed, col, row) : { col: col, row: row }
                    var key = spot.col + "," + spot.row
                    claimed[key] = true
                    overrides[member] = { col: spot.col, row: spot.row }
                    if (occupant[key] !== undefined) {
                        displaced.push({ name: occupant[key], prefer: from })
                        delete occupant[key]
                    }
                })
                var blocked = {}
                for (var key in claimed) blocked[key] = true
                for (var k in occupant) blocked[k] = true
                displaced.forEach(function(entry) {
                    var home = stage.iconCells[entry.name]
                    var spot = !blocked[entry.prefer.col + "," + entry.prefer.row] ? { col: entry.prefer.col, row: entry.prefer.row } : stage.nearestAvoiding(blocked, home.col, home.row)
                    blocked[spot.col + "," + spot.row] = true
                    overrides[entry.name] = spot
                })
                return overrides
            }

            function dropIcon(name, centerX, centerY) {
                var overrides = stage.computeDrop(name, centerX, centerY)
                stage.commitCells(overrides)
                stage.previewTarget = ""
                stage.preview = ({})
                stage.groupDragging = false
                stage.groupDX = 0
                stage.groupDY = 0
            }

            function nearestFreeCell(skip, col, row, extra) {
                var occupied = {}
                for (var other in stage.iconCells) {
                    if (skip[other]) continue
                    occupied[stage.iconCells[other].col + "," + stage.iconCells[other].row] = true
                }
                for (var k = 0; k < extra.length; k++) occupied[extra[k].col + "," + extra[k].row] = true
                var best = null
                for (var c = 0; c < stage.iconCols; c++) {
                    for (var r = 0; r < stage.iconRows; r++) {
                        if (occupied[c + "," + r]) continue
                        var dist = (c - col) * (c - col) + (r - row) * (r - row)
                        if (best === null || dist < best.dist) best = { col: c, row: r, dist: dist }
                    }
                }
                return best || { col: col, row: row }
            }

            property bool settled: false

            Timer {
                interval: 700
                running: true
                onTriggered: stage.settled = true
            }

            function publishLayout() {
                var out = []
                for (var i = 0; i < DesktopFiles.model.count; i++) {
                    var name = DesktopFiles.model.get(i, "fileName")
                    var cell = stage.iconCells[name]
                    if (cell === undefined) continue
                    out.push({
                        name: name,
                        path: DesktopFiles.model.get(i, "filePath"),
                        isDir: DesktopFiles.model.get(i, "fileIsDir"),
                        x: stage.x + stage.cellX(cell.col),
                        y: stage.y + stage.cellY(cell.row),
                        w: stage.iconW,
                        h: stage.iconH
                    })
                }
                DesktopFiles.layout = out
            }

            onIconCellsChanged: stage.publishLayout()
            onWidthChanged: {stage.relayout();stage.publishLayout()}
            onHeightChanged: {stage.relayout();stage.publishLayout()}
            onXChanged: stage.publishLayout()
            onYChanged: stage.publishLayout()
            Component.onDestruction: DesktopFiles.layout = []

            onIconColsChanged: stage.relayout()
            onIconRowsChanged: stage.relayout()
            Component.onCompleted: stage.relayout()

            Connections {
                target: DesktopFiles.model

                function onCountChanged() { Qt.callLater(stage.relayout) }
                function onModelReset() { Qt.callLater(stage.relayout) }
                function onRowsInserted() { Qt.callLater(stage.relayout) }
                function onRowsRemoved() { Qt.callLater(stage.relayout) }
            }

            Connections {
                target: WidgetState

                function onIconPositionsChanged() { stage.relayout() }
            }

            Binding {
                target: WidgetState
                property: "areaWidth"
                value: stage.width
            }

            Binding {
                target: WidgetState
                property: "areaHeight"
                value: stage.height
            }

            MouseArea {
                id: backdrop

                property real startX: 0
                property real startY: 0
                property var baseSelection: []
                property bool banding: false

                anchors.fill: parent
                acceptedButtons: Qt.LeftButton | Qt.RightButton

                function updateBand(mouse) {
                    var x1 = Math.min(backdrop.startX, mouse.x)
                    var y1 = Math.min(backdrop.startY, mouse.y)
                    var x2 = Math.max(backdrop.startX, mouse.x)
                    var y2 = Math.max(backdrop.startY, mouse.y)
                    band.x = x1
                    band.y = y1
                    band.width = x2 - x1
                    band.height = y2 - y1
                    var picked = backdrop.baseSelection.slice()
                    for (var name in stage.iconCells) {
                        var cell = stage.iconCells[name]
                        var left = stage.cellX(cell.col) + 6
                        var top = stage.cellY(cell.row) + 4
                        var hit = left < x2 && left + stage.iconW - 12 > x1 && top < y2 && top + stage.iconH - 8 > y1
                        var path = stage.iconPaths[name]
                        if (hit && picked.indexOf(path) < 0) picked.push(path)
                    }
                    DesktopFiles.selectMany(picked)
                }

onWheel: function(event) {
            if(!(event.modifiers & Qt.ControlModifier)){event.accepted=false;return}
            const delta=event.angleDelta.y || event.pixelDelta.y
            if(delta){WidgetState.resizeDesktopIcons(WidgetState.iconSize+(delta>0 ? 4:-4));event.accepted=true}
        }
                        onPressed: function(mouse) {
                    {WidgetState.resizingId="";DesktopFiles.desktopFocused=true;stage.forceActiveFocus()}
                    DesktopFiles.renaming = ""
                    if (mouse.button === Qt.RightButton) {
                        DesktopFiles.clearSelection()
                        menu.target = { kind: "desktop" }
                        menu.openAt(mouse.x + stage.x, mouse.y + stage.y, DesktopFiles.desktopMenu())
                        return
                    }
                    backdrop.startX = mouse.x
                    backdrop.startY = mouse.y
                    backdrop.baseSelection = (mouse.modifiers & Qt.ControlModifier) ? DesktopFiles.selection.slice() : []
                    if (!(mouse.modifiers & Qt.ControlModifier)) DesktopFiles.clearSelection()
                }
                onPositionChanged: function(mouse) {
                    if (!pressed || pressedButtons !== Qt.LeftButton) return
                    if (!backdrop.banding && Math.abs(mouse.x - backdrop.startX) + Math.abs(mouse.y - backdrop.startY) < 6) return
                    backdrop.banding = true
                    backdrop.updateBand(mouse)
                }
                onReleased: backdrop.banding = false
            }

            Repeater {
                model: WidgetState.showDesktopIcons && (!SettingsPreferences.stageManager.enabled || SettingsPreferences.stageManager.desktopItems) ? DesktopFiles.model:null

                delegate: DesktopIcon {
                    id: icon

                    required property var fileSize
                    previewVersion:String(fileSize)+":"+String(fileModified)
                    required property var fileModified

                    readonly property var shownCell: (!icon.selected && stage.preview[icon.fileName]) ? stage.preview[icon.fileName] : (stage.iconCells[icon.fileName] || ({ col: 0, row: 0 }))

                    cellX: stage.cellX(icon.shownCell.col)
                    cellY: stage.cellY(icon.shownCell.row)
                    cellWidth: stage.iconW
                    cellHeight: stage.iconH
                    instant: icon.selected && stage.groupDragging
                    animate: stage.settled && !WidgetState.desktopResizing
                    followX: icon.selected && !icon.dragActive && stage.groupDragging ? stage.groupDX : 0
                    followY: icon.selected && !icon.dragActive && stage.groupDragging ? stage.groupDY : 0

                    onDragMoved: function(dx, dy) {
                        stage.groupDragging = true
                        stage.groupDX = dx
                        stage.groupDY = dy
                        stage.updatePreview(icon.fileName, icon.cellX + dx + icon.width / 2, icon.cellY + dy + icon.height / 2)
                    }
                    onDropped: function(centerX, centerY) { stage.dropIcon(icon.fileName, centerX, centerY) }
                    onContextRequested: function(x, y) {
                        if (!icon.selected) DesktopFiles.selectOnly(icon.filePath)
                        menu.target = {
                            kind: "icon",
                            path: icon.filePath,
                            name: icon.fileName,
                            isDir: icon.fileIsDir,
                            size: icon.fileSize,
                            modified: icon.fileModified
                        }
                        var p = stage.mapToItem(menu, x, y)
                        menu.openAt(p.x, p.y, DesktopFiles.fileMenu(menu.target))
                    }
                }
            }

            Repeater {
                model: ScriptModel {
                    values: WidgetState.desktop
                    objectProp: "id"
                }

                delegate: Item {
                    id: slot

function padContext(){
                menu.target={kind:"widget",id:modelData.id}
                const p=mapToItem(menu,width/2,height/2)
                menu.openAt(p.x,p.y,WidgetState.menuEntries("desktop",spec))
            }
                    property real arrival: 1
                    property point landing
                    property Item flightView:null
                    opacity: flightView ? 0 : 1
                    function finishFlight() {
                        if (flightView) flightView.destroy()
                        flightView=null
                    }
                    Component.onDestruction: finishFlight()
                    property real originX: 0
                    property real originY: 0
                    property real initialScale: 1
                    transform: Translate {
                        x: (1-slot.arrival)*slot.originX
                        y: (1-slot.arrival)*slot.originY
                    }
                    NumberAnimation {
                        id: appear
                        target: slot; property: "arrival"; from: 0; to: 1
                        duration: ShellMotion.duration(460)
                        onFinished: slot.finishFlight()
                        easing.type: Easing.BezierSpline
                        easing.bezierCurve: [0.24,0.05,0.18,1.06,1,1]
                    }
                    Component.onCompleted: {
                        const point=WidgetState.insertOrigins[slot.spec.id]
                        if (!point || !QsWindow.window || point.screen!==QsWindow.window.screen.name) return
                        delete WidgetState.insertOrigins[slot.spec.id]
                        const center=slot.mapToItem(QsWindow.window.contentItem,slot.width/2,slot.height/2)
                        if (appear.duration===0) return
                        landing=center
                        originX=point.x-center.x
                        originY=point.y-center.y
                        initialScale=point.scale || .93
                        if (point.factory && point.overlay)
                            flightView=point.factory.createObject(point.overlay,{ownerSlot:slot})
                        appear.start()
                    }
                    visible:WidgetState.showDesktopWidgets || WidgetState.galleryZone==="desktop"

                    required property var modelData
                    readonly property var spec: WidgetState.entryOf("desktop", slot.modelData.id) || slot.modelData
                    readonly property var dims: WidgetState.desktopSize(slot.spec)

                    property bool resizing:false
                    property real resizeX:0
                    property real resizeY:0
                    property real resizeWidth:0
                    property real resizeHeight:0
                    property bool dragging: false
                    property bool freePlacement:false
                    property real dragDX: 0
                    property real dragDY: 0

                    x: slot.resizing ? slot.resizeX : WidgetState.widgetX(slot.spec.x + slot.dragDX, slot.width)
                    y: slot.resizing ? slot.resizeY : WidgetState.widgetY(slot.spec.y + slot.dragDY, slot.height)
                    z:slot.spec.locked===true ? -1:(slot.dragging || slot.resizing ? 500:20)
                    enabled:slot.spec.locked!==true
                    width:slot.resizing ? slot.resizeWidth:slot.dims.w
                    height:slot.resizing ? slot.resizeHeight:slot.dims.h
                    scale: slot.dragging ? 1.04 : slot.initialScale+(1-slot.initialScale)*slot.arrival

                    Behavior on x {
                        enabled: stage.settled && !slot.dragging && !slot.resizing
                        NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                    }
                    Behavior on y {
                        enabled: stage.settled && !slot.dragging && !slot.resizing
                        NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                    }
                    Behavior on scale {
                        enabled: !appear.running
                        NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                    }

                    MouseArea{anchors.fill:parent;z:-1;acceptedButtons:Qt.LeftButton}
                    WidgetView {
                        id:liveWidget
                        interactionPaused:slot.dragging && RenderingState.options.cacheWidgetDrag
                        desktopWidget:true
                        width:slot.width;height:slot.height
                        widgetData: slot.spec
                    }
                    GalleryAddBadge {
                        objectName:"desktop-remove-"+slot.spec.id
                        visible:WidgetState.galleryZone==="desktop" && !slot.dragging && slot.arrival===1 && slot.scale<=1.001
                        removeOnly:true
                        anchors.leftMargin:-WidgetState.badgeOutset
                        anchors.topMargin:-WidgetState.badgeOutset
                        color:"#303034"
                        border.width:1
                        border.color:"#50ffffff"
                        z:1100
                        added:true
                        hovered:false
                        onActivated:WidgetState.removeWidget("desktop",slot.spec.id)
                    }
                    WidgetResizeHandles{
                        anchors.fill:parent;slot:parent;stage:parent.parent
                        visible:slot.enabled && (WidgetState.galleryZone==='desktop' || WidgetState.resizingId===slot.spec.id || active)
                    }
                    ShaderEffectSource{
                        anchors.fill:parent;sourceItem:liveWidget
                        live:false;hideSource:slot.dragging && RenderingState.options.cacheWidgetDrag;visible:slot.dragging && RenderingState.options.cacheWidgetDrag
                        onVisibleChanged:if(visible)scheduleUpdate()
                    }

                    DragHandler {
                        enabled:!slot.resizing
                        target: null
                        acceptedModifiers:Qt.NoModifier
                        acceptedButtons: Qt.LeftButton
                        onActiveChanged: {
                            if (active) {
                                slot.freePlacement=false
                                slot.dragging = true
                                return
                            }
                            var nx = slot.x
                            var ny = slot.y
                            WidgetState.moveWidget(slot.modelData.id, nx, ny, slot.freePlacement)
                            slot.dragDX = 0
                            slot.dragDY = 0
                            slot.dragging = false
                        }
                        onCentroidChanged: {
                            if (!active) return
                            slot.dragDX = Math.max(-slot.width,Math.min(stage.width,slot.spec.x+centroid.scenePosition.x-centroid.scenePressPosition.x))-slot.spec.x
                            slot.dragDY = Math.max(-slot.height,Math.min(stage.height,slot.spec.y+centroid.scenePosition.y-centroid.scenePressPosition.y))-slot.spec.y
                        }
                    }

                    DragHandler {
                        enabled:!slot.resizing
                        target: null
                        acceptedModifiers:Qt.ControlModifier
                        acceptedButtons: Qt.LeftButton
                        onActiveChanged: {
                            if (active) {
                                slot.freePlacement=true
                                slot.dragging = true
                                return
                            }
                            var nx = slot.x
                            var ny = slot.y
                            WidgetState.moveWidget(slot.modelData.id, nx, ny, slot.freePlacement)
                            slot.dragDX = 0
                            slot.dragDY = 0
                            slot.dragging = false
                        }
                        onCentroidChanged: {
                            if (!active) return
                            slot.dragDX = Math.max(-slot.width,Math.min(stage.width,slot.spec.x+centroid.scenePosition.x-centroid.scenePressPosition.x))-slot.spec.x
                            slot.dragDY = Math.max(-slot.height,Math.min(stage.height,slot.spec.y+centroid.scenePosition.y-centroid.scenePressPosition.y))-slot.spec.y
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        acceptedButtons: Qt.RightButton
                        onPressed: function(mouse) {
                            menu.target = { kind: "widget", id: slot.modelData.id }
                            var p = mapToItem(menu, mouse.x, mouse.y)
                            menu.openAt(p.x, p.y, WidgetState.menuEntries("desktop", slot.spec))
                        }
                    }
                }
            }

            Rectangle {
                id: band
                visible: backdrop.banding
                color: Qt.rgba(Theme.accent.r,Theme.accent.g,Theme.accent.b,0.18)
                border.width: 1
                border.color: Qt.rgba(Theme.accent.r,Theme.accent.g,Theme.accent.b,0.75)
                radius: 3
                z: 50
            }

            Rectangle {
                id: dropGuide
                property var shape: null
                property real gx: 0
                property real gy: 0
                property bool active: false
                x: dropGuide.gx
                y: dropGuide.gy
                width: dropGuide.shape ? dropGuide.shape.w : 0
                height: dropGuide.shape ? dropGuide.shape.h : 0
                radius: 22
                color: Qt.rgba(Theme.accent.r,Theme.accent.g,Theme.accent.b,0.18)
                border.width: 2
                border.color: Qt.rgba(Theme.accent.r,Theme.accent.g,Theme.accent.b,0.75)
                opacity: dropGuide.active ? 1 : 0
                visible: opacity > 0
                Behavior on x {
                    enabled: dropGuide.opacity > 0.5
                    NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                }
                Behavior on y {
                    enabled: dropGuide.opacity > 0.5
                    NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                }
                Behavior on opacity {
                    NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                }
            }

            DropArea {
                anchors.fill: parent
                keys: ["text/uri-list"]

                onEntered: function(drag) {
                    drag.accepted = drag.hasUrls
                }
                onDropped: function(drop) {
                    if(!drop.hasUrls)return
                    const operation=DesktopFiles.dropOperation(drop)
                    if(!operation){drop.accepted=false;return}
                    if(drop.formats.indexOf("application/x-quickintosh-desktop")!==-1 && operation==='move' && DesktopFiles.selection.length){
                        stage.dropIcon(DesktopFiles.nameOfPath(DesktopFiles.selection[0]),drop.x,drop.y)
                        drop.accept(Qt.MoveAction);return
                    }
                    const token=DesktopFiles.importUrls(drop.urls,operation)
                    const next=Object.assign({},stage.pendingFileDrops);next[token]={x:drop.x,y:drop.y}
stage.pendingFileDrops=next
                    drop.accept(operation==="move" ? Qt.MoveAction:operation==="link" ? Qt.LinkAction:Qt.CopyAction)
                }
            }

            Item{
                readonly property var dragSpec:WidgetState.galleryDrag
                readonly property var target:dragSpec ? WidgetState.snap(dragSpec,dragSpec.x-WidgetState.desktopSize(dragSpec).w/2,dragSpec.y-WidgetState.desktopSize(dragSpec).h/2,!!dragSpec.free):null
                visible:!!dragSpec && dragSpec.outside && dragSpec.screen===win.screen.name
                x:target ? target.x:0
                y:target ? target.y:0
                width:dragSpec ? WidgetState.desktopSize(dragSpec).w:0;height:dragSpec ? WidgetState.desktopSize(dragSpec).h:0
                opacity:.65;z:500
                WidgetView{anchors.fill:parent;visible:!!parent.dragSpec;widgetData:parent.dragSpec || ({type:'personalclock',size:'s',theme:'transparent'})}
            }
            DropArea {
                anchors.fill: parent
                keys: ["text/plain"]

                function parse(drag) {
                    if (!drag.hasText || drag.text.indexOf("widget:") !== 0) return null
                    var parts = drag.text.split(":")
                    return { type: parts[1], size: parts[2], variant: parts[3] || "", theme: parts[4] || "glass" }
                }

                function track(drag) {
                    var spec = parse(drag)
                    if (!spec) return
                    var d = WidgetState.desktopSize(spec)
                    var p = WidgetState.snap(spec, drag.x - d.w / 2, drag.y - d.h / 2)
                    dropGuide.shape = d
                    dropGuide.gx = p.x
                    dropGuide.gy = p.y
                    dropGuide.active = true
                }

                onEntered: function(drag) {
                    drag.accepted = WidgetState.galleryZone === "desktop" && parse(drag) !== null
                    if (drag.accepted) track(drag)
                }
                onPositionChanged: function(drag) { track(drag) }
                onExited: dropGuide.active = false
                onDropped: function(drop) {
                    var spec = parse(drop)
                    dropGuide.active = false
                    if (!spec) return
                    drop.accept(Qt.CopyAction)
                    WidgetState.addWidgetAt("desktop", spec.type, spec.size, spec.variant, dropGuide.gx, dropGuide.gy, spec.theme)
                }
            }
        }

        Item {
            id: infoLayer
            anchors.fill: parent
            visible: DesktopFiles.infoTarget !== null
            z: 900

            MouseArea {
                anchors.fill: parent
                onPressed: DesktopFiles.infoTarget = null
            }

            Rectangle {
                anchors.centerIn: parent
                width: 320
                height: infoColumn.implicitHeight + 36
                radius: 18
                color: Qt.rgba(0.16, 0.16, 0.18, 0.97)
                border.width: 1
                border.color: Qt.rgba(1, 1, 1, 0.12)

                MouseArea {
                    anchors.fill: parent
                }

                ColumnLayout {
                    id: infoColumn
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 8

                    Text {
                        Layout.fillWidth: true
                        text: DesktopFiles.infoTarget ? DesktopFiles.labelFor(DesktopFiles.infoTarget.name) : ""
                        elide: Text.ElideMiddle
                        color: "#ffffff"
                        font.pixelSize: 16
                        font.weight: Font.Bold
                        font.family: "SF Pro Text"
                        renderType: Text.NativeRendering
                    }

                    Repeater {
                        model: DesktopFiles.infoTarget ? [
                            { key: "Kind", value: DesktopFiles.kindFor(DesktopFiles.infoTarget.name, DesktopFiles.infoTarget.isDir) },
                            { key: "Size", value: DesktopFiles.infoTarget.isDir ? "—" : DesktopFiles.formatSize(DesktopFiles.infoTarget.size) },
                            { key: "Modified", value: I18n.date(DesktopFiles.infoTarget.modified, "d MMM yyyy, HH:mm") },
                            { key: "Where", value: DesktopFiles.infoTarget.path.slice(0, DesktopFiles.infoTarget.path.lastIndexOf("/")) }
                        ] : []

                        delegate: RowLayout {
                            required property var modelData
                            Layout.fillWidth: true
                            spacing: 10

                            Text {
                                Layout.preferredWidth: 64
                                text: modelData.key
                                color: Qt.rgba(1, 1, 1, 0.55)
                                font.pixelSize: 12
                                font.family: "SF Pro Text"
                                renderType: Text.NativeRendering
                            }

                            Text {
                                Layout.fillWidth: true
                                text: modelData.value
                                elide: Text.ElideMiddle
                                color: "#ffffff"
                                font.pixelSize: 12
                                font.family: "SF Pro Text"
                                renderType: Text.NativeRendering
                            }
                        }
                    }
                }
            }
        }

        WidgetContextMenu {
            id: menu

            property var target: ({ kind: "desktop" })

            onChosen: function(action) {
                if (menu.target.kind === "widget") {
                    const id=menu.target.id
                    Qt.callLater(function(){
                        if(!WidgetState.entryOf("desktop",id))return
                        DesktopFiles.desktopFocused=true
                        WidgetState.applyAction("desktop",id,action)
                    })
                }
                else DesktopFiles.handle(action, menu.target)
            }
        }
    }
}
