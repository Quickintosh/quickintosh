.pragma library
// The applications that were given a title bar in the Dock, as {application: [window classes]}.
// Applications are kept by identity, so an entry applies before the first window
// has shown which class it uses.

function classes(bars) {
    const result = new Set()
    for (const list of Object.values(bars || {})) for (const name of list || []) if (name) result.add(name)
    return Array.from(result).sort()
}
function has(bars, app) { return !!app && Object.prototype.hasOwnProperty.call(bars || {}, app) }
function choose(bars, app, shown, names) {
    const next = Object.assign({}, bars)
    if (!app) return next
    if (shown) next[app] = Array.from(new Set((names || []).filter(Boolean)))
    else delete next[app]
    return next
}
// The entry of an application whose window came with a class not seen before; null if nothing is new.
function learn(bars, app, name) {
    if (!name || !has(bars, app) || (bars[app] || []).includes(name)) return null
    return choose(bars, app, true, (bars[app] || []).concat([name]))
}
// Arguments of the compositor's command. Encoded: a class may hold a space, and `;` separates commands.
function command(bars) { return ['quickintosh:titlebars', 'set'].concat(classes(bars).map(encodeURIComponent)).join(' ') }
