import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';
import {uiLanguage,strings,taskLabels,localizeMessage} from '../modules/quickintosh/intelligence/ui-locale.mjs';
const base=new URL('../modules/quickintosh/intelligence/',import.meta.url);
for(const [code,expected] of [['pt_BR','pt'],['pt-BR','pt'],['es_ES','es'],['en_US','en'],['auto','en'],['unknown','en']])assert.equal(uiLanguage(code),expected);
for(const language of ['en','pt','es']){
 assert.deepEqual(Object.keys(strings[language]).sort(),Object.keys(strings.en).sort());
 assert.deepEqual(Object.keys(taskLabels(language)).sort(),Object.keys(taskLabels('en')).sort());
 if(language!=='en')for(const text of [...Object.values(strings[language]),...Object.values(taskLabels(language)).filter(x=>typeof x==='string')])assert.ok(!text.includes('Settings'),text);
 assert.equal(localizeMessage('user wrote: Settings /api/model gpt-5',language),'user wrote: Settings /api/model gpt-5');
 assert.equal(localizeMessage(strings.en.auth,language),strings[language].auth);
 assert.equal(localizeMessage(strings.pt.auth,language),strings[language].auth);
}
class Element{
 constructor(tag='div'){this.tagName=tag;this.children=[];this.textContent='';this.value='';this.hidden=false;this.disabled=false;this.dataset={};this.attributes={};this.style={};this.scrollHeight=50;this.classList={add(){},remove(){},toggle(){}};this.validity={valid:true}}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(key,value){this.attributes[key]=value}
 removeAttribute(key){delete this.attributes[key]}
 addEventListener(){}
 focus(){this.focused=true}
 get lastElementChild(){return this.children.at(-1)}
}
const elements=new Map();
const document={documentElement:{lang:'en'},body:new Element(),createElement:tag=>new Element(tag),getElementById:id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id)}};
globalThis.document=document;
const formModule=await readFile(new URL('approval-form.mjs',base),'utf8');
let taskSource=await readFile(new URL('task-ui.js',base),'utf8');
taskSource=taskSource.replace("'/approval-form.mjs'",JSON.stringify('data:text/javascript;base64,'+Buffer.from(formModule).toString('base64'))).replace("'/ui-locale.mjs'",JSON.stringify(new URL('ui-locale.mjs',base).href));
const {taskUI}=await import('data:text/javascript;base64,'+Buffer.from(taskSource).toString('base64'));
let calls=[],approvals=[];
const approval={id:'a',reason:'USER CONTENT Settings',command:'echo Settings',cwd:'/tmp/Settings',form:{type:'object',properties:{name:{type:'string',title:'MODEL field Settings'}},required:['name']}};
const job={id:'j',state:'approval',phase:'waiting',approval};
const root=new Element();
const task=taskUI({api:async(path,body)=>{calls.push({path,body});return {active:true,job}},root,labels:taskLabels('en'),render(){},onState(){},onError:e=>{throw e},onApproval:value=>approvals.push(value)});
await task.start({prompt:'do not translate'});
const section=root.children[0],form=section.children[4],field=form.children[0].children[0],button=section.children[6].children[0];
field.value='draft à conservar';const callCount=calls.length;
for(const language of ['pt','es','en']){
 document.documentElement.lang=language;task.setLabels(taskLabels(language));
 assert.equal(section.children[1].textContent,approval.reason);
 assert.equal(section.children[2].textContent,approval.command);
 assert.equal(section.children[3].textContent,approval.cwd);
 assert.equal(form.children[0].textContent,'MODEL field Settings');
 assert.equal(form.children[0].children[0],field);assert.equal(field.value,'draft à conservar');
 assert.equal(button.textContent,taskLabels(language).allow);
 assert.equal(task.snapshot,job);assert.equal(calls.length,callCount);assert.equal(approvals.length,1);
}
await button.onclick();assert.equal(calls.find(x=>x.path==='harness/approve').body.content.name,field.value);task.close();
// Execute the actual app against a small DOM double. API startup stays pending;
// there is no network, Qt, browser, microphone, credential or graphical session.
let source=await readFile(new URL('app.js',base),'utf8');source=source.replace(/^import .*?;\n/gm,'');
const sandbox={document,window:{},location:{search:'?lang=pt_BR&mode=text'},URLSearchParams,uiLanguage,strings,taskLabels,localizeMessage,taskUI,
 ResizeObserver:class{observe(){}},MutationObserver:class{observe(){}},QWebChannel:class{},qt:{webChannelTransport:{}},
 popupHeightMotion:()=>({set(){},cancel(){}}),speechQueue:()=>({enqueue(){},cancel(){}}),relayEchoes:()=>({}),
 requestAnimationFrame:()=>1,cancelAnimationFrame(){},setTimeout:()=>1,clearTimeout(){},setInterval:()=>1,clearInterval(){},fetch:()=>new Promise(()=>{}),console};
vm.createContext(sandbox);vm.runInContext(source,sandbox);
const input=document.getElementById('input'),messages=document.getElementById('messages');
input.value='unsent draft Settings';input.selectionStart=4;input.selectionEnd=9;messages.append(new Element());messages.children[0].textContent='MODEL ANSWER Settings';
const original=messages.children[0];document.body.dataset.state='thinking';
for(const [code,lang] of [['es','es'],['en','en'],['pt_BR','pt']]){
 sandbox.window.quickintoshSetLanguage(code);
 assert.equal(input.value,'unsent draft Settings');assert.equal(input.selectionStart,4);assert.equal(input.selectionEnd,9);
 assert.equal(messages.children[0],original);assert.equal(original.textContent,'MODEL ANSWER Settings');
 assert.equal(input.attributes['aria-label'],strings[lang].type);assert.equal(document.getElementById('retry').textContent,strings[lang].retry);
 assert.equal(document.body.dataset.state,'thinking');
 assert.equal(document.documentElement.lang,lang==='pt'?'pt-BR':lang);
 document.getElementById('errorMessage').textContent=strings[lang].auth;
}
sandbox.window.quickintoshSetLanguage('es');assert.equal(document.getElementById('errorMessage').textContent,strings.es.auth);
// Existing popup reopen retains frontend draft and transcript while initialization
// is pending. Language change itself never invokes the close/reconnect protocol.
sandbox.window.quickintoshReopen('text');
assert.equal(input.value,'unsent draft Settings');assert.equal(messages.children[0],original);
console.log('Inteligence locale: dictionaries, exact diagnostics, live DOM/task forms and warm reopen passed');
