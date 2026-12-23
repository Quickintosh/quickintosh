const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const script=fs.readFileSync(__dirname+'/../shell/src/island-shelf/quickintosh-queue.js','utf8');
test('publishes manual queue and playlist in Spotify order; tracks updates and avoids duplicate workers',async()=>{
 const snapshots=[],events={},intervals=[];
 const context={Spicetify:{Player:{addEventListener:(name,callback)=>events[name]=callback},Queue:{nextTracks:[
  {contextTrack:{uri:'spotify:track:queued12345',metadata:{title:'Manually queued',artist_name:'First',duration:'120000',image_url:'spotify:image:cover'}}},
  {contextTrack:{uri:'spotify:track:context1234',metadata:{title:'Next in playlist',artist_name:'Second',duration_ms:'180000'}}},
  {contextTrack:{uri:'spotify:track:context1234',metadata:{title:'Repeated playlist entry'}}}
 ]}},fetch:async(url,options)=>snapshots.push(JSON.parse(options.body)),AbortSignal:{timeout:()=>({})},setInterval:callback=>intervals.push(callback),setTimeout,clearTimeout};
 vm.createContext(context);await vm.runInContext(script,context);
 assert.deepEqual(snapshots[0].items.map(i=>i.title),['Manually queued','Next in playlist','Repeated playlist entry']);
 assert.equal(snapshots[0].items[0].art,'https://i.scdn.co/image/cover');assert.equal(snapshots[0].items[0].length,120);
 context.Spicetify.Queue.nextTracks.reverse();await events.songchange();assert.equal(snapshots[1].items[0].title,'Repeated playlist entry');
 context.Spicetify.Queue.nextTracks=[];await intervals[0]();assert.deepEqual(snapshots[2].items,[]);
 await vm.runInContext(script,context);assert.equal(intervals.length,1);
 context.Spicetify.Queue.nextTracks=null;await intervals[0]();assert.equal(snapshots.length,3);
});
test('uses the native queue controller while Spotify leaves Player.origin unbound',async()=>{
 const snapshots=[],intervals=[];const native={nextTracks:[{uri:'spotify:track:context1234',metadata:{title:'From current playlist'}}]};
 const c={Spicetify:{Queue:null,Platform:{PlayerAPI:{_queue:{_queue:native}}},Player:{addEventListener(){}}},fetch:async(u,o)=>snapshots.push(JSON.parse(o.body)),setInterval:f=>intervals.push(f),AbortSignal:{timeout:()=>({})},setTimeout,clearTimeout};
 vm.createContext(c);await vm.runInContext(script,c);assert.equal(snapshots[0].items[0].title,'From current playlist');
 native.nextTracks=[];await intervals[0]();assert.equal(snapshots[1].items.length,0);
});
test('native queue move is acknowledged once and stale requests cannot move a track',async()=>{
 const snapshots=[],intervals=[],calls=[];let responses=0;
 const entries=['a','b','c'].map(uid=>({contextTrack:{uid,uri:'spotify:track:duplicate123',metadata:{title:uid}}}));
 const queue={nextTracks:entries,queueRevision:'r1'};
 const command={id:'a'.repeat(32),action:'move',track:{uid:'c',uri:'spotify:track:duplicate123'},anchor:{uid:'a',uri:'spotify:track:duplicate123'},position:'before',revision:'r1',expiresAt:Date.now()+5000};
 const api={_queue:{_queue:queue},async reorderQueue(tracks,where){calls.push({tracks,where});const moved=queue.nextTracks.splice(queue.nextTracks.findIndex(t=>t.contextTrack.uid===tracks[0].uid),1)[0];queue.nextTracks.splice(queue.nextTracks.findIndex(t=>t.contextTrack.uid===where.before.uid),0,moved);queue.queueRevision='r2'}};
 const c={Spicetify:{Queue:null,Player:{addEventListener(){}},Platform:{PlayerAPI:api}},fetch:async(u,o)=>{snapshots.push(JSON.parse(o.body));return {status:200,json:async()=>({commands:++responses<=2 ? [command]:[]})}},AbortSignal:{timeout:()=>({})},setInterval:f=>intervals.push(f),setTimeout,clearTimeout};
 vm.createContext(c);await vm.runInContext(script,c);
 for(let n=0;n<50 && responses<3;n++)await new Promise(r=>setTimeout(r,2));
 assert.equal(calls.length,1);assert.deepEqual(queue.nextTracks.map(t=>t.contextTrack.uid),['c','a','b']);assert.equal(snapshots[1].completed[0].ok,true);assert.equal(snapshots[0].reorderable,true);
 responses=0;command.id='b'.repeat(32);command.revision='stale';await intervals[0]();
 for(let n=0;n<50 && responses<3;n++)await new Promise(r=>setTimeout(r,2));
 assert.equal(calls.length,1);assert.equal(snapshots.at(-1).completed[0].ok,false);
});
test('an unresponsive native queue operation times out and releases the worker',async()=>{
 const snapshots=[];let requests=0;
 const queue={queueRevision:'r1',nextTracks:['a','b'].map(uid=>({contextTrack:{uid,uri:'spotify:track:duplicate123',metadata:{title:uid}}}))};
 const command={id:'c'.repeat(32),action:'move',track:{uid:'a',uri:'spotify:track:duplicate123'},anchor:{uid:'b',uri:'spotify:track:duplicate123'},position:'after',revision:'r1',expiresAt:Date.now()+550};
 const c={Spicetify:{Queue:queue,Player:{addEventListener(){}},Platform:{PlayerAPI:{reorderQueue:()=>new Promise(()=>{})}}},fetch:async(u,o)=>{snapshots.push(JSON.parse(o.body));return{status:200,json:async()=>({commands:++requests===1 ? [command]:[]})}},AbortSignal:{timeout:()=>({})},setInterval(){},setTimeout,clearTimeout};
 vm.createContext(c);await vm.runInContext(script,c);
 for(let n=0;n<100 && snapshots.length<2;n++)await new Promise(r=>setTimeout(r,4));
 assert.equal(snapshots[1].completed[0].ok,false);assert.match(snapshots[1].completed[0].error,/too long/);assert.deepEqual(queue.nextTracks.map(t=>t.contextTrack.uid),['a','b']);
});
test('shared context UID uses a unique URI for native move, not the wrong song',async()=>{
 const snapshots=[],calls=[];let requests=0;
 const queue={queueRevision:'r1',nextTracks:['a','b','c'].map(n=>({contextTrack:{uid:'shared',uri:'spotify:track:'+n.repeat(12),metadata:{title:n}}}))};
 const command={id:'d'.repeat(32),action:'move',track:{uid:'shared',uri:'spotify:track:'+'c'.repeat(12)},anchor:{uid:'shared',uri:'spotify:track:'+'a'.repeat(12)},position:'before',revision:'r1',expiresAt:Date.now()+5000};
 const matches=(row,ref)=>ref.uid && row.contextTrack.uid ? row.contextTrack.uid===ref.uid:row.contextTrack.uri===ref.uri;
 const api={_queue:{_queue:queue},async reorderQueue(tracks,where){calls.push(tracks[0]);const [moved]=queue.nextTracks.splice(queue.nextTracks.findIndex(t=>matches(t,tracks[0])),1);queue.nextTracks.splice(queue.nextTracks.findIndex(t=>matches(t,where.before)),0,moved);queue.queueRevision='r2'}};
 const c={Spicetify:{Player:{addEventListener(){}},Platform:{PlayerAPI:api}},fetch:async(u,o)=>{snapshots.push(JSON.parse(o.body));return{status:200,json:async()=>({commands:++requests===1 ? [command]:[]})}},AbortSignal:{timeout:()=>({})},setInterval(){},setTimeout,clearTimeout};
 vm.createContext(c);await vm.runInContext(script,c);
 for(let n=0;n<50 && snapshots.length<2;n++)await new Promise(r=>setTimeout(r,2));
 assert.equal(calls[0].uid,'');assert.deepEqual(queue.nextTracks.map(t=>t.contextTrack.metadata.title),['c','a','b']);assert.equal(snapshots[1].completed[0].ok,true);
});
