pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import qs.services
import qs.components.glass
Singleton {
    id: root
    property var targets: ({})
    property var cache: ({})
    property var pending: []
    property var current: null
    property var client: null
    property bool buttonsEnabled:true
    property string mode: 'tiled'
    property string nativeCommand: ''
    property bool hideInFlight:false
    property bool animationDone:false
    readonly property bool reduced: SettingsPreferences.accessibility.reduceMotion
    function registerTarget(address, rect, monitor, position) {
        if (!address || !rect || rect.width<=0) return
        const value={x:rect.x,y:rect.y,width:rect.width,height:rect.height,monitor:monitor,position:position}
        if (JSON.stringify(targets[address])===JSON.stringify(value)) return
        const copy=Object.assign({},targets);copy[address]=value;targets=copy
    }
    function request(address, restoring) {
        if (!/^0x[0-9a-f]+$/i.test(address) || current?.address===address || pending.some(p=>p.address===address)) return
        pending=pending.concat([{address:address,restoring:restoring}]);advance()
    }
    function control(address,zoom) {
        if(!/^0x[0-9a-f]+$/i.test(address))return
        const script=zoom ? 'if hl._quickintoshWM then hl._quickintoshWM.zoom('+JSON.stringify(address)+',false) end' : 'hl.dispatch(hl.dsp.window.close({window='+JSON.stringify('address:'+address)+'}))'
        Quickshell.execDetached(['hyprctl','eval',script])
    }
    function advance() {
        if(current || native.running || inventory.running || !pending.length)return
        current=pending[0];pending=pending.slice(1)
        inventory.running=true
    }
    function finish() {
        hideInFlight=false;animationDone=false;current=null;client=null;Qt.callLater(advance)
    }
    function perform(action, address) {
        nativeCommand='if hl._quickintoshWM then hl._quickintoshWM.'+action+'('+JSON.stringify(address)+') end'
        native.running=true
    }
    function animateOrApply() {
        const request=current
        if (!request || !client) {finish();return}
        if (reduced || !request.restoring && !client.quickintoshFrame) {perform(request.restoring?'restore':'minimize',request.address);return}
        if (request.restoring && !cache[request.address]) {perform('restore',request.address);return}
        scene.active=true
    }
    function remember(address, image, geometry) {
        const copy=Object.assign({},cache)
        copy[address]={image:image,client:geometry,time:Date.now()}
        const keys=Object.keys(copy).sort((a,b)=>copy[a].time-copy[b].time)
        while(keys.length>12)delete copy[keys.shift()]
        cache=copy
    }
    function completed(restoring) {
        if(!current)return
        if(restoring)perform('restore',current.address)
        else {animationDone=true;if(!native.running){scene.active=false;finish()}}
    }
    IpcHandler {
        target:'windowManager'
        function minimize(address:string):void{root.request(address,false)}
        function restore(address:string):void{root.request(address,true)}
        function close(address:string):void{root.control(address,false)}
        function zoom(address:string):void{root.control(address,true)}
        function state():string{return JSON.stringify({busy:!!root.current,mode:root.mode,cached:Object.keys(root.cache).length})}
    }
    Process {
        id:inventory;command:['python3',Qt.resolvedUrl('capture_inventory.py').toString().replace(/^file:\/\//,''),root.current?.address || '',root.current?.restoring?'true':'false']
        stdout:StdioCollector{id:clientsOutput}
        onExited:code=>{
            if(code!==0){root.finish();return}
            try {
                const clients=JSON.parse(clientsOutput.text)
                const address=root.current.address
                const live=clients.find(c=>c.address===address)
                root.client=root.current.restoring ? root.cache[address]?.client || live:live
                if(!live){const c=Object.assign({},root.cache);delete c[address];root.cache=c;root.finish();return}
                root.animateOrApply()
            }catch(e){console.warn('Window animation:',e);root.finish()}
        }
    }
    Process {
        id:native;command:['hyprctl','eval',root.nativeCommand]
        onExited:code=>{
            if(code!==0)console.warn('Window operation failed')
            if(root.hideInFlight){root.hideInFlight=false;if(!root.animationDone)return}
            scene.active=false
            if(root.current?.restoring){const c=Object.assign({},root.cache);delete c[root.current.address];root.cache=c}
            root.finish()
        }
    }
    LazyLoader {
        id:scene
        WindowGenie {
            request:root.current
            client:root.client
            target:root.targets[root.current?.address] || null
            snapshot:root.current?.restoring ? root.cache[root.current.address]?.image || null:null
            onCaptured:image=>root.remember(root.current.address,image,root.client)
            onHidden:{root.hideInFlight=true;root.perform('minimize',root.current.address)}
            onDone:restoring=>root.completed(restoring)
            onFailed:{if(root.current)root.perform(root.current.restoring?'restore':'minimize',root.current.address)}
        }
    }
    // Locking stops scene presentation immediately. Never show cached content on a lock screen.
    Connections{target:SettingsPreferences;function onLockedChanged(){if(SettingsPreferences.locked){scene.active=false;root.cache=({});root.pending=[];root.current=null;root.client=null}}}
    Connections{target:Hyprland;function onRawEvent(event){if(event.name==='closewindow'){const key=event.data.startsWith('0x')?event.data:'0x'+event.data;const c=Object.assign({},root.cache);delete c[key];root.cache=c}}}
    FileView {
        id:buttonsFile;path:Quickshell.env('HOME')+'/.config/quickintosh/core/window-buttons';watchChanges:true
        onFileChanged:buttonsFile.reload()
        onLoaded:{root.buttonsEnabled=buttonsFile.text().trim()!=='false';controlsTheme.restart()}
    }
    Connections{target:Theme;function onIsDarkChanged(){controlsTheme.restart()}}
    Timer{id:controlsTheme;interval:40;running:true;onTriggered:if(!controlsThemeProcess.running)controlsThemeProcess.running=true}
    Process{id:controlsThemeProcess;command:['hyprctl','eval','if hl._quickintoshConfigureControls then hl._quickintoshConfigureControls('+(root.buttonsEnabled?'true':'false')+','+(Theme.isDark?'true':'false')+') end']}
    FileView {
        id:modeFile;path:Quickshell.env('XDG_RUNTIME_DIR')+'/quickintosh-window-mode';watchChanges:true
        onFileChanged:modeFile.reload()
        onLoaded:{const value=modeFile.text().trim();root.mode=['macos','tiled','canvas','scrolling'].includes(value)?value:'tiled'}
    }
}
