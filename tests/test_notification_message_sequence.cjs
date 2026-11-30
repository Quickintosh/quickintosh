const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const context={};vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(__dirname,'../modules/quickintosh/notification-polish/MessageSequence.js'),'utf8'),context);
assert(context.unchanged(['first','last'],['first','last']));
assert(!context.unchanged(['first'],['first','first']));
assert.equal(JSON.stringify(context.merge(['first','last'],'edited',true)),JSON.stringify(['first','edited']));
assert.equal(JSON.stringify(context.merge(['first','last'],'last',false)),JSON.stringify(['first','last','last']));
assert.equal(JSON.stringify(context.tail(['1','2','3','4'],'')),JSON.stringify(['2','3','4']));
console.log('Notification replacements, repeated sync, and distinct identical messages passed');
