pragma ComponentBehavior: Bound
import QtQuick
import "Forecast.js" as Forecast
import qs.components
import qs.services

WidgetBase {
    id: w
    fullBleed: true
    WeatherAtmosphere{
        anchors.fill:parent;z:0
        visible:w.widgetData?.weatherBackground==='atmosphere'
        kind:w.hasData ? w.kind:''
        conditionCode:WeatherState.weatherCode
        daylight:WeatherState.isDay
        active:w.widgetData?.weatherAnimated!==false && !w.isSnapshot
        intensity:w.widgetData?.weatherIntensity ?? 1
        speed:w.widgetData?.weatherSpeed ?? 1
        lightning:w.widgetData?.weatherLightning!==false
        dropColor:w.widgetData?.weatherDropColor || '#9cd9ff'
    }

    readonly property bool isSmall: w.size === "s"
    readonly property bool isMedium: w.size === "m"
    readonly property bool isLarge: w.size === "l"

    readonly property bool dark: w.hasData || (w.look ? !w.look.light : true)
    readonly property string fam: "SF Pro Text"
    readonly property real s: w.isLarge ? Math.min(w.width, w.height) / 358 : Math.min(w.height / 158,w.width / (w.isMedium ? 338:158))
    readonly property real pad: 15 * w.s

    function fa(a) { return w.dark ? Qt.rgba(1, 1, 1, a) : Qt.rgba(0, 0, 0, a) }
    readonly property color fg: w.fa(w.dark ? 0.96 : 0.86)
    readonly property color fgSub: w.fa(w.dark ? 0.62 : 0.52)
    readonly property color fgHour: w.fa(w.dark ? 0.85 : 0.70)
    readonly property color line: w.fa(w.dark ? 0.16 : 0.12)
    readonly property color barTrack: w.fa(w.dark ? 0.22 : 0.14)
    readonly property color barFill: w.fa(w.dark ? 0.85 : 0.62)

    readonly property bool hasData: WeatherState.available
    readonly property var today: WeatherState.forecast.length > 0 ? WeatherState.forecast[0] : null
    readonly property string kind: WeatherState.kind
    readonly property int temp: Math.round(WeatherState.tempC)
    readonly property string unit: "°"

    readonly property string hiLo: w.hasData && w.today
        ? I18n.tr("H:") + w.today.tempMax + w.unit + " " + I18n.tr("L:") + w.today.tempMin + w.unit
        : " "

    component Caption: Text {
        color: w.fg
        font {
            family: w.widgetData?.widgetFont || w.fam
            pixelSize: 14 * w.s
            weight: Font.DemiBold
        }
        renderType: Text.CurveRendering
    }

    component Hour: Column {
        id: hour
        required property int index
        required property var modelData
        spacing: w.s * 3
        Caption {
            objectName: "weather-hour-label"
            width: hour.width
            text: hour.index ? Forecast.hourLabel(hour.modelData.time, I18n.lang) : I18n.tr("Now")
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            color: w.fgHour
            font.pixelSize: 12 * w.s
        }
        Item {
            width: hour.width
            height: 20 * w.s
            WeatherIconGlyph {
                anchors.centerIn: parent
                kind: WeatherState._kindFor(hour.modelData.code, hour.modelData.isDay)
                size: 18 * w.s
            }
        }
        Caption {
            objectName: "weather-hour-temperature"
            width: hour.width
            text: hour.modelData.temp + w.unit
            horizontalAlignment: Text.AlignHCenter
            font.pixelSize: 15 * w.s
        }
    }

    Row {
        x: w.pad
        y: w.pad - 1 * w.s
        spacing: 4 * w.s

        Text {
            id: cityText;visible:w.widgetData?.weatherLocation!==false
            text: WeatherState.city !== "" ? WeatherState.city : I18n.tr("Weather")
            width: Math.min(implicitWidth, (w.isLarge ? w.width : 158 * w.s) - 2 * w.pad - 14 * w.s)
            elide: Text.ElideRight
            color: w.fg
            font.family:w.widgetData?.widgetFont || w.fam
            font.pixelSize: 15 * w.s
            font.weight: Font.DemiBold
            renderType: Text.CurveRendering
        }

        Canvas {
            id: loc
            visible:w.widgetData?.weatherLocation!==false && WeatherState.city !== ""
            anchors.verticalCenter: cityText.verticalCenter
            anchors.verticalCenterOffset: 1 * w.s
            width: 9 * w.s
            height: 9 * w.s
            onWidthChanged: requestPaint()
            Connections {
                target: w
                function onDarkChanged() { loc.requestPaint() }
            }
            onPaint: {
                var ctx = getContext("2d")
                ctx.reset()
                ctx.clearRect(0, 0, width, height)
                ctx.fillStyle = w.dark ? "white" : "#1c1c1e"
                ctx.beginPath()
                ctx.moveTo(width, 0)
                ctx.lineTo(0.05 * width, 0.42 * height)
                ctx.lineTo(0.58 * width, 0.46 * height)
                ctx.lineTo(0.62 * width, 1.0 * height)
                ctx.closePath()
                ctx.fill()
            }
        }
    }

    Text {
        x: w.pad - 1 * w.s
        y: 30 * w.s
        text: w.hasData ? (w.temp + w.unit) : "–°"
        color: w.fg
        font.family:w.widgetData?.widgetFont || w.fam
        font.pixelSize: 46 * w.s
        font.weight: Font.Light
        renderType: Text.CurveRendering
    }

    Column {
        id: condCol
        width: w.isLarge ? 150 * w.s : 158 * w.s - 2 * w.pad
        x: w.isLarge ? w.width - w.pad - width : w.pad
        y: w.isLarge ? 36 * w.s : w.height - w.pad + 1 * w.s - implicitHeight
        spacing: 1 * w.s

        Item {
            visible: w.hasData
            width: parent.width
            height: visible ? 23 * w.s : 0

            WeatherIconGlyph {
                x: w.isLarge ? parent.width - width : 0
                kind: w.kind
                size: 20 * w.s
            }
        }

        Caption {
            width: condCol.width
            horizontalAlignment: w.isLarge ? Text.AlignRight : Text.AlignLeft
            text: WeatherState.description
            elide: Text.ElideRight
        }
        Caption {
            width: condCol.width
            horizontalAlignment: w.isLarge ? Text.AlignRight : Text.AlignLeft
            text: w.hiLo
            elide: Text.ElideRight
        }
    }

    Rectangle {
        visible: w.isMedium
        x: 164 * w.s
        y: 16 * w.s
        width: 1
        height: w.height - 32 * w.s
        color: w.line
    }

    Row {
        id: hours
        readonly property int capacity: w.isLarge ? 6 : w.isMedium ? 4 : 0
        readonly property real available: w.isMedium ? w.width - x - w.pad + 4 * w.s : w.width - 2 * w.pad
        x: w.isMedium ? 172 * w.s : w.pad
        y: w.isMedium ? (w.height - height) / 2 : 142 * w.s
        Repeater {
            model: hours.capacity ? WeatherState.hourly.slice(0, hours.capacity) : []
            delegate: Hour { width: hours.available / Math.max(1, hours.capacity) }
        }
    }

    Repeater {
        model: w.isLarge ? [134, 206] : []
        delegate: Rectangle {
            required property int modelData
            x: w.pad
            y: modelData * w.s
            width: w.width - 2 * w.pad
            height: 1
            color: w.line
        }
    }

    component DayText: Caption {
        anchors.verticalCenter: parent.verticalCenter
        horizontalAlignment: Text.AlignRight
        width: 32 * w.s
    }

    Column {
        id: week
        x: w.pad
        y: 210 * w.s
        width: w.width - 2 * w.pad

        Repeater {
            model: w.isLarge ? Forecast.days(WeatherState.forecast, I18n.tr("Today"),
                day => Qt.locale(I18n.lang).dayName(day, Locale.ShortFormat),
                (code, day) => WeatherState._kindFor(code, day)) : []
            delegate: Item {
                id: dayRow
                required property var modelData
                width: week.width
                height: 27 * w.s

                Caption {
                    anchors.verticalCenter: parent.verticalCenter
                    width: 66 * w.s
                    elide: Text.ElideRight
                    text: dayRow.modelData.label
                }
                WeatherIconGlyph {
                    anchors.verticalCenter: parent.verticalCenter
                    x: 72 * w.s
                    size: 18 * w.s
                    kind: dayRow.modelData.kind
                }
                DayText {
                    x: 104 * w.s
                    color: w.fgSub
                    text: dayRow.modelData.low + w.unit
                }
                Rectangle {
                    id: range
                    anchors.verticalCenter: parent.verticalCenter
                    x: 144 * w.s
                    width: dayRow.width - x - 38 * w.s
                    height: 4 * w.s
                    radius: height / 2
                    color: w.barTrack
                    Rectangle {
                        x: range.width * dayRow.modelData.start
                        width: Math.max(range.height, range.width * dayRow.modelData.extent)
                        height: range.height
                        radius: range.radius
                        color: w.barFill
                    }
                }
                DayText {
                    anchors.right: parent.right
                    text: dayRow.modelData.high + w.unit
                }
            }
        }
    }
}
