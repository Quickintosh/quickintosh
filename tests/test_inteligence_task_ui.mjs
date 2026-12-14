import test from 'node:test';import assert from 'node:assert/strict';import {readFile} from 'node:fs/promises';
test('a task completed while the popup is hidden restores its result and clears Stop without replaying speech',async()=>{const form=new URL('../modules/quickintosh/intelligence/approval-form.mjs',import.meta.url).href;const source=(await readFile(new URL('../modules/quickintosh/intelligence/task-ui.js',import.meta.url),'utf8')).replace("'/approval-form.mjs'",JSON.stringify(form));const {taskUI}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));class Element{children=[];hidden=false;append(...nodes){this.children.push(...nodes)}replaceChildren(...nodes){this.children=nodes}setAttribute(){}removeAttribute(){}};const old=globalThis.document;globalThis.document={createElement:()=>new Element()};let value={active:true,job:{id:'task',state:'running',text:''}},spoken=0,rendered='',state;const ui=taskUI({api:async()=>value,root:new Element(),render:text=>rendered=text,onState:v=>state=v,onComplete:()=>spoken++,onError:error=>{throw error}});try{await ui.resume();assert.equal(ui.active,true);ui.close();value={active:false,job:{id:'task',state:'completed',text:'Your project is ready'}};await ui.resume();assert.equal(ui.active,false);assert.equal(rendered,'Your project is ready');assert.equal(state,'idle');assert.equal(spoken,0)}finally{ui.close();globalThis.document=old}});

test('a new conversation never displays the completed result from another chat',async()=>{const form=new URL('../modules/quickintosh/intelligence/approval-form.mjs',import.meta.url).href;const source=(await readFile(new URL('../modules/quickintosh/intelligence/task-ui.js',import.meta.url),'utf8')).replace("'/approval-form.mjs'",JSON.stringify(form));const {taskUI}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));class Element{children=[];hidden=false;append(...nodes){this.children.push(...nodes)}replaceChildren(...nodes){this.children=nodes}}const old=globalThis.document;globalThis.document={createElement:()=>new Element()};let rendered='';const ui=taskUI({api:async()=>({active:false,job:{id:'old',chatId:'old-chat',state:'completed',text:'Old private result'}}),isCurrent:job=>job.chatId==='new-chat',root:new Element(),render:text=>rendered=text,onState:()=>{},onComplete:()=>{},onError:error=>{throw error}});try{await ui.resume();assert.equal(ui.active,null);assert.equal(rendered,'')}finally{ui.close();globalThis.document=old}});
test('opening the assistant does not replay a previous task failure',async()=>{const form=new URL('../modules/quickintosh/intelligence/approval-form.mjs',import.meta.url).href;const source=(await readFile(new URL('../modules/quickintosh/intelligence/task-ui.js',import.meta.url),'utf8')).replace("'/approval-form.mjs'",JSON.stringify(form));const {taskUI}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));class Element{children=[];hidden=false;append(...n){this.children.push(...n)}replaceChildren(){}}const old=globalThis.document;globalThis.document={createElement:()=>new Element()};let errors=0;const ui=taskUI({api:async()=>({active:false,job:{id:'old',state:'failed',text:'',error:'Selected model is at capacity'}}),root:new Element(),render:()=>{},onState:()=>{},onError:()=>errors++});try{await ui.resume();assert.equal(errors,0);assert.equal(ui.active,false)}finally{ui.close();globalThis.document=old}});
test('completed agent messages are relayed once before the overall task finishes',async()=>{const form=new URL('../modules/quickintosh/intelligence/approval-form.mjs',import.meta.url).href;const source=(await readFile(new URL('../modules/quickintosh/intelligence/task-ui.js',import.meta.url),'utf8')).replace("'/approval-form.mjs'",JSON.stringify(form));const {taskUI}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));class Element{children=[];hidden=false;append(...n){this.children.push(...n)}replaceChildren(){}}const old=globalThis.document;globalThis.document={createElement:()=>new Element()};let active=false,count=0,complete=0;const api=async path=>{if(path==='harness/start')active=true;return {active,job:{id:'work',state:active?'running':'completed',phase:'answering',text:'Real tool result',updates:[{id:'message',text:'Real tool result'}]}}};const ui=taskUI({api,root:new Element(),render:()=>{},onState:()=>{},onProgress:()=>count++,onComplete:()=>complete++,onError:error=>{throw error}});try{await ui.start({});assert.equal(count,1);assert.equal(complete,0);assert.equal(ui.active,true);ui.close();await ui.resume();assert.equal(count,1)}finally{ui.close();globalThis.document=old}});

test('reopening a chat never replays its previous answer or a late status response',async()=>{
 const form=new URL('../modules/quickintosh/intelligence/approval-form.mjs',import.meta.url).href;
 const source=(await readFile(new URL('../modules/quickintosh/intelligence/task-ui.js',import.meta.url),'utf8')).replace("'/approval-form.mjs'",JSON.stringify(form));
 const {taskUI}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
 class Element{append(){} replaceChildren(){}}
 const old=globalThis.document;
 globalThis.document={createElement:()=>new Element()};
 const value={active:false,job:{id:'old',chatId:'same',state:'completed',text:'previous answer'}};
 let status=Promise.resolve(value);
 const rendered=[];
 const ui=taskUI({api:()=>status,root:new Element(),isCurrent:job=>job.chatId==='same',
  render:text=>rendered.push(text),onState:()=>{},onError:assert.fail});
 try{
  await ui.resume();
  ui.close();
  const late=Promise.withResolvers();
  status=late.promise;
  const opening=ui.resume();
  ui.close();
  status=Promise.resolve(value);
  await ui.resume();
  late.resolve({active:true,job:{id:'old',state:'running'}});
  await opening;
  assert.deepEqual(rendered,[]);
  assert.equal(ui.active,false);
 }finally{ui.close();globalThis.document=old}
});
