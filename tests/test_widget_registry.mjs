// The widget table against the files and sizes it names; nothing else links a type to its file.
import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync, readdirSync} from 'node:fs'
import vm from 'node:vm'
import {library} from './library.mjs'

const shell = new URL('../shell/src/', import.meta.url)
const registry = readFileSync(new URL('services/WidgetRegistry.qml', shell), 'utf8')
const types = vm.runInNewContext(registry.slice(registry.indexOf('property var types: [') + 20, registry.indexOf('\n    ]') + 6), {I18n:{tr:text => text}})
const folder = new URL('ui/widgets/types/', shell)
const files = readdirSync(folder).filter(name => name.endsWith('.qml')).map(name => name.slice(0, -4))

test('every type has one row, a file and sizes that exist', () => {
    const {PRESETS} = library('services/WidgetPlacement.js')
    assert.equal(new Set(types.map(row => row.type)).size, types.length)
    for (const {type, file, sizes, variants = []} of types) {
        assert.ok(files.includes(file), `${type}: ${file}.qml`)
        for (const size of [sizes, ...variants.map(variant => variant.sizes)].flat()) assert.ok(size === 's' || PRESETS[size], `${type}: ${size}`)
    }
})

test('every file belongs to a type', () => {
    const used = new Set()
    const visit = name => {
        if (used.has(name) || !files.includes(name)) return
        used.add(name)
        for (const [, other] of readFileSync(new URL(name + '.qml', folder), 'utf8').matchAll(/\b([A-Z]\w+)(?:\s*\{|\.qml)/g)) visit(other)
    }
    for (const {file} of types) visit(file)
    assert.deepEqual(files.filter(name => !used.has(name)), [])
})
