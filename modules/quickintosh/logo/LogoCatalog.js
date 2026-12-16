.pragma library

// Largest accepted picture, and the size every stored logo has.
var SIZE = 512

// "mono" marks are a single colour by design and follow the text around them.
var presets = [
    {key: "apple", name: "Apple", file: "components/apple.png", mono: true},
    {key: "linux", name: "Linux", file: "assets/pngs/linux-logo.png", mono: true}
]

function effectiveType(type) {
    return type === "text" || type === "linux" ? type : "apple"
}

// Add a PNG here when a translated label starts with a different letter.
function textIcon(label) {
    const initial = String(label).trim().charAt(0).toUpperCase()
    return ({T: "text-t.png"})[initial] || "text-t.png"
}

function url(path) {
    return "file://" + path.split("/").map(encodeURIComponent).join("/")
}

function maxBarSize(type) {
    return type === "linux" ? 20 : 28
}

// Older choices resolve to Apple without modifying the stored source.
function source(options, shell, inBar = false) {
    const type = effectiveType(options && options.logoType)
    if (type === "text") return ""
    if (type === "linux" && (inBar || options.preview)) return url(shell + "/components/logo/linux-preview.png")
    return url(shell + "/" + presets.find(item => item.key === type).file)
}

function color(options, follow) {
    if (options && options.logoColorMode === "custom" && /^#[0-9a-f]{6}$/i.test(options.logoColor)) return options.logoColor
    return follow
}

// The startup screen is black; a colour that disappears on it becomes white.
function startupColor(options) {
    var chosen = color(options, "#ffffff")
    if (!chosen) return ""
    var light = [1, 3, 5].map(function(at) {
        var value = parseInt(chosen.slice(at, at + 2), 16) / 255
        return value <= 0.04045 ? value / 12.92 : Math.pow((value + 0.055) / 1.055, 2.4)
    })
    return 0.2126 * light[0] + 0.7152 * light[1] + 0.0722 * light[2] < 0.05 ? "#ffffff" : chosen
}
