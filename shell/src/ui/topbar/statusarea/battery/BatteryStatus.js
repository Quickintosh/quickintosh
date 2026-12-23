.pragma library

// UPower reports charge as a fraction. An attached AC adapter is not a
// charging indicator (charge limits and pending states are common).
function read(device, onBattery, saver) {
    const present = !!device && !!device.isLaptopBattery && device.isPresent !== false
    const raw = present ? device.percentage : null
    const valid = typeof raw === "number" && isFinite(raw) && raw >= 0 && raw <= 1
    const percent = valid ? Math.round(raw * 100) : null
    const charging = present && !onBattery && device.state === 1
    const level = valid ? Math.round(percent / 10) * 10 : 0
    return {
        present: present, charging: charging, percent: percent,
        label: valid ? percent + "%" : "—",
        icon: "battery-" + ("00" + level).slice(-3) + (charging ? "-charging" : "") + ".png",
        tint: charging || !valid ? "" : percent <= 10 ? "#ff453a" :
              saver || percent <= 20 ? "#ffcc00" : ""
    }
}
