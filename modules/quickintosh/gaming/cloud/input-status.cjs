'use strict'
const net=require('node:net')
const fs=require('node:fs')
const path=require('node:path')

// One private, read-only channel per player. Telemetry cannot change the input route.
module.exports=function inputStatus(endpoint,dir) {
    let current='pending\n',neutral=false,video=false
    let server
    const peers=new Set()
    function close() {
        for(const socket of peers) socket.destroy()
        peers.clear()
        if(server?.listening) server.close()
    }
    if(endpoint && path.dirname(endpoint)===path.dirname(dir) && /^input-[a-f0-9]{32}$/.test(path.basename(endpoint))) {
        const folder=fs.lstatSync(path.dirname(endpoint))
        if(folder.isDirectory() && folder.uid===process.getuid() && !(folder.mode&0o077)) {
            server=net.createServer(socket=>{
                if(peers.size>=3) {socket.destroy();return}
                peers.add(socket)
                socket.on('error',()=>socket.destroy())
                socket.on('close',()=>peers.delete(socket))
                socket.on('data',()=>socket.destroy())
                socket.write(current)
            })
            server.on('error',close)
            server.listen(endpoint)
        }
    }
    function metrics(sample) {
        if(!neutral || !video || !sample || !peers.size)return
        const values={}
        for(const name of ['width','height','fps','ping','bitrate','loss','jitter']) {
            const n=sample[name]
            if(Number.isFinite(n) && n>=0 && n<=20000)values[name]=Math.round(n*100)/100
        }
        if(!Object.keys(values).length)return
        const line='metrics '+JSON.stringify(values)+'\n'
        for(const socket of peers)if(!socket.writableLength)socket.write(line)
    }
    function publish() {
        const state=neutral ? (video?'released\n':'released-pending\n') : (video?'playing\n':'pending\n')
        if(current===state) return
        current=state
        for(const socket of peers) {
            if(socket.writableLength>256) socket.destroy()
            else socket.write(state)
        }
    }
    return {
        set(released) {neutral=released;publish()},
        ready(value) {video=value;publish()},
        metrics,close
    }
}
