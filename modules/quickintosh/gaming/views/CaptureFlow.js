// Presentation state. The host supplies a monotonic clock in seconds and acknowledges
// requests with their original serial. A button press never counts as a saved file.
const prompts = ["replayEnable","replayDuration","replayOff","recordStop","captureError","recordSwitch","captureSpace","replayWaiting","captureDevice","recordDiscard"]
const lists = ["capture","captureOptions","captureAudio","captureVideo","captureDest"]
const messages = ["captureSaving","clipSaved","shotSaved","recordSaved","replayReady","recordStarted","recordPaused","recordResumed","replayDisabled","recordDiscarded"]
const periods = [15,30,60,120,300,600,900]
function has(page) {return lists.includes(page) || prompts.includes(page) || isToast(page)}
function isToast(page) {return messages.includes(page)}
function fresh() {
    return {enabled:false,seconds:30,draft:30,since:0,now:0,record:"off",start:0,elapsed:0,clip:0,
        mic:false,sound:true,alerts:false,indicator:true,quality:1,rate:1,codec:0,format:0,target:0,
        recent:[],onReturn:"inGame",afterStop:"inGame",serial:0,pending:null,failed:null,returnTo:"capture",origin:"center",failedReason:""}
}
function available(c) {return c.enabled?Math.max(0,Math.min(c.seconds,Math.floor(c.now-c.since))):0}
function duration(c) {return Math.floor(c.elapsed+(c.record==="active"?Math.max(0,c.now-c.start):0))}
function time(seconds) {
    const two=n=>String(n).padStart(2,"0")
    return (seconds>=3600?Math.floor(seconds/3600)+":":"")+two(Math.floor(seconds/60)%60)+":"+two(seconds%60)
}
function label(seconds) {
    const min=Math.floor(seconds/60),sec=seconds%60
    return min?min+" min"+(sec?" "+sec+" s":""):sec+" s"
}
function rows(page,c) {
    const live=c.record==="active",busy=c.record!=="off",left=available(c)
    if(page==="capture")return [
        ["history","Salvar replay",c.enabled?time(left):"Desativado",
            !c.enabled?"Escolha a duração e ative para começar":left<c.seconds?"Acumulando até "+label(c.seconds):"Últimos "+label(c.seconds),c.enabled?"#bdebdc":""],
        ["camera","Capturar tela",c.format?"JPEG":"PNG"],
        busy?[live?"pause":"play",live?"Pausar gravação":"Continuar gravação",time(duration(c)),live?"Gravando":"Em pausa",live?"#ffada9":"#ffda96"]:
            ["circle-dot","Iniciar gravação","","","#ffaca9"],
        ...(busy?[["square","Parar e salvar"]]:[]),
        ["sliders-horizontal","Ajustes de captura"],
        ["images","Galeria"]
    ]
    if(page==="captureOptions")return [
        ["history","Replay",c.enabled?"+":"-",c.enabled?"Guarda o trecho mais recente":"Ative para salvar jogadas anteriores"],
        ["timer","Duração do replay",label(c.seconds)],
        ["clapperboard","Vídeo e imagem",["720p","1080p","1440p","2160p"][c.quality]+"  ·  "+[30,60][c.rate]+" FPS"],
        ["audio-lines","Áudio",c.mic?"Com microfone":c.sound?"Jogo":"Sem áudio"],
        ["folder-open","Salvar em",["Vídeos / Jogos","SSD / Capturas","Disco externo"][c.target]],
        ["bell-off","Ocultar avisos na gravação",c.alerts?"-":"+"],
        ["circle-dot","Contador de gravação",c.indicator?"+":"-"]
    ]
    if(page==="captureVideo")return [
        ["monitor","Resolução",["720p","1080p","1440p","2160p"][c.quality]],
        ["gauge","Quadros por segundo",[30,60][c.rate]+" FPS"],
        ["video","Codificação",["Automática","H.264","HEVC","AV1"][c.codec]],
        ["image","Capturas de tela",c.format?"JPEG":"PNG"]]
    if(page==="captureAudio")return [
        ["volume-2","Som do jogo",c.sound?"+":"-"],["mic","Incluir microfone",c.mic?"+":"-","A voz também sai nos replays"]]
    if(page==="captureDest")return [
        ["folder-open","Vídeos / Jogos","128 GB livres"],["hard-drive","SSD / Capturas","392 GB livres"],
        ["unplug","Disco externo","Desconectado","","",true]]
    return []
}
function open(s,page,index) {
    s.page=page
    s.index=index||0
    s.button=0
    s.focus="cards"
}
function request(s,op,amount) {
    const c=s.capture
    if(c.pending)return
    c.failed=null
    c.pending={id:++c.serial,op:op,seconds:amount||0}
    s.captureRequest=c.pending
    if(["clip","shot","stop"].includes(op))open(s,"captureSaving")
}
function complete(s,reply) {
    const c=s.capture,req=c.pending
    if(!req || !reply || req.id!==reply.id)return
    c.pending=null
    if(!reply.ok) {
        c.failed=req
        c.failedReason=reply.reason||"Verifique o local de destino e tente novamente."
        open(s,reply.reasonCode==="space"?"captureSpace":reply.reasonCode==="device"?"captureDevice":"captureError")
        return
    }
    if(["clip","shot","stop"].includes(req.op)) {
        const requested=req.op==="shot"?0:req.seconds
        const seconds=reply.seconds===undefined?requested:reply.seconds
        if(!Number.isFinite(seconds)||seconds<0||req.op==="clip"&&(!seconds||seconds>requested)) {
            c.failed=req
            c.failedReason="Não foi possível confirmar o trecho salvo. Confira o destino antes de tentar novamente."
            open(s,"captureError")
            return
        }
        const record={id:req.id,kind:req.op,seconds:seconds,game:s.records?.[0]?.id||"1551360",path:reply.path||""}
        c.recent=[record].concat(c.recent).slice(0,12)
    }
    switch(req.op) {
    case "enable":
        c.enabled=true
        c.seconds=req.seconds
        c.since=c.now
        open(s,"replayReady")
        break
    case "duration":
        c.since=Math.max(c.since,c.now-Math.min(c.seconds,req.seconds))
        c.seconds=req.seconds
        open(s,"captureOptions",1)
        break
    case "disable":c.enabled=false;c.since=0;c.onReturn="captureOptions";open(s,"replayDisabled");break
    case "clip":c.clip=Math.min(req.seconds,reply.seconds||req.seconds);open(s,"clipSaved");break
    case "shot":open(s,"shotSaved");break
    case "start":c.record="active";c.elapsed=0;c.start=c.now;open(s,"recordStarted");break
    case "pause":c.elapsed+=Math.max(0,c.now-c.start);c.record="paused";open(s,"recordPaused");break
    case "resume":c.record="active";c.start=c.now;open(s,"recordResumed");break
    case "discard":
        c.record="off"
        c.elapsed=0
        open(s,"recordDiscarded")
        break
    case "stop":
        c.clip=reply.seconds??req.seconds
        if(c.afterStop!=="inGame"){c.enabled=false;c.since=0}
        c.onReturn=c.afterStop
        c.afterStop="inGame"
        c.record="off"
        c.elapsed=0
        open(s,"recordSaved")
        break
    }
}
function edit(s,page) {
    s.capture.draft=s.capture.seconds
    s.capture.returnTo=s.page
    open(s,page)
}
function save(s) {
    const c=s.capture
    if(!c.enabled)edit(s,"replayEnable")
    else if(available(c)>0)request(s,"clip",available(c))
    else open(s,"replayWaiting")
}
function adjust(c,key) {
    if(key==="prev" || key==="next") {
        const ahead=key==="next"
        const choices=ahead?periods:periods.slice().reverse()
        c.draft=choices.find(x=>ahead?x>c.draft:x<c.draft) || (ahead?900:5)
    } else {
        const n=key==="up"?60:key==="down"?-60:key==="right"?1:-1
        c.draft=Math.max(5,Math.min(900,c.draft+n))
    }
}
function select(s,i,step) {
    const c=s.capture
    const entries=rows(s.page,c)
    if(!entries[i] || entries[i][5])return
    s.index=i
    if(s.page==="capture") {
        if(i===0)save(s)
        else if(i===1)request(s,"shot")
        else if(i===2)request(s,c.record==="off"?"start":c.record==="paused"?"resume":"pause")
        else if(i===3&&c.record!=="off")open(s,"recordStop")
        else if(i===entries.length-1)open(s,"captureGallery")
        else open(s,"captureOptions")
    } else if(s.page==="captureOptions") {
        if(i===0)edit(s,c.enabled?"replayOff":"replayEnable")
        else if(i===1)edit(s,"replayDuration")
        else if(i===5)c.alerts=!c.alerts
        else if(i===6)c.indicator=!c.indicator
        else open(s,["captureVideo","captureAudio","captureDest"][i-2],i===4?c.target:0)
    } else if(s.page==="captureAudio") {
        if(i===0)c.sound=!c.sound
        else c.mic=!c.mic
    } else if(s.page==="captureVideo") {
        const k=["quality","rate","codec","format"][i],n=[4,2,4,2][i]
        c[k]=(c[k]+n+step)%n
    } else if(s.page==="captureDest") {
        c.target=i
        if(c.failed&&["clip","shot","stop"].includes(c.failed.op))request(s,c.failed.op,c.failed.seconds)
        else open(s,"captureOptions",4)
    }
}
function cancel(s) {
    const c=s.capture
    switch(s.page) {
    case "capture":open(s,c.origin,c.origin==="center"?3:0);break
    case "captureOptions":open(s,"capture",c.record==="off"?3:4);break
    case "captureVideo":open(s,"captureOptions",2);break
    case "captureAudio":open(s,"captureOptions",3);break
    case "captureDest":if(c.failed){c.failed=null;open(s,"capture")}else open(s,"captureOptions",4);break
    case "replayEnable":case "replayDuration":case "replayOff":open(s,c.returnTo,s.page==="replayDuration"?1:0);break
    case "recordStop":case "recordSwitch":c.afterStop="inGame";open(s,"capture",3);break
    case "recordDiscard":open(s,"recordStop");break
    case "replayWaiting":case "captureError":case "captureDevice":
    case "captureSpace":c.failed=null;c.afterStop="inGame";open(s,"capture");break
    case "replayDisabled":case "recordSaved":open(s,c.onReturn);c.onReturn="inGame";break
    default:open(s,"inGame")
    }
}
function dispatch(before,key,value,now) {
    const s=Object.assign({},before,{request:null,captureRequest:null,capture:Object.assign({},before.capture||fresh())})
    const c=s.capture
    if(Number.isFinite(now))c.now=Math.max(c.now,now)
    if(key==="captureDone") {complete(s,value);return s}
    if(key==="locked") {
        c.record="off"
        c.elapsed=0
        c.start=0
        c.enabled=false
        c.since=0
        c.pending=null
        c.failed=null
        c.afterStop="inGame"
        open(s,"locked")
        return s
    }
    if(key==="switchGame" && !c.pending) {
        if(c.record!=="off") {
            c.afterStop=value==="anotherGame"?"anotherGame":"openGames"
            open(s,"recordSwitch")
        } else open(s,"openGames")
        return s
    }
    if(c.pending || key==="tick")return s
    if(key==="capture" || key==="replay") {
        c.origin=s.page==="inGame"||isToast(s.page)?"inGame":"center"
        open(s,"capture")
        if(key==="replay")save(s)
    } else if(key==="back")cancel(s)
    else if(isToast(s.page)) {
        if(key==="timeout"||key==="ok")cancel(s)
        else if(key==="guide")open(s,"center")
    } else if(s.page==="recordStop"&&key==="x")open(s,"recordDiscard")
    else if(s.page==="capture" && key==="x")save(s)
    else if(s.page==="capture" && key==="y")open(s,"captureGallery")
    else if(s.page==="capture" && key==="next")open(s,"captureOptions")
    else if(lists.includes(s.page)) {
        if(key==="up"||key==="down") {
            const all=rows(s.page,c)
            let i=s.index+(key==="up"?-1:1)
            while(all[i]?.[5])i+=key==="up"?-1:1
            if(all[i])s.index=i
        } else if(key==="ok"||key==="row"||s.page==="captureVideo"&&["left","right"].includes(key))
            select(s,key==="row"?value:s.index,key==="left"?-1:1)
    } else if(prompts.includes(s.page)) {
        const editor=s.page==="replayEnable"||s.page==="replayDuration"
        if(editor&&["left","right","up","down","prev","next"].includes(key))adjust(c,key)
        else if(editor&&key==="preset" && periods.includes(value))c.draft=value
        else if(!editor&&["left","right"].includes(key))s.button=key==="right"&&(s.page!=="replayWaiting"||available(c))?1:0
        else if(key==="ok" || key==="choice") {
            const button=key==="choice"?value:s.button
            if(![0,1].includes(button))return s
            if(s.page==="recordDiscard") {
                if(button===1)request(s,"discard")
                else cancel(s)
            } else if(s.page==="replayWaiting") {
                if(button===0 && available(c)>0)save(s)
                else open(s,"inGame")
            } else if(s.page==="captureSpace" || s.page==="captureDevice") {
                if(button===0)open(s,"captureDest")
                else if(c.failed)request(s,c.failed.op,c.failed.seconds)
                else cancel(s)
            } else if(button===1)cancel(s)
            else if(s.page==="replayEnable")request(s,"enable",c.draft)
            else if(s.page==="replayOff")request(s,"disable")
            else if(s.page==="recordStop"||s.page==="recordSwitch")request(s,"stop",duration(c))
            else if(s.page==="captureError" && c.failed)request(s,c.failed.op,c.failed.seconds)
            else if(s.page==="replayDuration") {
                if(c.enabled)request(s,"duration",c.draft)
                else {c.seconds=c.draft;cancel(s)}
            }
        }
    }
    return s
}
