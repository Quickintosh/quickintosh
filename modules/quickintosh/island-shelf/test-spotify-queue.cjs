const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const script=fs.readFileSync(__dirname+'/quickintosh-queue.js','utf8');
test('publishes manual queue and playlist in Spotify order; tracks updates and avoids duplicate workers',async()=>{
 const snapshots=[],events={},intervals=[];
 const context={Spicetify:{Player:{addEventListener:(name,callback)=>events[name]=callback},Queue:{nextTracks:[
  {contextTrack:{uri:'spotify:track:queued12345',metadata:{title:'Manually queued',artist_name:'First',duration:'120000',image_url:'spotify:image:cover'}}},
  {contextTrack:{uri:'spotify:track:context1234',metadata:{title:'Next in playlist',artist_name:'Second',duration_ms:'180000'}}},
  {contextTrack:{uri:'spotify:track:context1234',metadata:{title:'Repeated playlist entry'}}}
 ]}},fetch:async(url,options)=>snapshots.push(JSON.parse(options.body)),AbortSignal:{timeout:()=>({})},setInterval:callback=>intervals.push(callback),setTimeout};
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
 const c={Spicetify:{Queue:null,Platform:{PlayerAPI:{_queue:{_queue:native}}},Player:{addEventListener(){}}},fetch:async(u,o)=>snapshots.push(JSON.parse(o.body)),setInterval:f=>intervals.push(f),AbortSignal:{timeout:()=>({})},setTimeout};
 vm.createContext(c);await vm.runInContext(script,c);assert.equal(snapshots[0].items[0].title,'From current playlist');
 native.nextTracks=[];await intervals[0]();assert.equal(snapshots[1].items.length,0);
});
