import {test} from 'node:test';import assert from 'node:assert/strict';import {mkdtemp,rm,readdir,readFile,stat} from 'node:fs/promises';import {tmpdir} from 'node:os';import {join} from 'node:path';
import {createService} from '../modules/quickintosh/intelligence/server.mjs';
test('private local service rejects unauthenticated, cross-origin and traversal requests; persistent encrypted sessions',async()=>{
 const root=await mkdtemp(join(tmpdir(),'qi-intelligence-'));let calls=0;
 const fetchImpl=async()=>{calls++;return new Response(JSON.stringify({device_auth_id:'test-device',user_code:'TEST-CODE',interval:5}),{headers:{'content-type':'application/json'}})};
 const service=await createService({state:join(root,'state'),runtime:join(root,'runtime'),fetchImpl});
 const base='http://127.0.0.1:'+service.descriptor.port,headers={authorization:'Bearer '+service.descriptor.access};
 try{
  assert.equal((await fetch(base+'/health')).status,403);
  assert.equal((await fetch(base+'/health',{headers})).status,200);
  assert.equal((await fetch(base+'/health',{headers:{cookie:'quickintosh_access='+service.descriptor.access}})).status,200);
  assert.equal((await fetch(base+'/api/login',{method:'POST',headers:{...headers,origin:'https://example.invalid'}})).status,403);
  assert.equal((await fetch(base+'/sdk/../../server.mjs',{headers})).status,404);
  assert.equal((await fetch(base+'/api/realtime/wm',{method:'POST',headers})).status,404);
  assert.equal((await (await fetch(base+'/api/session',{headers})).json()).status,'unauthenticated');
  const login=await (await fetch(base+'/api/login',{method:'POST',headers})).json();assert.equal(login.userCode,'TEST-CODE');assert.equal(calls,1);
  const pending=await (await fetch(base+'/api/session',{headers})).json();assert.equal(pending.status,'pending');assert.equal('tokens' in pending,false);
  const cookie=await readFile(join(root,'state/session-cookie'),'utf8');assert.ok(cookie.startsWith('lwc_session='));
  const file=(await readdir(join(root,'state'))).find(p=>p.startsWith('session-') && p.endsWith('.json'));assert.ok(file);
  assert.equal((await stat(join(root,'state',file))).mode&0o777,0o600);
  const sdk=await fetch(base+'/sdk/realtime-app-server-browser.ts',{headers});assert.equal(sdk.status,200);assert.equal((await sdk.text()).includes('export interface'),false);
  const html=await fetch(base+'/',{headers});assert.equal(html.status,200);assert.ok(html.headers.get('content-security-policy').includes("frame-ancestors 'none'"));
  const loggedOut=await (await fetch(base+'/api/logout',{method:'POST',headers})).json();assert.equal(loggedOut.status,'unauthenticated');
  assert.equal((await (await fetch(base+'/api/session',{headers})).json()).status,'unauthenticated');
  // Stored tokens are the SDK's AES-GCM ciphertext, never a UI payload.
  const {encryptJson}=await import('../modules/quickintosh/intelligence/vendor/server/src/crypto.ts');
  const secret=await readFile(join(root,'state/secret'),'utf8');const cipher=await encryptJson({accessToken:'TEST-ACCESS-NOT-REAL',refreshToken:'TEST-REFRESH-NOT-REAL'},secret);
  await service.store.set('encrypted-test',{tokensCipher:cipher,status:'authenticated'});
  const stored=await readFile(join(root,'state/session-encrypted-test.json'),'utf8');assert.ok(!stored.includes('TEST-ACCESS'));assert.ok(!stored.includes('TEST-REFRESH'));
 }finally{await service.close();await rm(root,{recursive:true,force:true})}
});
test('device login, account model discovery, response streaming and restart keep credentials server-side',async()=>{
 const root=await mkdtemp(join(tmpdir(),'qi-intelligence-auth-'));let upstream=[];
 const jwt='x.'+Buffer.from(JSON.stringify({exp:Math.floor(Date.now()/1000)+3600,email:'test@example.invalid',name:'Test Account','https://api.openai.com/auth':{chatgpt_account_id:'test-account',chatgpt_plan_type:'plus'}})).toString('base64url')+'.x';
 const fetchImpl=async(input,init)=>{
  const url=String(input);upstream.push(url);
  if(url.endsWith('/deviceauth/usercode'))return Response.json({device_auth_id:'test-device',user_code:'TEST-CODE',interval:5});
  if(url.endsWith('/deviceauth/token'))return Response.json({authorization_code:'not-real',code_verifier:'not-real',code_challenge:'not-real'});
  if(url.endsWith('/oauth/token'))return Response.json({access_token:jwt,id_token:jwt,refresh_token:'NOT-A-REAL-REFRESH',expires_in:3600});
  if(url.includes('/models'))return Response.json({models:[{slug:'entitled-test-model'}]});
  if(url.includes('/responses'))return new Response('data: {"type":"response.output_text.delta","delta":"Test response"}\n\ndata: {"type":"response.completed"}\n\n',{headers:{'content-type':'text/event-stream'}});
  throw Error('Unexpected upstream request: '+url);
 };
 let service=await createService({state:join(root,'state'),runtime:join(root,'runtime'),fetchImpl});
 const access=()=>({authorization:'Bearer '+service.descriptor.access,'content-type':'application/json'});
 const call=async(path,body)=>fetch('http://127.0.0.1:'+service.descriptor.port+'/api/'+path,{method:body===undefined?'GET':'POST',headers:access(),body:body===undefined?undefined:JSON.stringify(body)});
 try{
  await call('login',{});const status=await (await call('status')).json();assert.equal(status.status,'authenticated');assert.equal(status.user.plan,'plus');assert.equal('tokens' in status,false);
  const models=await (await call('models')).json();assert.deepEqual(models.models,['entitled-test-model']);
  await Promise.all([call('models'),call('models'),call('models')]);
  assert.equal(upstream.filter(url=>url.includes('/models')).length,1,'Repeated opens must not refetch account models');
  const denied=await call('responses',{model:'invented-model',input:'Hello'});assert.equal(denied.status,403);
  const response=await call('responses',{model:models.models[0],input:'Hello',stream:true});assert.equal(response.status,200);assert.ok((await response.text()).includes('Test response'));
  for(const file of await readdir(join(root,'state'))){const data=await readFile(join(root,'state',file),'utf8');assert.ok(!data.includes('NOT-A-REAL-REFRESH'));assert.ok(!data.includes(jwt))}
  await service.close();service=await createService({state:join(root,'state'),runtime:join(root,'runtime'),fetchImpl});
  const restored=await (await call('session')).json();assert.equal(restored.user.email,'test@example.invalid');assert.equal(restored.status,'authenticated');
  assert.ok(upstream.every(url=>url.startsWith('https://auth.openai.com/') || url.startsWith('https://chatgpt.com/')));
 }finally{await service.close();await rm(root,{recursive:true,force:true})}
});
test('voice signaling uses the isolated account and closes its app-server session',async()=>{
 const root=await mkdtemp(join(tmpdir(),'qi-intelligence-voice-'));let owner,closed=false;
 const jwt='x.'+Buffer.from(JSON.stringify({exp:Math.floor(Date.now()/1000)+3600,'https://api.openai.com/auth':{chatgpt_account_id:'voice-test-account'}})).toString('base64url')+'.x';
 const fetchImpl=async url=>{
  if(String(url).endsWith('/deviceauth/usercode'))return Response.json({device_auth_id:'d',user_code:'TEST',interval:5});
  if(String(url).endsWith('/deviceauth/token'))return Response.json({authorization_code:'x',code_verifier:'x',code_challenge:'x'});
  if(String(url).endsWith('/oauth/token'))return Response.json({access_token:jwt,id_token:jwt,expires_in:3600});
  if(String(url).includes('/models'))return Response.json({models:['voice-entitled-model']});throw Error('Unexpected call');
 };
 const sessionFactory=options=>{owner=options;return {id:'test-voice',start:async()=> 'v=0\r\n',onEvent:()=>()=>{},close:async()=>{closed=true},resolveConfirmation:async()=>{throw Error('No actions')}}};
 const service=await createService({state:join(root,'state'),runtime:join(root,'runtime'),fetchImpl,sessionFactory});
 const call=(path,method='GET',body)=>fetch('http://127.0.0.1:'+service.descriptor.port+'/api/'+path,{method,headers:{authorization:'Bearer '+service.descriptor.access,'content-type':'application/json'},body:body?JSON.stringify(body):undefined});
 try{
  await call('login','POST',{});await call('status');await call('models');
  await call('preferences','POST',{model:'voice-entitled-model',voice:'cove'});
  assert.deepEqual(await (await call('preferences')).json(),{model:'voice-entitled-model',voice:'cove'});
  await call('preferences','POST',{voice:'invalid'});assert.equal((await (await call('preferences')).json()).voice,'cove');
  const response=await call('realtime/app-server','POST',{sdp:'v=0\r\n',session:{model:'voice-entitled-model',voice:'vale'}});assert.equal(response.status,201);const data=await response.json();assert.ok(data.sessionId);assert.equal(owner.tokens.accountId,'voice-test-account');assert.deepEqual(owner.tools,[]);
  const end=await call('realtime/app-server/'+data.sessionId,'DELETE');assert.ok(end.ok);assert.equal(closed,true);
 }finally{await service.close();await rm(root,{recursive:true,force:true})}
});

test('conversation clock supplies actual local date and forbids empty promises',async()=>{
 const {conversationInstructions}=await import('../modules/quickintosh/intelligence/server.mjs');
 const prompt=conversationInstructions(new Date('2026-12-04T12:00:00Z'));
 assert.match(prompt,/4 December 2026/);assert.match(prompt,/timezone:/);
 assert.match(prompt,/No browsing/);assert.match(prompt,/Never promise/);
});
test('saving the shared ChatGPT login starts model discovery without Refresh',async()=>{
 const root=await mkdtemp(join(tmpdir(),'qi-auto-catalog-'));let calls=0;
 const service=await createService({state:join(root,'state'),runtime:join(root,'runtime'),catalogProbe:async()=>{calls++;return {version:'6.2.1',capabilities:{solAvailable:true,proAvailable:false,extraHighAvailable:false},models:[{id:'chatgpt-web/account-model',name:'Account model',efforts:['medium'],defaultEffort:'medium',contextWindow:90000,autoCompactTokenLimit:80000}]}}});
 const base='http://127.0.0.1:'+service.descriptor.port,headers={authorization:'Bearer '+service.descriptor.access,'content-type':'application/json'};
 try{const result=await fetch(base+'/api/web-account',{method:'POST',headers,body:JSON.stringify({accessToken:'TEST-ACCOUNT-TOKEN-01234567890123456789'})});assert.equal(result.status,200);for(let i=0;i<50&&calls===0;i++)await new Promise(r=>setTimeout(r,10));assert.equal(calls,1);let catalog;for(let i=0;i<50;i++){catalog=await(await fetch(base+'/api/web-catalog',{headers})).json();if(catalog.state==='ready')break;await new Promise(r=>setTimeout(r,10))}assert.equal(catalog.state,'ready');assert.equal(catalog.models[0].id,'chatgpt-web/account-model');assert.equal(calls,1)}finally{await service.close();await rm(root,{recursive:true,force:true})}
});
test('computer observation counts real temporary desktop entries through the protected API',async()=>{
 const root=await mkdtemp(join(tmpdir(),'qi-observe-http-'));const {mkdir,writeFile}=await import('node:fs/promises');const home=join(root,'home'),state=join(root,'state');await mkdir(join(home,'Desktop'),{recursive:true});await mkdir(join(home,'.config'));await writeFile(join(home,'Desktop','file.txt'),'fixture');await mkdir(join(home,'Desktop','Folder'));
 const oldHome=process.env.HOME,oldConfig=process.env.XDG_CONFIG_HOME;process.env.HOME=home;process.env.XDG_CONFIG_HOME=join(home,'.config');const service=await createService({state,runtime:join(root,'runtime'),fetchImpl:async()=>{throw Error('No network allowed')}});const base='http://127.0.0.1:'+service.descriptor.port,headers={authorization:'Bearer '+service.descriptor.access,'content-type':'application/json'};
 try{await fetch(base+'/api/features',{method:'POST',headers,body:'{"agentEnabled":true}'});assert.equal((await fetch(base+'/api/computer/observe',{method:'POST',body:'{}'})).status,403);assert.equal((await fetch(base+'/api/computer/observe',{method:'POST',headers:{...headers,origin:'https://example.invalid'},body:'{}'})).status,403);const value=await(await fetch(base+'/api/computer/observe',{method:'POST',headers,body:'{"kind":"directory","folder":"desktop"}'})).json();assert.equal(value.files,1);assert.equal(value.directories,1);assert.equal(value.total,2);assert.equal(JSON.stringify(value).includes('file.txt'),false)}finally{await service.close();if(oldHome===undefined)delete process.env.HOME;else process.env.HOME=oldHome;if(oldConfig===undefined)delete process.env.XDG_CONFIG_HOME;else process.env.XDG_CONFIG_HOME=oldConfig;await rm(root,{recursive:true,force:true})}
});
