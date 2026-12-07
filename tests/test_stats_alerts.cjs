const fs=require('fs'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync('modules/quickintosh/island-shelf/StatsAlerts.js','utf8').replace(/^\.pragma library\s*/,'');const box={};vm.createContext(box);vm.runInContext(source,box);
function sample(state,now,value=94,on=true){return box.step(state,{cpu:value},now,on)}
let state={},events=[];for(let t=0;t<=120000;t+=2000){const next=sample(state,t);state=next.state;events.push(...next.events)}assert.equal(events.length,1);assert.equal(events[0].key,'cpu');
for(let t=122000;t<=240000;t+=2000){const next=sample(state,t);state=next.state;assert.equal(next.events.length,0)}
state=sample(state,242000,84).state;for(let t=244000;t<=364000;t+=2000){const next=sample(state,t);state=next.state;if(t===364000)assert.equal(next.events.length,1);else assert.equal(next.events.length,0)}
assert.equal(Object.keys(sample(state,366000,94,false).state).length,0);
assert.equal(Object.keys(sample(state,366000,NaN).state).length,0);
let gap=sample({},0).state;gap=sample(gap,120000).state;assert.equal(gap.cpu.since,120000);assert.equal(sample(gap,122000).events.length,0);
let interrupted={};for(let t=0;t<120000;t+=2000)interrupted=sample(interrupted,t).state;interrupted=sample(interrupted,120000,89).state;assert.equal(sample(interrupted,122000).events.length,0);
const multi=box.step({}, {cpu:99,memory:99,gpu:99,disk:99,temperature:99},0,true);assert.equal(Object.keys(multi.state).length,5);
console.log('PASS sustained two-minute threshold, one alert per episode, hysteresis/rearm, lock/disable/sensor loss, sleep gap and five metrics');
