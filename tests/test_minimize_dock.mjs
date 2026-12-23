import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import vm from 'node:vm'

const source = name => readFileSync(new URL('../shell/src/'+name,import.meta.url),'utf8')
const dock = source('tahoedock/TahoeDockSurface.qml')
const wm = source('services/WindowManager.qml')
const rank = vm.runInNewContext('('+wm.slice(wm.indexOf('function rank('),wm.indexOf('    property bool macKeys'))+')')
const Policy = vm.createContext({})
vm.runInContext(source('tahoedock/DockPolicy.js'),Policy)
function click(instances,clickAction='default',focusedAddress='') {
    const calls = []
    const context = {
        Qt:{ShiftModifier:1}, instances, controller:{focusedAddress,hiddenDestinations:{}},
        Policy, DesktopEntries:{heuristicLookup:()=>null}, options:{clickOverrides:[],clickAction},
        focusWindow: address=>calls.push(['focus',address]),
        WindowManager:{rank,macKeys:true,request:(address,restore)=>calls.push(['restore',address,restore])},
        Quickshell:{execDetached:args=>calls.push(['unhide',args.at(-1)])}
    }
    vm.runInNewContext(dock.slice(dock.indexOf('function activate(entry'),dock.indexOf(' function menu(entry'))+'\nactivate({kind:"app",instances},0,null)',context)
    return calls
}
const first = {address:'0xa',ws:-10,wsName:'special:hidden_qimin_100_1'}
const last = {address:'0xb',ws:-11,wsName:'special:hidden_qimin_101_3'}
test('prefer visible MRU over minimized windows',()=>{
    assert.deepEqual(click([last,{address:'0xc',ws:2,focusOrder:3},{address:'0xd',ws:1,focusOrder:0},first]),[['focus','0xd']])
})
test('restore only the last minimized window or the exact thumbnail',()=>{
    for(const list of [[first,last],[last,first]])assert.deepEqual(click(list),[['restore','0xb',true]])
    assert.deepEqual(click([first]),[['restore','0xa',true]])
})
test('unhide without restoring minimized siblings',()=>{
    const calls=click([last,{address:'0xc',ws:-20,wsName:'special:hidden_editor'}])
    assert.equal(calls.length,1)
    assert.match(calls[0][1],/unhide\("0xc"\)/)
})
test('a filtered utility stays restorable without duplicating an existing Dock item',()=>{
    const context = {identitySignature:'', minimizedWindows:[], WindowManager:{rank}, send(){}, appIcon:()=>'/icon',
        clients:[first,last,{address:'0xc',wsName:'1'}].map(w=>({...w,pid:1,workspace:{name:w.wsName}}))}
    const tiles=vm.runInNewContext(dock.slice(dock.indexOf('function identifyClients('),dock.indexOf(' onProcessIdentitiesChanged:'))+
        '\nidentifyClients(clients); ungroupedMinimized([{instances:[clients[0]]}])',context)
    assert.equal(tiles.length,1)
    assert.deepEqual(click(tiles[0].instances),[['restore','0xb',true]])
})

test('running icons keep their place when windows are raised, opened or closed',()=>{
    const original=source('ui/dock/Dock.qml')
    const order=vm.runInNewContext('('+original.slice(original.indexOf('function stableOrder('),original.indexOf('    function _rebuildGroupedClients'))+')')
    const plain=value=>Array.from(value)
    assert.deepEqual(plain(order([],['a','b'])),['a','b'])
    assert.deepEqual(plain(order(['a','b'],['b','a'])),['a','b'])
    assert.deepEqual(plain(order(['a','b'],['c','b','a'])),['a','b','c'])
    assert.deepEqual(plain(order(['a','b','c'],['c','a'])),['a','c'])
})

test('only a click made during the restore keeps the arriving window from taking focus',()=>{
    const run=({mode='macos',restoring=true,next='other'})=>{
        const context={root:{mode,current:{address:'0xa',restoring},restoringOver:'before',superseded:false},
            native:{running:false},nativeCommand:'',ToplevelManager:{activeToplevel:next}}
        const body=wm.slice(wm.indexOf('    function focusMoved('),wm.indexOf('    function animateOrApply('))
        vm.runInNewContext('with(root){'+body+'\nfocusMoved();perform("'+(restoring?'restore':'minimize')+'","0xa")}',context)
        return context.nativeCommand
    }
    assert.match(run({}),/restore\("0xa",false\)$/)
    assert.match(run({next:'before'}),/restore\("0xa"\)$/)
    assert.match(run({next:null}),/restore\("0xa"\)$/)
    assert.match(run({mode:'tiled'}),/restore\("0xa"\)$/,'Focus that follows the pointer is not a choice')
    assert.match(run({restoring:false}),/minimize\("0xa"\)$/)
})

test('toggle, cycle, focus and restore dispatch the chosen window',()=>{
    const a={address:'0x1',ws:1,focusOrder:0}, b={address:'0x2',ws:3,focusOrder:1}
    const windows=[first,b,a,last]
    assert.deepEqual(click(windows,'toggle',a.address),[['restore',a.address,false]])
    assert.deepEqual(click(windows,'cycle',a.address),[['focus',b.address]])
    assert.deepEqual(click(windows,'focus',a.address),[['focus',a.address]])
    assert.deepEqual(click(windows,'restore',a.address),[['restore',last.address,true]])
})
