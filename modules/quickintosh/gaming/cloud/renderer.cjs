// Isolated local playback surface for the same WebRTC library used by
// Greenlight Desktop. Renderer has no Node access or sign-in capabilities.
'use strict'
const Player=require('xbox-xcloud-player').default
const StreamPad=require('./stream-pad.cjs')
const api=window.quickgaming
const el=id=>document.getElementById(id)
console.log=console.warn=console.debug=()=>{}
const messages={
    access:['Checking access…','Verificando acesso…','Comprobando el acceso…'],
    starting:['Opening game…','Abrindo jogo…','Abriendo juego…'],
    waiting:['Waiting for a server','Aguardando um servidor','Esperando un servidor'],
    linking:['Connecting…','Conectando…','Conectando…'],
    queue:['Estimated wait','Espera estimada','Espera estimada'],
    back:['Back','Voltar','Volver'],
    voiceUnavailable:['Microphone unavailable','Microfone indisponível','Micrófono no disponible'],
    network:['Connection interrupted.','A conexão foi interrompida.','Se interrumpió la conexión.'],
    unsupported:['Continue in the Xbox app.','Continue no aplicativo Xbox.','Continúa en la aplicación Xbox.'],
    ownership:['This game is no longer available on this account.','Este jogo não está disponível nesta conta.','Este juego no está disponible en esta cuenta.'],
    account:['Sign in again in Streaming settings.','Entre novamente nos ajustes de streaming.','Inicia sesión de nuevo en los ajustes de streaming.'],
    subscription:['Check your region, plan and remaining playtime.','Confira sua região, plano e tempo de jogo disponível.','Comprueba tu región, plan y tiempo de juego disponible.'],
    limited:['Please try again later.','Tente novamente mais tarde.','Inténtalo de nuevo más tarde.'],
    busy:['Another session needs attention.','Outra sessão precisa de atenção.','Otra sesión necesita atención.'],
    unavailable:['Xbox could not open the game.','O Xbox não conseguiu abrir o jogo.','Xbox no pudo abrir el juego.']
}
let prefs,player,driver,stats,disconnect,ready=false,failed=false,active=false
let language=navigator.language
let hideArtwork
function tr(id) {
    return (messages[id]||messages.unavailable)[language.startsWith('pt')?1:language.startsWith('es')?2:0]
}
function state(id,extra) {
    if(failed || (ready && id!=='error')) return
    if(id==='error') {
        clearTimeout(hideArtwork)
        failed=true
        ready=false
        document.body.className='error'
        clearInterval(stats)
        el('numbers').hidden=true
        clearTimeout(disconnect)
        endVoice()
        driver?.enable(false)
        player?.close()
    }
    // Keep routine setup silent visually. Queue estimates and errors stay visible.
    const routine=!failed && ['access','starting','linking'].includes(id)
    if(routine) el('status').setAttribute('aria-label',tr(id))
    else el('status').removeAttribute('aria-label')
    el('message').hidden=routine
    el('message').textContent=routine?'':tr(failed?extra:id)+(id==='waiting' && extra>0?'   ·   '+tr('queue')+' '+extra+' min':'')
    el('prompt').textContent=tr('back')
}

// A fresh voice track is acquired only while the game has focus. Keep the
// negotiated sender for resume, but stop the device even if a permission
// prompt or a chat offer resolves after leaving the game.
let currentStream,voiceSender,connectingVoice=false,voiceEpoch=0,voiceReady=false
function endVoice() {
    voiceEpoch++
    for(const track of currentStream?.getTracks() || []) track.stop()
    currentStream=null
    if(voiceSender?.track) voiceSender.replaceTrack(null).catch(()=>{})
    el('voice').hidden=true
}

async function voice() {
    if(!prefs.microphone || !active || !ready || connectingVoice || currentStream) return
    connectingVoice=true
    const epoch=voiceEpoch
    const live=()=>epoch===voiceEpoch && active && ready && !failed
    const peer=player._webrtcClient
    try {
        const stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,sampleRate:24000}})
        if(!live()) {
            for(const track of stream.getTracks()) track.stop()
            return
        }
        currentStream=stream
        const track=stream.getAudioTracks()[0]
        if(!track) throw Error()
        track.addEventListener('ended',()=>{if(live()) voiceError()},{once:true})
        if(!voiceSender) voiceSender=peer.addTrack(track,stream)
        else await voiceSender.replaceTrack(track)
        if(!live() || voiceReady) return
        const sdp=await createOffer(peer)
        const answer=await api.exchange('chat',sdp)
        if(!answer) throw Error()
        await peer.setRemoteDescription({type:'answer',sdp:answer})
        voiceReady=true
    } catch {
        if(peer.signalingState==='have-local-offer')
            await peer.setLocalDescription({type:'rollback'}).catch(()=>{})
        if(live()) voiceError()
    } finally {
        connectingVoice=false
        if(epoch!==voiceEpoch && active && !failed && !voiceDenied) voice()
    }
}
let voiceDenied=false
function voiceError() {
    endVoice()
    voiceDenied=true
    el('voice').textContent=tr('voiceUnavailable')
    el('voice').hidden=false
    setTimeout(()=>{el('voice').hidden=true},5000)
}

let mainFocused=false,epoch=-1,backHeld=true
function updateFocus() {
    const next=mainFocused && document.hasFocus() && !document.hidden
    if(next!==active) backHeld=true
    active=next
    if(!driver || failed) return
    driver.enable(active && ready)
    if(!active) {
        endVoice()
        voiceDenied=false
    } else if(ready && !voiceDenied) voice()
}

function foreground(value,serial) {
    if(!Number.isSafeInteger(serial) || serial<epoch) return
    epoch=serial
    mainFocused=!!value
    updateFocus()
    // Only the main process can certify the loss of window focus.
    if(!mainFocused) api.released(epoch)
}

// Await the actual local description before contacting the server. A
// rejected offer must reach the error surface rather than hanging on launch.
async function createOffer(peer) {
    const offer=await peer.createOffer()
    if(prefs.bitrate) offer.sdp=player._setBitrate(offer.sdp,'video',prefs.bitrate*1000)
    offer.sdp=offer.sdp.replace('useinbandfec=1','useinbandfec=1; stereo=1')
    await peer.setLocalDescription(offer)
    return offer.sdp
}

let previous,reading=false
async function measure() {
    if(!ready || reading || (active && !prefs.stats)) return
    reading=true
    const sample={}
    try {
        const reports=await player._webrtcClient.getStats()
        if(!ready || failed)return
        for(const s of reports.values()) {
            if(s.type==='inbound-rtp' && s.kind==='video') {
                if(s.frameWidth && s.frameHeight) {sample.width=s.frameWidth;sample.height=s.frameHeight}
                if(s.framesPerSecond>0) sample.fps=s.framesPerSecond
                if(Number.isFinite(s.jitter)) sample.jitter=s.jitter*1000
                if(previous && previous.id===s.id && s.timestamp>previous.timestamp) {
                    const elapsed=s.timestamp-previous.timestamp
                    const bytes=s.bytesReceived-previous.bytesReceived
                    if(bytes>=0)sample.bitrate=bytes*.008/elapsed
                    const received=s.packetsReceived-previous.packetsReceived
                    const lost=s.packetsLost-previous.packetsLost
                    if(received>=0 && lost>=0 && lost+received>0)sample.loss=100*lost/(lost+received)
                }
                previous=s
            }
            if(s.type==='candidate-pair' && s.state==='succeeded' && s.nominated && s.currentRoundTripTime>0)
                sample.ping=s.currentRoundTripTime*1000
        }
        if(!active){api.metrics(sample);return}
        if(!prefs.stats)return
        const row=[]
        if(sample.width)row.push(sample.width+' × '+sample.height)
        if(sample.fps)row.push(Math.round(sample.fps)+' FPS')
        if(sample.ping)row.push(Math.round(sample.ping)+' ms')
        if(Number.isFinite(sample.bitrate))row.push(sample.bitrate.toFixed(1)+' Mb/s')
        el('numbers').textContent=row.join('   ·   ')
        el('numbers').hidden=!row.length
    } finally {reading=false}
}

function connected() {
    if(ready || failed) return
    ready=true
    api.connected()
    document.body.classList.add('playing')
    // Don't keep decoding or animating full-screen compositing layers during play.
    hideArtwork=setTimeout(()=>{
        for(const id of ['scenery','logo']) {el(id).removeAttribute('src');el(id).hidden=true}
        el('game').hidden=false
    },1500)
    updateFocus()
    stats=setInterval(()=>measure().catch(()=>{}),1500)
}

async function play() {
    await configured
    driver=new StreamPad(prefs)
    player=new Player('stream',{ui_systemui:[],input_driver:driver,input_legacykeyboard:false,
        input_touch:false,input_mousekeyboard:!!prefs.keyboard})
    player.bind()
    driver.bind()
    const peer=player._webrtcClient
    if(prefs.profile!=='auto') player._setCodec('video/H264',[prefs.profile])
    peer.addEventListener('connectionstatechange',()=>{
        clearTimeout(disconnect)
        if(peer.connectionState==='failed') api.lost()
        if(peer.connectionState==='disconnected') disconnect=setTimeout(()=>api.lost(),12000)
    })
    peer.addEventListener('track',event=>{
        if(event.track.kind==='video') {
            const video=document.querySelector('video')
            video?.addEventListener('playing',connected,{once:true})
            if(video && video.readyState>=3 && !video.paused) connected()
            event.track.addEventListener('ended',()=>api.lost())
        }
    })
    player.getEventBus().on('connectionstate',event=>{
        if(event.state==='closed' && !failed) api.lost()
    })
    const sdp=await api.exchange('sdp',await createOffer(peer))
    if(!sdp || failed) return
    await peer.setRemoteDescription({type:'answer',sdp})
    for(let n=0;n<50 && peer.iceGatheringState!=='complete';n++)
        await new Promise(resolve=>setTimeout(resolve,75))
    const candidates=player.getIceCandidates().map(({candidate,sdpMLineIndex,sdpMid})=>({candidate,sdpMLineIndex,sdpMid}))
    const answer=await api.exchange('ice',candidates)
    if(!answer || failed) return
    const results=await Promise.allSettled(answer.map(candidate=>peer.addIceCandidate({
        ...candidate,candidate:candidate.candidate==='a=end-of-candidates'?'':candidate.candidate
    })))
    if(results.length && results.every(r=>r.status==='rejected') && !ready) api.lost()
    setTimeout(()=>{if(!ready && !failed) api.lost()},45000)
}

api.onState(state)
api.onPlay(()=>play().catch(()=>api.lost()))
api.onForeground(foreground)
window.addEventListener('blur',updateFocus)
window.addEventListener('focus',updateFocus)
document.addEventListener('visibilitychange',updateFocus)
window.addEventListener('pagehide',()=>{mainFocused=false;updateFocus()})
window.addEventListener('keydown',event=>{
    if(event.key==='Escape' && !ready && active) api.exit()
})
setInterval(()=>{
    if(ready || !active) return
    const pressed=[...navigator.getGamepads()].some(p=>p?.buttons[1]?.pressed)
    if(pressed && !backHeld) api.exit()
    backHeld=pressed
},60)
const configured=api.configuration().then(data=>{
    prefs=data.settings
    language=data.language || navigator.language
    document.documentElement.lang=language.replace('_','-')
    el('game').textContent=data.title
    const scene=data.scene || {}
    el('symbol').textContent=scene.back || 'B'
    el('symbol').classList.toggle('wide',scene.back==='Esc')
    el('back').addEventListener('click',()=>{if(!ready && active) api.exit()})
    for(const [key,value] of Object.entries({safe:scene.safe,motion:scene.motion,text:scene.textScale}))
        if(Number.isFinite(value)) document.body.style.setProperty('--'+key,String(value))
    document.body.classList.toggle('still',scene.motion===0)
    document.body.classList.toggle('simple',!!scene.simple)
    for(const id of ['logo','scenery']) {
        if(!scene[id]) continue
        const img=el(id)
        img.onload=()=>{
            if(ready) return
            img.hidden=false
            if(id==='logo') el('game').hidden=true
        }
        img.src=scene[id]
    }
    document.body.classList.toggle('stretch',!!prefs.stretch)
    el('numbers').style.setProperty('--stat-scale',String((prefs.statsScale || 100)/100))
    el('numbers').style.setProperty('--stat-opacity',String((prefs.statsOpacity || 85)/100))
    const position=prefs.statsPosition || 'top-right'
    el('numbers').classList.toggle('left',position.endsWith('left'))
    el('numbers').classList.toggle('bottom',position.startsWith('bottom'))
    foreground(data.foreground,data.serial)
    state('access')
})
