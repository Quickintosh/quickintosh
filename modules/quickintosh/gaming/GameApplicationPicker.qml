pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// A desktop app must be selected explicitly. Media switches persist independently
// of the editor so choosing an app cannot overwrite a per-title launch profile.
GameSheet {
    id:picker
    required property var library
    readonly property bool media:library.browsingMedia
    full:true
    cinematic:true
    alignPanelTop:true
    columnFraction:.487
    edgeShade:.75
    sceneMass:.93
    artworkHeight:.073
    artworkTop:media?.104:.218
    listTop:.21
    symbol:media?"":"game"
    landscape:media?GameImages.landscape(library.backgroundGame,true) || GameImages.libraryScene:GameImages.libraryScene
    sceneTint:media?"#7107080e":"#91090d19"
    breadcrumb:I18n.tr(media?"Console media":"Library")
    title:I18n.tr(media?"Media apps":"Installed applications")
    description:library.failed?I18n.tr("Could not update the app. Refresh and try again."):
        I18n.tr(media?"Choose which apps appear in Media.":"Select an app to review it before adding it.")
    busy:library.busy
    rows:library.filtered.map(g=>({
        id:g.uid,label:g.name,icon:media?"play":"game",
        toggle:media?g.media:undefined,
        value:media?"":g.origin?.launcher || "",
        terminal:media
    }))
    shortcut:media?I18n.tr("Game options"):I18n.tr("Refresh")
    secondaryShortcut:I18n.tr("Search")
    accept:I18n.tr(media?"Toggle app":"Select")
    onIndexChanged:if(index>=0 && library.pickingApp && index!==library.appIndex)library.appIndex=index
    Component.onCompleted:{index=selectable(library.appIndex);Qt.callLater(reveal)}
    onDismissed:library.back()
    onShoulder:next=>library.shoulder(next)
    onSecondaryPressed:library.keyboard=true
    onShortcutPressed:{
        if(media)library.run("edit")
        else library.run("apps","")
    }
    onMore:library.run("edit")
    onChoose:key=>{
        const selected=library.filtered[index]
        if(!selected || selected.uid!==key)return
        if(media)library.run("media",key,{media:!selected.media})
        else library.run("edit")
    }
}
