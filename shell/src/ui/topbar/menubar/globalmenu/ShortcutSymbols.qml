pragma Singleton
import QtQuick

QtObject {
    id: shortcuts
    // Keep keyboard legends in one place for both measurement and rendering.
    readonly property var legends: ({
        "plus": "+",
        "minus": "-",
        "Left": "←",
        "Right": "→",
        "Up": "↑",
        "Down": "↓",
        "Delete": "⌫",
        "Return": "⏎",
        "Tab": "⇥",
        "space": "Space",
        "grave": "`",
        "slash": "/",
        "bar": "|",
        "Page_Down": "Pg⇓",
        "Page_Up": "Pg⇑"
    })
    readonly property var modifiers: [["SUPER", "❖"], ["ALT", "⌥"], ["SHIFT", "⇧"], ["CTRL", "⌘"]]
    readonly property var prefixes: Object.create(null)

    function format(mods, key) {
        const combination = mods || ""
        if (prefixes[combination] === undefined) {
            prefixes[combination] = modifiers.filter(pair => combination.includes(pair[0]))
                                             .map(pair => pair[1]).join("")
        }
        const text = Object.prototype.hasOwnProperty.call(legends, key) ? legends[key] : key
        return prefixes[combination] + text
    }

    function formatChord(chord) {
        return chord.map(stroke => shortcuts.format(stroke.mods, stroke.key)).join(" ")
    }
}
