// Isolated screenshots only. The real state starts empty. Never request a live monitor here.
function setup(state,mode,c) {
    if(["capture-running","capture-second","capture-active","capture-allow","clipSaved","replayReady","replayOff","replayDuration","captureSaving","captureError"].includes(mode)) {
        c.enabled=true;c.now=mode==="capture-second"?9:151
    }
    if(mode==="capture-active"||mode==="recordStarted"||mode==="recordResumed"||mode==="recordStop") {
        c.now=311;c.record="active";c.start=mode==="recordStarted"?310:174
    }
    if(mode==="capture-allow"||mode==="recordPaused") {c.record="paused";c.elapsed=137}
    if(mode==="capture-active"||mode==="capture-allow")state.index=2
    if(mode==="capture-second")state.index=0
    if(mode==="capture-allow")state.button=0
    if(mode==="replayDuration")c.draft=135
    if(mode==="captureError"){
        c.failed={id:12,op:"clip",seconds:30}
        c.failedReason="Falta espaço para o clipe de 30 segundos. Libere espaço ou escolha outra unidade nos ajustes de captura."
    }
    if(["captureSpace","captureDevice"].includes(mode)) {
        c.failed={id:13,op:"clip",seconds:30}
        c.now=85;c.enabled=true
    }
    if(mode==="replayWaiting")c.enabled=true
    if(["recordSwitch","recordDiscard"].includes(mode)) {
        c.now=311;c.elapsed=137;c.start=c.now
        c.record="active"
        if(mode==="recordSwitch")c.afterStop="openGames"
    }
    if(mode==="clipSaved"||mode==="recordSaved")c.clip=mode==="clipSaved"?30:137
    state.capture=c
}
