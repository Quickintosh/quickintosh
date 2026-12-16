import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import vm from 'node:vm'

// The production functions, with the compositor and the panel replaced.
const source = readFileSync(new URL('../modules/quickintosh/window-manager/WindowSwitching.qml.inc',import.meta.url),'utf8')
const dockSource = readFileSync(new URL('../modules/quickintosh/dock/DockIcons.qml',import.meta.url),'utf8')
const windowIcons = dockSource.slice(dockSource.indexOf('function isStudio'),dockSource.lastIndexOf('}'))
const wm = readFileSync(new URL('../modules/quickintosh/window-manager/WindowManager.qml',import.meta.url),'utf8')
const functions = [...source.matchAll(/^    function [\s\S]*?^    }$/gm)].map(m=>m[0]).join('\n')
const rank = vm.runInNewContext('('+wm.slice(wm.indexOf('function rank('),wm.indexOf('    property bool macKeys'))+')')
const win = (address,appId,title,workspace='1') => ({appId,title,ipc:{address,class:appId,pid:1,workspace:{id:1,name:workspace}}})

function shell(windows, active=windows[0]) {
    const calls = []
    const timer = name=>({running:false,restart(){this.running=true;calls.push(name)},stop(){this.running=false}})
    const root = {opened:false,shown:false,apps:[],index:0,mru:windows.slice(),pending:'',appCatalog:{}}
    const context = {root,calls,console:{log(){}},
        ToplevelManager:{toplevels:{values:windows},activeToplevel:active},
        Hyprland:{refreshToplevels(){},toplevels:{values:windows.map(w=>({wayland:w,address:w.ipc.address.slice(2),lastIpcObject:w.ipc}))}},
        WindowManager:{rank}, StageManagerState:{selectAddress:()=>false}, AppRegistry:{clients:{},lookup:id=>({name:id.toUpperCase()})},
        Dock:{DockIcons:{isStudio:vm.runInNewContext(windowIcons+';isStudio'),byName:()=>'icon'}}, IconResolver:{byName:()=>'icon',generic:()=>'icon'},
        Quickshell:{execDetached:args=>calls.push(args.at(-1))},
        revealTimer:timer('reveal'),idleTimer:timer('idle'),settleTimer:timer('settle'),expiryTimer:timer('expiry')}
    vm.createContext(context)
    vm.runInContext(functions+'\nfor(const f of [normalize,hyprFor,track,build,step,cancel,commit,activate,layerClosed,activeChanged])root[f.name]=f',context)
    return {root,calls,context,activated:()=>calls.filter(c=>/activate/.test(c)).map(c=>c.match(/0x\w+/)[0])}
}
const A=win('0xa','kitty','notes'), B=win('0xb','kitty','build'), C=win('0xc','ardia','Inbox')

test('every window is its own entry, in last-used order',()=>{
    const s=shell([A,B,C]);s.root.step(1)
    assert.deepEqual(Array.from(s.root.apps,a=>a.addr),['0xa','0xb','0xc'])
    assert.equal(s.root.index,1)
    s.root.commit();assert.deepEqual(s.activated(),['0xb'])
})
test('captions tell windows of one application apart',()=>{
    const s=shell([A,B,C]);s.root.step(1)
    assert.deepEqual(Array.from(s.root.apps,a=>a.caption),['notes','build','ARDIA'])
})
test('a quick tap switches immediately and never shows the keyboard-grabbing panel',()=>{
    const s=shell([A,C]);s.root.step(1)
    assert.equal(s.root.shown,false);s.root.commit()
    assert.deepEqual(s.activated(),['0xc']);assert.equal(s.root.opened,false)
})
test('after the panel was shown, focus waits until its keyboard grab is gone',()=>{
    const s=shell([A,C]);s.root.step(1);s.root.shown=true;s.root.commit()
    assert.deepEqual(s.activated(),[]);assert.ok(s.context.settleTimer.running)
    s.root.layerClosed('another-layer');assert.deepEqual(s.activated(),[])
    s.root.layerClosed('quickshell:switcher');assert.deepEqual(s.activated(),['0xc'])
    s.root.layerClosed('quickshell:switcher');assert.deepEqual(s.activated(),['0xc'])
})
test('a click elsewhere cancels a late switch',()=>{
    const s=shell([A,C]);s.root.step(1);s.root.shown=true;s.root.commit()
    s.context.settleTimer.running=false;s.root.activeChanged();s.root.layerClosed('quickshell:switcher')
    assert.deepEqual(s.activated(),[])
})
test('releasing the modifier twice commits once, and cancel commits nothing',()=>{
    const s=shell([A,C]);s.root.step(1);s.root.commit();s.root.commit();assert.equal(s.activated().length,1)
    const c=shell([A,C]);c.root.step(1);c.root.cancel();c.root.commit();assert.equal(c.activated().length,0)
})
test('minimized windows stay reachable after the visible ones',()=>{
    const old=win('0xd','kitty','old','special:hidden_qimin_100_1'), recent=win('0xe','kitty','recent','special:hidden_qimin_200_1')
    const s=shell([old,A,recent,C],A);s.root.step(1)
    assert.deepEqual(Array.from(s.root.apps,a=>a.addr),['0xa','0xc','0xe','0xd'])
    s.root.step(1);s.root.commit();assert.deepEqual(s.activated(),['0xe'])
})
test('with nothing focused the first tab selects the most recent window',()=>{
    const s=shell([A,C],null);s.root.step(1);assert.equal(s.root.index,0)
    const r=shell([A,B,C],null);r.root.step(-1);assert.equal(r.root.index,2)
})
test('windows opened before the shell use the compositor history',()=>{
    const used=(w,order)=>({...w,ipc:{...w.ipc,focusHistoryID:order}})
    const a=used(A,2), b=used(B,1), c=used(C,0), s=shell([a,b,c],c);s.root.mru=[c];s.root.step(1)
    assert.deepEqual(Array.from(s.root.apps,x=>x.addr),['0xc','0xb','0xa'])
})
test('both directions wrap',()=>{
    const s=shell([A,B,C]);s.root.step(-1);assert.equal(s.root.index,2);s.root.step(1);assert.equal(s.root.index,0)
})
test('choosing a window that closed before its address was known does nothing',()=>{
    const s=shell([A,C]);s.root.step(1);Object.assign(s.root.apps[1],{addr:'',handle:null})
    s.root.commit();assert.equal(s.root.opened,false);assert.deepEqual(s.activated(),[])
})

test('Studio under Vinegar wins over the Wine host identity',()=>{
    const studio=win('0xd','wine','Project')
    studio.ipc.class='RobloxStudioBeta.exe'
    const s=shell([studio,A])
    s.context.AppRegistry.clients['1']={name:'Wine',icon:'wine'}
    s.root.step(1)
    assert.equal(s.root.apps[0].name,'Roblox Studio')
    assert.equal(s.root.apps[0].cls,'RobloxStudioBeta.exe')
})
test('window icons use the current material for Studio and absolute app paths',()=>{
    const env={root:{icons:{'MacTahoe-dark:roblox':'dark.png','MacTahoe-light:roblox':'light.png'}},
        AppearanceState:{iconDark:true},Quickshell:{shellDir:'/shell'},
        AppRegistry:{lookup:()=>null},LayeredIcons:{resolve:(...args)=>args}}
    const resolve=vm.runInNewContext(windowIcons+';forWindow',env)
    assert.deepEqual(resolve('robloxstudiobeta.exe',{icon:'wine'}),['file:///shell/dark.png','roblox',true])
    env.AppearanceState.iconDark=false
    assert.deepEqual(resolve('RobloxStudioBeta.exe'),['file:///shell/light.png','roblox',true])
    assert.deepEqual(resolve('org.vinegarhq.Sober',{icon:'/apps/sober.png'}),['file:///apps/sober.png','/apps/sober.png',true])
})
