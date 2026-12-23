pragma Singleton
import QtQuick
import Quickshell

Singleton {
    id: root

    readonly property var styles: [
        { name: "SF Pro",           family: "SF Pro Display", italic: false, spacing: 0 },
        { name: "SF Pro Rounded",   family: "SF Pro Rounded", italic: false, spacing: 0 },
        { name: "SF Pro Italic",  family: "SF Pro Display", italic: true,  spacing: 0 },
        { name: "SF Mono",          family: "SF Mono",        italic: false, spacing: 0 },
        { name: "Serif",            family: "serif",          italic: false, spacing: 0 },
        { name: "Spaced Rounded",   family: "SF Pro Rounded", italic: false, spacing: 6 }
    ].concat(WidgetFonts.families.slice(4).map((family,i)=>({name:WidgetFonts.names[i+4],family:family,italic:false,spacing:0})))

    function styleAt(i) {
        const n = root.styles.length
        return root.styles[Math.max(0, Math.min(n - 1, Math.round(i)))]
    }

    function weightFor(v, family) {
        const c = Math.max(0, Math.min(1, v))
        const weight = Math.round((100 + c * 800) / 100) * 100
        // Baloo 2's bundled variable font ends at 800. Asking Qt for 900
        // extrapolates the outline and leaves a spur on glyphs such as "9".
        return family === "Baloo 2" ? Math.min(800, weight) : weight
    }
}
