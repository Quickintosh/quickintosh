pragma Singleton
import QtQuick
import qs.services

QtObject {
    function channel(c) {
        return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)
    }
    function luminance(c) {
        return 0.2126 * channel(c.r) + 0.7152 * channel(c.g) + 0.0722 * channel(c.b)
    }
    readonly property color activeInk: {
        const limit = SettingsPreferences.accessibility.increaseContrast ? 0.095 : 0.18
        let c = Theme.accent
        for (let i = 0; i < 12 && luminance(c) > limit; ++i)
            c = Qt.darker(c, 1.12)
        return Qt.rgba(c.r, c.g, c.b, 1)
    }
}
