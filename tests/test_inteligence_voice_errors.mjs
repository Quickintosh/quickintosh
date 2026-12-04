import {test} from 'node:test';import assert from 'node:assert/strict';
import {createService} from '../modules/quickintosh/intelligence/server.mjs';
const {ChatGPTRealtimeAppServerSession}=await import('../modules/quickintosh/intelligence/vendor/server/src/realtime-app-server.ts');
for(const [message,code] of [['You have hit your usage limit. private account detail','usage_limit_reached'],['Token revoked','authentication_required'],['Unexpected upstream failure','voice_unavailable']])test('realtime rejection cancels SDP wait: '+code,async()=>{
 const session=new ChatGPTRealtimeAppServerSession({tokens:{accessToken:'fixture',accountId:'fixture'},tools:[],executeTool:async()=>({output:{}})});
 const pending=session.waitForNotification('thread/realtime/sdp',30000);
 const outcome=assert.rejects(pending,error=>error.code===code && !error.message.includes('private account detail'));
 const began=Date.now();session.handleNotification('thread/realtime/error',{message});await outcome;
 assert.ok(Date.now()-began<1000);await session.close();
});
test('real child-process handshake reports quota before SDP instead of waiting for its timeout',async()=>{
 const {mkdtemp,writeFile,rm}=await import('node:fs/promises');const {tmpdir}=await import('node:os');const {join}=await import('node:path');
 const root=await mkdtemp(join(tmpdir(),'qi-voice-protocol-'));const fixture=join(root,'fixture.mjs');
 await writeFile(fixture,`import{createInterface}from'node:readline';for await(const line of createInterface({input:process.stdin})){const x=JSON.parse(line);if(!x.id)continue;let result={};if(x.method==='thread/start')result={thread:{id:'fixture-thread'}};console.log(JSON.stringify({id:x.id,result}));if(x.method==='thread/realtime/start')console.log(JSON.stringify({method:'thread/realtime/error',params:{threadId:'fixture-thread',message:"You've hit your usage limit."}}));}`);
 const session=new ChatGPTRealtimeAppServerSession({tokens:{accessToken:'fixture',accountId:'fixture'},tools:[],executeTool:async()=>({output:{}}),command:[process.execPath,fixture]});
 try{const began=Date.now();await assert.rejects(session.start({sdp:'v=0\r\n',model:'fixture-model'}),error=>error.code==='usage_limit_reached');assert.ok(Date.now()-began<5000)}finally{await session.close();await rm(root,{recursive:true,force:true})}
});
