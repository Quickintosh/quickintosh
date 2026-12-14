import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import vm from 'node:vm'

const geometry = {}
vm.runInNewContext(readFileSync(new URL('../modules/quickintosh/island-shelf/RingGeometry.js', import.meta.url), 'utf8'), geometry)
test('all visible slots select clockwise from north', () => {
    for (let count=1; count<=3; count++) {
        for (let index=0; index<count*6; index++) {
            const angle=index*Math.PI/3
            const radius=110+86*Math.floor(index/6)
            assert.equal(geometry.hit(radius*Math.sin(angle), -radius*Math.cos(angle),count),index)
        }
        assert.equal(geometry.hit(0,0,count),-1)
        assert.equal(geometry.hit(0,165+86*(count-1),count),-1)
    }
})
test('rounded sectors are closed and finite', () => {
    for(let band=0;band<3;band++) {
        const path=geometry.sector(63+band*86,154+band*86)
        assert.match(path,/^M .* A .* Q .* A .* Z$/)
        assert.doesNotMatch(path,/NaN|Infinity/)
    }
})
