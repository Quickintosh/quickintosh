.pragma library

// Cells of the desktop icons, {col, row}. Columns count from the right edge.
// Objects with file names as keys have no prototype: a file may be called "constructor".
// A grid is {cols, rows, width, pad, iconW, iconH, stepX, stepY}, in the coordinates of the desktop.

function cellX(grid, col) {
    return grid.width - grid.pad - grid.iconW - col * grid.stepX
}

function cellY(grid, row) {
    return grid.pad + row * grid.stepY
}

function within(value, count) {
    return Math.min(count - 1, Math.max(0, value))
}

function cellAt(grid, centerX, centerY) {
    return {
        col: within(Math.round((grid.width - grid.pad - grid.iconW / 2 - centerX) / grid.stepX), grid.cols),
        row: within(Math.round((centerY - grid.pad - grid.iconH / 2) / grid.stepY), grid.rows)
    }
}

function keyOf(cell) {
    return cell.col + "," + cell.row
}

function nearest(grid, taken, col, row) {
    let best = null
    for (let c = 0; c < grid.cols; c++) {
        for (let r = 0; r < grid.rows; r++) {
            if (taken[c + "," + r]) continue
            const dist = (c - col) * (c - col) + (r - row) * (r - row)
            if (best === null || dist < best.dist) best = {col: c, row: r, dist: dist}
        }
    }
    return best || {col: col, row: row}
}

// Saved positions first; whatever has none, or lost its cell to another name, fills the free cells.
function layout(grid, names, positions, snap) {
    const saved = new Map()
    for (const position of positions) {
        if (!saved.has(position.name)) saved.set(position.name, position)
    }
    const taken = new Set()
    const cells = Object.create(null)
    for (const name of names) {
        const p = saved.get(name)
        if (!p || p.col < 0 || p.row < 0) continue
        const cell = {
            col: Math.min(grid.cols - 1, snap ? Math.round(p.col) : p.col),
            row: Math.min(grid.rows - 1, snap ? Math.round(p.row) : p.row)
        }
        if (snap && taken.has(keyOf(cell))) continue
        taken.add(keyOf(cell))
        cells[name] = cell
    }
    let next = 0
    const slot = () => ({col: Math.floor(next / grid.rows), row: next % grid.rows})
    for (const name of names) {
        if (cells[name]) continue
        while (taken.has(keyOf(slot()))) ++next
        cells[name] = slot()
        ++next
    }
    return cells
}

// The cells that change when the icon is dropped there together with the rest of its group.
function planDrop(grid, cells, name, centerX, centerY, group, snap) {
    return snap ? planSnapped(grid, cells, name, cellAt(grid, centerX, centerY), group)
                : planFree(grid, cells, name, centerX, centerY, group)
}

// The group keeps its shape and stops at the edges.
function planFree(grid, cells, name, centerX, centerY, group) {
    const origin = cells[name]
    const cols = group.map(member => cells[member].col), rows = group.map(member => cells[member].row)
    const shift = (wanted, taken, count) => Math.max(-Math.min(...taken), Math.min(count - 1 - Math.max(...taken), wanted))
    const dx = shift((cellX(grid, origin.col) + grid.iconW / 2 - centerX) / grid.stepX, cols, grid.cols)
    const dy = shift((centerY - cellY(grid, origin.row) - grid.iconH / 2) / grid.stepY, rows, grid.rows)
    const overrides = Object.create(null)
    for (const member of group) overrides[member] = {col: cells[member].col + dx, row: cells[member].row + dy}
    return overrides
}

// Icons in the way take the place that the arriving one leaves, or else the nearest free cell.
function planSnapped(grid, cells, name, target, group) {
    const origin = cells[name]
    const inGroup = Object.create(null)
    for (const member of group) inGroup[member] = true
    const occupant = Object.create(null)
    for (const other in cells) {
        if (!inGroup[other]) occupant[keyOf(cells[other])] = other
    }
    const taken = Object.create(null)
    const overrides = Object.create(null)
    const displaced = []
    for (const member of [name].concat(group.filter(other => other !== name))) {
        const from = cells[member]
        const wanted = member === name ? target : {
            col: within(from.col + target.col - origin.col, grid.cols),
            row: within(from.row + target.row - origin.row, grid.rows)
        }
        const spot = taken[keyOf(wanted)] ? nearest(grid, taken, wanted.col, wanted.row) : wanted
        const key = keyOf(spot)
        taken[key] = true
        overrides[member] = {col: spot.col, row: spot.row}
        if (occupant[key] !== undefined) {
            displaced.push({name: occupant[key], prefer: from})
            delete occupant[key]
        }
    }
    for (const key in occupant) taken[key] = true
    for (const entry of displaced) {
        const home = cells[entry.name]
        const spot = taken[keyOf(entry.prefer)] ? nearest(grid, taken, home.col, home.row) : entry.prefer
        taken[keyOf(spot)] = true
        overrides[entry.name] = spot
    }
    return overrides
}

// Free cells for new files, as near as possible to the point where they were dropped.
function planArrivals(grid, cells, names, point) {
    const arriving = Object.create(null)
    for (const name of names) arriving[name] = true
    const taken = Object.create(null)
    for (const other in cells) {
        if (!arriving[other]) taken[keyOf(cells[other])] = true
    }
    const col = within(Math.round((grid.width - grid.pad - point.x) / grid.iconW - .5), grid.cols)
    const row = within(Math.round((point.y - grid.pad - grid.iconH / 2) / grid.iconH), grid.rows)
    const overrides = Object.create(null)
    for (const name of names) {
        overrides[name] = nearest(grid, taken, col, row)
        taken[keyOf(overrides[name])] = true
    }
    return overrides
}

// The positions to save once the overrides apply.
function positions(cells, overrides) {
    const list = []
    for (const name in cells) {
        const cell = overrides[name] || cells[name]
        list.push({name: name, col: cell.col, row: cell.row})
    }
    for (const name in overrides) {
        if (cells[name] === undefined) list.push({name: name, col: overrides[name].col, row: overrides[name].row})
    }
    return list
}
