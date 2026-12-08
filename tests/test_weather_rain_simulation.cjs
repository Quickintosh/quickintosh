const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const sim=vm.createContext({});vm.runInContext(fs.readFileSync('modules/quickintosh/personalization/RainSimulation.js','utf8'),sim);
const first=sim.create(41),second=sim.create(41);
for(let i=0;i<400;i++){sim.advance(first,.05);sim.advance(second,.05);assert(first.drops.length<=24);for(const d of first.drops){assert(Number.isFinite(d.y));assert(d.momentum<=.45);assert(d.hold>=0);}}
assert.equal(JSON.stringify(first),JSON.stringify(second));
const snapshot=JSON.stringify(first);sim.advance(first,0);assert.equal(JSON.stringify(first),snapshot);
assert(first.drops.length>=3);assert(new Set(first.drops.map(d=>d.gravity)).size>=3);
const before=new Map(first.drops.map(d=>[d.id,d.y]));for(let i=0;i<10;i++)sim.advance(first,.05);
const motion=first.drops.filter(d=>before.has(d.id)).map(d=>d.y-before.get(d.id));assert(Math.max(...motion)-Math.min(...motion)>.01);
const oldIds=new Set(first.drops.map(d=>d.id));for(let i=0;i<400;i++)sim.advance(first,.05);assert(first.drops.every(d=>!oldIds.has(d.id)));
console.log('PASS deterministic independent speeds/pauses, zero-delta, bounded live count, finite coordinates and exit cleanup');
