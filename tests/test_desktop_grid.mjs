// Where desktop icons go: what they answer for a broad set of screens, icons and drags is
// kept as digests in fixtures/desktop-grid.json. RECORD in the environment writes them again.
import test from 'node:test'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync, writeFileSync} from 'node:fs'
import vm from 'node:vm'
import {library} from './library.mjs'

const fixture = new URL('fixtures/desktop-grid.json', import.meta.url)
const qml = readFileSync(new URL('../shell/src/ui/desktop/DesktopIconGrid.qml', import.meta.url), 'utf8')

const Grid = library('ui/desktop/DesktopGrid.js')

// Asks the grid what the desktop asks, on a desktop of this size.
function desktopOf({width, height, iconSize, iconSpacing, snap}) {
    const grid = {}
    const context = vm.createContext({stage:Object.assign(grid, {width, height}), WidgetState:{iconSize, iconSpacing}})
    for (const [property, name] of Object.entries({iconW:'iconW', iconH:'iconH', iconPad:'pad', iconCols:'cols', iconRows:'rows', iconStepX:'stepX', iconStepY:'stepY'})) {
        const [, expression] = qml.match(new RegExp(`readonly property \\w+ ${property}: (.*)`))
        grid[name] = grid[property] = vm.runInContext(expression, context)
    }
    let cells = {}, paths = {}
    return {
        cols:grid.cols, rows:grid.rows,
        layout(names, positions) {
            paths = {}
            for (const name of names) paths[name] = '/' + name
            return cells = Grid.layout(grid, names, positions, snap)
        },
        corner:cell => [Grid.cellX(grid, cell.col), Grid.cellY(grid, cell.row)],
        plan(name, x, y, selected) {
            const group = Object.keys(paths).filter(name => selected.includes(name))
            return Grid.planDrop(grid, cells, name, x, y, group.includes(name) ? group : [name], snap)
        },
        merged:overrides => Grid.positions(cells, overrides),
        imported:(names, point) => Grid.positions(cells, Grid.planArrivals(grid, cells, names, point))
    }
}

function random(seed) {
    return () => {
        seed = seed + 0x6d2b79f5 | 0
        let t = Math.imul(seed ^ seed >>> 15, 1 | seed)
        t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t
        return ((t ^ t >>> 14) >>> 0) / 4294967296
    }
}

// Objects list names like 2024 first, and already have a "constructor".
const special = ['Folder', '2024', '7', 'constructor', '__proto__', 'a,b.txt']
const screens = [[1912, 1036], [1272, 676], [2552, 1396], [792, 556], [1072, 1876], [292, 156], [3432, 1396]]

function digests() {
    const found = {}
    for (const [width, height] of screens) for (const [iconSize, iconSpacing] of [[56, 40], [32, 0], [128, 80]]) for (const snap of [true, false]) {
        const name = `${width}x${height} icons ${iconSize}+${iconSpacing} ${snap ? 'grid' : 'free'}`
        const next = random(name.length * 7919 + width * height + iconSize)
        const desktop = desktopOf({width, height, iconSize, iconSpacing, snap})
        const answers = [desktop.cols, desktop.rows]
        for (const count of [0, 1, 6, 25, 90]) {
            const names = Array.from({length:count}, (_, i) => special[i] || `File ${i}.txt`)
            for (let round = 0; round < 6; round++) {
                const positions = []
                for (const name of [...names, 'gone.txt', names[0]]) {
                    if (next() < .3) continue
                    const at = extent => next() < .08 ? [null, undefined, -1, extent + 3][Math.floor(next() * 4)] :
                        next() < .5 ? Math.floor(next() * extent) : next() * extent
                    positions.push({name, col:at(desktop.cols), row:at(desktop.rows)})
                }
                const cells = desktop.layout(names, positions)
                answers.push(cells, Object.values(cells).map(desktop.corner))
                for (let drag = 0; drag < 8 && count; drag++) {
                    const name = names[Math.floor(next() * count)]
                    const selected = names.filter(() => next() < [0, .1, .5, 1][drag % 4])
                    const x = (next() * 1.4 - .2) * width, y = (next() * 1.4 - .2) * height
                    const overrides = desktop.plan(name, x, y, selected)
                    answers.push([name, overrides, desktop.merged(overrides)])
                    if (drag % 3 === 0) desktop.layout(names, desktop.merged(overrides))
                }
                const incoming = ['New.txt', names[2] || 'Other.txt', 'constructor']
                answers.push(desktop.imported(incoming.slice(0, 1 + round % 3), {x:next() * width, y:next() * height}))
            }
        }
        const text = JSON.stringify(answers, (_, value) => value === undefined ? 'undefined' : Number.isNaN(value) ? 'NaN' : value)
        found[name] = createHash('sha256').update(text).digest('hex').slice(0, 24)
    }
    return found
}

test('icons lie, move, make room and arrive as recorded', () => {
    const found = digests()
    if (process.env.RECORD) writeFileSync(fixture, JSON.stringify(found, null, 1) + '\n')
    assert.deepEqual(found, JSON.parse(readFileSync(fixture, 'utf8')))
})

test('an icon dropped on another changes places with it', () => {
    const desktop = desktopOf({width:1912, height:1036, iconSize:56, iconSpacing:40, snap:true})
    const cells = desktop.layout(['a', 'b', 'c'], [])
    assert.deepEqual(Object.entries(cells).map(([name, {col, row}]) => [name, col, row]), [['a', 0, 0], ['b', 0, 1], ['c', 0, 2]])
    const [x, y] = desktop.corner(cells.c)
    assert.deepEqual(JSON.parse(JSON.stringify(desktop.merged(desktop.plan('a', x + 48, y + 54, ['a'])))),
        [{name:'a', col:0, row:2}, {name:'b', col:0, row:1}, {name:'c', col:0, row:0}])
})

test('no name takes an icon off the desktop', () => {
    for (const snap of [true, false]) {
        const desktop = desktopOf({width:1912, height:1036, iconSize:56, iconSpacing:40, snap})
        for (const selected of [['Folder'], special]) {
            desktop.layout(special, [])
            const saved = [...desktop.merged(desktop.plan('Folder', 900, 500, selected))]
            assert.deepEqual(saved.map(entry => entry.name).sort(), [...special].sort())
            for (const {name, col, row} of saved) assert.ok(Number.isFinite(col) && Number.isFinite(row), name)
        }
    }
})
