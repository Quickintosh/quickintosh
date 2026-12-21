pragma ComponentBehavior: Bound
import QtQuick
import OpenNOW

// Only the loading layer is ours. Account selection, PINs, queue messages,
// conflicts and session confirmations remain interactive provider surfaces.
GameLaunchScene {
    id: surface
    required property var sceneData
    required property var progress
    required property string launchState
    required property bool mayExit
    signal exitRequested()
    readonly property bool portuguese: String(sceneData.language).startsWith("pt")
    readonly property bool spanish: String(sceneData.language).startsWith("es")
    function tr(en,pt,es) {return portuguese ? pt : spanish ? es : en}
    continuation:true
    safe: sceneData.safe || 1
    motion: sceneData.motion ?? 1
    textScale:sceneData.textScale || 1
    simple: !!sceneData.simple
    name: sceneData.name || ""
    leaf: sceneData.leaf || ""
    wordmark: sceneData.logo || ""
    backdrop: sceneData.scenery || ""
    caption: {
        if (launchState==="stopping") return tr("Closing game…","Encerrando jogo…","Cerrando el juego…")
        if (launchState==="resuming") return tr("Reconnecting…","Reconectando…","Reconectando…")
        if (progress?.queued) {
            const label=tr("Waiting for a server","Aguardando um servidor","Esperando un servidor")
            const place=Number(progress.queuePosition)
            return place>0 && Number.isInteger(place) ? label+"   ·   "+
                tr("Queue position ","Posição na fila ","Puesto en la cola ")+place : label
        }
        if (progress?.setupStep===5 || progress?.setupStep===6)
            return tr("Preparing storage…","Preparando armazenamento…","Preparando el almacenamiento…")
        return ""
    }
    Accessible.role: Accessible.ProgressBar
    Accessible.name:name+" · "+(caption || tr("Opening game…","Abrindo o jogo…","Abriendo el juego…"))
    function leave() {if(mayExit) exitRequested()}
    Keys.onPressed: event=>{
        event.accepted=true
        if(!event.isAutoRepeat && (event.key===Qt.Key_Escape || event.key===Qt.Key_Back))leave()
    }
    MouseArea {anchors.fill:parent}
    Row {
        id:back
        visible:surface.mayExit
        anchors.bottom:parent.bottom
        anchors.right:parent.right
        anchors.rightMargin:surface.width*(1-surface.safe)/2+surface.unit*92
        anchors.bottomMargin:surface.height*(1-surface.safe)/2+surface.unit*51
        spacing:9*surface.unit
        Accessible.role:Accessible.Button
        Accessible.name:label.text
        Accessible.onPressAction:surface.leave()
        Rectangle {
            height:Math.max(22,29*surface.textUnit)
            width:symbol.text==="Esc"?height*1.6:height
            radius:symbol.text==="Esc"?height*.27:height/2
            color:"white"
            Text {
                id:symbol
                anchors.centerIn:parent
                color:"#10151c"
                text:String(surface.sceneData.back || "B")
                textFormat:Text.PlainText
                font.family:"SF Pro Text"
                font.weight:Font.Bold
                font.pixelSize:Math.round(parent.height*(text==="Esc"?.5:.64))
            }
        }
        Text {
            id: label
            anchors.verticalCenter:parent.verticalCenter
            font.family:"SF Pro Text"
            font.weight: Font.Medium
            font.pixelSize:Math.max(14,Math.round(19*surface.textUnit))
            color:"white"
            text:surface.tr("Back","Voltar","Volver")
        }
        TapHandler {onTapped:surface.leave()}
    }
}
