'use strict'
const {contextBridge,ipcRenderer}=require('electron')
function listen(name) {
    return callback=>ipcRenderer.on(name,(_, ...args)=>callback(...args))
}
contextBridge.exposeInMainWorld('quickgaming',{
    configuration:()=>ipcRenderer.invoke('session'),
    exchange:(name,body)=>ipcRenderer.invoke('exchange',name,body),
    onState:listen('state'),onPlay:listen('play'),onForeground:listen('foreground'),
    exit:()=>ipcRenderer.send('exit'),lost:()=>ipcRenderer.send('lost'),
    released:id=>ipcRenderer.send('released',id),
    metrics:sample=>ipcRenderer.send('metrics',sample),
    connected:()=>ipcRenderer.send('connected')
})
