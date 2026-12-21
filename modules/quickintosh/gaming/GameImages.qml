pragma Singleton
import Quickshell
import qs.services

// A desktop icon is not cover art. Only use a photo, banner or cover
// identified by the library. This lookup never schedules network work.
Singleton {
    readonly property var prefs: SettingsPreferences.accessibility
    readonly property bool enabled: prefs.gamingBackdrop && !prefs.increaseContrast && !prefs.reduceTransparency

    // Keep the library independent of the last selected game while browsing
    // system apps, folders or an empty catalogue.
    readonly property string libraryScene:enabled ? Quickshell.shellDir+"/assets/wallpapers/jonatan.jpg":""

    // Use a scene from the selected title for the handoff, leaving its
    // library banner available as the fallback for entries without stills.
    function opening(game) {
        if(!enabled || !game)return ""
        return game.stills?.[0] || landscape(game)
    }
    function landscape(game,browsing=false) {
        if (!enabled || !game) return ""
        if(browsing && game.stills?.length)return game.stills[2] || game.stills[0]
        return game.banner || game.stills?.[0] || (game.cover && game.image) || game.capsule || ""
    }
}
