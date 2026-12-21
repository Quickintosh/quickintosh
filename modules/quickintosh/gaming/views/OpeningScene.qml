pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Shapes

Item {
    id: scene
    readonly property var feature:parent.context
    readonly property var ui:feature.ui
    readonly property bool failed:feature.page==="startError"
    readonly property bool waiting:feature.page==="startDelay"
    Image {
        id:image
        transform:Cue {ui:scene.ui;subject:image;part:"launchArt"}
        anchors.fill:parent;source:scene.feature.game.still0;sourceSize.width:1800
        fillMode:Image.PreserveAspectCrop
        NumberAnimation on scale {
            from:1;to:1.06;duration:14000;running:scene.visible&&scene.ui.motion&&!scene.failed
            easing.type:Easing.OutCubic
        }
    }
    Rectangle {
        id:vignette
        transform:Cue {ui:scene.ui;subject:vignette;part:"shade"}
        anchors.fill:parent
        gradient:Gradient {
            GradientStop {position:0;color:"#9d080d1a"}
            GradientStop {position:.22;color:"#50060c19"}
            GradientStop {position:.5;color:"#82070e1b"}
            GradientStop {position:.78;color:"#be080d17"}
            GradientStop {position:1;color:"#f9050913"}
        }
    }
    Image {
        id:logo
        transform:Cue {ui:scene.ui;subject:logo;part:"headingLogo";match:"logo-"+scene.ui.targetId}
        visible:scene.ui.targetId!=="1551360"
        source:scene.feature.game.logo
        anchors.centerIn:parent;anchors.verticalCenterOffset:scene.failed?-144:-65
        width:scene.failed?530:687;height:278
        fillMode:Image.PreserveAspectFit;mipmap:true
    }
    ConsoleText {
        id:title
        transform:Cue {ui:scene.ui;subject:title;part:"headingLogo";match:"words-"+scene.ui.targetId}
        visible:scene.ui.targetId==="1551360"
        anchors.centerIn:parent;anchors.verticalCenterOffset:scene.failed?-144:-65
        text:scene.feature.game.title;px:84;weight:Font.Bold
    }
    Item {
        id:loader
        transform:Cue {ui:scene.ui;subject:loader;part:"loading"}
        visible:!scene.failed
        anchors.horizontalCenter:parent.horizontalCenter
        y:parent.height-199;width:82;height:82
        Image {source:scene.ui.resourcesModel.leaf;anchors.centerIn:parent;width:59;height:59}
        Rectangle {anchors.fill:parent;radius:width/2;color:"#18061121";border.color:"#50ffffff";border.width:3}
        Shape {
            anchors.fill:parent
            preferredRendererType:Shape.CurveRenderer
            ShapePath {
                fillColor:"transparent";strokeWidth:3;strokeColor:"white";capStyle:ShapePath.RoundCap
                PathAngleArc {centerX:41;centerY:41;radiusX:39.5;radiusY:39.5;startAngle:-85;sweepAngle:105}
            }
            RotationAnimation on rotation {from:0;to:360;duration:1160;loops:Animation.Infinite;running:scene.ui.motion&&scene.visible&&!scene.failed}
        }
        ConsoleText {
            text:scene.waiting?"Aguardando a janela do jogo…":"Abrindo o jogo…";px:18
            y:105;anchors.horizontalCenter:parent.horizontalCenter
        }
    }
    Column {
        id:errorBody
        transform:Cue {ui:scene.ui;subject:errorBody;part:"detail"}
        visible:scene.failed
        anchors.horizontalCenter:parent.horizontalCenter
        y:parent.height*.546;spacing:19
        ConsoleText {text:"Não foi possível abrir o jogo";px:38;weight:Font.DemiBold;anchors.horizontalCenter:parent.horizontalCenter}
        ConsoleText {text:"A versão do Proton selecionada não está disponível.";px:22;color:"#d6d9de";anchors.horizontalCenter:parent.horizontalCenter}
        Item {height:3;width:1}
        Row {
            anchors.horizontalCenter:parent.horizontalCenter;spacing:16
            ConsoleAction {title:"Ver compatibilidade";primary:true}
            ConsoleAction {title:"Voltar à biblioteca"}
        }
    }
    ConsoleFooter {
        ui:scene.ui;visible:scene.waiting||scene.failed
        actions:scene.failed?[["B","Voltar"],["A","Selecionar"]]:[["B","Ocultar tela de abertura"]]
    }
}
