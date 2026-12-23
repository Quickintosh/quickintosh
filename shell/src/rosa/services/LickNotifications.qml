pragma Singleton
import Quickshell
import QtQuick
import qs.rosa.services
Singleton {
 readonly property bool consumePopups: IslandConfig.s("enabled") && IslandConfig.on("notif") && IslandConfig.s("eatPopups")
 function receive(n) { if (!IslandConfig.s("enabled") || !IslandConfig.on("notif")) return; NotifHistory.live=n; NotifHistory.add(n) }
}
