pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Services.UPower
import "BatterySources.js" as Sources

Singleton {
    id: root
    function bluetooth(devices,prefix) {
        return devices.map(d=>{
            const gamepad=/gaming|joystick|gamepad/i.test(d.icon)
            return {link:Sources.deviceTag(prefix,d),
                name:d.name || d.deviceName, connected:d.connected, paired:d.paired,
                connection:"Bluetooth", icon:BluetoothState.deviceIcon(d), gamepad:gamepad,
                battery:d.batteryAvailable && d.connected ? Sources.percent(d.battery) : -1}
        })
    }

    function powerIcon(type) {
        switch(type) {
        case UPowerDeviceType.Keyboard: return "devices/keyboard.svg"
        case UPowerDeviceType.Mouse: return "devices/mouse.svg"
        case UPowerDeviceType.Headset:
        case UPowerDeviceType.Headphones:
        case UPowerDeviceType.Speakers: return "devices/airpods-pro.svg"
        case UPowerDeviceType.Phone: return "devices/smartphone.svg"
        default: return "notch/battery.svg"
        }
    }
    function upower(devices,prefix) {
        const list=[]
        for (const d of devices) {
            if(!d || !d.ready || d.powerSupply || d.isLaptopBattery ||
                    (d.type===UPowerDeviceType.Battery && !d.isPresent) ||
                    d.type===UPowerDeviceType.LinePower || d.type===UPowerDeviceType.Ups) continue
            const bt=String(d.nativePath).startsWith("/org/bluez/")
            const full=d.state===UPowerDeviceState.FullyCharged
            const valid=d.state!==UPowerDeviceState.Unknown || d.percentage>0
            list.push({link:Sources.pathTag(prefix,d.nativePath), name:d.model || I18n.tr("Accessory"),
                connection:bt?"Bluetooth":"", bluetooth:bt, gamepad:d.type===UPowerDeviceType.GamingInput,
                icon:powerIcon(d.type), charging:d.state===UPowerDeviceState.Charging,
                full:full, battery:valid ? Sources.percent(d.percentage) : -1})
        }
        return list
    }

    function pairedController(pad,pads,prefix) {
        return Sources.pairedController(pad,pads,BluetoothState.devices,prefix)
    }
    function resolve(pads,prefix) {
        return Sources.resolve(pads,bluetooth(BluetoothState.devices,prefix),upower(UPower.devices?.values || [],prefix))
    }
}
