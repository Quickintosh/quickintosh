pragma Singleton
import QtQuick
import Quickshell
import qs.services

// Keep compositor and desktop effects off. The console times only visible UI.
Singleton {
    readonly property real scale: SettingsPreferences.accessibility.reduceMotion ? 0 :
        Math.max(0, Math.min(3, ShellMotion.speed * RenderingState.motionScale))
    function duration(ms) { return Math.round(ms * scale) }
}
