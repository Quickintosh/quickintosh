// A slot is a row-major cell number, independent of monitor scale.
function layout(items, sizeOf, cell, gap, moving, target) {
    const used = [], positions = [], sizes = items.map(w => {
        const d = sizeOf(w)
        const h = d.h * Math.min(1, (2 * cell + gap) / d.w)
        return {cols:d.w > cell ? 2 : 1, rows:Math.ceil((h + gap) / (cell + gap))}
    })
    function place(i, start, exact) {
        const size = sizes[i]
        for (let n = start; ; n++) {
            if (size.cols === 2 && n % 2) n++
            const cells = []
            for (let y = 0; y < size.rows; y++)
                for (let x = 0; x < size.cols; x++) cells.push(n + y * 2 + x)
            if (cells.every(c => !used[c])) {
                cells.forEach(c => used[c] = true)
                positions[i] = n
                return
            }
            if (exact) return
        }
    }
    if (moving >= 0) place(moving, target, false)
    items.forEach((w,i) => {
        if (i !== moving && Number.isInteger(w.gridSlot) && w.gridSlot >= 0)
            place(i, w.gridSlot, true)
    })
    let cursor = 0
    items.forEach((w,i) => {
        if (positions[i] === undefined) {
            place(i, moving >= 0 ? items[moving].gridSlot || 0 : cursor, false)
            cursor = positions[i] + sizes[i].cols
        }
    })
    const rows = {}
    used.forEach((_,n) => rows[Math.floor(n/2)] = true)
    const map = rowMap(rows)
    const slot = n => 2 * map[Math.floor(n/2)] + n % 2
    const compact = []
    used.forEach((_,n) => compact[slot(n)] = true)
    return {positions:positions.map(slot), used:compact, rows:Object.keys(rows).length}
}

// Collapse only completely empty rows. A tall card occupies every row it spans.
function rowMap(rows) {
    const result = {}
    Object.keys(rows).map(Number).sort((a,b) => a-b).forEach((row,i) => result[row] = i)
    return result
}
