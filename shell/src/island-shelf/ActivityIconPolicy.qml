pragma Singleton
import QtQuick
import qs.services
import "IconRules.js" as Rules
QtObject {
 id:root
 readonly property var spec:{"icons": ["bell", "clock", "video", "headphones", "smartphone", "laptop", "volume-2", "volume-x", "mic", "mic-off", "sun", "wifi", "vpn", "file-text", "clipboard", "command", "moon", "terminal", "download", "check", "x", "inbox", "cloud", "link", "battery", "battery-status", "battery-charging", "pause", "play", "camera", "music", "grid", "bluetooth", "watch", "chart", "basket", "external", "cpu", "coffee"], "kinds": ["osd", "power", "low", "timer", "alarm", "record", "vpn", "net", "bt", "peri", "notif", "cmd", "cmdfail", "task", "taskfail", "download", "share", "cloud", "tray", "done", "fail", "focus", "route", "print", "clip", "keys", "desk", "remind", "weather", "launch", "stocks", "sales", "aiStats", "breather", "systemStats", "deviceBattery"], "defaults": {"iconPolicySmart": true, "iconPolicyStatus": true, "iconPolicyDevices": true, "iconPolicyColors": true, "iconPolicyAppBadges": true, "iconPolicyCompactSize": 16, "iconPolicyExpandedSize": 28, "iconPolicySatelliteSize": 16, "iconPolicyOverrides": {}, "iconPolicyMeterSize": 16, "iconPolicyStatusOverrides": {}}, "sizes": {"iconPolicyCompactSize": [12, 20], "iconPolicyExpandedSize": [20, 32], "iconPolicySatelliteSize": [12, 18], "iconPolicyMeterSize": [12, 24]}, "statuses": ["completed", "failed", "paused", "disconnected"]}
 readonly property var preferences:ShelfState.utilityPreferences
 function resolve(event,presentation){return Rules.resolve(spec,preferences,event,presentation)}
 function set(key,value){ShelfState.send({action:'utilityPreferences',values:{[key]:value}})}
 function override(kind,icon){const saved=Object.assign({},preferences.iconPolicyOverrides || {});if(icon)saved[kind]=icon;else delete saved[kind];set('iconPolicyOverrides',saved)}
 function stateOverride(state,icon){const saved=Object.assign({},preferences.iconPolicyStatusOverrides || {});if(icon)saved[state]=icon;else delete saved[state];set('iconPolicyStatusOverrides',saved)}
 function reset(){ShelfState.send({action:'utilityPreferences',values:spec.defaults})}
}
