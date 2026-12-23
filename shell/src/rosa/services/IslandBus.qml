pragma Singleton

import Quickshell
import QtQuick

Singleton {
    id: root

    signal screenshotSaved(string path)
    signal settingsRequested()
    signal failed(string glyph, string text)
    signal finished(string glyph, string text)

    property real isleX: 0
    property real isleY: 0
    property real isleW: 0
    property real isleH: 0
    property string isleScreen: ""
    property int watch: 0
    property bool locked: false
    property var expandedScreens: ({})
    function setExpanded(screen, on) {
        const next=Object.assign({},expandedScreens);
        if(on) next[screen]=true; else delete next[screen];
        expandedScreens=next;
    }
    property bool crabDemo: false

    signal calendarAt(real ms)
    signal sysOpen()
    signal procsOpen()
}
