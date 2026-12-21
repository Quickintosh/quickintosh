// The Electron process is a dedicated video surface. The QuickGaming shell
// and all sign-in screens stay in QML. No website or local HTTP server.
'use strict'
const { app, BrowserWindow, ipcMain, screen }=require('electron')
const path=require('node:path')
const fs=require('node:fs')
const { pathToFileURL }=require('node:url')
const XboxSession=require('./xbox-stream.cjs')
const { reason,timed }=require('./xbox-account.cjs')

console.log=console.warn=console.error=console.debug=()=>{}
app.setName('QuickGaming')
app.enableSandbox()
app.commandLine.appendSwitch('autoplay-policy','no-user-gesture-required')
const tmp=process.env.QUICKGAMING_XBOX_RUNTIME
if(!tmp || !path.isAbsolute(tmp)) process.exit(1)
const info=fs.lstatSync(tmp)
if(!info.isDirectory() || info.uid!==process.getuid() || (info.mode&0o077)) process.exit(1)
const controls=require('./input-status.cjs')(process.env.QUICKGAMING_INPUT_SOCKET,tmp)
const profile=fs.mkdtempSync(path.join(tmp,'player-'))
app.setPath('userData',profile)
const address=pathToFileURL(path.join(__dirname,'player.html')).href
let win,session,ready,heartbeat,timer
let serial=0
let closing=false
let launch

function receive() {
    return new Promise((resolve,reject)=>{
        let input=''
        process.stdin.setEncoding('utf8')
        process.stdin.on('error',reject)
        process.stdin.on('data',chunk=>{
            input+=chunk
            if(input.length>16384) reject(new Error())
        })
        process.stdin.on('end',()=>{
            try {
                const data=JSON.parse(input)
                if(!/^[0-9a-f]{32}$/.test(data.account) || typeof data.title!=='string' ||
                   !data.settings || typeof data.name!=='string') throw new Error()
                resolve(data)
            } catch(e) {reject(e)}
        })
    })
}

// The shell re-encodes these two optional assets into the private runtime
// folder. Only provide decoded content to the sandbox, never a file URL.
function appearance() {
    const scene=launch.scene || {}
    const result={motion:scene.motion,safe:scene.safe,textScale:scene.textScale,back:scene.back,simple:scene.simple}
    for(const [key,format] of [['logo','png'],['scenery','webp']]) {
        const file=path.join(tmp,key+'.'+format)
        if(scene[key]!==pathToFileURL(file).href) continue
        let fd
        try {
            fd=fs.openSync(file,fs.constants.O_RDONLY|fs.constants.O_NOFOLLOW|fs.constants.O_NONBLOCK)
            const stat=fs.fstatSync(fd)
            if(stat.isFile() && stat.uid===process.getuid() && stat.size<=5*1024**2)
                result[key]='data:image/'+format+';base64,'+fs.readFileSync(fd).toString('base64')
        } catch {} finally {if(fd!==undefined) fs.closeSync(fd)}
    }
    return result
}

function send(topic,...args) {
    if(!closing && win && !win.isDestroyed()) win.webContents.send(topic,...args)
}
function status(state,remaining=0) { send('state',state,remaining) }
async function finish(code) {
    if(closing) return
    closing=true
    controls.close()
    clearInterval(heartbeat)
    clearTimeout(timer)
    await session?.stop().catch(()=>{})
    if(ready) await timed(ready,4000).catch(()=>{})
    win?.destroy()
    app.exit(code)
}
function error(key) {
    if(closing || timer) return
    clearInterval(heartbeat)
    controls.ready(false)
    status('error',key)
    timer=setTimeout(()=>finish(1),18000)
}
function fromPlayer(event) {
    return !!win && !win.isDestroyed() && event.sender===win.webContents &&
        event.senderFrame===win.webContents.mainFrame && event.senderFrame.url===address
}

async function start() {
    launch=await timed(receive(),12000)
    await app.whenReady()
    win=new BrowserWindow({show:false,fullscreen:true,backgroundColor:'#080c14',frame:false,
        autoHideMenuBar:true,title:launch.name+' · QuickGaming',webPreferences:{
            preload:path.join(__dirname,'preload.cjs'),sandbox:true,contextIsolation:true,nodeIntegration:false,
            webSecurity:true,allowRunningInsecureContent:false,devTools:false,backgroundThrottling:false,partition:'quickgaming-video'}})
    win.removeMenu()
    const web=win.webContents
    web.setWindowOpenHandler(()=>({action:'deny'}))
    web.on('will-navigate',event=>event.preventDefault())
    web.on('will-attach-webview',event=>event.preventDefault())
    web.on('render-process-gone',()=>finish(1))
    web.session.on('will-download',event=>event.preventDefault())
    web.session.setPermissionRequestHandler((contents,permission,cb,details)=>{
        cb(contents===web && web.getURL()===address && permission==='media' &&
            launch.settings.microphone===true && win.isFocused() &&
            details.mediaTypes?.length===1 && details.mediaTypes[0]==='audio')
    })
    web.session.setPermissionCheckHandler((contents,permission,origin,details)=>
        contents===web && web.getURL()===address && permission==='media' &&
        launch.settings.microphone===true && details.mediaType==='audio' && win.isFocused())
    function focus() {
        const active=win.isFocused()
        controls.set(false)
        web.setAudioMuted(!active && !!launch.settings.muteBackground)
        send('foreground',active,++serial)
    }
    win.on('blur',focus)
    win.on('focus',focus)
    ipcMain.on('released',(event,id)=>{
        if(fromPlayer(event) && !closing && id===serial && !win.isFocused()) controls.set(true)
    })
    win.on('close',event=>{if(!closing){event.preventDefault();finish(0)}})
    ipcMain.handle('session',event=>{
        if(!fromPlayer(event)) return null
        return {scene:appearance(),settings:launch.settings,title:launch.name,serial,foreground:win.isFocused(),language:launch.uiLanguage || app.getLocale()}
    })
    ipcMain.handle('exchange',async(event,name,value)=>{
        if(!fromPlayer(event)) return null
        try { return await session.exchange(name,value) }
        catch(e) { if(name!=='chat') error(reason(e));return null }
    })
    ipcMain.on('exit',event=>{if(fromPlayer(event))finish(0)})
    ipcMain.on('lost',event=>{if(fromPlayer(event))error('network')})
    ipcMain.on('metrics',(event,sample)=>{
        if(fromPlayer(event) && !closing && !timer && !win.isFocused()) controls.metrics(sample)
    })
    ipcMain.on('connected',event=>{
        if(!fromPlayer(event) || !session?.active || heartbeat || closing || timer) return
        controls.ready(true)
        let failures=0
        heartbeat=setInterval(async()=>{
            try { await session.keepalive();failures=0 }
            catch(e) { if(++failures>=2) error(reason(e)) }
        },30000)
    })
    await win.loadURL(address)
    win.show()
    focus()
    const display=screen.getDisplayMatching(win.getBounds())
    launch.display={width:Math.round(display.size.width*display.scaleFactor),
        height:Math.round(display.size.height*display.scaleFactor),scale:display.scaleFactor}
    launch.chrome=process.versions.chrome
    session=new XboxSession(launch,status)
    ready=session.start()
    try {
        await ready
        if(!closing && session.active) send('play')
    } catch(e) { error(reason(e)) }
}
app.on('before-quit',event=>{ if(!closing){event.preventDefault();finish(0)} })
app.on('quit',()=>{fs.rmSync(profile,{force:true,recursive:true})})
process.on('SIGTERM',()=>finish(0))
start().catch(()=>finish(1))
