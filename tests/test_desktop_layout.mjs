// Run with QUICKINTOSH_TEST_SOURCE pointing at the built shell.
import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import vm from 'node:vm'
import {library} from './library.mjs'

const root = process.env.QUICKINTOSH_TEST_SOURCE
test('desktop keeps saved slots and only previews new snap targets', {skip: !root}, () => {
    const qml = readFileSync(root + '/ui/desktop/DesktopLayer.qml', 'utf8')
    const names = ['a','b','c','d']
    const WidgetState = {snapDesktopIcons:true, iconPositions:[
        {name:'a',col:0,row:1}, {name:'b',col:0,row:1}, {name:'d',col:1,row:0}
    ]}
    let previews = 0
    const stage = {
        grid:()=>({cols:4,rows:2}),
        computeDrop(){previews++;return {}}
    }
    const DesktopFiles = {model:{count:names.length,get:i=>names[i]}}
    const Grid = {...library('ui/desktop/DesktopGrid.js'), cellAt:(grid,x,y)=>({col:Math.floor(x/10),row:Math.floor(y/10)})}
    const context = vm.createContext({stage,WidgetState,DesktopFiles,Grid})
    for (const name of ['relayout','updatePreview']) {
        const start = qml.indexOf('function '+name+'(')
        assert.ok(start>=0)
        const end = qml.indexOf('\n            }',start)
        assert.ok(end>start)
        stage[name] = vm.runInContext('('+qml.slice(start,end)+'\n})',context)
    }
    stage.relayout()
    assert.deepEqual(Object.values(stage.iconCells).map(p=>[p.col,p.row]).sort(),[[0,0],[0,1],[1,0],[1,1]])
    assert.equal(stage.iconCells.a.row,1)
    assert.equal(stage.iconCells.b.row,0)
    for(let x=0;x<30;x++)stage.updatePreview('a',x,0)
    assert.equal(previews,3)
    WidgetState.snapDesktopIcons=false
    WidgetState.iconPositions[0].col=0.25
    stage.relayout()
    stage.updatePreview('a',40,0)
    assert.equal(previews,3)
    assert.equal(stage.iconCells.a.col,0.25)
})
