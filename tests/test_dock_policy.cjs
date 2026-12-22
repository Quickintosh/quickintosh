const assert = require('node:assert/strict')
const vm = require('node:vm')
const fs = require('node:fs')
const path = require('node:path')
const policy = vm.createContext({})
vm.runInContext(fs.readFileSync(path.join(__dirname,'../modules/quickintosh/dock/DockPolicy.js'),'utf8'),policy)
const prefs={innerPadding:8,iconSpacing:3,edgeDistance:4,clickAction:'toggle',clickOverrides:[]}
for (const room of [600,768,1080,1366,1920,2560,3840]) {
  for (const count of [4,12,25,40]) for (const pad of [4,8,24]) for (const gap of [0,3,20]) {
    const m=policy.metrics({...prefs,innerPadding:pad,iconSpacing:gap},96,room,count,2)
    assert(m.size>0 && m.size<=96 && m.gap>=0 && m.gap<=gap)
    assert(Number.isInteger(m.gap) && Number.isInteger(m.size))
    assert.equal(m.thickness,m.size+2*pad)
    assert((count-2)*m.size+24+(count-1)*m.gap+2*pad<=room+1e-6)
  }
}
assert.equal(policy.metrics(prefs,48,1920,15,2).thickness,64)
assert.equal(policy.actionFor(prefs,'kitty'),'toggle')
prefs.clickOverrides=[{id:'kitty',action:'cycle'},{id:'org.gnome.nautilus',action:'restore'}]
assert.equal(policy.actionFor(prefs,'Kitty.desktop'),'cycle')
assert.equal(policy.actionFor(prefs,'quickintosh-finder'),'restore')
assert.equal(policy.actionFor(prefs,'other','Kitty'),'cycle')
assert.equal(policy.actionFor(prefs,'other'),'toggle')
const a={ws:1,address:'0x1',focusOrder:1},b={ws:3,address:'0x2',focusOrder:0}
const hidden={ws:-99,wsName:'2'},latest={ws:-98,wsName:'8'},all=[a,b,hidden,latest]
const pick=(action,active=a.address,windows=all)=>policy.choose(action,windows,active,Number)
assert.equal(pick('new').op,'new')
assert.equal(pick('toggle').op,'minimize')
assert.equal(pick('toggle','0xff').target,b)
assert.equal(pick('restore').target,latest)
assert.equal(pick('focus').target,b)
assert.equal(pick('cycle').target,b)
assert.equal(pick('cycle',b.address).target,a)
assert.equal(pick('focus','',[hidden]).op,'default')
assert.equal(pick('toggle','',[]).op,'default')
console.log('Dock geometry and click actions passed')
