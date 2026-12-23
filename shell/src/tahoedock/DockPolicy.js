// All lengths are logical pixels. Fit the entire resting plate before zoom.
function metrics(options, requested, available, count, separators) {
    const padding = Math.max(4, Math.min(24, options.innerPadding))
    const edge = Math.max(0, Math.min(32, options.edgeDistance))
    const icons = Math.max(1, count - separators)
    const room = Math.max(1, available - 2*padding - 12*separators)
    const gap = Math.floor(Math.min(Math.max(0, Math.min(20, options.iconSpacing)),
        Math.max(0, (room - 24*icons)/Math.max(1,count-1))))
    // Grid spacing is integral. Use the same pitch for slot layout and lens math.
    const fit = (room-gap*Math.max(0,count-1))/icons
    const size = Math.min(requested, fit >= 1 ? Math.floor(fit) : fit)
    return {padding, edge, gap, size, thickness:size+2*padding}
}

const actions = ['default','toggle','focus','restore','new','cycle']
function appKey(id) {
    const name = String(id || '').toLowerCase().replace(/\.desktop$/, '')
    if (name === 'quickintosh-finder') return 'org.gnome.nautilus'
    if (name === 'quickintosh-app-store') return 'io.github.kolunmi.bazaar'
    if (name === 'org.quickintosh.settings' || name === '__settings-app__') return 'settings-app'
    return name
}
function actionFor(options, app, alias) {
    const key = appKey(app), alt = appKey(alias)
    const item = options.clickOverrides.find(o=>o.id===key || (alt && o.id===alt))
    const action = item ? item.action : options.clickAction
    return actions.includes(action) ? action : 'default'
}
function choose(action, windows, active, rank) {
    const visible = windows.filter(w=>w.ws>=0).sort((a,b)=>a.focusOrder-b.focusOrder)
    const minimized = windows.filter(w=>rank(w.wsName)).sort((a,b)=>rank(b.wsName)-rank(a.wsName))
    if (action==='new') return {op:'new'}
    if (action==='restore' && minimized.length) return {op:'restore',target:minimized[0]}
    if (!visible.length) return {op:'default'}
    const focused = visible.find(w=>w.address===active)
    if (action==='toggle' && focused) return {op:'minimize',target:focused}
    if (action==='cycle' && focused && visible.length>1) {
        const ordered=visible.sort((a,b)=>a.address.localeCompare(b.address))
        return {op:'focus',target:ordered[(ordered.indexOf(focused)+1)%ordered.length]}
    }
    return {op:'focus',target:visible[0]}
}
