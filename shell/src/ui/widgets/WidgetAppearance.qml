import QtQuick
import Quickshell.Hyprland
import qs.services

// How a widget looks: its own theme, or the one of all widgets, in the current light or dark mode.
QtObject {
    id: root

    required property var widgetData
    property bool themed: true

    readonly property var resolved: WidgetRegistry.resolve(root.widgetData)
    readonly property string requestedStyle: (root.widgetData.theme || "auto") === "auto" ? WidgetState.widgetStyle : root.widgetData.theme
    readonly property string style: root.requestedStyle === "auto" ? (Theme.isLight ? "light" : "dark")
        : root.requestedStyle === "dark" && root.widgetData.theme !== "dark" && !AppearanceState.iconDark ? "light" : root.requestedStyle
    readonly property bool colored: root.style === "color" && root.resolved.type !== "weather"
    readonly property string material: {
        if (root.colored) return "color"
        if (root.widgetData.material !== "auto" && root.widgetData.material) return root.widgetData.material
        if (root.widgetData.type === "weather" && root.widgetData.weatherBackground !== "atmosphere") return "glass"
        if (root.style === "transparent") return "transparent"
        if (["glass", "clear"].includes(root.style)) return "glass"
        return ["dark", "light", "tinted"].includes(root.style) ? "solid" : WidgetState.widgetMaterial
    }
    readonly property bool muted: root.widgetData.type !== "image" && root.style !== "color" && root.widgetData.dimWithDesktop === true
        && WidgetState.galleryZone === "" && (WidgetState.dimWidgets === "always" || (WidgetState.dimWidgets === "auto" && !!Hyprland.activeToplevel))

    readonly property WidgetPalette palette: WidgetPalette {
        fixedGlass: !root.themed && root.material === "glass"
        theme: root.style
    }
    readonly property color fill: {
        const tint = WidgetState.effectiveWidgetTint
        return root.style === "tinted" ? Qt.tint(root.palette.background, Qt.rgba(tint.r, tint.g, tint.b, 0.32)) : root.palette.background
    }
}
