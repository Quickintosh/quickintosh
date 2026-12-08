const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const rain=vm.createContext({});vm.runInContext(fs.readFileSync(__dirname+'/../modules/quickintosh/personalization/RainSimulation.js','utf8'),rain);
const a=rain.create(123),b=rain.create(123);let peak=0;
for(let frame=0;frame<2400;frame++){
 rain.advance(a,.05);rain.advance(b,.05);assert.equal(JSON.stringify(a),JSON.stringify(b));peak=Math.max(peak,a.drops.length);
 assert(a.drops.length<=24);for(const d of a.drops){assert(d.r>=.018 && d.r<=.038);assert(d.y-d.r<=1);assert(d.momentum<=.9)}
}
assert(peak>=5,'Rain must spawn a visible falling population');
const old=JSON.stringify(a);rain.advance(a,0);assert.equal(JSON.stringify(a),old,'Paused simulation must not move');
const merge=rain.create(1);merge.drops=[{x:.5,y:.5,r:.02,momentum:.1,killed:false},{x:.5,y:.5,r:.019,momentum:.1,killed:false}];rain.advance(merge,0);
assert.equal(merge.drops.length,1);assert(merge.drops[0].r>.02);assert(merge.drops[0].momentum>.1);
console.log('PASS Noctalia rain deterministic spawning, falling, bounded population, area merging, pause');
