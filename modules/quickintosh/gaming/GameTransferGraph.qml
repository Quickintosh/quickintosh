pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// The graph is redrawn only on receipt of real samples, never per frame.
Item {
    id:chart
    required property var samples
    required property real factor
    readonly property var last:samples.length?samples[samples.length-1]:null
    readonly property real seconds:last?Math.max(1,Math.round((last.at-samples[0].at)/1000)):0
    onSamplesChanged:line.requestPaint()
    Accessible.ignored:true
    Canvas {
        id:line
        width:parent.width
        height:Math.max(0,parent.height-39*chart.factor)
        onPaint:{
            const ctx=getContext("2d"), data=chart.samples
            ctx.reset()
            ctx.lineWidth=1
            ctx.strokeStyle="#29d0e8ff"
            for(let i=1;i<=4;i++){
                ctx.beginPath()
                ctx.moveTo(0,Math.floor(i*(height-1)/4)+.5)
                ctx.lineTo(width,Math.floor(i*(height-1)/4)+.5)
                ctx.stroke()
            }
            if(data.length<2)return
            const origin=data[0].at
            const peak=Math.max(1,...data.map(v=>v.rate))
            const span=Math.max(1,chart.last.at-origin)
            const fill=ctx.createLinearGradient(0,0,0,height)
            fill.addColorStop(0,"#6689dffa")
            fill.addColorStop(1,"#0089dffa")
            ctx.beginPath()
            data.forEach((v,i)=>{
                const x=(v.at-origin)/span*width, y=height-3-v.rate/peak*(height-9)
                if(i)ctx.lineTo(x,y)
                else ctx.moveTo(x,y)
            })
            ctx.lineJoin="round"
            ctx.lineCap="round"
            ctx.lineWidth=Math.max(1.8,2.6*chart.factor)
            ctx.strokeStyle="#abe5fd"
            ctx.stroke()
            ctx.lineTo(width,height)
            ctx.lineTo(0,height)
            ctx.closePath()
            ctx.fillStyle=fill
            ctx.fill()
        }
    }
    component Tick:Text {
        color:"#c7ccdc"
        font.pixelSize:Math.round(16*chart.factor)
        anchors.bottom:parent.bottom
        textFormat:Text.PlainText
    }
    Tick {visible:chart.samples.length>1;text:I18n.tr("%1 seconds ago").arg(chart.seconds)}
    Tick {visible:chart.samples.length>1;anchors.right:parent.right;text:I18n.tr("Now")}
}
