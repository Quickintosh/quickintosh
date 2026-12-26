.pragma library
// Applications chosen in the Dock's menu, as {application: [window classes]}.
// Applications are kept by identity, so an entry applies before the first window
// has shown which class it uses.

// Terminals that quickintosh-terminal gives a title bar by itself, by identity; isTerminal() in
// terminal.cpp has their window classes. One switch in Settings is for all of them.
const terminals = ['kitty', 'alacritty', 'foot', 'footclient', 'org.wezfurlong.wezterm', 'org.kde.konsole']
function isTerminal(app) { return terminals.includes(app) }

function classes(apps) {
    const result = new Set()
    for (const list of Object.values(apps || {})) for (const name of list || []) if (name) result.add(name)
    return Array.from(result).sort()
}
function has(apps, app) { return !!app && Object.prototype.hasOwnProperty.call(apps || {}, app) }
function choose(apps, app, chosen, names) {
    const next = Object.assign({}, apps)
    if (!app) return next
    if (chosen) next[app] = Array.from(new Set((names || []).filter(Boolean)))
    else delete next[app]
    return next
}
// The entry of an application whose window came with a class not seen before; null if nothing is new.
function learn(apps, app, name) {
    if (!name || !has(apps, app) || (apps[app] || []).includes(name)) return null
    return choose(apps, app, true, (apps[app] || []).concat([name]))
}
// A command of the compositor plugin with the whole list. Encoded: a class may hold a space,
// and `;` separates commands.
function command(name, apps) { return [name, 'set'].concat(classes(apps).map(encodeURIComponent)).join(' ') }
