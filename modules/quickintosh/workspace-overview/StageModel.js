.pragma library

// A workspace name is also a recovery record if the shell is restarted.
function origin(client) {
    const match = /^special:qistage_([1-9][0-9]*)$/.exec(client.workspace?.name || "")
    return match ? Number(match[1]) : 0
}
function eligible(c) {
    return c.mapped !== false && !c.pinned && !c.hidden && /^0x[0-9a-f]+$/i.test(c.address)
        && (origin(c) || c.workspace?.id > 0)
}
function groups(clients, space, links, together, recent) {
    const rows = new Map()
    for (const c of clients) {
        const parked = origin(c)
        if (!eligible(c) || (parked || c.workspace.id) !== space) continue
        const key = links[c.address] || (together && c.class ? "app:" + c.class : c.address)
        if (!rows.has(key)) rows.set(key, {key, windows:[], rank:Infinity, active:false})
        const row = rows.get(key)
        row.windows.push(c)
        row.active = row.active || !parked
        const index = recent.indexOf(c.address)
        row.rank = Math.min(row.rank, index < 0 ? 100000 + (c.focusHistoryID ?? 0) : index)
    }
    return Array.from(rows.values()).sort((a,b) => a.rank - b.rank)
}

// During a workspace move Hyprland may publish a placeholder buffer. Never
// use it as the geometry for either the texture or its projected card.
function frameRatio(width, height) {
    if (!Number.isFinite(width) || !Number.isFinite(height) || width < 32 || height < 32) return 0
    const aspect = width / height
    return aspect >= .2 && aspect <= 5 ? aspect : 0
}
function cardRatio(aspect, size) {
    const value = aspect || frameRatio(size?.[0], size?.[1]) || 4/3
    return Math.max(.66, Math.min(2.15, value))
}
