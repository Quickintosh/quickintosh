// Where desktop icons go: what they answer for a broad set of screens, icons and drags is
// kept as digests in fixtures/desktop-grid.json. RECORD in the environment writes them again.
import test from 'node:test'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync, writeFileSync} from 'node:fs'
import vm from 'node:vm'

const fixture = new URL('fixtures/desktop-grid.json', import.meta.url)
const qml = readFileSync(new URL('../shell/src/ui/desktop/DesktopLayer.qml', import.meta.url), 'utf8')

// Drives the functions of DesktopLayer.qml on a desktop of this size.
function desktopOf({width, height, iconSize, iconSpacing, snap}) {
    const WidgetState = {iconSize, iconSpacing, snapDesktopIcons:snap, iconPositions:[], setIconPositions(list) { this.iconPositions = list }}
    const stage = {width, height}
    const DesktopFiles = {
        names:[], selection:[], selectMany() {},
        model:{get count() { return DesktopFiles.names.length }, get:(i, role) => role === 'fileName' ? DesktopFiles.names[i] : '/' + DesktopFiles.names[i]},
        isSelected:path => DesktopFiles.selection.includes(path), nameOfPath:path => path.slice(1)
    }
    const context = vm.createContext({stage, WidgetState, DesktopFiles})
    for (const name of ['iconW','iconH','iconPad','iconCols','iconRows','iconStepX','iconStepY']) {
        const [, expression] = qml.match(new RegExp(`readonly property \\w+ ${name}: (.*)`))
        stage[name] = vm.runInContext(expression, context)
    }
    for (const name of ['fileNames','relayout','cellX','cellY','cellFromCenter','commitCells','selectedNames','nearestAvoiding','computeDrop','nearestFreeCell','placeImported']) {
        const start = qml.indexOf(`function ${name}(`), end = qml.indexOf('\n            }', start)
        stage[name] = vm.runInContext('(' + qml.slice(start, end) + '\n})', context)
    }
    return {
        cols:stage.iconCols, rows:stage.iconRows,
        layout(names, positions) {
            DesktopFiles.names = names
            WidgetState.iconPositions = positions
            stage.relayout()
            return stage.iconCells
        },
        corner:cell => [stage.cellX(cell.col), stage.cellY(cell.row)],
        plan(name, x, y, selected) {
            DesktopFiles.selection = selected.map(name => '/' + name)
            return stage.computeDrop(name, x, y)
        },
        merged(overrides) {
            stage.commitCells(overrides)
            return WidgetState.iconPositions
        },
        imported(names, point) {
            stage.placeImported(names.map(name => '/' + name), point)
            return WidgetState.iconPositions
        }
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
