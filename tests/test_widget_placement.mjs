// Where desktop widgets go and how large they get: the answers for a broad set of screens and
// layouts are kept as digests in fixtures/widget-placement.json. RECORD writes them again.
import test from 'node:test'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync, writeFileSync} from 'node:fs'
import vm from 'node:vm'
import {library} from './library.mjs'

const fixture = new URL('fixtures/widget-placement.json', import.meta.url)
const source = name => readFileSync(new URL(`../shell/src/${name}`, import.meta.url), 'utf8')

// The functions of a singleton, on an object that stands for its root.
function methods(qml, root, context) {
    vm.createContext(Object.assign(context, {root}))
    for (const [, name] of qml.matchAll(/^    function (\w+)\(/gm)) {
        const start = qml.indexOf(`    function ${name}(`), line = qml.slice(start, qml.indexOf('\n', start))
        const end = line.endsWith('}') ? start + line.length : qml.indexOf('\n    }', start) + 6
        root[name] = vm.runInContext(`(${qml.slice(start, end).trim()})`, context)
    }
    return root
}
const Placement = library('services/WidgetPlacement.js')
const I18n = {tr:text => text}
const registry = source('services/WidgetRegistry.qml')
const WidgetRegistry = methods(registry, {
    types:vm.runInNewContext(registry.slice(registry.indexOf('property var types: [') + 20, registry.indexOf('\n    ]') + 6), {I18n}),
    legacy:{ram:{type:'battery', variant:''}}, sizeLabels:{}
}, {I18n})

function desktopOf({width, height, grid, icons, widgets}) {
    const step = {coarse:167, fine:16, finer:4}[grid]
    return methods(source('services/WidgetState.qml'), {
        desktop:widgets, notifCenter:[], pendingConfiguration:{}, insertOrigins:{}, galleryDrag:null, resizingId:'', editingId:'',
        cell:153, gap:14, step:167, placementStep:step, desktopOffsetX:4, desktopOffsetY:44, badgeOutset:7, widgetLeft:7,
        areaWidth:width, areaHeight:height, allowCtrlFreePlacement:true, avoidDesktopIcons:!!icons.length
    }, {WidgetRegistry, DesktopFiles:{layout:icons}, Placement, expireOrigins:{restart() {}}, Date:{now:() => 1}})
}

function random(seed) {
    return () => {
        seed = seed + 0x6d2b79f5 | 0
        let t = Math.imul(seed ^ seed >>> 15, 1 | seed)
        t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t
        return ((t ^ t >>> 14) >>> 0) / 4294967296
    }
}

const screens = [[1912, 1036], [1272, 676], [2552, 1396], [1072, 1876], [400, 300], [120, 90]]
const kinds = WidgetRegistry.types.flatMap(({type}) => WidgetRegistry.tilesOf(type).map(tile => ({type, ...tile})))
    .map(({type, size, variant}) => ({type, size, variant})).concat({type:'ram', size:'l'}, {type:'unknown', size:'m'})

function digests() {
    const found = {}
    for (const [width, height] of screens) for (const grid of ['coarse', 'fine', 'finer']) for (const count of [0, 2, 9, 40]) {
        const name = `${width}x${height} ${grid} ${count} widgets`
        const next = random(name.length * 104729 + width * height + count)
        const pick = list => list[Math.floor(next() * list.length)]
        const icons = next() < .5 ? [] : Array.from({length:12}, (_, i) => ({x:4 + width - 104 - 106 * Math.floor(i / 5), y:52 + 130.29 * (i % 5), w:96, h:108}))
        const entry = id => ({id, ...pick(kinds), x:Math.round((next() * 1.4 - .2) * width), y:Math.round((next() * 1.4 - .2) * height),
            ...next() < .3 ? {customWidth:Math.round(next() * 900), customHeight:Math.round(next() * 900)} : {},
            ...next() < .15 ? {locked:true} : {}, ...next() < .3 ? {freePosition:true} : {}})
        const answers = []
        const state = desktopOf({width, height, grid, icons, widgets:Array.from({length:count}, (_, i) => entry(`w${i}`))})
        const outcome = () => state.desktop.map(({id, x, y, size, customWidth, customHeight, freePosition}) => [id, x, y, size, customWidth, customHeight, freePosition])
        for (let turn = 0; turn < 8; turn++) {
            const one = entry('new'), id = `w${Math.floor(next() * (count + 1))}`
            const x = (next() * 1.4 - .2) * width, y = (next() * 1.4 - .2) * height, free = next() < .3
            answers.push([state.sizeOf(one), state.sizeOf(one.size), state.desktopSize(one), state.desktopSize(one.size), state.resizeLimits(one),
                state.widgetX(x, one.customWidth || 153), state.widgetY(y, one.customHeight || 153),
                state.snap(one, x, y, free), state.freeSlot(state.desktop, id, one), Placement.nearestFree(state.area(), state.obstacles(state.desktop, id), state.desktopSize(one), x, y),
                state.collides(state.desktop, id, x, y, 200, 100)])
            const before = state.desktop
            state.moveWidget(id, x, y, free)
            answers.push(outcome())
            answers.push(state.resizeWidgetTo(id, next() * 900, next() * 900, free, ...next() < .5 ? [x, y] : []), outcome())
            state.resizeWidget('desktop', id, pick(['s', 'm', 'l']))
            answers.push(outcome())
            state.addWidget('desktop', one.type, one.size, one.variant, 'dark')
            state.addWidgetAt('desktop', one.type, one.size, one.variant, x, y, 'light', free)
            answers.push(outcome())
            if (turn % 2) state.desktop = before
        }
        found[name] = createHash('sha256').update(JSON.stringify(answers)).digest('hex').slice(0, 24)
    }
    return found
}

test('widgets are sized, placed, moved and resized as recorded', () => {
    const found = digests()
    if (process.env.RECORD) writeFileSync(fixture, JSON.stringify(found, null, 1) + '\n')
    assert.deepEqual(found, JSON.parse(readFileSync(fixture, 'utf8')))
})

test('a widget dropped on another goes to the nearest place that keeps the gap', () => {
    const state = desktopOf({width:1280, height:800, grid:'fine', icons:[], widgets:[{id:'a', type:'image', size:'s', x:160, y:160}, {id:'b', type:'clock', size:'s', x:700, y:500}]})
    state.moveWidget('b', 200, 170, false)
    assert.deepEqual([state.desktop[1].x, state.desktop[1].y], [336, 176])
    state.moveWidget('b', 17.5, 23, true)
    assert.deepEqual([state.desktop[1].x, state.desktop[1].y, state.desktop[1].freePosition], [17.5, 23, true])
})
