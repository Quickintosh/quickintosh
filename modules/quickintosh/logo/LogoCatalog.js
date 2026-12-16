.pragma library

// Largest accepted picture, and the size every stored logo has.
var SIZE = 512

// "mono" marks are a single colour by design and follow the text around them.
var presets = [
    {key: "apple", name: "Apple", file: "components/apple.png", mono: true},
    {key: "claude", name: "Claude Code", file: "components/logo/claude.png"},
    {key: "chatgpt", name: "ChatGPT", file: "components/logo/chatgpt.png", mono: true},
    {key: "gemini", name: "Gemini", file: "components/logo/gemini.png"},
    {key: "linux", name: "Linux", file: "assets/pngs/linux-logo.png", mono: true}
]

function preset(key) {
    return presets.find(function(item) { return item.key === key }) || null
}

function url(path) {
    return "file://" + path.split("/").map(encodeURIComponent).join("/")
}

// Empty for text logos. Anything missing or unknown is the Apple logo.
function source(options, shell, home) {
    var type = options ? options.logoType : ""
    if (type === "text") return ""
    if (type === "image" && options.logoSource) {
        var path = String(options.logoSource)
        return url(path.indexOf("~/") === 0 ? home + path.slice(1) : path)
    }
    return url(shell + "/" + (preset(type) || presets[0]).file)
}

// Empty means: keep the picture's own colours.
function color(options, follow) {
    var mode = options ? options.logoColorMode : ""
    if (mode === "custom" && /^#[0-9a-f]{6}$/i.test(options.logoColor)) return options.logoColor
    if (mode !== "original" || options.logoType === "text") return follow
    var chosen = preset(options.logoType)
    return chosen && chosen.mono ? follow : ""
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
