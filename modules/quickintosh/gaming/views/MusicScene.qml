pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: library
    readonly property var ui:parent.context
    readonly property string page:ui.page
    readonly property real margin:ui.side
    readonly property real span:width-2*margin
    readonly property var covers:ui.resourcesModel.music
    readonly property bool now:["song","lyrics","musicVideo","lyricSettings"].includes(page)
    readonly property bool rack:["sound","customEq","audioOutputs"].includes(page)
    readonly property bool finding:["musicFind","musicSearch","musicOffline","songMissing"].includes(page)
    readonly property bool hub:["musicBrowse","musicShelf","artist","artistRadio","musicHistory"].includes(page)
    readonly property bool tracks:["record","playlist"].includes(page)
    readonly property bool control:["songActions","trackSettings","musicImports","musicSources","addToPlaylist","sleep"].includes(page)
    readonly property bool synthetic:["lyrics","lyricSettings"].includes(page)
    readonly property var song:synthetic?["Faróis","Lia Moura","aurora","3:42"]:ui.songs[0]
    readonly property url artwork: synthetic?covers.aurora:covers.midnight
    readonly property var albums: [
        ["Hurry Up, We’re Dreaming","2011","midnight"],["Fantasy","2023","fantasy"],
        ["Saturdays = Youth","2008","youth"],["Before the Dawn Heals Us","2005","dawn"]
    ]
    readonly property var results:[
        ["Midnight City","M83","midnight","4:03"],["Wait","M83","midnight","5:43"],
        ["Outro","M83","midnight","4:07"],["We Own the Sky","M83","youth","5:03"],
        ["Oceans Niagara","M83","fantasy","4:31"],["Lower Your Eyelids to Die with the Sun","M83","dawn","10:42"]
    ]
    readonly property var recordTracks:[
        ["Intro","M83, Zola Jesus","midnight","5:22"],results[0],["Reunion","M83","midnight","3:55"],
        ["Where the Boats Go","M83","midnight","1:43"],results[1],["This Bright Flash","M83","midnight","2:21"],
        ["When Will You Come Home?","M83","midnight","1:23"]
    ]
    Atmosphere {
        picture:library.artwork
        base:library.synthetic?"#0e2230":"#281934"
        amount:library.synthetic?.57:.84
    }
    Loader {
        id: area
        anchors.fill:parent
        property var context:library
        source:library.now?"MusicNow.qml":library.rack?"Equalizer.qml":library.hub?"MusicHub.qml":
            library.finding?"MusicSearch.qml":library.tracks?"MusicCollection.qml":library.control?"MusicOptions.qml":"MediaShelf.qml"
    }
}
