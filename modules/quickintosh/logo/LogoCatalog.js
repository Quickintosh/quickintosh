.pragma library

// Largest accepted picture, and the size every stored logo has.
var SIZE = 512

// "mono" marks are a single colour by design and follow the text around them.
var presets = [
    {key: "mac", name: "Mac", file: "components/logo/mac.png", mono: true},
    {key: "quickintosh", name: "Quickintosh", file: "components/logo/quickintosh.png", mono: true},
    {key: "linux", name: "Linux", file: "assets/pngs/linux-logo.png", mono: true}
]

function effectiveType(type) {
    return type === "image" || type === "linux" || type === "quickintosh" ? type : "mac"
}

function url(path) {
    return "file://" + path.split("/").map(encodeURIComponent).join("/")
}

function maxBarSize(type) {
    return type === "linux" ? 20 : 28
}

// Older choices resolve to Mac without modifying the stored source.
function source(options, shell, inBar = false, pixels = 0, home = "") {
    const type = effectiveType(options && options.logoType)
    if (type === "image" && options.logoSource) {
        const path = String(options.logoSource)
        return url(path.startsWith("~/") ? home + path.slice(1) : path)
    }
    if (type === "linux" && (inBar || options.preview) && pixels > 0) {
        const sizes = [12,14,16,18,20,24,25,30,32,36,40,45,48,54,64,72]
        const edge = sizes.find(n => n >= pixels)
        if (edge) return url(shell + "/components/logo/linux-" + edge + ".png")
    }
    if (type === "linux" && (inBar || options.preview)) return url(shell + "/components/logo/linux-preview.png")
    return url(shell + "/" + (presets.find(item => item.key === type) || presets[0]).file)
}

function color(options, follow) {
    if (options && options.logoColorMode === "custom" && /^#[0-9a-f]{6}$/i.test(options.logoColor)) return options.logoColor
    if (options && options.logoType === "image" && options.logoSource && options.logoColorMode === "original") return ""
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
