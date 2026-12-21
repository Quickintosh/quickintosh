pragma ComponentBehavior: Bound
import QtQuick
import "SessionFlow.js" as Flow
import "CaptureFlow.js" as Capture
import "SampleCaptures.js" as Samples

// Local review only. This object neither reads user processes nor launches them.
Item {
    id: demo
    required property var art
    required property string name
    required property bool touring
    required property bool cards
    property int serial:0
    property int step:0
    property var current:initial(name)
    property var waiting:null
    readonly property string base:name.replace(/-white$/,"")
    readonly property var gallery: ["1551360","1977170","638230","1382070","683320"]
    readonly property var clock: ["1 h 24 min","18 min","13 min","9 min","5 min"]
    readonly property var tour:cards?[
        [1930,"ok","anotherGame"],[1850,"ok","openGames"],[1690,"right","openGames"],
        [1550,"back","anotherGame"],[1560,"ok","openGames"],[1800,"finish","openGames"]
    ]:[
        [3200,"ok","anotherGame"],[3970,"ok","openGames"],[2500,"right","openGames"],
        [2350,"x","closeGame"],[2970,"right","closeGame"],[1250,"ok","closingGame"],
        [3270,"back","anotherGame"],[2700,"right","anotherGame"],[1270,"ok","opening"],
        [4550,"guide","center"],[2250,"ok","sessionMenu"],[2210,"down","sessionMenu"],
        [1200,"ok","quickHome"],[2580,"y","openGames"],[2090,"right","openGames"],
        [2060,"ok","openGames"],[1920,"home","quickHome"],[2750,"finish","quickHome"]
    ]
    function record(id,index) {
        return Object.assign({id:id,token:index<0?"new-"+(++serial):"game-"+id,
            elapsed:clock[index] || "Agora",source:index===1?"Epic Games":"Steam"},art[id])
    }
    function initial(sceneName) {
        const mode=sceneName.replace(/-white$/,"")
        const page=mode.replace(/-(running|multi|many|focused|second|allow|last|active)$/,"")
        const amount=/(?:-many|-last)$/.test(mode)?5:/-(multi|focused|second|allow|active)$/.test(mode)?2:
                    mode.endsWith("-running")||page==="resumeHome"?1:0
        const list=gallery.slice(0,page==="padModels"?0:amount).map((id,i)=>record(id,i))
        const state=Flow.create(page,list,"383870")
        if(mode.endsWith("-focused"))state.focus="header"
        if(mode.endsWith("-second"))state.index=1
        if(mode.endsWith("-last"))state.index=amount-1
        if(mode.endsWith("-allow"))state.button=1
        if(mode.endsWith("-active"))state.selection=1
        if(["padDriver","padOrder"].includes(page))state.index=1
        if(page==="padModels"&&mode.endsWith("-second"))state.index=8
        if(page==="padModels"&&mode.endsWith("-last"))state.index=16
        Samples.setup(state,mode,Capture.fresh())
        return state
    }
    Timer {
        interval:1000;repeat:true
        running:demo.touring && (demo.current.capture.enabled || demo.current.capture.record==="active")
        onTriggered:demo.press("tick")
    }
    Timer {
        id:captureAck
        interval:440
        onTriggered:demo.press("captureDone",{id:demo.current.capture.pending.id,ok:true})
    }
    Timer {
        id:noticeEnd
        interval:2650
        onTriggered:demo.press("timeout")
    }
    function press(key,value) {
        if(Capture.has(current.page) || ["capture","replay","captureDone","tick"].includes(key)) {
            const prev=current.page
            current=Capture.dispatch(current,key,value,current.capture.now+(key==="tick"?1:0))
            if(current.captureRequest)captureAck.restart()
            if(prev!==current.page) {
                noticeEnd.stop()
                if(Capture.isToast(current.page) && !current.capture.pending)noticeEnd.start()
            }
            return
        }
        current=Flow.dispatch(current,key,value)
        const command=current.request
        if(!command)return
        if(waiting && waiting.action===command.action)throw Error("Pedido duplicado")
        waiting=command
        simulated.interval=command.action==="launch"?2960:command.action==="resume"?110:1270
        simulated.restart()
    }
    Timer {
        id: simulated
        onTriggered: {
            const req=demo.waiting
            demo.waiting=null
            if(req.action==="launch")demo.press("opened",demo.record(req.id,-1))
            else demo.press(req.action==="resume"?"resumed":"ended",req.token)
        }
    }
    Timer {
        id: director
        interval:demo.tour[demo.step][0]
        running:demo.touring
        onTriggered:{
            const [delay,key,expected]=demo.tour[demo.step]
            demo.press(key)
            if(demo.current.page!==expected){
                console.error("Falha no passo",demo.step,key,demo.current.page,expected)
                Qt.exit(2)
                return
            }
            console.log("PASS",key,demo.current.page,demo.current.records.map(r=>r.title).join(", "))
            if(key==="finish"){Qt.quit();return}
            demo.step++
            director.restart()
        }
    }
}
