pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// The same view serves the first run, an empty query and a catalog failure.
// Only the first run offers importing games as the primary action.
GameSheet {
    id:page
    required property var library
    readonly property bool apps:library.browsingApps || library.browsingMedia
    readonly property bool unavailable:!library.configurationAvailable || library.failed
    readonly property bool favorites:library.tab===2 && !library.query && !library.filter &&
        !library.category && !library.originFilter && !library.collectionName && !library.controllerOnly
    readonly property bool first:!apps && !favorites && !library.query && !library.activeFilters &&
        library.tab!==3 && !library.games.some(g=>!g.media && !g.hidden)
    readonly property bool filtered:!apps && !unavailable && !first && !favorites && library.tab!==3
    full:true
    centered:true
    leadingDecision:true
    cinematic:true
    edgeShade:.83
    sceneMass:1
    sceneTint:"#91090d19"
    breadcrumb:I18n.tr(library.tab===3?"Console media":"Library")
    statusIcon:library.playing?"game":""
    statusText:library.playing?library.runningTitle:""
    landscape:GameImages.libraryScene
    symbol:unavailable?"alert-triangle":first?"book":favorites?"heart":"search"
    title:unavailable?I18n.tr("Library unavailable"):first?I18n.tr("Your library starts here"):
          favorites?I18n.tr("Your favorites"):I18n.tr(apps?"No apps found":library.tab===3?"No media apps found":"No games found")
    description:unavailable?(!library.configurationAvailable ?
                    I18n.tr("The library settings file could not be read. Changes are blocked to protect your data."):
                    I18n.tr("Check your library settings. No changes have been made.")):
                first?I18n.tr("Find games on this device or connect a store."):
                favorites?I18n.tr("Mark a game as a favorite to see it here."):
                library.query?I18n.tr("Try another title or remove the filters."):
                filtered?I18n.tr("No games match these filters."):""
    function action(id,label) {return {id,label:I18n.tr(label)}}
    rows:{
        if(unavailable)return [action("refresh","Try again"),action("settings","View diagnostics")]
        if(first)return [action("add","Add game"),action("stores","Connect a store")]
        if(favorites)return [action("clear","Browse library")]
        if(library.query)return [action("search","Edit search"),action("clear","Reset filters")]
        if(filtered)return [action("filters","Filters"),action("clear","Reset filters")]
        if(apps)return [action("back","Back")]
        return [action("media","Choose media apps")]
    }
    shortcut:filtered?I18n.tr("Filters"):""
    secondaryShortcut:filtered && !library.query?I18n.tr("Search"):""
    onShortcutPressed:library.organize("filter")
    onSecondaryPressed:{
        if(secondaryShortcut)library.keyboard=true
    }
    onShoulder:next=>library.shoulder(next)
    onDismissed:library.back()
    onChoose:key=>{
        switch(key){
        case "clear":library.clearSearch();break
        case "filters":library.organize("filter");break
        case "search":library.keyboard=true;break
        case "refresh":library.run("list");break
        case "settings":library.go(4);library.preferences?.go("libraryStatus");break
        case "stores":library.market?.open("accounts");break
        case "media":library.run("browse");break
        case "add":library.editNew();break
        case "back":library.back();break
        }
    }
}
