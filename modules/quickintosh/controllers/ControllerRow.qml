pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.settingsapp
import qs.services

SettingsRow {
    id: row
    controllerPage: true
    readonly property var host:Controllers.consolePanel
    readonly property bool customFocus:!!host
    controllerSurface:surface.item
    Loader {
        id:surface
        anchors.fill:parent
        active:!!row.host
        sourceComponent:GamePadRow {entry:row}
    }
    Layout.minimumHeight: host || Controllers.settingsClient ? 0 : description ? 64 : 48
    Layout.preferredHeight: Math.max(implicitHeight,Layout.minimumHeight)
    property bool padIgnore: !available
    property var padStep: !available ? null : kind==="choice" && choices.length ? stepChoice :
        host && kind==="slider" ? stepAmount : null
    function stepAmount(delta) {
        committed(Math.max(minimum,Math.min(maximum,Math.round((number+step*delta)*10000)/10000)))
    }
    function stepChoice(delta) {
        if(host && label==="Controller layout"){host.studio?.showModels();return}
        picked((Math.max(0,selection)+delta+choices.length)%choices.length)
    }
    function padActivate() {
        if (!available) return
        if (kind==="switch") toggled(!checked)
        else if (kind==="button" || kind==="navigate") activated()
        else if (host && kind==="slider") host.navigator.adjusting=!host.navigator.adjusting
        else if (host && (kind==="choice" || kind==="color")) host.studio?.options(row)
        else if (kind==="choice" && choices.length) stepChoice(1)
    }
    property bool useInner: host ? kind==="field" || kind==="info" : !["button","navigate","switch","choice"].includes(kind)
}
