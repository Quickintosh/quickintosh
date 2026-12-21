// The screen's active workspace is kept even when empty; other regular
// workspaces need real windows. Slot positions never stand in for workspace IDs.
function nameOf(workspace) {
    return String(workspace ? workspace.name || workspace.address || '' : '').replace(/^name:/, '')
}
function gaming(workspace) { return nameOf(workspace) === 'gaming' }
function same(a, b) {
    if (!a || !b) return false
    if (a.id > 0 && b.id > 0) return Number(a.id) === Number(b.id)
    return nameOf(a) !== '' && nameOf(a) === nameOf(b)
}
function model(workspaces, current, reserved = []) {
    const extras = reserved.map(id => ({id, name: String(id), count: 0}))
    workspaces = (workspaces || []).concat(extras)
    const rows = [], seen = {}
    for (const workspace of workspaces || []) {
        const name = nameOf(workspace)
        if (!name || gaming(workspace) || name.startsWith('special:') || workspace.type === 'special') continue
        if (!(workspace.count > 0) && !reserved.includes(workspace.id) && !same(workspace, current)) continue
        const target = workspace.id > 0 ? Number(workspace.id) : 'name:' + name
        const key = String(target)
        if (seen[key]) continue
        seen[key] = true
        rows.push({ key: key, target: target, id: workspace.id, name: name, gaming: false, active: same(workspace, current) })
    }
    if (current && current.type !== 'special' && !gaming(current) && !nameOf(current).startsWith('special:') && nameOf(current)) {
        const target = current.id > 0 ? Number(current.id) : 'name:' + nameOf(current)
        if (!seen[String(target)]) rows.push({ key: String(target), target: target, id: current.id, name: nameOf(current), gaming: false, active: true })
    }
    rows.sort((a, b) => a.id > 0 && b.id > 0 ? a.id - b.id : a.id > 0 ? -1 : b.id > 0 ? 1 : a.name.localeCompare(b.name))
    const gamingUsed = gaming(current) || (workspaces || []).some(workspace => gaming(workspace) && workspace.count > 0)
    return gamingUsed ? [{ key: 'gaming', target: 'name:gaming', name: 'gaming', gaming: true, active: gaming(current) }].concat(rows) : rows
}

function occupied(clients) {
    const groups = {}
    for (const client of clients || []) {
        if (client.hidden || client.mapped === false || !client.workspace) continue
        const workspace = client.workspace, name = nameOf(workspace)
        const key = workspace.id > 0 ? String(workspace.id) : name
        if (!key) continue
        if (!groups[key]) groups[key] = {id: workspace.id || 0, name: name, type: workspace.type || '', count: 0}
        groups[key].count++
    }
    return Object.keys(groups).map(key => groups[key])
}

// Workspace events precede asynchronous monitor-query responses. Keep the last
// event per output so an older response cannot restore the previous selection.
function workspaceFromName(name) {
    name = String(name || '').replace(/^name:/, '')
    if (!name) return null
    const number = /^\d+$/.test(name) ? Number(name) : 0
    return {name: name, id: number, type: name.startsWith('special:') ? 'special' : 'normal'}
}
function workspaceEvent(previous, eventName, data, focusedOutput) {
    const fields = String(data).split(','), next = Object.assign({}, previous)
    let output = focusedOutput, workspace = null
    if (eventName === 'focusedmon') {
        output = fields[0]
        workspace = workspaceFromName(fields.slice(1).join(','))
    } else if (eventName === 'workspacev2') {
        workspace = workspaceFromName(fields.slice(1).join(','))
        if (workspace && Number(fields[0]) > 0) workspace.id = Number(fields[0])
    } else if (eventName === 'workspace') workspace = workspaceFromName(data)
    else if (eventName === 'monitorremoved') { delete next[String(data)]; return next }
    else return previous
    if (!output || !workspace || workspace.type === 'special') return previous
    next[output] = workspace
    return next
}

// Ordering is independent of Hyprland IDs, wallpaper keys and assignment targets.
function ordered(rows, order) {
    const rank = new Map((order || []).map((key, index) => [key, index]))
    if (!rank.size) return rows
    return rows.slice().sort((a,b) => Number(!!b.gaming) - Number(!!a.gaming)
        || (rank.get(a.key) ?? rank.size) - (rank.get(b.key) ?? rank.size) || rows.indexOf(a) - rows.indexOf(b))
}

// Bar view: keep empty desktops reported by the compositor and explicit
// reservations, but never show a desktop owned by a different output.
function forOutput(spaces, current, monitor, reserved, order) {
    const local = [], foreign = new Set()
    for (const ws of spaces) {
        const owner = ws.monitor?.name
        if (owner && monitor && owner !== monitor) {
            foreign.add(ws.id)
            continue
        }
        if (!ws.name || ws.name === 'special' || ws.name.startsWith('special:') || ws.type === 'special') continue
        local.push({id:ws.id, name:ws.name, count:1})
    }
    return ordered(model(local, current, reserved.filter(id => !foreign.has(id))), order)
}

function step(rows, key, delta) {
    if (!rows.length) return null
    let i = rows.findIndex(r => r.key === key)
    if (i < 0) i = rows.findIndex(r => r.active)
    return rows[i < 0 ? 0 : ((i + delta) % rows.length + rows.length) % rows.length]
}
