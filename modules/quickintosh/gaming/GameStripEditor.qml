pragma ComponentBehavior: Bound
import QtQuick
import qs.services

GameSheet {
    id:editor
    property bool onGame:false
    readonly property bool moving:!!movingId
    property string movingId:""
    property var draft:[]
    readonly property var order:moving ? draft : buttons.rows
    signal closed()
    GameShortcuts {id:buttons}
    title:I18n.tr("Customize game panel")
    inPanel:onGame
    full:!onGame
    consoleSettings:!onGame
    visualFraction:.098
    breadcrumb:onGame?"":I18n.tr("Console settings")
    symbol:"sliders"
    description:moving ? I18n.tr("Move up or down and confirm. Back cancels the move.") :
        onGame ? "" : I18n.tr("Choose which shortcuts to keep on your game panel.")
    rows:order.map(row=>({id:row.key,label:row.label,icon:row.icon,toggle:!row.hidden,
        value:row.key===movingId ? "↕" : ""}))
    shortcut:I18n.tr(moving?"Cancel":"Move")
    secondaryShortcut:moving?"":I18n.tr("Restore")
    accept:moving?I18n.tr("Done"):""
    reorderMode:moving
    function cancelMove() {
        const key=movingId
        movingId=""
        index=Math.max(0,buttons.rows.findIndex(row=>row.key===key))
        draft=[]
    }
    onShortcutPressed:{
        if(moving){cancelMove();return}
        if(!selected)return
        draft=buttons.rows.slice()
        movingId=selected.id
    }
    onMoveSelection:delta=>{
        const from=draft.findIndex(row=>row.key===movingId)
        const to=from+delta
        if(from<0 || to<0 || to>=draft.length)return
        const items=draft.slice()
        items.splice(to,0,items.splice(from,1)[0])
        draft=items
        index=to
    }
    onSecondaryPressed:if(!moving){buttons.reset();index=0}
    onChoose:(key,delta)=>{
        if(moving) {
            const items=draft.slice()
            const from=items.findIndex(row=>row.key===movingId)
            if(from<0){cancelMove();return}
            items.splice(index,0,items.splice(from,1)[0])
            buttons.save(items)
            movingId=""
            draft=[]
        } else buttons.save(buttons.rows.map(row=>row.key===key ? Object.assign({},row,{hidden:!row.hidden}) : row))
    }
    onDismissed:if(moving)cancelMove();else closed()
}
