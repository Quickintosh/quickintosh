    readonly property string lowPowerRule: ShellConfig.options.battery.lowPowerRule || "never"
    readonly property bool onBattery: UPower.onBattery
    function profileFor(rule,discharging) {
        return rule === "always" || (rule === "only-battery" && discharging) ||
               (rule === "only-ac" && !discharging) ? "power-saver" : "balanced"
    }
    function setLowPowerRule(rule) {
        if (!["always","never","only-battery","only-ac"].includes(rule)) return
        ShellConfig.setPowerProfile(profileFor(rule,onBattery), rule)
    }
}
