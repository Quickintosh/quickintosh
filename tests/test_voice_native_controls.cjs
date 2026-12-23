const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../shell/src/rosa/discord-bridge.js','utf8');
const wait=()=>new Promise(r=>setTimeout(r,65));
test('official Stable/PTB/Canary call actions change audio state and leave the selected channel',async()=>{
 for(const client of ['stable','ptb','canary']){
  let channel='voice-a',muted=false,deaf=false,socket;const snapshots=[],listeners=[],calls=[];
  const dispatcher={subscribe(){},unsubscribe(){},dispatch(){assert.fail('Raw Flux dispatch is not a native call action')}};
  const changed=()=>listeners.forEach(f=>f());
  const stores=[
   {getName:()=> 'UserStore',getCurrentUser:()=>({id:'10'}),getUser:()=>({id:'10',username:'Self'})},
   {getName:()=> 'VoiceStateStore',getVoiceStateForUser:()=>({channelId:channel}),getVoiceStatesForChannel:()=>channel ? [{userId:'10'}]:[],addChangeListener:f=>listeners.push(f)},
   {getName:()=> 'ChannelStore',getChannel:()=>({name:'Call'})},
   {getName:()=> 'MediaEngineStore',...(client==='ptb' ? {isSelfMute:()=>muted,isSelfDeaf:()=>deaf}:{getSelfMute:()=>muted,getSelfDeaf:()=>deaf}),addChangeListener:f=>listeners.push(f)},dispatcher,
   {toggleSelfMute(){calls.push('mute');muted=!muted;changed()},toggleSelfDeaf(){calls.push('deaf');deaf=!deaf;changed()}},
   {selectVoiceChannel(id){calls.push('disconnect');channel=id;changed()}}
  ];
  // A real auxiliary runtime claims arbitrary named methods through RPC proxies.
  const fakeActions=new Proxy({}, {get(t,k){return t[k] || (t[k]=r=>e.get(t,r))}});
  const fakeDispatcher=new Proxy({}, {get(t,k){return t[k] || (t[k]=r=>e.get(t,r))}});
  Object.assign(fakeActions,{toggleSelfMute:fakeActions.toggleSelfMute,toggleSelfDeaf:fakeActions.toggleSelfDeaf,selectVoiceChannel:fakeActions.selectVoiceChannel});
  Object.assign(fakeDispatcher,{dispatch:fakeDispatcher.dispatch,subscribe:fakeDispatcher.subscribe,unsubscribe:fakeDispatcher.unsubscribe});
  const req={c:Object.fromEntries([fakeActions,fakeDispatcher,...stores].map((s,i)=>[i,{exports:{default:s}}]))};
  class WS{static OPEN=1;constructor(){socket=this;this.readyState=1}send(data){snapshots.push(JSON.parse(data))}close(){}}
  const context={WebSocket:WS,DiscordNative:{app:{getReleaseChannel:()=>client}},location:{hostname:'discord.com'},webpackChunkdiscord_app:{push:a=>a[2](req)},setTimeout,clearTimeout,addEventListener(){}};
  vm.runInNewContext(source,context);socket.onopen();assert.equal(snapshots.at(-1).controls,true);
  async function action(action,channelId='voice-a'){await socket.onmessage({data:JSON.stringify({type:'control',channelId,action})});await wait()}
  await action('mute','stale-channel');assert.equal(calls.length,0);
  await action('mute');assert.equal(snapshots.at(-1).participants[0].muted,true);
  await action('mute');assert.equal(snapshots.at(-1).participants[0].muted,false);
  await action('deaf');assert.equal(snapshots.at(-1).participants[0].deaf,true);
  await action('deaf');assert.equal(snapshots.at(-1).participants[0].deaf,false);
  await action('disconnect');assert.equal(snapshots.at(-1).active,false);
  assert.deepEqual(calls,['mute','mute','deaf','deaf','disconnect']);
 }
});
