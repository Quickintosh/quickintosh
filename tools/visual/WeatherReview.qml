import QtQuick
import Quickshell
import ReviewClock 1.0
import qs.services
import qs.ui.widgets.types as Widgets

ShellRoot {
    id: review
    readonly property string theme: Quickshell.env("REVIEW_THEME")
    readonly property bool light: theme === "light"
    readonly property var cases: ["empty", "compact", "night", "equal", "pt", "rain-0", "rain-25", "rain-50", "rain-75", "rain-100"]
    property int frame: -1
    property real pulse: 0
    NumberAnimation on pulse { from: 0; to: 1; duration: 10000; loops: Animation.Infinite }

    PanelWindow {
        implicitWidth: 480
        implicitHeight: 560
        anchors { top: true; left: true }
        Rectangle {
            id: scene
            anchors.fill: parent
            color: review.light ? "#eeeeef" : "#19191a"
            Widgets.WeatherWidget {
                id: main
                anchors.horizontalCenter: parent.horizontalCenter
                y: 12
                size: review.frame === 1 ? "s" : "l"
                width: size === "s" ? 158 : 358
                height: width
                look: ({light: review.light})
                widgetData: ({weatherBackground: "atmosphere", weatherSpeed: 0})
            }
            Widgets.WeatherWidget {
                id: medium
                anchors.horizontalCenter: parent.horizontalCenter
                y: 388
                size: "m"
                width: 338
                height: 158
                look: ({light: review.light})
                widgetData: ({weatherBackground: "atmosphere", weatherSpeed: 0, weatherLocation: false})
            }
        }
    }
    function stage() {
        ++frame
        if (frame === cases.length) { Qt.quit(); return }
        if (frame <= 5) {
            ShellConfig.options.general.language = frame === 4 ? "pt_BR" : frame === 3 ? "es" : "en"
            WeatherState.available = frame !== 0
            WeatherState.city = frame ? "São José dos Campos" : ""
            WeatherState.tempC = -2.6
            WeatherState.description = frame ? "Nuvens passageiras" : ""
            WeatherState.weatherCode = [3, 0, 2, 45, 95, 65][frame]
            WeatherState.isDay = frame !== 2
            WeatherState.hourly = frame ? [0, 0, 2, 2, 3, 45].map((code, i) => ({
                time: "2026-11-10T" + ["22", "23", "00", "01", "12", "13"][i] + ":00",
                code, isDay: i % 2 === 0, temp: -3 + i
            })) : []
            WeatherState.forecast = frame ? [65, 71, 95, 2, 3, 3].map((code, i) => ({
                date: "2026-11-" + (10 + i), code,
                tempMin: frame === 3 ? 5 : -3 + i, tempMax: frame === 3 ? 5 : 12 + i
            })) : []
        }
        for (const widget of [main, medium]) {
            const sky = widget.children.find(child => child.objectName === "weather-atmosphere")
            sky.shaderTime = 8 + Math.max(0, frame - 5) * 1.25
        }
        driver.step(300)
    }
    ReviewTime {
        id: driver
        onReady: {
            if (review.frame < 0) { review.stage(); return }
            const path = Quickshell.env("REVIEW_PATH") + "/" + review.theme + "-" + review.cases[review.frame] + ".png"
            if (!scene.grabToImage(result => {
                if (!result.saveToFile(path)) { Qt.exit(2); return }
                review.stage()
            })) Qt.exit(3)
        }
    }
    Component.onCompleted: {
        RenderingState.options.ambientAnimations = true
        SettingsPreferences.accessibility.reduceMotion = false
        ShellConfig.options.appearance.mode = theme
        driver.step(500)
    }
}
