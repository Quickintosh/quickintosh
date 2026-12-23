const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const dir=path.join(__dirname,'../shell/src/island-shelf');
const source=fs.readFileSync(path.join(dir,'ActivityData.qml'),'utf8');
const body=source.split('readonly property var value:{')[1].split('\n function action')[0].replace(/\}\s*$/, '');
const data=new Function('context','fraction','I18n',`const kind='download',label='',demo={};${body}`);
const I18n={tr:text=>text};
const rules={};vm.createContext(rules);vm.runInContext(fs.readFileSync(path.join(dir,'IconRules.js'),'utf8').replace('.pragma library',''),rules);
const spec=JSON.parse(fs.readFileSync(path.join(dir,'icon_policy.json')));
for(const progress of [.1,.45,.9]){
 const event=data({progress,status:'active'},-1,I18n);
 assert.equal(event.fraction,progress);
 assert.equal(event.icon,'download');
 const glyph=rules.resolve(spec,{iconPolicySatelliteSize:999},event,'satellite');
 assert.ok(glyph.size<=16);
 assert.equal(glyph.icon,'download');
 assert.equal(event.fraction*360,progress*360);
}
for(const progress of [null,undefined,-1])assert.equal(data({progress},-1,I18n).fraction,-1);
const done=data({progress:1,status:'completed'},-1,I18n);
assert.equal(done.icon,'check');assert.equal(done.fraction,1);
assert.equal(data({progress:.4,status:'failed'},-1,I18n).status,'failed');
console.log('PASS: download updates, unknown progress, completion/failure and satellite glyph bounds');
