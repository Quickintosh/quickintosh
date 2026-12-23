.pragma library

// Sizes and free places of the desktop widgets, in logical pixels.
// An area is {width, height, left, step}: its size, the first column that widgets may use and the pitch they snap to.
// Rectangles in the way are {x, y, w, h}.

const CELL = 153
const GAP = 14
const STEP = CELL + GAP
const WIDE = CELL * 2 + GAP
const HUGE = CELL * 3 + GAP * 2
const PRESETS = {
    m: {w: WIDE, h: CELL}, l: {w: WIDE, h: WIDE}, portrait: {w: CELL, h: WIDE},
    banner: {w: HUGE, h: CELL}, wide: {w: HUGE, h: WIDE}, tall: {w: WIDE, h: HUGE}, square: {w: HUGE, h: HUGE}
}

// Of a preset name, or of a widget, which may have a size of its own.
function sizeOf(size) {
    if (typeof size === "object" && size) {
        const preset = sizeOf(size.size)
        return {w: size.customWidth > 0 ? size.customWidth : preset.w, h: size.customHeight > 0 ? size.customHeight : preset.h}
    }
    const preset = PRESETS[size]
    return preset ? {w: preset.w, h: preset.h} : {w: CELL, h: CELL}
}

// From the smallest preset, or the given minimum, to half as much again as the largest that fits.
function resizeLimits(presets, minimum, area) {
    const widths = presets.map(size => sizeOf(size).w), heights = presets.map(size => sizeOf(size).h)
    const maxW = Math.min(Math.floor(Math.max(...widths) * 1.5), Math.max(1, area.width - area.left))
    const maxH = Math.min(Math.floor(Math.max(...heights) * 1.5), Math.max(1, area.height))
    return {minW: Math.min(minimum || Math.min(...widths), maxW), minH: Math.min(minimum || Math.min(...heights), maxH), maxW, maxH}
}

function bounded(limits, width, height) {
    return {
        w: within(limits.minW, Math.round(width), limits.maxW),
        h: within(limits.minH, Math.round(height), limits.maxH)
    }
}

// The low end wins when there is no room.
function within(low, value, high) {
    return Math.max(low, Math.min(value, high))
}

function blocked(rects, x, y, w, h, spacing) {
    const s = spacing || 0
    for (const r of rects) {
        if (x < r.x + r.w + s && x + w + s > r.x && y < r.y + r.h + s && y + h + s > r.y) return true
    }
    return false
}

// Snapped to the grid there, or the nearest free place to it.
function snapped(area, rects, shape, x, y) {
    const align = value => Math.round(value / area.step) * area.step
    const spot = {x: within(area.left, align(x), area.width - shape.w), y: within(0, align(y), area.height - shape.h)}
    return blocked(rects, spot.x, spot.y, shape.w, shape.h) ? nearestFree(area, rects, shape, spot.x, spot.y) : spot
}

// A new widget fills whole cells first, then any space left between freely arranged ones.
function freeSlot(area, rects, shape) {
    const cols = Math.max(1, Math.floor(area.width / STEP))
    const rows = Math.max(1, Math.floor(area.height / STEP))
    for (let c = 0; c < cols; c++) {
        for (let r = 0; r < rows; r++) {
            const x = Math.max(area.left, c * STEP), y = r * STEP
            if (x + shape.w > area.width || y + shape.h > area.height) continue
            if (!blocked(rects, x, y, shape.w, shape.h)) return {x: x, y: y}
        }
    }
    return nearestFree(area, rects, shape, area.left, 0)
}

// The nearest free place is at the target itself or touches the target's row or column,
// an edge or a rectangle in the way, so only those positions are tried.
function nearestFree(area, rects, shape, x, y) {
    const p = area.step
    const cols = Math.max(1, Math.floor(area.width / p))
    const rows = Math.max(1, Math.floor(area.height / p))
    const lastCol = Math.min(cols - 1, Math.floor((area.width - shape.w) / p))
    const lastRow = Math.min(rows - 1, Math.floor((area.height - shape.h) / p))
    if (lastCol < 0 || lastRow < 0) return {x: area.left, y: 0}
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
    for (const spacing of [GAP, 0]) {
        const xs = axis(x, lastCol, area.left, shape.w, area.width, r => r.x, r => r.x + r.w, spacing)
        const ys = axis(y, lastRow, 0, shape.h, area.height, r => r.y, r => r.y + r.h, spacing)
        const candidates = []
        for (const cx of xs) {
            for (const cy of ys) candidates.push({x: cx, y: cy, dist: (cx - x) * (cx - x) + (cy - y) * (cy - y)})
        }
        candidates.sort((a, b) => a.dist - b.dist || a.x - b.x || a.y - b.y)
        for (const c of candidates) {
            if (!blocked(rects, c.x, c.y, shape.w, shape.h, spacing)) return {x: c.x, y: c.y}
        }
    }
    return {x: area.left, y: 0}
}
