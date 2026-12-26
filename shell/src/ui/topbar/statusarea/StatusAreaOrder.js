.pragma library

var DEFAULT_ITEM_ORDER = [
    "tray",
    "runningApps",
    "btDevices",
    "screenSharing",
    "display",
    "stats",
    "volume",
    "ethernet",
    "notifications",
    "spotlight",
    "controlCenter",
    "ai",
    "bluetooth",
    "wifi",
    "battery",
    "weather",
    "clock"
];

var ITEM_META = {
    tray: { label: "System tray icons", toggle: "showSystemTray", defaultVisible: true },
    runningApps: { label: "Running apps", toggle: "showRunningApps", defaultVisible: true },
    btDevices: { label: "Bluetooth devices", toggle: "showBluetoothDevices", defaultVisible: true },
    screenSharing: { label: "Screen sharing", toggle: "showScreenSharing", defaultVisible: true },
    display: { label: "Display", toggle: "brightnessVisible", defaultVisible: false },
    stats: { label: "System stats", toggle: "showStats", defaultVisible: true },
    volume: { label: "Sound", toggle: "volumeVisible", defaultVisible: true },
    ethernet: { label: "Ethernet", toggle: "showEthernet", defaultVisible: true },
    notifications: { label: "Notifications", toggle: "showNotifications", defaultVisible: true },
    spotlight: { label: "Spotlight", toggle: "showSpotlight", defaultVisible: true },
    controlCenter: { label: "Control Center", toggle: "showControlCenter", defaultVisible: true },
    ai: { label: "AI", toggle: "showAI", defaultVisible: true },
    bluetooth: { label: "Bluetooth", toggle: "showBluetooth", defaultVisible: true },
    wifi: { label: "Wi-Fi", toggle: "showWifi", defaultVisible: true },
    battery: { label: "Battery", toggle: "batteryVisible", defaultVisible: true },
    weather: { label: "Weather", toggle: "weatherVisible", defaultVisible: false },
    clock: { label: "Clock", toggle: "clockVisible", defaultVisible: true }
};

function defaultOrder() {
    return DEFAULT_ITEM_ORDER.slice();
}

function normalizeOrder(saved) {
    var known = {};
    var i;
    for (i = 0; i < DEFAULT_ITEM_ORDER.length; i++) known[DEFAULT_ITEM_ORDER[i]] = true;
    var result = [];
    var seen = {};
    if (saved && saved.length) {
        for (i = 0; i < saved.length; i++) {
            var id = String(saved[i] || "");
            if (id && known[id] && !seen[id]) {
                seen[id] = true;
                result.push(id);
            }
        }
    }
    for (i = 0; i < DEFAULT_ITEM_ORDER.length; i++) {
        var fallback = DEFAULT_ITEM_ORDER[i];
        if (!seen[fallback]) {
            seen[fallback] = true;
            result.push(fallback);
        }
    }
    return result;
}

function moveItem(order, id, delta) {
    var list = normalizeOrder(order);
    var idx = list.indexOf(id);
    if (idx < 0) return list;
    var target = idx + delta;
    if (target < 0 || target >= list.length) return list;
    var moved = list.splice(idx, 1)[0];
    list.splice(target, 0, moved);
    return list;
}

// Keep closed apps in savedAppOrder so reopening puts them back in place.
function mergeAppOrder(savedAppOrder, currentKeys) {
    var result = [];
    var seen = {};
    var i, key;
    if (savedAppOrder && savedAppOrder.length) {
        for (i = 0; i < savedAppOrder.length; i++) {
            key = String(savedAppOrder[i] || "");
            if (key && !seen[key]) {
                seen[key] = true;
                result.push(key);
            }
        }
    }
    if (currentKeys && currentKeys.length) {
        for (i = 0; i < currentKeys.length; i++) {
            key = String(currentKeys[i] || "");
            if (key && !seen[key]) {
                seen[key] = true;
                result.push(key);
            }
        }
    }
    return result;
}

function sortApps(apps, savedAppOrder) {
    if (!apps || !apps.length) return [];
    var rank = {};
    var i;
    if (savedAppOrder && savedAppOrder.length) {
        for (i = 0; i < savedAppOrder.length; i++) {
            var k = String(savedAppOrder[i] || "");
            if (k && rank[k] === undefined) rank[k] = i;
        }
    }
    var indexed = [];
    for (i = 0; i < apps.length; i++) {
        var entry = apps[i];
        var key = String(entry && entry.key || "");
        indexed.push({
            entry: entry,
            pos: rank[key] !== undefined ? rank[key] : 100000 + i
        });
    }
    indexed.sort(function (a, b) { return a.pos - b.pos; });
    var out = [];
    for (i = 0; i < indexed.length; i++) out.push(indexed[i].entry);
    return out;
}

function labelFor(id) {
    return ITEM_META[id] ? ITEM_META[id].label : id;
}

function toggleKeyFor(id) {
    return ITEM_META[id] ? ITEM_META[id].toggle : "";
}

function defaultVisibleFor(id) {
    return ITEM_META[id] ? ITEM_META[id].defaultVisible : true;
}

function indexOfItem(order, id) {
    var list = normalizeOrder(order);
    var idx = list.indexOf(id);
    return idx >= 0 ? idx : list.length;
}
