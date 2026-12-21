pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// Only the compositor can admit a new window. Keep the original launch
// active while the user is deciding and never select a late popup for them.
GameSheet {
    id: panel
    required property var coordinator
    readonly property var candidates: coordinator?.session?.choices || []
    readonly property var entry: coordinator?.entry
    full: true
    dismissOnBackground: false
    landscape: GameImages.landscape(entry)
    artwork: prefs.gamingLogo && !simple ? entry?.logo || entry?.capsule || "" : ""
    symbol: "game"
    heading: entry?.name || "QuickGaming"
    title: candidates.length ? I18n.tr("Select game window") :
        coordinator?.waitExpired ? I18n.tr("Still waiting for %1").arg(heading) : I18n.tr("Starting game…")
    description: candidates.length ? I18n.tr("Only show a window you recognize as part of this game.") :
        coordinator?.waitExpired ? I18n.tr("The launcher may need your attention. You can check it on the desktop.") :
        I18n.tr("Waiting for the game. Keep this screen open while it starts.")
    rows: candidates.map(item=>({id:item.address,icon:"game",label:item.name || item.title,
        detail:item.name ? item.title : ""})).concat([
        {id:"library",icon:"grid",label:I18n.tr("Back to library"),
            detail:I18n.tr("Stop waiting without closing any programs.")},
        {id:"desktop",icon:"log-out",label:I18n.tr("Return to desktop")}])
    onChoose:(key,delta)=>{
        if(!coordinator?.choosing) return
        if(key==="library") coordinator.stopWaiting()
        else if(key==="desktop") coordinator.leaveGame("")
        else coordinator.session.select(key)
    }
    onDismissed: coordinator.stopWaiting()
}
