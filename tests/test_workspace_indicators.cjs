const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const policy={};vm.createContext(policy);
vm.runInContext(fs.readFileSync(path.join(__dirname,'../modules/quickintosh/workspace-indicators/WorkspacePolicy.js'),'utf8'),policy);
const model=(workspaces,current)=>JSON.parse(JSON.stringify(policy.model(workspaces,current)));
const work=(id,count=1)=>({id,name:String(id),count});
let rows=model([work(1),work(2),work(3),work(9),work(4,0)],work(9));
assert.deepEqual(rows.map(r=>r.target),[1,2,3,9]);
assert.equal(rows[3].target,9);assert.equal(rows[3].active,true);
assert.equal(rows.filter(r=>r.active).length,1);
rows=model([work(1),work(1),work(7,0)],work(7,0));
assert.deepEqual(rows.map(r=>r.target),[1,7]);
rows=model([work(1),{id:-1337,name:'gaming',count:1},{id:-2,name:'special:superleft',count:5}],work(1));
assert.deepEqual(rows.map(r=>r.target),['name:gaming',1]);
assert.equal(rows[0].gaming,true);assert.equal(rows[0].active,false);
rows=model([work(1),{id:-1337,name:'gaming',count:0}],work(1));
assert.deepEqual(rows.map(r=>r.target),[1]);
rows=model([work(1)],{id:-1337,name:'gaming',count:0});
assert.equal(rows[0].target,'name:gaming');assert.equal(rows[0].active,true);
rows=model([work(1),{id:-1,name:'special:hidden_window',count:1}],{id:1,name:'1'});
assert.deepEqual(rows.map(r=>r.target),[1]);
assert.deepEqual(model([],null),[]);
assert.deepEqual(model([],{id:-7,name:'hidden',type:'special'}),[]);
const inventory=policy.occupied([{workspace:{id:9,name:'9'},mapped:true},{workspace:{id:9,name:'9'},hidden:true},{workspace:{name:'gaming'},mapped:true},{workspace:{id:7,name:'7'},mapped:false}]);
assert.deepEqual(JSON.parse(JSON.stringify(inventory)),[{id:9,name:'9',type:'',count:1},{id:0,name:'gaming',type:'',count:1}]);
assert.equal(model([work(1),work(1000000)],work(1)).length,2);

console.log('PASS sparse IDs, occupied filtering, active empty workspace, conditional gaming, deduplication and special-workspace exclusion');

let hints={};
const event=(name,data,output='DP-1')=>hints=policy.workspaceEvent(hints,name,data,output);
event('workspacev2','2,2');
assert.equal(hints['DP-1'].id,2);
assert.deepEqual(model([work(3),work(5)],hints['DP-1']).map(r=>r.target),[2,3,5]);
for(const id of [9,1,2,9,2])event('workspacev2',id+','+id);
assert.equal(hints['DP-1'].id,2);
assert.equal(model([work(3),work(5)],hints['DP-1']).filter(r=>r.active)[0].target,2);
event('focusedmon','HDMI-A-1,9');
assert.equal(hints['DP-1'].id,2);assert.equal(hints['HDMI-A-1'].id,9);
event('workspacev2',',gaming','HDMI-A-1');assert.equal(hints['HDMI-A-1'].name,'gaming');
event('activespecialv2','-99,special:left,DP-1');assert.equal(hints['DP-1'].id,2);
event('workspace','special:left');assert.equal(hints['DP-1'].id,2);
event('workspace','3');assert.equal(hints['DP-1'].id,3);
event('monitorremoved','HDMI-A-1');assert.equal(hints['HDMI-A-1'],undefined);
console.log('PASS immediate workspace events, rapid switches, independent outputs, gaming and special-event isolation');

// Reservations and stale empty workspace objects never create extra pills.
const local = {name:'eDP-1'}, external = {name:'DP-2'};
const spaces=[3,7,9,12].map(id=>({...work(id),monitor:id===9?external:local}));
const clients=[3,9,12].map(id=>({workspace:work(id),mapped:true}));
clients.push({workspace:work(7),hidden:true});
for (let i=0;i<500;i++){
 const id=i%2?3:12;
 const rows=policy.forOutput(spaces,work(id),local.name,clients,['12','7']);
 assert.deepEqual(Array.from(rows,r=>r.target),[12,3]);
 assert.equal(rows.filter(r=>r.active).length,1);
 assert.equal(policy.step(rows,'',1).target,id===3?12:3);
}
assert.equal(policy.step([], '', -1),null);
console.log('PASS 500 switches with empty, hidden and foreign desktops');
