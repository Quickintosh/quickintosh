import QtQuick
import Quickshell
import qs.services

Item {
    id: dial
    property string face: "numbered"
    property string city: ""
    property var reading: null
    property bool localClock: false
    property color ink: Theme.textPrimary
    readonly property real unit: Math.min(width, height)
    readonly property bool indices: face === "indices" || face === "cityIndices"
    readonly property bool quarter: face === "quarter" || face === "cityQuarter"
    readonly property bool digital: face === "cityDigital"
    readonly property bool ready: localClock || !!reading?.valid
    readonly property int minutes: localClock ? tick.minutes : reading?.minute || 0
    readonly property int hours: localClock ? tick.hours : reading?.hour || 0
    SystemClock {
        id: tick
        enabled: dial.visible
        precision: SettingsPreferences.accessibility.reduceMotion || dial.digital ? SystemClock.Minutes : SystemClock.Seconds
    }
    Item {
        anchors.centerIn: parent
        width: dial.unit; height: width
        visible: !dial.digital && dial.ready
        Repeater {
            model: dial.indices ? 12 : 60
            delegate: Item {
                required property int index
                anchors.fill: parent
                rotation: index * (dial.indices ? 30 : 6)
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: dial.unit * .041
                    width: Math.max(1, dial.unit * (dial.indices ? .021 : .009))
                    height: dial.unit * (dial.indices ? .094 : index%5===0 ? .06 : .027)
                    radius: width/2; color: dial.ink
                    opacity: index%5===0 || dial.indices ? 1 : .52
                }
            }
        }
        Repeater {
            model: dial.indices ? 0 : dial.quarter ? 4 : 12
            delegate: Text {
                required property int index
                readonly property int number: (index+1)*(dial.quarter ? 3 : 1)
                text: number
                x: (0.5 + .326*Math.sin(number*Math.PI/6))*dial.unit - width/2
                y: (0.5 - .326*Math.cos(number*Math.PI/6))*dial.unit - height/2
                font.pixelSize: dial.unit*.101; font.weight: Font.DemiBold; color: dial.ink
            }
        }
        Repeater {
            model: SettingsPreferences.accessibility.reduceMotion ? 2 : 3
            delegate: Item {
                required property int index
                anchors.fill: parent
                rotation: index===0 ? dial.hours*30 + dial.minutes/2 : index===1 ? dial.minutes*6 + tick.seconds*.1 : tick.seconds*6
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: Math.max(1,dial.unit*[.035,.024,.011][index])
                    y: dial.unit*[.254,.14,.086][index]
                    height: dial.unit*(index===2 ? .60:.517)-y
                    radius: width/2; color: index===2 ? "#ff9500" : dial.ink
                }
            }
        }
    }
    Text {
        anchors.centerIn: parent
        width: parent.width*.92
        horizontalAlignment: Text.AlignHCenter
        visible: dial.digital || !dial.ready
        text: dial.reading?.time || "—"
        color: dial.ink; font.pixelSize: dial.unit*.33; minimumPixelSize: 10; fontSizeMode: Text.HorizontalFit
        font.weight: Font.Medium
    }
    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height/2 - dial.unit*(dial.digital ? .37:.21)
        width: dial.unit*.58; elide: Text.ElideRight; horizontalAlignment: Text.AlignHCenter
        text: dial.unit<90 ? dial.city.slice(0,3).toUpperCase():dial.city; color: dial.ink; opacity: .8; font.pixelSize: Math.max(7,dial.unit*.081)
    }
    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height/2+dial.unit*(dial.digital ? .22:.127)
        text: dial.reading?.offset || ""; color: dial.ink; opacity: .78
        font.pixelSize: Math.max(7,dial.unit*.078)
    }
}
