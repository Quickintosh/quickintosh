// Pure grouping logic shared with the Settings search field.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const path = require('node:path')
const script = fs.readFileSync(path.join(__dirname, '../modules/quickintosh/settings/ShortcutGroups.js'), 'utf8')
const group = vm.runInNewContext(script + '\nsections')
const rows = [
    {name: 'Command S', key: 'Super+S', editable: true},
    {name: 'Command A', key: 'Super+Ctrl+A', editable: true},
    {name: 'Shift Command P', key: 'Super+Shift+P', editable: true},
    {name: 'Toggle right scratchpad (slide from right)', key: 'Super+D', editable: true},
    {name: 'Move window to scratchpad', key: 'Super+Alt+S', editable: true},
    {name: 'Toggle left scratchpad (slide from left)', key: 'Super+J', editable: true, customized: true},
    {name: 'Move window (mouse)', key: 'Super+mouse:272', editable: false},
    {name: 'My own action', key: 'Ctrl+5', editable: true},
]
const section = (query, mac = true) => group(rows, mac, query, text => text === 'Left space' ? 'Espaço à esquerda' : text)
const all = section('')
assert.equal(all[0].title, 'Super Workspaces')
assert.equal(all[0].items[0].caption, 'Espaço à esquerda')
assert.equal(all.flatMap(group => group.items).length, rows.length)
assert.equal(section('espaco a')[0].items[0].key, 'Super+J')
assert.equal(section('Super + J')[0].items[0].customized, true)
assert.equal(section('select all')[0].items[0].name, 'Command A')
assert.equal(section('Super + Ctrl + A')[0].items[0].caption, 'Select All')
for (const query of ['Ctrl+Super+A', 'Control + Command + A', '⌃⌘A', 'cmd ctrl a'])
    assert.equal(section(query)[0].items[0].caption, 'Select All', query)
assert.equal(section('⌘D')[0].items[0].caption, 'Right space')
assert.equal(section('command palette')[0].items[0].key, 'Super+Shift+P')
assert.equal(section('Super+A').length, 0, 'An overridden shortcut must not match Super+Alt')
assert.equal(section('missing').length, 0)
assert.equal(section('mouse')[0].title, 'Hyprland')
assert.equal(section('Command S', false)[0].items[0].caption, 'Command S')
assert.equal(section('My own action')[0].items[0].key, 'Ctrl+5')
console.log('PASS shortcut groups, live overrides, classic, localized search and non-editable rows')
const {buildIndex,filterIndex}=vm.runInNewContext(script+'\n({buildIndex,filterIndex})')
const index=buildIndex(rows.concat(Array.from({length:240},(_,i)=>({name:'Workspace '+i,key:'Super+Alt+'+i,editable:true}))),true,x=>x)
assert.equal(filterIndex(index,'⌥').flatMap(g=>g.items).length,241)
const samples=Array.from({length:1000},(_,i)=>{
    const t=performance.now()
    filterIndex(index,['⌥','⌘⇧P','workspace','missing','⌃'][i%5])
    return performance.now()-t
}).sort((a,b)=>a-b)
console.log('248 rows, filter p95 ms',samples[950], 'max',samples[999])
assert.ok(samples[950]<50)
