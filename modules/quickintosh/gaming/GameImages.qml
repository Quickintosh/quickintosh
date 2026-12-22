pragma Singleton
import Quickshell
import qs.services
import qs.components.glass

// A desktop icon is not cover art. Only use a photo, banner or cover
// identified by the library. This lookup never schedules network work.
Singleton {
    readonly property var prefs: SettingsPreferences.accessibility
    readonly property bool enabled: prefs.gamingBackdrop && !prefs.increaseContrast && !prefs.reduceTransparency

    // Keep a still fallback for reduced motion and protected games.
    function desktop(output) {
        const path=WallpaperSettings.pathFor(output) || GlassWallpaper.stillPath || WallpaperSettings.pictureFor(output)
        if(!path || WallpaperSettings.isVideo(path))return ""
        if(path.startsWith("/"))return "file://"+path.split("/").map(encodeURIComponent).join("/")
        return path
    }
    property string output:Quickshell.screens[0]?.name || ""
    readonly property int style:Number(prefs.gamingHub?.[1] || 0)
    function background(mode,photo,monitor){
        if(!enabled || (!prefs.reduceMotion && movie(mode,photo,monitor)))return ""
        if(mode===4)return WallpaperSettings.isVideo(photo)?"":photo || ""
        return mode===0?desktop(monitor):""
    }
    function movie(mode,photo,monitor=output){
        if(mode===4)return WallpaperSettings.isVideo(photo)?photo:""
        if(mode!==0 || !WallpaperSettings.options.videoEnabled)return ""
        if(GlassWallpaper.preview)return ""
        const shared=WallpaperSettings.sharedVideos[monitor]
        if(!shared && WallpaperSettings.projectFor(monitor))return "engine:"+monitor
        const path=shared || WallpaperSettings.videoFor(monitor) ||
            (!WallpaperSettings.independent(monitor) && GlassWallpaper.videoActive?WallpaperSettings.options.videoPath:"")
        if(!WallpaperSettings.isVideo(path))return ""
        return path.startsWith("/")?"file://"+path.split("/").map(encodeURIComponent).join("/"):path
    }
    function shade(mode){return ["#000000","#1c1c1e","#101e32","#000000","#000000","#2b1927","#0b2926"][mode] || "#000000"}
    readonly property string libraryScene:background(style,prefs.gamingHubPhoto,output)
    readonly property string musicScene:enabled && MprisState.isPlaying ?
        MprisState.nativeArtUrl || MprisState.expandedArtUrl || "":""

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
