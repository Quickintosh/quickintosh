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
    {name: 'Toggle right scratchpad (slide from right)', key: 'Super+D', editable: true},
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
assert.equal(section('missing').length, 0)
assert.equal(section('mouse')[0].title, 'Hyprland')
assert.equal(section('Command S', false)[0].items[0].caption, 'Command S')
assert.equal(section('My own action')[0].items[0].key, 'Ctrl+5')
console.log('PASS shortcut groups, live overrides, classic, localized search and non-editable rows')
