import QtQuick
import qs.components.glass

// One material for both panel editing actions; the owning panel supplies only
// its registered scene backdrop, never an extra opaque/tinted rectangle.
BoxGlass {
 objectName:'panel-edit-material'
 height:28
 radius:14
 color:'transparent'
 light:'transparent'
 rimStrength:1
}
