"""Publish the actual mapped island/navigation bounds for the floating player."""
from pathlib import Path


def integrate(root):
    path=Path(root)/'rosa/overlays/IslandDashboard.qml'
    source=path.read_text()
    anchor='    id: panel\n'
    if source.count(anchor)!=1:raise ValueError('Island dashboard geometry anchor changed')
    source=source.replace(anchor,anchor+'''    readonly property var playerSurface:visible && expandedBody ? ({screen:output.name,screenWidth:output.width,
        x:(output.width-width)/2+body.x,width:body.width,
        bottom:margins.top+Math.max(body.y+body.height,navigation.visible ? navigation.y+navigation.height:0)}) : null
    onPlayerSurfaceChanged:ShelfState.publishPlayerSurface(output.name,playerSurface)
    QtObject{property string ownerScreen:'';Component.onCompleted:ownerScreen=panel.output.name;Component.onDestruction:if(ownerScreen)ShelfState.publishPlayerSurface(ownerScreen,null)}
''',1)
    path.write_text(source)
