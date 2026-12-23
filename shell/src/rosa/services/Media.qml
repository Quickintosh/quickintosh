pragma Singleton

import Quickshell
import qs.services as Native
import Quickshell.Services.Mpris
import QtQuick
import qs.rosa.services

Singleton {
    id: root

    property var player: Native.MprisState.activePlayer

    readonly property bool has: player !== null
    readonly property bool playing: has && player.isPlaying

    readonly property string title:  has && player.trackTitle  ? player.trackTitle  : ""
    readonly property string artist: has && player.trackArtist ? player.trackArtist : ""
    readonly property string art: has && player===Native.MprisState.activePlayer ? Native.MprisState.compactArtUrl : has ? Native.MprisState.artworkFor(player) : ""
    readonly property string source: has && player.identity    ? player.identity    : ""

    readonly property bool canNext: has && player.canGoNext
    readonly property bool canPrev: has && player.canGoPrevious
    readonly property bool canToggle: has && player.canTogglePlaying

    readonly property bool hasPosition:
        has && player.positionSupported && player.lengthSupported && player.length > 0

    readonly property real progress:
        hasPosition ? Math.max(0, Math.min(1, player.position / player.length)) : 0

    readonly property string label: {
        if (!has) return "";
        if (artist === "" || title.indexOf(artist) !== -1) return title;
        return artist + " — " + title;
    }

    function pick() { player = Qt.binding(function() { return Native.MprisState.activePlayer }) }

    function toggle()   { if (canToggle) { Sfx.press(); player.togglePlaying(); } }
    function next()     { if (canNext)   { Sfx.swoosh(); player.next(); } }
    function previous() { if (canPrev)   { Sfx.swoosh(); player.previous(); } }

    function seekTo(fraction) {
        if (!hasPosition || !player.canSeek) return;
        player.position = Math.max(0, Math.min(1, fraction)) * player.length;
    }

    function clock(seconds) {
        if (!isFinite(seconds) || seconds < 0) seconds = 0;
        const total = Math.floor(seconds);
        const m = Math.floor(total / 60);
        const s = total % 60;
        return m + ":" + (s < 10 ? "0" + s : s);
    }

    Connections {
        target: Mpris.players
        function onValuesChanged() { root.pick(); }
    }

    property bool positionHeld:false
    readonly property bool needsPosition:!Native.GameMode.quickGaming && root.playing && root.hasPosition
    function syncPosition(){if(positionHeld===needsPosition)return;positionHeld=needsPosition;Native.MprisState.watchPosition(positionHeld)}
    onNeedsPositionChanged:syncPosition()
    Component.onDestruction:if(positionHeld)Native.MprisState.watchPosition(false)

    Component.onCompleted:{pick();syncPosition()}
}
