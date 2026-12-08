import QtQuick
import "RainSimulation.js" as Rain

// Data texture, not artwork: 24 bounded drops, four opaque RG texels per drop.
// Opaque texels avoid losing arbitrary data bytes to Qt's premultiplied alpha.
Canvas {
    id: root
    width: 120; height: 1
    renderTarget: Canvas.Image
    property int seed: 0
    property var simulation: Rain.create(seed)
    property int count: 0
    function advance(delta) {
        Rain.advance(simulation,delta);count=simulation.drops.length;requestPaint();
    }
    onPaint: {
        const context=getContext('2d');context.clearRect(0,0,width,height);
        function encoded(x,value) {
            const packed=Math.round(Math.max(0,Math.min(1,value))*65535);
            context.fillStyle=Qt.rgba((packed>>8)/255,(packed&255)/255,0,1);
            context.fillRect(x,0,1,1);
        }
        simulation.drops.forEach(function(drop,i) {
            encoded(i*4,drop.x);encoded(i*4+1,(drop.y+.25)/1.5);
            encoded(i*4+2,drop.r/.0625);encoded(i*4+3,Math.min(1,drop.momentum/.9));
        });
    }
}
