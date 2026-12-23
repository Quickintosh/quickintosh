pragma Singleton
pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

Singleton {
    id: root
    property var pendingConfiguration:({})
    Timer{id:configurationFrame;interval:16;onTriggered:root.flushConfiguration()}
    function flushConfiguration(){
        const patches=root.pendingConfiguration,keys=Object.keys(patches)
        if(!keys.length)return
        root.pendingConfiguration={}
        for(const zone of ['desktop','notifCenter']){
            const list=(zone==='desktop' ? root.desktop:root.notifCenter).slice();let changed=false
            for(const key of keys){const patch=patches[key];if(patch.zone!==zone)continue
                const index=root.indexOfId(list,patch.id);if(index<0)continue
                const previous=list[index],next=Object.assign({},previous,patch.changes)
                if(Object.keys(patch.changes).some(field=>JSON.stringify(previous[field])!==JSON.stringify(next[field]))){list[index]=next;changed=true}
            }
            if(changed)root.setList(zone,list)
        }
    }
    onEditingIdChanged:root.flushConfiguration()
    onEditingZoneChanged:root.flushConfiguration()
    property var galleryDrag:null
    property var desktopBackdrop:null
    property string resizingId:""

    property alias desktopMenuMaterial:widgetsAdapter.desktopMenuMaterial
    property alias widgetMaterial:widgetsAdapter.widgetMaterial
    property alias allowCtrlFreePlacement:widgetsAdapter.allowCtrlFreePlacement
    property alias widgetGrid:widgetsAdapter.widgetGrid
    property alias avoidDesktopIcons:widgetsAdapter.avoidDesktopIcons

    reloadableId: "widgetState"

    readonly property string filePath: Quickshell.env("HOME") + "/.config/quickintosh/core/widgets.json"

    property alias desktop: widgetsAdapter.desktop
    property alias notifCenter: widgetsAdapter.notifCenter
    property alias snapDesktopIcons:widgetsAdapter.snapDesktopIcons
    property alias iconPositions: widgetsAdapter.iconPositions
    property alias desktopSort: widgetsAdapter.desktopSort
    property alias showHidden: widgetsAdapter.showHidden
    property alias showDesktopIcons: widgetsAdapter.showDesktopIcons
    property bool desktopResizing:false
    Timer{id:desktopResizeIdle;interval:180;onTriggered:root.desktopResizing=false}
    function resizeDesktopIcons(size){
        root.desktopResizing=true;desktopResizeIdle.restart()
        root.iconSize=Math.max(32,Math.min(128,Math.round(size)))
    }
    property alias iconSize: widgetsAdapter.iconSize
    property alias iconSpacing: widgetsAdapter.iconSpacing
    property alias showDesktopWidgets: widgetsAdapter.showDesktopWidgets
    property alias widgetStyle: widgetsAdapter.widgetStyle
    property alias dimWidgets: widgetsAdapter.dimWidgets
    readonly property color effectiveWidgetTint:AppearanceState.iconColor
    property alias widgetTint: widgetsAdapter.widgetTint
    property string editingId:""
    property string editingZone:"desktop"
    function editWidget(zone,id){root.editingZone=zone;root.editingId=id}

    property string galleryZone: ""
    property bool typing: false
    property string galleryTheme: "auto"
    property int areaWidth: 1280
    property int areaHeight: 720

    readonly property int cell: 153
    readonly property int gap: 14
    readonly property int step: root.cell + root.gap
    // Positions snap to this pitch in logical pixels. Coarse is the original
    // one-cell grid; every grid shares the same origin.
    readonly property var gridSteps: ({coarse:root.step, fine:16, finer:4})
    readonly property string placementGrid: root.gridSteps[root.widgetGrid] ? root.widgetGrid : "fine"
    readonly property int placementStep: root.gridSteps[root.placementGrid]
    function gridAlign(value) {
        return Math.round(value / root.placementStep) * root.placementStep
    }
    readonly property int desktopOffsetX: 4
    readonly property int badgeOutset: 7
    readonly property int widgetLeft: Math.max(0, badgeOutset + 4 - desktopOffsetX)
    function widgetY(y, h) {
        return Math.max(0, Math.min(y, areaHeight - h))
    }
    function widgetX(x, w) {
        return Math.max(widgetLeft, Math.min(x, areaWidth - w))
    }
    readonly property int desktopOffsetY: 44

    Timer {
        id: reloadTimer
        interval: 100
        onTriggered: widgetsFile.reload()
    }

    Timer {
        id: writeTimer
        interval: 100
        onTriggered: widgetsFile.writeAdapter()
    }

    FileView {
        id: widgetsFile
        path: root.filePath
        watchChanges: true
        onFileChanged: reloadTimer.restart()
        onAdapterUpdated: writeTimer.restart()
        onLoadFailed: function(error) {
            if (error === FileViewError.FileNotFound) writeAdapter()
        }

        JsonAdapter {
            id: widgetsAdapter
            property list<var> desktop: []
            property list<var> notifCenter: [
                { "id": "w_default_weather", "type": "weather", "size": "m", "x": 0, "y": 0 }
            ]
            property bool snapDesktopIcons:true
            property list<var> iconPositions: []
            property string desktopSort: "name"
            property bool showHidden: false
            property bool showDesktopIcons:true
            property int iconSize:56
            property int iconSpacing:40
            property bool showDesktopWidgets:true
            property string desktopMenuMaterial:"glass"
            property string widgetMaterial:"glass"
            property bool allowCtrlFreePlacement:true
            property string widgetGrid:"fine"
            property bool avoidDesktopIcons:true
            property string widgetStyle:"auto"
            property string dimWidgets:"auto"
            property string widgetTint:"#5589c9"
        }
    }

    // Dimensions are logical pixels. Keep the registry as the authority for
    // allowed presets, including variant-specific and extended sizes.
    function resizeLimits(entry) {
        const kind = WidgetRegistry.resolve(entry)
        const sizes = WidgetRegistry.sizesOf(kind.type, kind.variant)
        let minW = Infinity, minH = Infinity, maxW = 0, maxH = 0
        for (const size of sizes) {
            const d = root.sizeOf(size)
            minW = Math.min(minW, d.w)
            minH = Math.min(minH, d.h)
            maxW = Math.max(maxW, d.w)
            maxH = Math.max(maxH, d.h)
        }
        if (kind.type === "musicsticker") minW = minH = 180
        maxW = Math.min(Math.floor(maxW * 1.5), Math.max(1, root.areaWidth - root.widgetLeft))
        maxH = Math.min(Math.floor(maxH * 1.5), Math.max(1, root.areaHeight))
        return {minW:Math.min(minW,maxW), minH:Math.min(minH,maxH), maxW, maxH}
    }

    function boundedSize(limits, width, height) {
        return {
            w:Math.max(limits.minW, Math.min(limits.maxW, Math.round(width))),
            h:Math.max(limits.minH, Math.min(limits.maxH, Math.round(height)))
        }
    }

    function desktopSize(entry) {
        const d = root.sizeOf(entry)
        if (typeof entry !== "object") return d
        return root.boundedSize(root.resizeLimits(entry), d.w, d.h)
    }

    function sizeOf(size) {
        if(typeof size==='object' && size){
            const preset=root.sizeOf(size.size)
            return {w:size.customWidth>0 ? size.customWidth:preset.w,h:size.customHeight>0 ? size.customHeight:preset.h}
        }
        const extended={portrait:{w:153,h:320},banner:{w:487,h:153},wide:{w:487,h:320},tall:{w:320,h:487},square:{w:487,h:487}}
        if(extended[size])return extended[size]
        var wide = root.cell * 2 + root.gap
        if (size === "m") return { w: wide, h: root.cell }
        if (size === "l") return { w: wide, h: wide }
        return { w: root.cell, h: root.cell }
    }

    function listOf(zone) {
        root.flushConfiguration()
        return zone === "desktop" ? root.desktop.slice() : root.notifCenter.slice()
    }

    function setList(zone, list) {
        if (zone === "desktop") root.desktop = list
        else root.notifCenter = list
    }

    function indexOfId(list, id) {
        for (var i = 0; i < list.length; i++) {
            if (list[i].id === id) return i
        }
        return -1
    }

    function obstacles(list, skipId) {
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
    }

    function freeSlot(list, skipId, size) {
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
    }

    function nearestFree(list, skipId, size, x, y) {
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
    }

    function hasWidget(zone, type, size, variant, theme) {
        return !!root.matchWidget(zone, type, size, variant, theme)
    }
    function matchWidget(zone, type, size, variant, theme) {
        const entries = zone === "desktop" ? root.desktop : root.notifCenter
        return entries.find(w => w.type === type && w.size === size &&
            (w.variant || "") === (variant || "") && (w.theme || "auto") === (theme || "auto"))
    }

    property var insertOrigins: ({})
    function recordOrigin(id, origin) {
        if (!origin) return
        insertOrigins[id] = origin
        expireOrigins.restart()
    }
    Timer { id: expireOrigins; interval: 900; onTriggered: root.insertOrigins = ({}) }
    function addWidget(zone, type, size, variant, theme, origin) {
        if (root.hasWidget(zone, type, size, variant, theme)) return
        var list = root.listOf(zone)
        var entry = { id: "w_" + Date.now(), type: type, variant: variant || "", size: size, theme: theme || "auto", x: 0, y: 0 }
        if (zone === "desktop") {
            var p = root.freeSlot(list, "", entry)
            const dims = root.desktopSize(entry)
            if (p.x+dims.w>root.areaWidth || p.y+dims.h>root.areaHeight ||
                root.collides(list, "", p.x, p.y, dims.w, dims.h)) return
            root.recordOrigin(entry.id, origin)
            entry.x = p.x
            entry.y = p.y
        }
        list.push(entry)
        root.setList(zone, list)
    }

    function snap(size, x, y, free) {
        var list = root.listOf("desktop")
        var d = root.desktopSize(size)
        if(free && root.allowCtrlFreePlacement)return {x:root.widgetX(x, d.w),y:Math.max(0,Math.min(y,root.areaHeight-d.h))}
        var nx = root.widgetX(root.gridAlign(x), d.w)
        var ny = Math.max(0, Math.min(root.gridAlign(y), root.areaHeight - d.h))
        if (root.collides(list, "", nx, ny, d.w, d.h)) return root.nearestFree(list, "", size, nx, ny)
        return { x: nx, y: ny }
    }

    function addWidgetAt(zone, type, size, variant, x, y, theme, free) {
        if (root.hasWidget(zone, type, size, variant, theme)) return
        if (zone !== "desktop") {
            root.addWidget(zone, type, size, variant, theme)
            return
        }
        var list = root.listOf("desktop")
        const spec = {type,variant,size}
        const p = root.snap(spec, x, y, free)
        const d = root.desktopSize(spec)
        if (!(free && root.allowCtrlFreePlacement) && root.collides(list,"",p.x,p.y,d.w,d.h)) return
        const newId = "w_" + Date.now()
        root.recordOrigin(newId, root.galleryDrag)
        list.push({ id: newId, type: type, variant: variant || "", size: size, theme: theme || "auto", x: p.x, y: p.y, freePosition:!!free && root.allowCtrlFreePlacement })
        root.setList("desktop", list)
    }

    function entryOf(zone, id) {
        var list = zone === "desktop" ? root.desktop : root.notifCenter
        var i = root.indexOfId(list, id)
        return i < 0 ? null : list[i]
    }

    function removeWidget(zone, id) {
        if(root.resizingId===id)root.resizingId=""
        if(root.editingId===id)root.editingId=""
        root.setList(zone, root.listOf(zone).filter(function(w) { return w.id !== id }))
    }

    function moveWidget(id, x, y, free) {
        var list = root.listOf("desktop")
        var i = root.indexOfId(list, id)
        if (i < 0) return
        var d = root.desktopSize(list[i])
        free=!!free && root.allowCtrlFreePlacement
        var nx = free ? x : root.gridAlign(x)
        var ny = free ? y : root.gridAlign(y)
        nx = root.widgetX(nx, d.w)
        ny = Math.max(0, Math.min(ny, root.areaHeight - d.h))
        if (!free && root.collides(list, id, nx, ny, d.w, d.h)) {
            var p = root.nearestFree(list, id, list[i], nx, ny)
            nx = p.x
            ny = p.y
        }
        list[i] = Object.assign({}, list[i], { x: nx, y: ny, freePosition:free })
        root.setList("desktop", list)
    }

    function setTheme(zone, id, theme) {
        var list = root.listOf(zone)
        var i = root.indexOfId(list, id)
        if (i < 0) return
        list[i] = Object.assign({}, list[i], { theme: theme })
        root.setList(zone, list)
    }

    function configure(zone,id,changes){
        zone=zone==='desktop' ? 'desktop':'notifCenter'
        if(!root.entryOf(zone,id))return
        const key=zone+':'+id,previous=root.pendingConfiguration[key]
        const merged=Object.assign({},previous?.changes || {},changes)
        root.pendingConfiguration[key]={zone:zone,id:id,changes:merged}
        if(!configurationFrame.running)configurationFrame.start()
    }
    function setImage(zone, id, path) {
        var list = root.listOf(zone)
        var i = root.indexOfId(list, id)
        if (i < 0) return
        list[i] = Object.assign({}, list[i], { image:path, mediaFiles:path ? [path]:[], mediaFolder:'' })
        root.setList(zone, list)
    }

    function resizeWidgetTo(id, width, height, free, left, top) {
        const list = root.listOf("desktop"), i = root.indexOfId(list,id)
        if (i < 0 || list[i].locked || !Number.isFinite(width) || !Number.isFinite(height)) return false
        const entry = list[i]
        const d = root.boundedSize(root.resizeLimits(entry), width, height)
        const x = root.widgetX(Math.round(left ?? entry.x), d.w)
        const y = root.widgetY(Math.round(top ?? entry.y), d.h)
        const overlap = (free && root.allowCtrlFreePlacement) || !!entry.freePosition
        if (!overlap && root.collides(list,id,x,y,d.w,d.h)) return false
        list[i] = Object.assign({},entry,{x,y,customWidth:d.w,customHeight:d.h,freePosition:overlap})
        root.setList("desktop",list)
        return true
    }

    function resizeWidget(zone, id, size) {
        var list = root.listOf(zone)
        var i = root.indexOfId(list, id)
        if (i < 0) return
        var next = Object.assign({}, list[i], { size: size, customWidth:0, customHeight:0 })
        if (zone === "desktop") {
            var d = root.desktopSize(next)
            next.x = Math.max(root.widgetLeft, next.x)
            if (next.x + d.w > root.areaWidth || next.y + d.h > root.areaHeight
                    || (!next.freePosition && root.collides(list, id, next.x, next.y, d.w, d.h))) {
                var p = root.freeSlot(list, id, next)
                next.x = p.x
                next.y = p.y
            }
        }
        list[i] = next
        root.setList(zone, list)
    }

    function shiftWidget(zone, id, delta) {
        var list = root.listOf(zone)
        var i = root.indexOfId(list, id)
        var j = i + delta
        if (i < 0 || j < 0 || j >= list.length) return
        if(zone==='notifCenter') {
            list=list.map(w=>{const copy=Object.assign({},w);delete copy.gridSlot;return copy})
        }
        var tmp = list[i]
        list[i] = list[j]
        list[j] = tmp
        root.setList(zone, list)
    }

    function openGallery(zone) {
        root.galleryZone = zone
    }

    function closeGallery() {
        root.resizingId=""
        root.galleryDrag=null
        root.galleryZone = ""
    }

    function menuEntries(zone, widget) {
        var entries = []
        if(widget && zone==='desktop')entries.push({label:I18n.tr('Lock Widget'),action:'lock',checkable:true,checked:widget.locked===true})
        if (widget) entries.push({label:I18n.tr("Edit Widget…"),action:"configure"})
        if(widget && zone==='desktop' && !widget.locked)entries.push({label:I18n.tr('Resize Widget'),action:'resize'})
        if (widget) {
            entries.push({ label: I18n.tr("Remove Widget"), action: "remove" })
            var current = widget.theme || "auto"
            entries.push({ label: I18n.tr("Style"), children: [
                { label: I18n.tr("Transparent"), action: "theme:transparent", checkable: true, checked: current === "transparent" },
                { label: I18n.tr("Automatic"), action: "theme:auto", checkable: true, checked: current === "auto" },
                { label: I18n.tr("Full Color"), action: "theme:color", checkable: true, checked: current === "color" },
                { label: I18n.tr("Liquid Glass"), action: "theme:clear", checkable: true, checked: current === "clear" || current === "glass" },
                { label: I18n.tr("Tinted"), action: "theme:tinted", checkable: true, checked: current === "tinted" },
                { label: I18n.tr("Light"), action: "theme:light", checkable: true, checked: current === "light" },
                { label: I18n.tr("Dark"), action: "theme:dark", checkable: true, checked: current === "dark" }
            ] })
            var resolved = WidgetRegistry.resolve(widget)
            if (resolved.type === "image")entries.push({label:I18n.tr("Choose Media…"),action:"configure"})
            var sizes = WidgetRegistry.sizesOf(resolved.type, resolved.variant)
            if (sizes.length > 1) {
                for (var i = 0; i < sizes.length; i++) {
                    entries.push({
                        label: (widget.size === sizes[i] ? "✓ " : "    ") + WidgetRegistry.sizeLabels[sizes[i]],
                        action: "size:" + sizes[i]
                    })
                }
            }
            if (zone === "notifCenter") {
                entries.push({ label: I18n.tr("Move Up"), action: "up" })
                entries.push({ label: I18n.tr("Move Down"), action: "down" })
            }
        }
        entries.push({ label: I18n.tr("Edit Widgets…"), action: "edit" })
        return entries
    }

    function applyAction(zone, id, action) {
        if(action==='lock'){const list=root.listOf(zone),i=root.indexOfId(list,id);if(i>=0){list[i]=Object.assign({},list[i],{locked:!list[i].locked});root.setList(zone,list);if(root.resizingId===id)root.resizingId=''}}
        else if(action==="resize")root.resizingId=id
        else if (action === "configure") root.editWidget(zone,id)
        else if (action === "edit") root.openGallery(zone)
        else if (action === "remove") root.removeWidget(zone, id)
        else if (action === "up") root.shiftWidget(zone, id, -1)
        else if (action === "down") root.shiftWidget(zone, id, 1)
        else if (action.indexOf("size:") === 0) root.resizeWidget(zone, id, action.slice(5))
        else if (action.indexOf("image:") === 0) root.setImage(zone, id, action.slice(6))
        else if (action.indexOf("theme:") === 0) root.setTheme(zone, id, action.slice(6))
    }

    function iconPosition(name) {
        for (var i = 0; i < root.iconPositions.length; i++) {
            if (root.iconPositions[i].name === name) return root.iconPositions[i]
        }
        return null
    }

    function setIconPosition(name, col, row) {
        var list = root.iconPositions.filter(function(p) { return p.name !== name })
        list.push({ name: name, col: col, row: row })
        root.iconPositions = list
    }

    function setIconPositions(entries) {
        root.iconPositions = entries
    }

    function renameIcon(oldName, newName) {
        var list = root.iconPositions.map(function(p) {
            return p.name === oldName ? { name: newName, col: p.col, row: p.row } : p
        })
        root.iconPositions = list
    }
}
