'use strict'
const GamepadDriver=require('xbox-xcloud-player/dist/Driver/Gamepad').default

function axis(x,y,deadzone) {
    const length=Math.hypot(x,y)
    if(!(length>deadzone)) return [0,0]
    const ratio=Math.min(1,(length-deadzone)/(1-deadzone))/length
    return [x*ratio,y*ratio]
}

// The library opens slot 0 during the control handshake. A reconnected
// browser device can be at index 2 or higher even when it is the only pad.
class StreamPad extends GamepadDriver {
    constructor(settings) {
        super()
        this.prefs=settings
        this.slots=[]
        this.rumble=new Map()
        this.active=false
        this.neutral=true
    }
    bind() {
        const player=this._application
        const input=player.getChannelProcessor('input')
        input.onMessage=event=>this.vibrate(event.data)
        const keyboard=player._keyboardDriver
        const listen=keyboard.start.bind(keyboard)
        keyboard.start=()=>{ if(this.active && this.prefs.keyboard) listen() }
        const onKey=keyboard.onKeyChange.bind(keyboard)
        keyboard.onKeyChange=(event,down)=>{
            // Key repeat may begin on a different surface.
            if(this.active && !event.repeat) onKey(event,down)
        }
    }
    start() { this.neutral=true }
    stop() {
        clearInterval(this.frame)
        this.frame=null
        this.enable(false)
    }
    enable(active) {
        this.active=active
        const player=this._application
        const keyboard=player._keyboardDriver
        if(active) {
            keyboard.start()
            return
        }
        this.neutral=true
        keyboard.stop()
        const state=keyboard.requestState()
        for(const name of Object.keys(state)) state[name]=0
        for(const slot of this.rumble.keys()) this.silence(slot)
        const input=player.getChannelProcessor('input')
        if(!input) return
        // Never replay frames queued while the previous surface had focus.
        input._gamepadFrames.length=0
        if(player.getChannel('input')?.readyState==='open')
            input.queueGamepadStates(this.requestStates())
    }
    run() {
        if(this.frame) return
        const channel=this._application.getChannelProcessor('input')
        this.frame=setInterval(()=>{
            if(this._application.getChannel('input')?.readyState!=='open') return
            const pads=this.requestStates()
            if(channel.getGamepadQueueLength()>16) channel._gamepadFrames.length=0
            channel.queueGamepadStates(pads)
        },16)
    }
    requestStates() {
        const all=[...navigator.getGamepads()].filter(p=>p?.connected && p.mapping==='standard')
        // Keep logical order stable until a pad is unplugged.
        const next=this.slots.filter(i=>all.some(p=>p.index===i))
        for(const p of all) if(next.length<4 && !next.includes(p.index)) next.push(p.index)
        const control=this._application.getChannelProcessor('control')
        const connected=this._application.getChannel('control')?.readyState==='open'
        for(let i=0;i<Math.max(next.length,this.slots.length);i++) {
            if(next[i]===this.slots[i]) continue
            this.silence(i)
            this.neutral=true
            if(i && connected) {
                if(this.slots[i]!==undefined) control.sendGamepadRemoved(i)
                if(next[i]!==undefined) control.sendGamepadAdded(i)
            }
        }
        this.slots=next
        const pads=next.map(i=>all.find(p=>p.index===i))
        if(!this.active) this.neutral=true
        else if(this.neutral && pads.every(p=>p.buttons.every(b=>!b.pressed && b.value<.25)
            && p.axes.every(v=>Math.abs(v)<.35))) this.neutral=false
        const frames=[]
        for(let i=0;i<Math.max(1,pads.length);i++) {
            const pad=pads[i]
            const d=this.prefs.deadzone/100
            const right=this.prefs.rightDeadzone>=0?this.prefs.rightDeadzone/100:d
            const skip=!pad || this.neutral
            const axes=skip?[0,0,0,0]:[...axis(pad.axes[0],pad.axes[1],d),...axis(pad.axes[2],pad.axes[3],right)]
            const value=this.mapStateLabels(skip?[]:pad.buttons,axes)
            // This preference affects physical gameplay only, never the local Guide or keyboard.
            if(this.prefs.swapAB) [value.A,value.B]=[value.B,value.A]
            value.GamepadIndex=i
            // Guide stays with QuickGaming. View+Menu sends the remote Xbox
            // button instead of also opening both game menus.
            value.Nexus=value.View && value.Menu ? 1:0
            if(value.Nexus) value.View=value.Menu=0
            frames.push(value)
        }
        if(!this.neutral && this.prefs.keyboard) {
            const input=this._application.getChannelProcessor('input')
            frames[0]=input.mergeState(frames[0],this._application._keyboardDriver.requestState(),null)
        }
        return frames
    }
    silence(slot) {
        const pulse=this.rumble.get(slot)
        if(!pulse) return
        this.rumble.delete(slot)
        clearTimeout(pulse.timer)
        try { pulse.actuator.reset()?.catch(()=>{}) } catch {}
    }
    vibrate(data) {
        if(!this.active || !this.prefs.vibration || !(data instanceof ArrayBuffer) || data.byteLength<13) return
        const view=new DataView(data)
        if(view.getUint8(0)!==128 || view.getUint8(2)!==0) return
        const slot=view.getUint8(3)
        this.silence(slot)
        const index=this.slots[slot]
        const actuator=navigator.getGamepads()[index]?.vibrationActuator
        if(!actuator?.playEffect) return
        const duration=Math.min(5000,view.getUint16(8,true))
        if(!duration) return
        const startDelay=Math.min(2000,view.getUint16(10,true))
        const multi=actuator.effects?.includes('trigger-rumble')
        const gain=this.prefs.vibration/100
        const motor=i=>Math.min(1,view.getUint8(i)/100)
        const left=motor(6),right=motor(7)
        const effect={
            duration,startDelay,
            strongMagnitude:gain*Math.max(motor(4),multi?0:left),
            weakMagnitude:gain*Math.max(motor(5),multi?0:right),
            leftTrigger:multi?gain*left:0,rightTrigger:multi?gain*right:0
        }
        const pulse={actuator}
        this.rumble.set(slot,pulse)
        let repeats=Math.min(view.getUint8(12),8)
        const play=()=>{
            if(!this.active || this.rumble.get(slot)!==pulse) return
            try {
                actuator.playEffect(multi?'trigger-rumble':'dual-rumble',effect)?.catch(()=>{})
                if(repeats-- > 0) pulse.timer=setTimeout(play,Math.max(16,duration+startDelay))
            } catch { this.silence(slot) }
        }
        play()
    }
}
module.exports=StreamPad
