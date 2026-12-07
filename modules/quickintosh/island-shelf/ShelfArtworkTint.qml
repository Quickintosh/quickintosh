import QtQuick
import qs.rosa.reusables as RosaVisual
// Color analysis must never paint its miniature sampling canvas into the UI.
RosaVisual.ArtTint {
 opacity:0
 fallback:'#60606a'
 readonly property color surfaceColor:found ? Qt.rgba(color.r*.32,color.g*.32,color.b*.32,.9):'#e61c1c20'
 onSourceChanged:{found=false;color=fallback}
}
