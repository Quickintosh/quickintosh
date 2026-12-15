import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import vm from 'node:vm'

const source = name => readFileSync(new URL('../modules/quickintosh/'+name,import.meta.url),'utf8')
const dock = source('dock/TahoeDockSurface.qml')
const wm = source('window-manager/WindowManager.qml')
const rank = vm.runInNewContext('('+wm.slice(wm.indexOf('function rank('),wm.indexOf('    property bool macKeys'))+')')
function click(instances) {
    const calls = []
    const context = {
        Qt:{ShiftModifier:1}, instances, controller:{hiddenDestinations:{}},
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
    const context = {minimizedWindows:[], WindowManager:{rank}, send(){}, appIcon:()=>'/icon',
        clients:[first,last,{address:'0xc',wsName:'1'}].map(w=>({...w,pid:1,workspace:{name:w.wsName}}))}
    const tiles=vm.runInNewContext(dock.slice(dock.indexOf('function identifyClients('),dock.indexOf(' onProcessIdentitiesChanged:'))+
        '\nidentifyClients(clients); ungroupedMinimized([{instances:[clients[0]]}])',context)
    assert.equal(tiles.length,1)
    assert.deepEqual(click(tiles[0].instances),[['restore','0xb',true]])
})
