// The same rows feed the list, grid, preview navigation and context menu.
const extensions = {
    documents: ["pdf","docx","doc","odt","txt","md","rtf","epub"],
    images: ["png","jpg","jpeg","gif","webp","svg","avif","heic","bmp","tiff"],
    videos: ["mp4","mkv","webm","mov","avi","m4v"],
    audio: ["mp3","flac","wav","aac","ogg","m4a"],
    tables: ["xlsx","xls","csv","ods"],
    archives: ["zip","tar","gz","tgz","7z","rar","xz","bz2"],
    code: ["py","js","ts","lua","qml","c","cpp","rs","go","html","css","json","sh"]
}
function normalized(value) {
    return String(value || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
}
function allowed(path, excludes) {
    if (!path.startsWith("/")) return false
    const parts = path.split("/")
    return !parts.some(part => part.startsWith(".")) &&
        !excludes.some(rule => rule && (parts.includes(rule) || path === rule || path.startsWith(rule + "/")))
}
function fileTypes(filter) {
    return extensions[filter] || (filter.startsWith(".") ? [filter.slice(1)] : [])
}
function matchesType(path, types) {
    return !types.length || types.includes(path.split(".").pop().toLowerCase())
}
function filePaths(recent, indexed, query, types, excludes) {
    const paths = new Set()
    const limit = query ? 40 : 150
    for (const source of query ? [indexed] : [recent, indexed]) {
        for (const path of source) {
            if (allowed(path, excludes) && matchesType(path, types)) paths.add(path)
            if (paths.size >= limit) return Array.from(paths)
        }
    }
    return Array.from(paths)
}
function actionGroup(row) {
    if (row.group) return row.group
    if (row.controllerPage) return "apps"
    if (row.powerAction) return "power"
    const prefix = row.targetPrefix || ""
    if (prefix === ">search ") return "search"
    if (prefix === ">wall ") return "appearance"
    if (prefix === ">sh ") return "system"
    if (prefix) return "productivity"
    return "system"
}
// The solid Applications mark needs less ink than the outline symbols at 1x.
function symbolTint(ink, applications, custom) {
    if (!applications) return ink
    return custom ? "transparent" : Qt.alpha(ink, ink.a * 0.70)
}
function symbol(row) {
    if (row.isCalc || row.targetPrefix === ">calc ") return "calculator"
    if (row.clearClipboard) return "files"
    if (row.isWeb || row.targetPrefix === ">search ") return "globe"
    if (row.reindex) return "recent"
    if (row.path) return row.isImage ? "picture" : "document"
    return ({apps:"apps",search:"search",appearance:"picture",capture:"eye",
             productivity:"list",custom:"star",power:"actions"})[actionGroup(row)] || "actions"
}
function suggested(apps, counts, recent) {
    function rank(a) {
        const order = recent.indexOf(a.id)
        return Math.log2(1 + (counts[a.name] || 0)) + (order < 0 ? 0 : 4/(order+1))
    }
    return apps.filter(a => rank(a) > 0).sort((a,b) => rank(b)-rank(a)).slice(0,8)
}
function applicationRows(apps, filter, favorites, recent, counts, query, showSuggestions) {
    let rows = apps
    if (filter === "favorites")
        rows = favorites.map(id => apps.find(a => a.id === id)).filter(Boolean)
    else if (filter === "suggested")
        rows = showSuggestions ? suggested(apps, counts, recent) : []
    else if (filter) rows = apps.filter(a => a._category === filter)
    const needle = normalized(query.trim())
    return needle ? rows.filter(a => normalized(a.name).includes(needle)) : rows
}
function formatNumber(value, locale) {
    if (!isFinite(value)) return value < 0 ? "-∞" : "∞"
    const digits = String(Number(value.toPrecision(12)))
    if (digits.includes("e")) return value.toLocaleString(locale, "e", 6)
    return value.toLocaleString(locale, "f", (digits.split(".")[1] || "").length)
}
// Applications grid preferences, shared by the More menu and Settings.
const gridColumns = {minimum: 4, maximum: 10, standard: 7}
const gridRows = {minimum: 2, maximum: 8, standard: 4}
const listRows = {minimum: 4, maximum: 12, standard: 9}
function clampCount(value, range) {
    const n = Math.round(Number(value))
    return isFinite(n) ? Math.max(range.minimum, Math.min(range.maximum, n)) : range.standard
}
function counts(range) {
    const out = []
    for (let n = range.minimum; n <= range.maximum; ++n) out.push(n)
    return out
}
// Tiles stay 78 px with 10 px spacing (88 px per column), so columns change the
// panel width instead of the icon size. Seven columns keep the 680 px panel.
function gridPanelWidth(columns) {
    return 680 + (clampCount(columns, gridColumns) - gridColumns.standard) * 88
}
