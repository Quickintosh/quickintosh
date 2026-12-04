import QtQuick
import QtQml.Models
import Quickshell
import qs.components.glass
import "DesktopInputGeometry.js" as Geometry

Region {
    id: root
    required property var output
    width: output ? output.width : 0
    height: output ? output.height : 0
    readonly property var monitor: GlassTracker.monitorSnapshots.find(value => value.name === root.output?.name) || null
    readonly property string geometryKey: JSON.stringify(Geometry.occlusions(root.monitor, GlassTracker.clientsSnapshot))
    readonly property var occlusions: JSON.parse(root.geometryKey)
    property Instantiator holes: Instantiator {
        model: root.occlusions
        delegate: Region {
            required property var modelData
            intersection: Intersection.Subtract
            x: modelData.x
            y: modelData.y
            width: modelData.width
            height: modelData.height
        }
        onObjectAdded: (index, object) => root.regions.push(object)
        onObjectRemoved: (index, object) => {
            const position = root.regions.indexOf(object)
            if (position >= 0) root.regions.splice(position, 1)
        }
    }
}
