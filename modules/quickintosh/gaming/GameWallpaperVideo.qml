pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// One silent local decoder for the foreground surface, released when covered.
Loader {
    id:motion
    anchors.fill:parent
    property string movie:GameImages.movie(GameImages.style,GameImages.prefs.gamingHubPhoto)
    property bool permitted:true
    property bool failed:false
    readonly property bool showing:!!item?.showing
    active:visible && permitted && !failed && !!movie && GameImages.enabled &&
        !GameImages.prefs.reduceMotion && !Controllers.protectedGame && !Controllers.gameId
    onMovieChanged:failed=false
    sourceComponent:GamePreview {
        file:motion.movie
        repeat:true
        wallpaper:true
        onComplete:motion.failed=true
    }
}
