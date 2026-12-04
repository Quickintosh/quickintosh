import {test} from 'node:test';import assert from 'node:assert/strict';import {mkdtemp,rm,readFile,stat} from 'node:fs/promises';import {join} from 'node:path';import {tmpdir} from 'node:os';
import {execFile} from 'node:child_process';import {promisify} from 'node:util';
import {createService} from '../modules/quickintosh/intelligence/server.mjs';
import {webVoiceSession,signalWebVoice,voices} from '../modules/quickintosh/intelligence/web-voice.mjs';
import {captionDelta} from '../modules/quickintosh/intelligence/web-captions.js';
test('web voice preserves timezone, maps all nine voices and does not pin a Codex model',()=>{
 for(const voice of voices){const session=webVoiceSession({voice,timezone:'America/Sao_Paulo',timezoneOffsetMinutes:180,language:'pt',model:'codex'});assert.equal(session.timezone_offset_min,180);assert.equal(session.timezone,'America/Sao_Paulo');assert.equal(session.language_code,'pt');assert.equal(session.model_slug,'');assert.equal(session.voice,({arbor:'fathom',sol:'glimmer',spruce:'orbit'})[voice]||voice);assert.deepEqual(session.client_tools,[])}
 assert.equal(webVoiceSession({conversationId:'conversation-id',parentMessageId:'message-id'}).conversation_id,'conversation-id');assert.equal(webVoiceSession({conversationId:'../../bad'}).conversation_id,undefined);
 assert.equal(webVoiceSession({voice:'invalid',timezoneOffsetMinutes:99999}).voice,'vale');assert.equal(webVoiceSession({timezoneOffsetMinutes:99999}).timezone_offset_min,0);
});
test('single-account web session is encrypted, capability/origin protected, revocable and independent of Codex',async()=>{
 const root=await mkdtemp(join(tmpdir(),'qi-web-voice-'));let upstream=[],nextStatus=200;
 const secretToken='TEST-WEB-ACCESS-TOKEN-NOT-REAL-0123456789012345';
 const service=await createService({state:join(root,'state'),runtime:join(root,'runtime','quickintosh-intelligence'),fetchImpl:async(url,options)=>{upstream.push(String(url));assert.equal(String(url),'https://chatgpt.com/realtime/wm?dcid=0');assert.equal(options.headers.authorization,'Bearer '+secretToken);assert.equal(JSON.parse(options.body.get('session')).voice,'fathom');return new Response(nextStatus===200?'v=0\r\n':'PRIVATE-UPSTREAM-ERROR',{status:nextStatus})}});
 const base='http://127.0.0.1:'+service.descriptor.port,headers={authorization:'Bearer '+service.descriptor.access,'content-type':'application/json'};
 const call=(path,method='GET',data)=>fetch(base+'/api/'+path,{method,headers,body:data?JSON.stringify(data):undefined});
 try{
  assert.equal((await call('web-account')).status,200);assert.equal((await (await call('web-account')).json()).status,'unauthenticated');
  assert.equal((await call('realtime/web','POST',{sdp:'v=0\r\n'})).status,401);assert.equal(upstream.length,0);
  assert.equal((await fetch(base+'/api/web-account',{method:'POST',headers:{...headers,origin:'https://example.invalid'},body:JSON.stringify({accessToken:secretToken})})).status,403);
  const logged=await (await call('web-account','POST',{accessToken:secretToken,expires:new Date(Date.now()+3600000).toISOString()})).json();assert.deepEqual(logged,{status:'authenticated',transport:'chatgpt-web',browserReady:false});
  const cli=await promisify(execFile)('python3',['modules/quickintosh/intelligence/control.py','web-status'],{env:{...process.env,HOME:root,XDG_RUNTIME_DIR:join(root,'runtime')}});assert.equal(JSON.parse(cli.stdout).status,'authenticated');
  assert.ok(!(await readFile(join(root,'state/web-account.enc'),'utf8')).includes(secretToken));assert.equal((await stat(join(root,'state/web-account.enc'))).mode&0o777,0o600);
  assert.equal((await call('realtime/web','POST',{sdp:'bad'})).status,400);assert.equal(upstream.length,0);
  const answer=await call('realtime/web','POST',{sdp:'v=0\r\n',session:{voice:'arbor'}});assert.equal(answer.status,200);assert.equal(await answer.text(),'v=0\r\n');
  nextStatus=429;const limited=await call('realtime/web','POST',{sdp:'v=0\r\n',session:{voice:'arbor'}});assert.equal(limited.status,429);assert.deepEqual(await limited.json(),{error:'usage_limit_reached'});
  nextStatus=401;const revoked=await call('realtime/web','POST',{sdp:'v=0\r\n',session:{voice:'arbor'}});assert.equal(revoked.status,401);assert.deepEqual(await revoked.json(),{error:'web_authentication_required'});assert.equal((await (await call('web-account')).json()).status,'unauthenticated');
  await call('web-account','POST',{accessToken:secretToken,expires:'2020-01-01T00:00:00Z'});assert.equal((await call('realtime/web','POST',{sdp:'v=0'})).status,401);
  await call('web-account','DELETE');assert.equal((await (await call('web-account')).json()).status,'unauthenticated');
  assert.ok(upstream.every(url=>!url.includes('codex')));
 }finally{await service.close();await rm(root,{recursive:true,force:true})}
});
test('SDP rejects unexpected bodies and propagates cancellation without retry or fallback',async()=>{
 assert.equal((await signalWebVoice({token:'test',sdp:'v=0',fetchImpl:async()=>new Response('<html>not SDP</html>')})).status,502);
 const abort=new AbortController();abort.abort();await assert.rejects(signalWebVoice({token:'test',sdp:'v=0',signal:abort.signal,fetchImpl:async()=>{throw abort.signal.reason}}));
});
test('web captions handle message snapshots, incremental patches and bound growth',()=>{
 const event={type:'chat_message_delta',payload:{delta:{v:{message:{id:'m1',author:{role:'assistant'},content:{parts:['Today is Friday']}}}}}};
 let state=captionDelta({},event);assert.equal(state.text,'Today is Friday');assert.equal(state.role,'assistant');
 state=captionDelta(state,{type:'chat_message_delta',delta:{v:[{o:'append',p:'/message/content/parts/0/text',v:', December 4.'}]}});assert.equal(state.text,'Today is Friday, December 4.');
 assert.equal(captionDelta(state,{type:'unrelated'}),state);
 assert.equal(captionDelta(state,{type:'chat_message_delta',delta:{v:[{o:'append',p:'/message/content/parts/0/text',v:'a'.repeat(40000)}]}}).text.length,32000);
});
