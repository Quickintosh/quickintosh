.pragma library

// The provider sends wall-clock times in the forecast location. Do not apply
// the desktop's timezone when reading the hour.
function hourLabel(time, language) {
    const hour = Number(time.slice(11, 13))
    if (language !== "en") return hour + "h"
    return (hour % 12 || 12) + (hour < 12 ? "AM" : "PM")
}

function days(forecast, today, weekday, condition) {
    const visible = forecast.slice(0, 5)
    if (!visible.length) return []
    const minimum = Math.min(...visible.map(day => day.tempMin))
    const maximum = Math.max(...visible.map(day => day.tempMax))
    const span = Math.max(1, maximum - minimum)
    return visible.map((day, index) => ({
        label: index ? weekday(new Date(day.date + "T12:00:00").getDay()) : today,
        kind: condition(day.code, true),
        low: day.tempMin,
        high: day.tempMax,
        start: (day.tempMin - minimum) / span,
        extent: (day.tempMax - day.tempMin) / span
    }))
}
