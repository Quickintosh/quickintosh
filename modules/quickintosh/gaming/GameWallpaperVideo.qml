pragma ComponentBehavior: Bound
import QtQuick
import qs.services
import qs.components.glass

// One silent local decoder for the foreground surface, released when covered.
Loader {
    id:motion
    anchors.fill:parent
    property string movie:GameImages.movie(GameImages.style,GameImages.prefs.gamingHubPhoto)
    property bool permitted:true
    property bool failed:false
    readonly property bool engine:movie.startsWith("engine:")
    readonly property bool showing:engine ? !!item?.hasFrame : !!item?.showing
    active:visible && permitted && !failed && !!movie && GameImages.enabled &&
        !GameImages.prefs.reduceMotion && !Controllers.protectedGame && !Controllers.gameId
    onMovieChanged:failed=false
    sourceComponent:engine ? relay : decoder
    Component {
        id:relay
        AnimatedBackdrop {path:motion.movie;playing:motion.permitted}
    }
    Component {
        id:decoder
        GamePreview {
            file:motion.movie
            repeat:true
            wallpaper:true
            onComplete:motion.failed=true
        }
    }
}
