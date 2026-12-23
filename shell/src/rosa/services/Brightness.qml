pragma Singleton
import QtQuick
import Quickshell
import qs.services
Singleton{
 readonly property bool available:BrightnessController.available
 readonly property real value:BrightnessController.value
 readonly property string device:'display'
 function set(fraction){BrightnessController.set(fraction)}
 function change(delta){BrightnessController.change(delta)}
}
