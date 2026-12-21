pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Widgets
import qs.components
import qs.services

ColumnLayout {
    id: music
    required property var panel
    property bool compact: false
    property bool ribbonMode:false
    property bool summaryOnly:false
    property bool cinematic: false
    readonly property bool showingQueue: cinematic && !!stage.item?.showingQueue
    function back() {return !!stage.item?.back()}
    function shortcut(code) {return !!stage.item?.shortcut(code)}
    property real availableHeight: 0
    readonly property int pageSize:cinematic ? stage.item?.pageSize || 1 : pages.perPage
    readonly property int pageIndex:cinematic ? stage.item?.pageIndex || 0 : pages.page
    function changePage(delta) {
        if(cinematic)return !!stage.item?.changePage(delta)
        if (!watching || pages.pages<=1) return false
        pages.go(delta)
        queuedFocus=pages.start
        Qt.callLater(focusRow)
        return true
    }
    readonly property real unit: panel.factor
    readonly property bool small: width < 435 * unit
    readonly property bool playerAvailable: MprisState.hasPlayer
    readonly property string player: MprisState.activePlayer?.dbusName || ""
    readonly property string title: MprisState.trackTitle || MprisState.identity || I18n.tr("Music")
    readonly property string subtitle: [MprisState.trackArtist, compact ? "" : MprisState.trackAlbum].filter(Boolean).join("  •  ") ||
        (playerAvailable ? MprisState.identity : I18n.tr("Now Playing"))
    readonly property string watcher: "quickgaming-" + Date.now() + "-" + Math.random()
    readonly property bool watching: !compact && visible && enabled && !!player && !Controllers.locked
    readonly property var queue: watching && ShelfState.queueData.player === player ? ShelfState.queueData : ({})
    readonly property var tracks: {
        const rows = queue.items || []
        const index = rows.findIndex(t => t.id === queue.current)
        return index < 0 ? rows : rows.slice(index + 1)
    }
    readonly property var firstControl: cinematic ? stage.item?.firstControl || null : summaryOnly ? song : playerAvailable && controls.primary.enabled ? controls.primary : null
    property bool positionActive: false
    property bool disposed: false
    property bool timeout: false
    property string lastPlayer: ""
    property string expandedTrack: ""
    property int queuedFocus: -1
    property string lastStamp: ""
    spacing: 14

    // The Island owns queue subscriptions, edits and the preferred MPRIS player.
    // A compact player never polls position or asks for a TrackList.
    function sync() {
        // A queued sync may still run after a Loader has begun destroying
        // this view. Never release the next player's position watcher.
        if (disposed) return
        if (positionActive !== watching) {
            positionActive = watching
            MprisState.watchPosition(watching)
        }
        if (lastPlayer && (!watching || player !== lastPlayer))
            ShelfState.watchQueue(watcher,lastPlayer,false)
        lastPlayer = watching ? player : ""
        if (watching) ShelfState.watchQueue(watcher,player,true)
    }
    function refresh() {
        if (watching) ShelfState.watchQueue(watcher,player,true)
    }
    function cyclePlayer() {
        const players = MprisState.players
        if (players.length > 1) MprisState.selectPlayer(players[(players.indexOf(MprisState.activePlayer)+1) % players.length])
    }
    function timestamp(seconds) {
        const n = Math.floor(Math.max(0,seconds || 0))
        return Math.floor(n / 60) + ":" + String(n % 60).padStart(2,"0")
    }
    function seek(seconds) {
        if (watching && MprisState.canSeek)
            MprisState.seek(Math.min(MprisState.length,Math.max(0,seconds)))
    }
    function operate(track,operation) {
        if (!watching || !track?.id || !tracks.some(t=>t.id===track.id) || ShelfState.queueReordering) return
        if (operation==="remove" && !queue.editable) return
        queuedFocus = operation==="jump"?0:tracks.findIndex(t=>t.id===track.id)
        expandedTrack = ""
        ShelfState.send({action:"queueAction",player:player,operation:operation,id:track.id})
    }
    function move(track,offset) {
        if (!watching || !queue.reorderable || track.reorderable===false || ShelfState.queueReordering) return
        const from=tracks.findIndex(t=>t.id===track.id)
        const other=tracks[from+offset]
        if (from<0 || !other || other.reorderable===false) return
        queuedFocus = from+offset
        ShelfState.moveQueue(player,track.id,other.id,offset<0 ? "before":"after",String(queue.revision || ""))
    }
    function focusRow() {
        if(cinematic){stage.item?.focusRow();return}
        if (!watching || queuedFocus < 0) return
        const index = Math.max(0,Math.min(queuedFocus, tracks.length-1))
        queuedFocus = -1
        pages.page = Math.floor(index / pages.perPage)
        Qt.callLater(()=>{
            const target=rows.itemAt(index-pages.start)?.trackButton || controls.primary
            if (!visible || !target) return
            if (Controllers.method==="controller") panel.navigator.select(target)
            else if (Controllers.method==="keyboard") target.forceActiveFocus()
        })
    }
    function defaultFocus() { return firstControl || (hub.visible ? hub : null) }
    onPlayerChanged: {
        timeout=false
        expandedTrack=""
        queuedFocus=-1
        if (pages) pages.page=0
        Qt.callLater(sync)
    }
    onWatchingChanged: Qt.callLater(sync)
    Component.onCompleted: sync()
    Component.onDestruction: {
        disposed=true
        if (positionActive) MprisState.watchPosition(false)
        if (lastPlayer) ShelfState.watchQueue(watcher,lastPlayer,false)
    }
    onTracksChanged: {
        const stamp=JSON.stringify(tracks.map(t=>t.id))
        if (stamp===lastStamp) return
        lastStamp=stamp
        if (!tracks.some(t=>t.id===expandedTrack)) expandedTrack=""
        if (queuedFocus>=0) Qt.callLater(focusRow)
    }
    Connections {
        target: MprisState.activePlayer
        enabled: music.watching
        function onTrackChanged() {music.refresh()}
    }
    Timer {
        running: music.watching
        interval: 4000
        repeat: true
        onTriggered: music.refresh()
    }
    Timer {
        running: music.watching && !music.queue.fetched
        interval: 12000
        onTriggered: music.timeout=true
    }

    component Artwork: ClippingRectangle {
        id: artwork
        required property string art
        property real extent: 48
        Layout.preferredWidth: Math.round(extent * music.unit)
        Layout.preferredHeight: Layout.preferredWidth
        radius: Math.round(Math.min(16,extent*.2)*music.unit)
        color: Qt.alpha(music.panel.ink,.09)
        GalleryPngIcon {
            anchors.centerIn: parent
            visible: cover.status!==Image.Ready
            iconName: "music"
            size: Math.round(artwork.width*.47)
            foreground: music.panel.secondary
        }
        Image {
            id: cover
            anchors.fill: parent
            asynchronous: true
            source: artwork.art
            sourceSize: Qt.size(Math.max(1,width*Screen.devicePixelRatio),Math.max(1,height*Screen.devicePixelRatio))
            fillMode: Image.PreserveAspectCrop
            opacity: status===Image.Ready ? 1 : 0
            Behavior on opacity { NumberAnimation {duration:GameMotion.duration(110)} }
        }
    }
    component Song: ColumnLayout {
        required property string heading
        required property string detail
        property bool big: false
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        spacing: 3
        GamePanelText {
            panel: music.panel
            text: parent.heading
            points: parent.big ? 22 : music.ribbonMode ? 20 : 15
            font.letterSpacing: parent.big ? -.45 : -.1
        }
        GamePanelText {
            panel: music.panel
            visible: !!text
            quiet: true
            points: parent.big ? 15 : music.ribbonMode ? 16 : 13
            text: parent.detail
        }
    }

    Loader {
        id:stage
        Layout.fillWidth:true
        Layout.fillHeight:true
        active:music.cinematic
        visible:active
        sourceComponent:GameNowOverlay { session:music }
    }
    Rectangle {
        id: card
        visible: !music.cinematic
        Layout.fillWidth: true
        implicitHeight: main.implicitHeight + 2*margin
        readonly property real margin: (music.ribbonMode ? 0 : music.compact ? 10:16)*music.unit
        radius: 20
        color: music.ribbonMode && !music.panel.solid ? "transparent" : music.panel.fill
        border.color: music.ribbonMode && !music.panel.contrast ? "transparent" : music.panel.edge
        ColumnLayout {
            id: main
            anchors.fill: parent
            anchors.margins: card.margin
            spacing: 8
            GridLayout {
                Layout.fillWidth: true
                columns: music.compact && !music.summaryOnly && (!music.small || music.ribbonMode) && music.playerAvailable ? 2 : 1
                columnSpacing: 6
                rowSpacing: 8
                Button {
                    id: song
                    objectName: "quickgaming-track"
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    implicitHeight: contentItem.implicitHeight
                    hoverEnabled: true
                    padding: 0
                    enabled: music.compact || MprisState.players.length>1
                    Accessible.name: [music.title,music.subtitle,music.compact ? I18n.tr("Playing Next") : I18n.tr("Switch player")].join(" · ")
                    onClicked: if (music.compact) music.panel.openSection("music"); else music.cyclePlayer()
                    onActiveFocusChanged: if (activeFocus) music.panel.navigator.reveal(song)
                    background: Rectangle {
                        radius: 13
                        color: song.hovered ? Qt.alpha(music.panel.ink,.06) : "transparent"
                        border.color: song.visualFocus ? Theme.accent : "transparent"
                    }
                    contentItem: RowLayout {
                        spacing: 12*music.unit
                        Artwork {
                            art: music.cinematic ? "" : MprisState.expandedArtUrl
                            extent: music.ribbonMode ? 64 : music.compact ? 48 : music.small ? 68 : 90
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Layout.minimumWidth: 0
                            spacing: 5
                            GamePanelText {
                                panel: music.panel
                                visible: !music.compact && music.playerAvailable
                                text: MprisState.identity + (MprisState.players.length>1 ? "  ·  "+I18n.tr("Switch player") : "")
                                quiet: true
                            }
                            Song {
                                heading: music.title
                                detail: music.playerAvailable ? music.subtitle : music.compact ?
                                    I18n.tr("Now Playing") : I18n.tr(music.panel.immersive?"Find a song or import your music.":"Start playback in a music app.")
                                big: !music.compact && !music.small
                            }
                        }
                        GalleryPngIcon {
                            visible: !music.ribbonMode && (music.compact || MprisState.players.length>1)
                            iconName: "back"
                            size: Math.round(14*music.unit)
                            foreground: music.panel.secondary
                        }
                    }
                }
                GameTransport {
                    id:controls
                    visible:music.playerAvailable && !music.summaryOnly
                    session:music
                    Layout.fillWidth: !music.compact || music.small && !music.ribbonMode
                    Layout.alignment: Qt.AlignHCenter
                }
            }
        }
    }

    GamePanelButton {
        id:hub
        objectName:"quickgaming-music-library"
        visible:!music.cinematic && !music.compact && !!music.panel.host?.audio && music.panel.immersive
        panel:music.panel
        single:false
        Layout.fillWidth:true
        text:I18n.tr("Music library")
        glyph:"notch/headphones"
        onClicked:music.panel.host.audio.open("discover")
    }
    ColumnLayout {
        visible: !music.cinematic && !music.compact && music.playerAvailable
        Layout.fillWidth: true
        spacing: 7
        RowLayout {
            Layout.fillWidth: true
            GamePanelText {
                panel: music.panel
                text: I18n.tr("Playing Next")
                points: 17
            }
            GamePager {
                id: pages
                panel: music.panel
                count: music.tracks.length
                // Reserve the card, library button, pager and spacing before
                // fitting whole rows. Expanded actions may still scroll.
                perPage: {
                    if (!music.availableHeight) return 6
                    const fixed=card.implicitHeight+(hub.visible ? hub.implicitHeight+music.spacing : 0) +
                        music.spacing+38*music.unit+9
                    return Math.max(1,Math.min(8,Math.floor((music.availableHeight-fixed)/(54*music.unit+7))))
                }
                onMoved: music.expandedTrack=""
            }
        }
        GamePanelText {
            panel: music.panel
            visible: !!text
            quiet: true
            wrapMode: Text.Wrap
            text: ShelfState.queueMoveError ? I18n.tr("Could not change the queue.") : music.tracks.length ? "" :
                music.queue.supported ? I18n.tr("This queue is empty.") :
                music.queue.status==="bridge_required" ? I18n.tr("Reopen Spotify to connect Playing Next.") :
                music.queue.status==="error" || (music.timeout && !music.queue.fetched) ? I18n.tr("Could not load the queue. Retrying…") :
                music.queue.status==="unavailable" ? I18n.tr("This player is no longer available.") :
                music.queue.fetched ? I18n.tr("This player does not expose Playing Next.") : I18n.tr("Loading Playing Next…")
        }
        Repeater {
            id: rows
            // A numeric model preserves controller focus when the player refreshes.
            model: music.cinematic ? 0 : Math.max(0,Math.min(pages.perPage,music.tracks.length-pages.start))
            ColumnLayout {
                id: row
                required property int index
                readonly property int number: pages.start+index
                readonly property var entry: music.tracks[number] || ({})
                readonly property bool canMove: !!music.queue.reorderable && entry.reorderable!==false
                readonly property bool expanded: !!entry.id && entry.id===music.expandedTrack
                readonly property alias trackButton: track
                Layout.fillWidth: true
                spacing: 4
                RowLayout {
                    Layout.fillWidth: true
                    Button {
                        id: track
                        objectName: "quickgaming-queue-"+row.number
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        padding: 6
                        implicitHeight: 54*music.unit
                        hoverEnabled: true
                        Accessible.name: [row.entry.title,row.entry.artist].filter(Boolean).join(" · ")
                        onClicked: music.operate(row.entry,"jump")
                        onActiveFocusChanged: if (activeFocus) music.panel.navigator.reveal(track)
                        background: Rectangle {
                            radius: 13
                            color: track.hovered || track.down ? music.panel.fill : "transparent"
                            border.color: track.visualFocus ? Theme.accent : "transparent"
                        }
                        contentItem: RowLayout {
                            spacing: 12
                            Artwork {art:row.entry.art || "";extent:40}
                            Song {heading:row.entry.title || "";detail:row.entry.artist || ""}
                            GamePanelText {
                                panel: music.panel
                                Layout.fillWidth: false
                                visible: !music.small && !!row.entry.length
                                quiet: true
                                text: music.timestamp(row.entry.length)
                            }
                        }
                    }
                    GamePanelButton {
                        panel: music.panel
                        objectName: "quickgaming-remove-"+row.number
                        visible: !!music.queue.editable
                        text: I18n.tr("Remove from queue")
                        glyph: "notch/minus-circle"
                        flatStyle: true
                        onClicked: music.operate(row.entry,"remove")
                    }
                    GamePanelButton {
                        panel: music.panel
                        visible: row.canMove
                        text: I18n.tr("Reorder")
                        glyph: "notch/more-horizontal"
                        marked: row.expanded
                        flatStyle: true
                        onClicked: music.expandedTrack=row.expanded ? "" : row.entry.id
                    }
                }
                RowLayout {
                    visible: row.expanded && row.canMove
                    Layout.alignment: Qt.AlignRight
                    GamePanelButton {
                        panel: music.panel
                        text: I18n.tr("Move up")
                        single: false
                        enabled: row.number>0 && !ShelfState.queueReordering && music.tracks[row.number-1]?.reorderable!==false
                        onClicked: music.move(row.entry,-1)
                    }
                    GamePanelButton {
                        panel: music.panel
                        text: I18n.tr("Move down")
                        single: false
                        enabled: row.number+1<music.tracks.length && !ShelfState.queueReordering && music.tracks[row.number+1]?.reorderable!==false
                        onClicked: music.move(row.entry,1)
                    }
                }
            }
        }
    }
}
