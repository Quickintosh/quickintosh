// Real Electron surface and xbox-xcloud-player channels. Replace the remote
// end of the session only. Requires the private compositor test runner.
'use strict'
const {app,BrowserWindow,ipcMain}=require('electron')
const fs=require('node:fs')
const path=require('node:path')
const net=require('node:net')
const {setTimeout:delay}=require('node:timers/promises')
const assert=require('node:assert/strict')
const player=process.env.QI_XBOX_TEST_PLAYER
const home=process.env.HOME
if(process.env.QUICKINTOSH_ISOLATED!=='1' || !player ||
   process.env.WLR_BACKENDS!=='headless' || process.env.XDG_RUNTIME_DIR!==home+'/run' ||
   !app.commandLine.hasSwitch('use-fake-device-for-media-stream')) process.exit(2)
function note(text) {fs.appendFileSync(home+'/result',text+'\n')}
function die(error) {
    note('FAIL '+error.stack)
    app.exit(1)
}
let main,other,stopped=0,renegotiated=0,status=''
let connected=false,metrics
const inspect=source=>main.webContents.executeJavaScript(source)
const until=async(fn,label,ms=7500)=>{
    for(let n=0;n<ms;n+=50) {
        if(await fn()) return
        await delay(50)
    }
    throw Error('Timeout: '+label)
}
async function loopback() {
    window.fixture={pads:[],frames:[],voices:[],haptics:[],resets:0,errors:[]}
    const f=window.fixture
    window.addEventListener('error',e=>f.errors.push(e.message))
    window.addEventListener('unhandledrejection',e=>f.errors.push(String(e.reason)))
    // No external STUN or game endpoints. Both peers live in this renderer.
    const RTC=window.RTCPeerConnection
    window.RTCPeerConnection=class extends RTC {constructor() {super({iceServers:[]}); f.local=this}}
    const remote=f.remote=new RTC({iceServers:[]})
    f.pad={connected:true,mapping:'standard',index:2,axes:[0,0,0,0],
        buttons:Array.from({length:17},()=>({value:0,pressed:false})),
        vibrationActuator:{
            effects:['dual-rumble','trigger-rumble'],
            playEffect:async(type,p)=>{ f.haptics.push([type,p.strongMagnitude,p.leftTrigger]) },
            reset:async()=>{ f.resets++ }
        }}
    f.pads[2]=f.pad
    f.press=(i,down)=>{f.pad.buttons[i]={pressed:down,value:Number(down)}}
    navigator.getGamepads=()=>f.pads
    const capture=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices)
    navigator.mediaDevices.getUserMedia=async options=>{
        const stream=await capture(options)
        f.voices.push(stream.getAudioTracks()[0])
        if(f.delayMic) await new Promise(resolve=>{f.allow=resolve})
        return stream
    }
    const canvas=document.createElement('canvas')
    canvas.width=480;canvas.height=270
    const ctx=canvas.getContext('2d')
    setInterval(()=>{
        ctx.fillStyle='#123554'
        ctx.fillRect(0,0,480,270)
        ctx.fillStyle='white'
        ctx.fillRect(Date.now()/10%480,120,16,30)
    },40)
    const stream=canvas.captureStream(25)
    const audio=new AudioContext()
    const dest=audio.createMediaStreamDestination()
    stream.addTrack(dest.stream.getAudioTracks()[0])
    f.audio=audio
    f.answer=async(sdp,initial)=>{
        await remote.setRemoteDescription({type:'offer',sdp})
        if(initial) for(const track of stream.getTracks()) remote.addTrack(track,stream)
        await remote.setLocalDescription(await remote.createAnswer())
        return remote.localDescription.sdp
    }
    f.ice=async candidates=>{
        for(const candidate of candidates)
            if(candidate.candidate?.startsWith('candidate:')) await remote.addIceCandidate(candidate)
        for(let n=0;n<40 && remote.iceGatheringState!=='complete';n++) await new Promise(resolve=>setTimeout(resolve,50))
        return f.candidates
    }
    f.candidates=[]
    remote.onicecandidate=e=>{if(e.candidate)f.candidates.push(e.candidate.toJSON())}
    remote.ondatachannel=event=>{
        const ch=event.channel
        if(ch.label==='message') ch.onmessage=e=>{
            const data=typeof e.data==='string'?e.data:new TextDecoder().decode(e.data)
            if(JSON.parse(data).type==='Handshake') ch.send(JSON.stringify({type:'HandshakeAck'}))
        }
        if(ch.label!=='input') return
        f.input=ch
        ch.binaryType='arraybuffer'
        ch.onmessage=e=>{
            const data=new DataView(e.data)
            if(!(data.getUint8(0)&2)) return
            let off=14
            if(data.getUint8(0)&1) off+=1+28*data.getUint8(off)
            const count=data.getUint8(off++)
            for(let i=0;i<count;i++,off+=23) {
                f.frames.push([data.getUint8(off),data.getUint16(off+1,true),data.getInt16(off+3,true),data.getInt16(off+7,true)])
            }
        }
    }
    return RTCRtpReceiver.getCapabilities('video').codecs.some(c=>c.mimeType==='video/H264')
}
class MockPeer {
    constructor(launch,notify) { this.launch=launch;this.notify=notify }
    async start() {
        main=BrowserWindow.getAllWindows()[0]
        this.notify('waiting',3)
        const client=net.createConnection(process.env.QUICKGAMING_INPUT_SOCKET)
        let buffer=''
        client.on('data',d=>{
            const lines=(buffer+d.toString()).split('\n')
            buffer=lines.pop()
            for(const line of lines) {
                if(line.startsWith('metrics '))metrics=JSON.parse(line.slice(8))
                else status=line
            }
        })
        client.on('error',die)
        const supports=await inspect('('+loopback.toString()+')()')
        note('H264='+supports)
        await delay(850)
        assert.equal(status,'pending')
        fs.writeFileSync(home+'/launch.png',(await main.webContents.capturePage()).toPNG())
        this.active=true
        this.notify('linking')
        check().catch(die)
    }
    async exchange(name,value) {
        if(name==='chat') renegotiated++
        const data=JSON.stringify(value)
        return await inspect(name==='ice'?'fixture.ice('+data+')':'fixture.answer('+data+','+(name==='sdp')+')')
    }
    async keepalive() {}
    async stop() {stopped++;this.active=false}
}
async function check() {
    try {
        await until(()=>connected,'video',10000)
        await until(()=>inspect('fixture.frames.length>4 && fixture.voices.length===1'),'pad and mic')
        await until(()=>renegotiated===1 && inspect("fixture.local.signalingState==='stable'"),'voice renegotiation')
        await until(()=>status==='playing','first video frame')
        assert.equal(await inspect('document.querySelector("video").videoWidth'),480)
        assert.equal(await inspect('fixture.voices[0].readyState'),'live')
        assert.equal(await inspect('typeof require'), 'undefined')
        note('PASS sandbox, WebRTC video, audio, mic and channels')
        assert.equal(await inspect("document.getElementById('numbers').matches('.left.bottom')"),true)
        assert.equal(await inspect("document.getElementById('numbers').style.getPropertyValue('--stat-scale')"),'1.25')
        await inspect('fixture.press(0,true);fixture.pad.axes[0]=.6;fixture.pad.axes[2]=.3')
        await until(()=>inspect('fixture.frames.some(([i,b,x,r])=>i===0 && b===32 && x>13000 && x<20000 && !r)'),'A/B swap and right stick threshold')
        await inspect('fixture.pad.axes[2]=.8')
        await until(()=>inspect('fixture.frames.at(-1)[3]>20000'),'right stick above threshold')
        await inspect('fixture.pad.axes[2]=0')
        await inspect('fixture.press(0,false);fixture.press(8,true);fixture.press(9,true)')
        await until(()=>inspect('fixture.frames.at(-1)?.[1]===2'),'View + Menu')
        await inspect("fixture.press(8,false);fixture.press(9,false);fixture.pad.axes[0]=0;fixture.press(16,true);window.dispatchEvent(new KeyboardEvent('keydown',{key:'a'}))")
        await until(()=>inspect('fixture.frames.at(-1)?.[1]===16'),'keyboard, physical Guide reserved')
        await inspect('fixture.input.send(new Uint8Array([128,0,0,0,100,0,75,0,120,0,0,0,8]))')
        await until(()=>inspect('fixture.haptics.length>0'),'rumble')
        assert.deepEqual(await inspect('fixture.haptics[0]'),['trigger-rumble',.5,.375])
        note('PASS remote wire format, Guide and vibration')
        main.setFullScreen(false)
        await delay(200)
        other=new BrowserWindow({width:400,height:250,show:true,webPreferences:{sandbox:true}})
        other.focus()
        await until(()=>status==='released','release on blur')
        assert.equal(main.webContents.isAudioMuted(),true)
        assert.equal(await inspect('fixture.voices[0].readyState'),'ended')
        assert.equal(await inspect('fixture.resets>0'),true)
        await inspect('fixture.press(16,false);fixture.press(0,true);fixture.frames.length=0;fixture.haptics.length=0;fixture.input.send(new Uint8Array([128,0,0,0,100,0,75,0,50,0,0,0,5]))')
        await delay(380)
        assert.equal(await inspect('fixture.haptics.length'),0)
        assert.equal(await inspect('fixture.frames.length>0 && fixture.frames.slice(-3).every(([,b,x])=>!b && !x)'),true)
        assert.equal(stopped,0)
        await until(()=>metrics?.width>0 && metrics.height>0 && metrics.bitrate>0,'background video measurements')
        assert.equal(status,'released')
        assert.ok(Object.values(metrics).every(Number.isFinite))
        note('PASS live video dimensions and bitrate in the private menu')
        note('PASS menu — neutral controller, stopped haptics and mic, muted audio, session retained')
        await inspect('fixture.delayMic=true')
        other.hide()
        main.focus()
        await until(()=>status==='playing' && inspect('fixture.voices.length===2'),'resume')
        await delay(240)
        assert.equal(await inspect('fixture.frames.every(([,b,x])=>!b && !x)'),true)
        assert.equal(main.webContents.isAudioMuted(),false)
        await inspect('fixture.press(0,false)')
        await delay(140)
        await inspect('fixture.press(0,true)')
        await until(()=>inspect('fixture.frames.at(-1)[1]===32'),'new input')
        other.show()
        other.focus()
        await until(()=>status==='released','second blur')
        await inspect('fixture.allow();fixture.delayMic=false;fixture.press(0,false)')
        await until(()=>inspect("fixture.voices.every(v=>v.readyState==='ended')"),'late permission cancellation')
        other.destroy()
        main.focus()
        await until(()=>status==='playing' && inspect("fixture.voices.length===3 && fixture.voices[2].readyState==='live' && fixture.local.getSenders().filter(s=>s.track).length===1"),'single voice sender after resume')
        assert.equal(renegotiated,1)
        assert.deepEqual(await inspect('fixture.errors'),[])
        assert.equal(stopped,0)
        note('PASS resume guard, fresh keypress, late permission, single audio sender')
        app.on('quit',()=>note(stopped===1?'PASS close exactly once':'FAIL stop count '+stopped))
        main.close()
    } catch(e) {
        note('Window focus='+main.isFocused()+' status='+status)
        note(await inspect("JSON.stringify({errors:fixture.errors,sdp:fixture.remote.localDescription?.sdp.match(/m=[^\\r\\n]+/g),gather:fixture.remote.iceGatheringState,localGather:fixture.local?.iceGatheringState,candidates:fixture.candidates.length,signal:fixture.local?.signalingState,ice:fixture.local?.iceConnectionState,state:document.body.className,message:document.getElementById('message').textContent,frames:fixture.frames.length,voices:fixture.voices.length,voiceStatus:document.getElementById('voice').textContent,focus:document.hasFocus(),hidden:document.hidden})").catch(()=>'no surface'))
        throw e
    }
}
ipcMain.on('connected',()=>{connected=true})
process.on('unhandledRejection',die)
process.on('uncaughtException',die)
app.on('web-contents-created',(_,web)=>web.on('console-message',(_e,details)=> {
    if(details.level==='error') note('RENDER '+details.message.slice(0,180))
}))
app.on('quit',(_,status)=>note('Exit '+status))
const filename=require.resolve(path.join(player,'xbox-stream.cjs'))
require.cache[filename]={loaded:true,exports:MockPeer}
require(path.join(player,'xbox-player.cjs'))
